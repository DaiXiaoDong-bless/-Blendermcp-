# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.1.0] - 2026-08-25

### Added
- Blender MCP addon dependency documentation (third-party, not bundled)
  - Prerequisites section in README with installation steps
  - FAQ Section 3: Blender MCP Installation & Errors (6 new Q&A)
  - Dependencies section in README clarifying zero bundled dependencies
  - Acknowledgments updated with attribution to ahujasid/blender-mcp
- Time estimation model updated with empirical data from 672-3125 object scenes
  - Full pass formula: `time = 2.87 × object_count^0.78`
  - Decimate-only formula: `time = 0.0353 × object_count^1.33`
  - Export formula: `time = 11 × triangles_millions + 5`
  - Quick lookup table for 100-3000 objects
- Dual-threshold batch processing (25 objects / 1.2M triangles per batch)
- Large mesh isolation (>500K triangles = independent batch)
- Planar decimation priority for building outline preservation (35-45° threshold)
- Pre-execution AI-user interaction flow (target size, HP objects, merge needs)
- Explicit merge prohibition for different building components
- Internal geometry removal stage (before surface simplification)
- Stricter decimate ratio cap (0.6 max per batch)
- Default "no size limit" mode (user decides optimization target)
- Contour protection priority over compression ratio
- Batch-level self-check with bounding box deformation detection
- README updated with dual-threshold batch processing, AI interaction flow, memory safety config, and time estimation formulas
- FAQ expanded with 9 sections covering batch processing, contour protection, merging behavior, HP protection details, and no-target-size mode
- FAQ added: file size inflation from tangent space, processing stall on broken geometry, memory spike handling, Planar mode rationale, decimate ratio cap explanation

### Changed
- Merged two skill variants into unified optimal version
- Decimate mode selection: Planar priority → DISSOLVE fallback → COLLAPSE fallback
- HP matching now supports: exact names, collection names, suffix variants (.001/.002)
- Adaptive state detection threshold: skip if <75% of original triangles
- Pipeline stages restructured: Stage 0 (env + batch plan) → Stage 1 (clean) → Stage 2 (decimate) → Stage 3 (export) → Stage 4 (report)
- Config parameter documentation expanded with 12 parameters
- DECIMATE_RATIO default changed from 0.7 to 0.6 (stricter, safer)
- README configuration table updated with TARGET_SIZE_MB, TARGET_PCT, BATCH_OBJECTS_MAX, BATCH_TRIANGLES_MAX
- FAQ restructured from 6 sections to 9 sections with new categories

### Improved
- Memory safety rules expanded with batch-level pause-on-spike
- Troubleshooting section covers MCP timeout, HP not found, output size issues
- HP protection documentation expanded: exact list of what is skipped for HP objects
- Decimation rationale documented: why Planar priority, why 0.6 ratio cap
- Merging behavior documented: why disabled by default, how to enable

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
- Sample test FBX file

### Tested
- Blender 5.2.0 LTS
- Models with 672-3125 mesh objects
- File sizes from 234 MB to 478 MB
- MCP Blender plugin integration
