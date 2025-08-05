# Changelog

All notable changes to BackBonus will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.6.0] - 2025-01-XX

### Added
- Cross-type-system atom correspondence matching
- Support for SYBYL, AMBER, GAFF, and GAFF2 atom types
- Automatic atom type system detection
- Multiple matching strategies (exact, cross-system, relaxed, element-only, subgraph)
- Automatic bond detection based on covalent radii
- Rich console output with colored tables
- Multiple output formats (JSON, HTML, CSV)
- Atom renaming based on correspondence
- Molecular structure validation
- Comprehensive atom type mapping data from AmberTools/Antechamber
- Configuration file support (YAML)
- Extensive documentation and examples

### Fixed
- Cross-system matching logic for proper bidirectional type mapping
- Element extraction for lowercase GAFF/GAFF2 atom types
- Chlorine element standardization (Cl vs CL)

### Changed
- Improved error messages and warnings
- Enhanced progress reporting
- Better handling of partial matches

## [0.5.0] - 2024-XX-XX

### Added
- Initial release with basic mol2 correspondence finding
- Graph-based matching algorithm
- Simple element-based matching

[Unreleased]: https://github.com/MicheleBonus/backbonus/compare/v0.6.0...HEAD
[0.6.0]: https://github.com/MicheleBonus/backbonus/compare/v0.5.0...v0.6.0
[0.5.0]: https://github.com/MicheleBonus/backbonus/releases/tag/v0.5.0
