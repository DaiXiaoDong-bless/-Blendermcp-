# Blender BIM FBX Optimizer

A Blender-based FBX model lightweight pipeline for 3D Tiles, web platforms, and real-time rendering. Reduces file size while preserving building outlines and structural integrity. Default mode: no size limit, user decides optimization target.

## Features

- **Timer-based background execution** - Avoids MCP 120s timeout by running the full pipeline via `bpy.app.timers`, processing 3000+ mesh objects autonomously
- **Dual-threshold batch processing** - Auto-splits batches by object count (≤25) and triangle count (≤1.2M); large meshes (>500K triangles) get independent batches
- **High-precision object protection (HP)** - Designated objects retain 100% geometry; no decimation, welding, or modification. Supports exact names, collection names, and `.001/.002` suffix variants
- **Contour-preserving decimation** - Planar mode priority (35-45° threshold) with forced boundary preservation; building outline integrity takes priority over compression ratio
- **Pre-execution AI interaction** - Before running, AI asks 3 mandatory questions: target size, HP objects, merge requirements
- **Adaptive state detection** - Auto-detects if scene was already processed and skips redundant operations
- **Bounding box deformation check** - Warns if any object's outline changes >5% after decimation; auto-retries with reduced ratio
- **Deep material cleanup** - Removes unused material slots, extra UV channels, vertex colors, tangent space data, and orphan data blocks
- **No unconditional merging** - Cross-object merging is prohibited by default; only same-component objects may merge with explicit user instruction
- **JSON result report** - Full metrics output including HP verification, batch details, and timing
- **Time prediction model** - Empirical formulas for estimating processing time based on object count

## Quick Start

### Prerequisites

