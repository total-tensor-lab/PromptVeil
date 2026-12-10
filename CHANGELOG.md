# Changelog

All notable changes to PromptVeil are documented here.

## [Unreleased]

### Added

- `BelgiumDetector` for Belgian national register numbers
  (`be_national_number`), with modulo-97 checksum validation, including the
  2000+ variant.

## [0.3.0] - 2026-11-22

The library API is unchanged from 0.2.0. This release adds a live demo,
published accuracy benchmarks and contributor tooling.

### Added

- Interactive demo in `demo/huggingface/`: an in-browser page (Pyodide, no
  server) hosted as a free Static Hugging Face Space, a Gradio app for local
  use, and a Google Colab notebook in `demo/colab/`. A workflow syncs the Space
  on push.
- Detection-accuracy benchmarks in `benchmarks/accuracy/`: precision, recall
  and F1 per entity type on NVIDIA Nemotron-PII, Gretel synthetic PII (finance)
  and the new PromptVeil-Bench v1, which is generated at run time. Run with
  `python -m benchmarks.accuracy.run` after `pip install -e ".[bench]"`.
  Results are published in `docs/benchmarks.md`.
- `bench` optional extra (`datasets>=2.18`).
- `ROADMAP.md`, plus issue templates for missing detectors / false negatives
  and false positives.

### Changed

- `ruff` is now part of the `dev` extra, and CI runs `ruff check .`.

## [0.2.0] - 2026-11-03

### Added

- `wrap_openai(..., scan_responses=True)` scans the content of every returned
  choice with `Shield.scan_response`, for both `OpenAI` and `AsyncOpenAI`.
  `stream=True` raises `ConfigurationError` in this mode.
- `PromptVeilMiddleware(..., response_field="response")` scans that field of 2xx
  JSON responses. Blocked replies return `502` with code
  `SENSITIVE_DATA_BLOCKED_RESPONSE`.
- Audit log events now include `scan_id`, `method`, per-entity `confidence`,
  and (for `prompt_scan`) `risk_score` and `risk_level`. `prompt_blocked` events
  also include `position` and `prompt_length`.

### Changed

- `AuditLogger.log_scan_result` and `log_blocked` now receive extra keyword-only
  metadata from `Shield`. Custom loggers must accept these keywords (or
  `**metadata`).

## [0.1.4] - 2026-11-01

### Security

- The LangChain callback now enforces `block` rules. Previously LangChain
  swallowed `SensitiveDataError` and sent blocked prompts to the model.

### Changed

- The LangChain callback now raises `SensitiveDataError` when a string LLM prompt
  contains an entity that would be masked. Previously these prompts were sent
  unmasked, because a callback can't change them. Call `Shield.scan()` before
  invoking the LLM to send a masked prompt.

### Documentation

- Added a full API reference in `docs/api-reference.md`, replacing the README's
  API section.

## [0.1.3] - 2026-10-31

### Fixed

- `Shield.scan`, `scan_detailed`, and `scan_with_vault` no longer corrupt the
  output when two detectors report the same span (for example `phone` from the
  regex detector and `in_phone` from the India detector). Overlaps are now
  resolved among the spans being masked or pseudonymized, so
  `PseudonymVault.restore` returns the original text. `block` rules are still
  checked against every detected match.

## [0.1.2] - 2026-10-31

### Fixed

- Publish workflow's TestPyPI smoke test now resolves dependencies with
  `--index-strategy unsafe-best-match`. Previously, once `promptveil` existed
  on PyPI, the installer's dependency-confusion protection pinned all version
  lookups to PyPI and refused to see the just-published version on TestPyPI,
  blocking every release after 0.1.0 from reaching PyPI.

## [0.1.1] - 2026-09-19

### Changed

- Bumped the package and runtime version from `0.1.0` to `0.1.1`. This version
  was tagged and published to TestPyPI only; it was never published to PyPI.

## [0.1.0] - 2026-08-24

### Added

- Regex detection for emails, phone numbers, credit cards, and API keys.
- Configurable `allow`, `mask`, and `block` policies loaded from YAML.
- India, EU, and US compliance-oriented detector profiles.
- Confidence-aware policies and detailed scan risk results.
- Reversible pseudonymization with `PseudonymVault`.
- OpenAI, LangChain, and FastAPI integrations as optional features.
- Structured audit logging that excludes raw detected values.

### Known limitations

- Detectors are heuristic and cannot guarantee that all sensitive data is found.
- Compliance profiles are configuration presets, not legal compliance certifications.
- `PseudonymVault` is an in-process store and is not a durable or distributed vault.
- Optional integrations must be tested against the SDK versions used by the host application.
