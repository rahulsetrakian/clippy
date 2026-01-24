# Changelog

## [1.0.0] - 2026-01-25

### Summary
First stable release. Focuses on stability, deterministic behavior, and explicit configuration contracts.

### Added
- **Configuration**: Explicit `~/.config/clippy/config.yml` schema.
- **AI Contracts**: Strict gating for AI features; disabled by default.
- **Knowledge Resolution**: Formalized resolution order (Built-in > User > Man > AI).

### Changed
- **Architecture**: Migrated to Azure AI Inference (GitHub Models) for backend.
- **Error Handling**: AI failures are now silent by default to preserve CLI UX.
- **CLI**: Standardized exit codes and non-interactive defaults.

### Security
- No hidden network calls.
- No telemetry.
- AI requires explicit opt-in via config.