- **Blender 4.x or 5.x** (tested on 5.2.0 LTS) — [Download](https://www.blender.org/download/)
- **Blender MCP addon** (only for AI-driven workflow) — Third-party open-source plugin by [ahujasid/blender-mcp](https://github.com/ahujasid/blender-mcp), MIT licensed
  - Install: download `addon.py` from the [blender-mcp repo](https://github.com/ahujasid/blender-mcp), then in Blender: Edit > Preferences > Add-ons > Install > select the `.py` file
  - This addon is **NOT included** in this project — it is an independent dependency
- **TRAE or any MCP-compatible AI assistant** (optional, for AI-driven mode)
- **No MCP required for standalone mode** — the pipeline script runs directly in Blender's Text Editor

### Standalone Usage (No AI Required)

1. Import your FBX into Blender
2. Edit `blender_optimize_template.py` CONFIG section:
   ```python
   OUTPUT_PATH = r"/path/to/optimized.fbx"
   ORIGINAL_FBX_SIZE_MB = 478.86
   HP_NAMES = ['Building_Main', 'Column_01']  # Objects to protect
   TARGET_SIZE_MB = None  # None = no limit, or set e.g. 200
   ```
3. Run in Blender's Text Editor:
   ```python
   exec(open(r"/path/to/blender_optimize_template.py").read())
   ```
4. Wait for completion, check the JSON result file

### AI-Driven Usage (with MCP)

When using an AI assistant with MCP, the AI will first ask you 3 questions:

1. **Target size**: Do you want to limit the final file size? (e.g., <200 MB, or 50% of original)
2. **HP objects**: Are there objects needing 100% geometry preservation?
3. **Merge needs**: Are there objects that should be merged? (default: all stay independent)

After answering, the AI generates the config and executes:
```python
# Register timer via MCP - returns immediately, pipeline runs in background
exec(open(r"/path/to/blender_optimize_template.py").read())
```

Then poll for the done flag file and read the JSON report.

### Config File Usage

```python
# Load config from JSON
import json
config = json.load(open("config_demo.json"))
# Three presets: general_building, high_precision, web_platform
```

## File Structure

```
blender-bim-fbx-optimize/
├── README.md                    # This file
├── LICENSE                      # MIT License
├── CHANGELOG.md                 # Version history
├── FAQ.md                       # Common issues & solutions
├── blender_optimize_template.py # Core pipeline script (CONFIG + logic)
├── config_demo.json             # Three example configs
├── sample_test.fbx              # Small test model
└── skills/
    └── blender-bim-optimize/
        ├── SKILL.md             # AI Skill definition (with YAML frontmatter)
        └── references/
            └── tech_doc.md      # Full technical documentation
```

## Pipeline Stages

| Stage | Operations | HP Objects | Normal Objects |
|-------|-----------|------------|----------------|
| 0. Env & Batch Planning | Disable undo/overlays, split into batches (25 objs / 1.2M tris) | Same | Same |
| 1. Data Cleaning | Remove non-mesh, unused materials, extra UV/vertex colors, tangent space | Sub-data only | Full clean + vertex welding |
| 2. Decimation | Decimate modifier with contour protection | Skipped | Planar 40° → DISSOLVE → COLLAPSE 0.6 |
| 3. Export | Binary FBX, no tangent space, no metadata | Same | Same |
| 4. Report | JSON + done flag | Verify unchanged | Calculate retention |

## Export Parameters

| Parameter | Value | Description |
|-----------|-------|-------------|
| Format | Binary FBX | No ASCII |
| Embed Media | OFF | External textures |
| Object Types | MESH only | No cameras/lights |
| use_tspace | False | No tangent space (prevents size inflation) |
| use_custom_props | False | No custom properties |
| use_metadata | False | No metadata |
| use_triangles | True | Triangulated |
| bake_anim | False | No animation |

## Memory Safety Configuration

| Parameter | Default | Description |
|-----------|---------|-------------|
| `BATCH_OBJECTS_MAX` | 25 | Max objects per batch |
| `BATCH_TRIANGLES_MAX` | 1,200,000 | Max triangles per batch |
| `SINGLE_MESH_LARGE` | 500,000 | Triangles above this = independent batch |
| `DECIMATE_RATIO_MAX` | 0.6 | Max decimate ratio per batch |
| `PLANAR_ANGLE_LIMIT` | 40.0 | Planar mode angle threshold (35-45°) |

## Time Estimation

Based on empirical testing with 672-3125 object scenes (updated 2026-08-25):

| Objects | Full Pass (first run) | Decimate-Only (subsequent) |
|---------|----------------------|---------------------------|
| 100 | ~2 min | ~1 min |
| 500 | ~5 min | ~2 min |
| 1000 | ~8 min | ~4 min |
| 2000 | ~14 min | ~10 min |
| 3000 | ~20 min | ~17 min |

Formulas:
- Full pass: `time = 2.87 × object_count^0.78`
- Decimate-only: `time = 0.0353 × object_count^1.33`
- Export only: `time = 11 × triangles_millions + 5`

## Results

| Model | Objects | Original | Optimized | Reduction | HP Protected |
|-------|---------|----------|-----------|-----------|-------------|
| Sample A | 3125 | 478.86 MB | 284.47 MB | 59.4% | 76 objects, 0 changes |
| Sample B | 672 | 422.82 MB | 273.12 MB | 64.6% | N/A |

## Configuration

Key parameters in the CONFIG section of `blender_optimize_template.py`:

| Parameter | Default | Description |
|-----------|---------|-------------|
| `OUTPUT_PATH` | - | Output FBX file path |
| `ORIGINAL_FBX_SIZE_MB` | - | Original file size for ratio calculation |
| `TARGET_SIZE_MB` | None | Target file size in MB (None = no limit) |
| `TARGET_PCT` | None | Target percentage of original (None = no limit) |
| `DECIMATE_RATIO` | 0.6 | Single-pass decimate ratio (max 0.6) |
| `WELD_THRESHOLD` | 0.001 | Vertex merge distance (meters) |
| `TINY_FRAGMENT_SIZE` | 0.05 | Remove objects smaller than this (meters) |
| `HP_NAMES` | [] | High-precision object names to protect |
| `BATCH_OBJECTS_MAX` | 25 | Max objects per batch |
| `BATCH_TRIANGLES_MAX` | 1200000 | Max triangles per batch |

## FAQ

See [FAQ.md](FAQ.md) for common issues including texture errors, crashes, MCP errors, file size inflation, batch processing, and HP object protection.

## Technical Documentation

See [skills/blender-bim-optimize/references/tech_doc.md](skills/blender-bim-optimize/references/tech_doc.md) for the full technical design document.

## License

MIT License - see [LICENSE](LICENSE)

## Contributing

1. Fork the repository
2. Create a feature branch
3. Test with `sample_test.fbx`
4. Submit a pull request

## Dependencies

This project has **zero bundled dependencies** — the pipeline script uses only Blender's built-in Python API (`bpy`, `bmesh`, `bpy.app.timers`).

For AI-driven mode only, the [Blender MCP addon](https://github.com/ahujasid/blender-mcp) (by ahujasid, MIT licensed) is required as a separate installation. This project does not include, modify, or redistribute that addon.

## Acknowledgments

- [Blender](https://www.blender.org/) — the foundation of this pipeline
- [ahujasid/blender-mcp](https://github.com/ahujasid/blender-mcp) — the Blender MCP addon that enables AI-driven workflow
- Built and tested with Blender 5.2.0 LTS
- Designed for BIM/architectural models and 3D Tiles workflows
- Timer-based execution pattern solves MCP communication timeout issues
- Time estimation model derived from empirical testing (672-3125 objects)
