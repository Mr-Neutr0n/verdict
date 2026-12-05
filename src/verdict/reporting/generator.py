"""Report Generator orchestrator. See docs/architecture.md §6.7."""

from __future__ import annotations

import os
import shutil
import tempfile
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

    def _plan_bundle(
        self, result: ScenarioResult
    ) -> tuple[ScenarioResult, list[tuple[Path, Path]]]:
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
        local_assets_dir = (
            self.output_dir.resolve() / "assets" if self.output_dir.exists() else None
        )

        assigned: dict[Path, Path] = {}
        copy_plan: list[tuple[Path, Path]] = []
        reserved_names: set[str] = set()

        if not was_symlink_dir and local_assets_dir is not None:
            for resolved_src in resolved_sources:
                if resolved_src is not None and resolved_src.is_relative_to(local_assets_dir):
                    rel_inside = resolved_src.relative_to(local_assets_dir)
                    if resolved_src not in assigned:
                        assigned[resolved_src] = Path("assets") / rel_inside
                        copy_plan.append((resolved_src, rel_inside))
                        reserved_names.add(rel_inside.parts[0])

        next_index = 0
        resolved_iter = iter(resolved_sources)

        def plan_ref(ref: EvidenceRef) -> EvidenceRef:
            nonlocal next_index
            resolved_src = next(resolved_iter)
            if resolved_src is None:
                return ref
            if resolved_src in assigned:
                return ref.model_copy(update={"path": assigned[resolved_src]})
            while True:
                candidate = f"{next_index}-{ref.path.name}"
                next_index += 1
                if candidate not in reserved_names:
                    dest_rel = Path(candidate)
                    break
            reserved_names.add(candidate)
            rel_path = Path("assets") / dest_rel
            assigned[resolved_src] = rel_path
            copy_plan.append((resolved_src, dest_rel))
            return ref.model_copy(update={"path": rel_path})

        events: list[TimelineEvent] = []
        for event in result.timeline.events:
            rewritten_event_refs = [plan_ref(ref) for ref in event.evidence_refs]
            rewritten_assertions = [
                ar.model_copy(
                    update={"evidence_refs": [plan_ref(ref) for ref in ar.evidence_refs]}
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
        portable = result.model_copy(
            update={"timeline": result.timeline.model_copy(update={"events": events})}
        )
        return portable, copy_plan

    def generate(
        self, result: ScenarioResult, formats: tuple[str, ...] = DEFAULT_FORMATS
    ) -> dict[str, Path]:
        if not formats:
            self.output_dir.mkdir(parents=True, exist_ok=True)
            return {}
        renderers = [(name, report_renderer_registry.get(name)) for name in formats]
        portable_result, copy_plan = self._plan_bundle(result)
        rendered = [
            (name, renderer.extension, renderer.render(portable_result))
            for name, renderer in renderers
        ]

        self.output_dir.mkdir(parents=True, exist_ok=True)
        staging_dir = Path(tempfile.mkdtemp(prefix=".verdict-stage-", dir=self.output_dir))
        try:
            staged_assets = staging_dir / "assets"
            for resolved_src, dest_rel in copy_plan:
                target = staged_assets / dest_rel
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(resolved_src, target)
            for idx, (_name, extension, content) in enumerate(rendered):
                (staging_dir / f"{idx}-report.{extension}").write_text(content)

            assets_dir = self.output_dir / "assets"
            if assets_dir.is_symlink() or assets_dir.exists():
                assets_dir.replace(staging_dir / "old-assets")
            if copy_plan:
                staged_assets.replace(assets_dir)

            paths: dict[str, Path] = {}
            for idx, (name, extension, _content) in enumerate(rendered):
                dest_report = self.output_dir / f"report.{extension}"
                if dest_report.exists() and dest_report.is_dir() and not dest_report.is_symlink():
                    dest_report.replace(staging_dir / f"old-report-dir-{idx}")
                (staging_dir / f"{idx}-report.{extension}").replace(dest_report)
                paths[name] = dest_report

            written_names = {path.name for path in paths.values()}
            for entry in list(self.output_dir.iterdir()):
                ext_part = entry.name.removeprefix("report.")
                if (
                    entry.name != ext_part
                    and ext_part
                    and "." not in ext_part
                    and entry.name not in written_names
                    and (entry.is_symlink() or entry.is_file())
                ):
                    entry.unlink()
            return paths
        finally:
            shutil.rmtree(staging_dir, ignore_errors=True)
