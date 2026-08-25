# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.3.1] - 2026-08-26

### Maintenance — Bug Test & Fix (漏洞测试与修复)

### Fixed
- **GLB export parameter error** — removed `export_uv=True` which doesn't exist in Blender 5.2+ API (caused GLB export to fail silently)
- **Timer stacking bug** — multiple `exec()` calls registered duplicate timers, causing pipeline conflicts; now uses `bpy.app.driver_namespace` for deduplication
- **`exec()` scope bug (critical)** — `run()` function couldn't access `OUTPUT_PATH`, `stage_export`, etc. when called via timer from CLI/Addon; fixed by passing explicit `exec_globals` dict
- **Silent pipeline crashes** — `run()` had no try/except, errors were lost; added full error capture with traceback written to result JSON and done flag
- **`use_global_undo` crash on Blender 4.x+** — property removed in Blender 2.8+; wrapped undo settings in try/except
- **CLI `--import-only` bug** — `if args.input and not args.import_only` prevented FBX import entirely; fixed to `if args.input` so import always runs
- **CI `json.load` on string** — `json.load('{}')` expects file object not string; replaced dead code with proper file existence checks
- **ZeroDivisionError in log** — `T1/ORIGINAL_TRIS` crashed when `ORIGINAL_TRIS=0`; added guard
- **Addon missing `ORIGINAL_*` injection** — hardcoded defaults (478.86 MB, 18M tris) always used; now calculates from scene
- **`PLANAR_ANGLE` hardcoded** — 40° was hardcoded in decimation logic; added config variable and wired through CLI/Addon

### Added
- **GLB export integrated into template** — `EXPORT_FORMAT` config variable (`"fbx"` / `"glb"`), GLB export logic moved into `stage_export()` so all three interfaces (script/CLI/addon) support it
- **Output extension auto-fix** — CLI and Addon automatically correct `.fbx`↔`.glb` extension when format doesn't match
- **Error handling in pipeline** — `run()` wrapped in try/except, errors captured to JSON with traceback

### Changed
- `LOG_FILE`/`DONE_FLAG` now use `rsplit('.', 1)` instead of `replace('.fbx', ...)` to support both `.fbx` and `.glb` extensions
- CLI: removed redundant `export_glb()` function, GLB now handled by template's `stage_export()`
- CLI: `ORIGINAL_TRIS` now calculated from scene when not set by config
- README Configuration table: replaced non-existent `BATCH_OBJECTS_MAX`/`BATCH_TRIANGLES_MAX` with actual `EXPORT_FORMAT`, `WELD_THRESHOLD`, `TINY_FRAGMENT_SIZE`
- FAQ: replaced non-existent `ALLOW_MERGE = True` with correct guidance
- FAQ: replaced `GZ_1.001` example with generic `Building_01.001`
- FAQ Section 6: fixed batch size configuration to reference actual variables
- CONTRIBUTING.md: moved GLB/CLI/Addon from High Priority to completed; updated contribution areas
- PROMOTION_STRATEGY.md: fixed duplicate `### 3.3` section numbering → `### 3.4`
- tech_doc.md: fixed `DISSOLVE mode` → `PLANAR mode`; updated ratio 0.7→0.6; added `EXPORT_FORMAT`, `TARGET_SIZE_MB`, `TARGET_PCT`, `PLANAR_ANGLE` to parameter table; updated multi-pass table
- SKILL.md: unified parameter names with template (`PLANAR_ANGLE`, `TINY_FRAGMENT_SIZE`); removed non-existent `BATCH_*`/`SINGLE_MESH_LARGE`; fixed mode names; unified time formulas with tech_doc.md; added GLB export to Stage 3

### Tested
- Template script: FBX export (light + HP protection) — SUCCESS (163.52 MB, HP unchanged)
- Template script: GLB export — SUCCESS (163.52 MB)
- Timer deduplication: rapid double-exec verified — Timer A replaced by B, only B runs
- CLI script: syntax + 9/9 config injection checks — PASS
- Addon script: registration + 7/7 config injection checks — PASS
- Addon E2E: GLB export with extension auto-fix — SUCCESS (163.52 MB, .fbx→.glb)

## [1.3.0] - 2026-08-25

### Added
- **Third release update (第三次发布更新)**
- **Token savings documentation** — README now highlights 80%+ token reduction as the #1 benefit
  - Real-world test data: 200+ MCP calls → 1 call, 1000 credits → 100 credits for 5 rounds
  - FAQ Section 9: Token Savings & AI Cost (4 new Q&A)
- **3 optimization levels** — user chooses reduction vs. fidelity balance
  - `light` (ratio 0.85, ~15% reduction per pass) — high-quality archviz
  - `balanced` (ratio 0.6, ~40% reduction, default) — general BIM/3D Tiles
  - `aggressive` (ratio 0.4, ~60% reduction) — mobile/low-end devices
- **Default: no output size limit** — pipeline runs fidelity-first, reports actual results
  - `TARGET_SIZE_MB = None` and `TARGET_PCT = None` as defaults
  - User decides if further optimization is needed after seeing results

### Changed
- README restructured: Token Savings section moved to top (after title), Optimization Level section added
- Results table now includes Token Cost column
- Features list updated with "80%+ token savings" and "3 optimization levels" at top
- Pipeline stages table updated: decimate ratio now shows "(level-dependent)"
- Configuration table updated with OPTIMIZATION_LEVEL and defaults
- FAQ Section 7: "Why is the decimate ratio capped at 0.6?" replaced with "How do I choose an optimization level?"
- FAQ expanded from 9 to 10 sections (Section 9: Token Savings added)
- config_demo.json: all three profiles updated with `optimization_level` field
  - general_building: balanced (0.6)
  - high_precision: light (0.85)
  - web_platform: aggressive (0.4)
- blender_optimize_template.py: CONFIG section restructured
  - `TARGET_MIN_PCT`/`TARGET_MAX_PCT` replaced with `TARGET_SIZE_MB`/`TARGET_PCT` (both default None)
  - `OPTIMIZATION_LEVEL` parameter added with auto-ratio mapping
  - JSON config loading example updated

## [1.2.0] - 2026-08-25

### Added
- **Third release (第三次发布)**
- **Bilingual README** (Chinese + English) with badge shields
- **CLI tool** (`cli/optimize_cli.py`) — run from command line with `--input`, `--output`, `--ratio`, `--format`, `--hp`, `--config` options
- **GLB/glTF export support** — export as GLB in addition to FBX via `--format glb`
- **Blender addon panel** (`blender_addon/__init__.py`) — installable addon with UI panel in View3D sidebar
- **Social preview image** (`docs/social_preview.jpg`) — GitHub social card
- **GitHub Actions CI** — lint, structure validation, license check
- **Issue templates** — bug report and feature request templates
- **CONTRIBUTING.md** — contribution guide with commit conventions and test checklist
- **Demo video script** (`docs/DEMO_SCRIPT.md`) — 2-3 minute demo recording guide
- **Promotion strategy** (`docs/PROMOTION_STRATEGY.md`) — 500+ stars roadmap with community launch plan

### Changed
- README restructured as bilingual (中英文) with badge shields and 4 usage options
- File structure updated to include cli/, blender_addon/, docs/ directories
- Pipeline stages updated to mention GLB export option

## [1.1.0] - 2026-08-23

### Added
- **Second release (第二次发布)**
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

## [1.0.0] - 2026-08-22

### Added
- Initial public release (第一次发布)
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
- File sizes from 234 MB to 478 MB, optimized to 158-164 MB
- MCP Blender plugin integration
