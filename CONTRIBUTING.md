# Contributing to Verdict

Thank you for contributing to Verdict. Follow these steps to set up your workspace and submit a pull request.

## Local Setup

Verdict requires Python 3.11 or later.

1. Fork and clone the repository.
2. Create a virtual environment and install development dependencies:
   ```bash
   python3 -m venv .venv
   .venv/bin/pip install -e '.[dev]'
   ```
3. Optional: install iOS support when you work on `IosAppiumDriver` or `verdict doctor ios`:
   ```bash
   .venv/bin/pip install -e '.[dev,ios]'
   ```

## Checks Before You Submit

Run all three checks before you open a pull request:

```bash
.venv/bin/ruff check .
.venv/bin/mypy src
.venv/bin/pytest -q
```

### Device Guard Rule

Warning: Do not pass `--run-device` unless you connect a dedicated test device and expect live device actions.

- Standard unit and contract tests use `FakeDeviceDriver` and need no phone or emulator.
- `tests/conftest.py` blocks `adb`, `uiautomator2.connect`, `appium`, `xcrun`, and local WebDriverAgent traffic by default.
- Tests marked `@pytest.mark.requires_device` run only when you pass `--run-device`.

## Architecture and Design Changes

- Read [`docs/architecture.md`](docs/architecture.md) and [`docs/adr/`](docs/adr/) before you change module boundaries or protocols.
- Keep pull requests small and focused on one concern.
- Add or update unit tests for every behavior change or bug fix.
- For major architectural changes, open an issue first to discuss the design.
