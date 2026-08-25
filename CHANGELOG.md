# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-08-24

### Added
- Initial public release
- Core pipeline script with CONFIG section and fixed logic
- Timer-based background execution via `bpy.app.timers`
- High-precision (HP) object protection mechanism
- Adaptive state detection (skip if already decimated)
- Smart decimation: DISSOLVE for flat objects, COLLAPSE for 3D objects
- Bounding box deformation check (>5% = warning)
- Deep material cleanup (unused slots, extra UV, vertex colors, orphan blocks)
- JSON result report with full metrics
- Three example configs: general building, high-precision, web platform
- AI Skill definition (SKILL.md) with YAML frontmatter
- Full technical documentation
- FAQ covering texture errors, crashes, MCP timeouts, file size inflation
- Time estimation model based on empirical testing
- Sample test FBX file

### Tested
- Blender 5.2.0 LTS
- Models with 672-3125 mesh objects
- File sizes from 234 MB to 478 MB
- MCP Blender plugin integration
