# ADR-0001: Standalone repository

## Status
Accepted

## Context
A target mobile app repository is typically an Android/Kotlin/Gradle or iOS/Xcode project. The testing platform is
Python tooling (orchestration, LLM calls, MCP server) with a different release cadence, different
contributor audience, and reusable value across mobile apps.

## Decision
The testing platform lives in its own repository (`verdict`), separate from any target app
repository, as a single repo (not split further into e.g. `verdict-agent` + `verdict`).

## Consequences
**Positive:**
- Independent versioning and CI pipeline (Python tooling vs. Gradle/Android build) without
  polluting either repo's build matrix.
- Cleaner contributor experience for people who want to work on the testing platform without
  cloning/building the Android app.
- No forced coupling between the platform's release cadence and the app's.

**Negative:**
- Cross-repo coordination is needed when the app under test changes in ways that affect scenarios
  (new resource-ids, new screens). Mitigated by treating the APK or `.app` path/build as a runtime input to
  the testing platform (a CLI/MCP argument), not a git submodule or build-time dependency — the
  platform never needs to check out the target app's source.
- A single-repo split (not two) means the Agent Interface (MCP layer) cannot be
  independently versioned/distributed from the core engine. Acceptable: there is no current
  requirement for that, and splitting later if it becomes necessary is a mechanical extraction,
  not a redesign, given the existing internal module boundaries (see architecture.md §11).

## Alternatives Considered
- **Monorepo subdirectory inside the target app repository.** Rejected: forces Python and Gradle tooling into
  one CI matrix, and couples the platform's commit history/versioning to a single mobile app.
- **Two repos (`verdict-agent` + `verdict`) from day one.** Rejected as premature: the
  "agent interface" is a thin layer over the testing engine with the same contributors and release
  cadence; splitting now would mean cross-repo versioning overhead before there's an actual
  boundary forcing it.
