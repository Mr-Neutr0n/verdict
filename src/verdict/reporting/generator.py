"""Report Generator orchestrator. See docs/architecture.md §6.7."""

from __future__ import annotations

import os
import shutil
from pathlib import Path

from verdict.core.models import EvidenceRef, TimelineEvent
from verdict.reporting.base import report_renderer_registry
from verdict.scenario_engine.runner import ScenarioResult

DEFAULT_FORMATS = ("json", "markdown", "html")


class ReportGenerator:
    def __init__(self, output_dir: Path) -> None:
        self.output_dir = output_dir

    def _resolve_source(self, path: Path) -> Path | None:
        if not path.is_absolute():
            lexical_assets = Path(os.path.normpath(self.output_dir / "assets"))
            lexical_candidate = Path(os.path.normpath(self.output_dir / path))
            if (
                lexical_candidate != lexical_assets
                and lexical_candidate.is_relative_to(lexical_assets)
            ):
                candidate_in_output = self.output_dir / path
                if candidate_in_output.is_file():
                    return candidate_in_output.resolve()
        if path.is_file():
            return path.resolve()
        return None

    def _prune_assets(self, assets_dir: Path, retained_files: set[Path]) -> None:
        if not assets_dir.exists():
            return
        for child in list(assets_dir.rglob("*")):
            if child.is_symlink() or (
                child.is_file() and child.resolve() not in retained_files
            ):
                child.unlink()
        for child in sorted(
            (p for p in assets_dir.rglob("*") if p.is_dir()),
            key=lambda p: len(p.parts),
            reverse=True,
        ):
            if not any(child.iterdir()):
                child.rmdir()
        if not any(assets_dir.iterdir()):
            assets_dir.rmdir()

    def _bundle_evidence(self, result: ScenarioResult) -> ScenarioResult:
        # Resolve and cache all input evidence paths before mutating output_dir/assets
        # so replacing a symlinked assets directory or copying new files never
        # invalidates or shadows subsequent relative references.
        resolved_sources = [
            self._resolve_source(ref.path)
            for event in result.timeline.events
            for ref in (
                *event.evidence_refs,
                *(r for ar in event.assertion_results for r in ar.evidence_refs),
            )
        ]

        assets_dir = self.output_dir / "assets"
        was_symlink_dir = assets_dir.is_symlink()
        if was_symlink_dir:
            assets_dir.unlink()
        local_assets_dir = self.output_dir.resolve() / "assets"

        copied: dict[Path, Path] = {}
        retained_files: set[Path] = set()
        reserved_names: set[str] = set()

        if not was_symlink_dir:
            for resolved_src in resolved_sources:
                if resolved_src is not None and resolved_src.is_relative_to(local_assets_dir):
                    rel_inside = resolved_src.relative_to(local_assets_dir)
                    copied[resolved_src] = Path("assets") / rel_inside
                    retained_files.add(resolved_src)
                    reserved_names.add(rel_inside.parts[0])

        next_index = 0
        resolved_iter = iter(resolved_sources)

        def rewrite_ref(ref: EvidenceRef) -> EvidenceRef:
            nonlocal next_index
            resolved_src = next(resolved_iter)
            if resolved_src is None:
                return ref
            if resolved_src in copied:
                return ref.model_copy(update={"path": copied[resolved_src]})
            while True:
                candidate = f"{next_index}-{ref.path.name}"
                next_index += 1
                if candidate not in reserved_names:
                    dest_name = candidate
                    break
            reserved_names.add(dest_name)
            assets_dir.mkdir(parents=True, exist_ok=True)
            dest_file = assets_dir / dest_name
            if dest_file.is_symlink():
                dest_file.unlink()
                shutil.copyfile(resolved_src, dest_file)
            elif dest_file.exists():
                if not os.path.samefile(resolved_src, dest_file):
                    dest_file.unlink()
                    shutil.copyfile(resolved_src, dest_file)
            else:
                shutil.copyfile(resolved_src, dest_file)
            retained_files.add(dest_file.resolve())
            rel_path = Path("assets") / dest_name
            copied[resolved_src] = rel_path
            return ref.model_copy(update={"path": rel_path})

        events: list[TimelineEvent] = []
        for event in result.timeline.events:
            rewritten_event_refs = [rewrite_ref(ref) for ref in event.evidence_refs]
            rewritten_assertions = [
                ar.model_copy(
                    update={"evidence_refs": [rewrite_ref(ref) for ref in ar.evidence_refs]}
                )
                for ar in event.assertion_results
            ]
            events.append(
                event.model_copy(
                    update={
                        "evidence_refs": rewritten_event_refs,
                        "assertion_results": rewritten_assertions,
                    }
                )
            )
        self._prune_assets(assets_dir, retained_files)
        return result.model_copy(
            update={"timeline": result.timeline.model_copy(update={"events": events})}
        )

    def generate(
        self, result: ScenarioResult, formats: tuple[str, ...] = DEFAULT_FORMATS
    ) -> dict[str, Path]:
        if not formats:
            self.output_dir.mkdir(parents=True, exist_ok=True)
            return {}
        renderers = [(name, report_renderer_registry.get(name)) for name in formats]
        self.output_dir.mkdir(parents=True, exist_ok=True)
        portable_result = self._bundle_evidence(result)
        rendered = [
            (name, renderer.extension, renderer.render(portable_result))
            for name, renderer in renderers
        ]
        paths: dict[str, Path] = {}
        for name, extension, content in rendered:
            path = self.output_dir / f"report.{extension}"
            if path.is_symlink():
                path.unlink()
            path.write_text(content)
            paths[name] = path
        written_names = {path.name for path in paths.values()}
        for registered_name in report_renderer_registry.list():
            ext = report_renderer_registry.get(registered_name).extension
            stale_path = self.output_dir / f"report.{ext}"
            if stale_path.name not in written_names and (
                stale_path.is_symlink() or stale_path.is_file()
            ):
                stale_path.unlink()
        return paths
