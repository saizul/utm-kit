# Changelog

All notable changes to this project are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- `check --allow-source/--allow-medium` and `validate(allowed_sources=, allowed_mediums=)` enforce a team naming convention
- `strip` also removes Matomo `mtm_*` and Piwik `pk_*` campaign parameters

## [0.1.0] - 2026-12-02

### Added

- build, parse, strip and check commands
- Validation rules for keys, values, mediums, click IDs and fragments
- JSON output and CI exit codes
