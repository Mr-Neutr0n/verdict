"""Report Generator orchestrator. See docs/architecture.md §6.7."""

from __future__ import annotations

import shutil
from pathlib import Path

from verdict.core.models import EvidenceRef, TimelineEvent
from verdict.reporting.base import report_renderer_registry
from verdict.scenario_engine.runner import ScenarioResult

DEFAULT_FORMATS = ("json", "markdown", "html")


class ReportGenerator:
    def __init__(self, output_dir: Path) -> None:
        self.output_dir = output_dir

    def _bundle_evidence(self, result: ScenarioResult) -> ScenarioResult:
        assets_dir = self.output_dir / "assets"
        copied: dict[Path, Path] = {}
        next_index = 0

        def rewrite_ref(ref: EvidenceRef) -> EvidenceRef:
            nonlocal next_index
            if not ref.path.is_file():
                return ref
            resolved_src = ref.path.resolve()
            if resolved_src in copied:
                return ref.model_copy(update={"path": copied[resolved_src]})
            dest_name = f"{next_index}-{ref.path.name}"
            next_index += 1
            assets_dir.mkdir(parents=True, exist_ok=True)
            dest_file = assets_dir / dest_name
            if dest_file.resolve() != resolved_src:
                shutil.copy2(resolved_src, dest_file)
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
        return result.model_copy(
            update={"timeline": result.timeline.model_copy(update={"events": events})}
        )

    def generate(
        self, result: ScenarioResult, formats: tuple[str, ...] = DEFAULT_FORMATS
    ) -> dict[str, Path]:
        self.output_dir.mkdir(parents=True, exist_ok=True)
        if not formats:
            return {}
        portable_result = self._bundle_evidence(result)
        paths: dict[str, Path] = {}
        for name in formats:
            renderer = report_renderer_registry.get(name)
            content = renderer.render(portable_result)
            path = self.output_dir / f"report.{renderer.extension}"
            path.write_text(content)
            paths[name] = path
        return paths
