from verdict.domains.ime import (  # noqa: F401  self-registers IME plugin bundle
    actions,
    assertions,
    selectors,
)


def register() -> None:
    """Register all IME actions and assertions idempotently."""
    actions.register_ime_actions()
    assertions.register_ime_assertions()

