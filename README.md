# Blender BIM FBX Optimizer

A Blender-based FBX model lightweight pipeline for 3D Tiles, web platforms, and real-time rendering. Reduces file size by 35-50% while preserving building outlines and structural integrity.

## Features

- **Timer-based background execution** - Avoids MCP 120s timeout by running the full pipeline via `bpy.app.timers`, processing 3000+ mesh objects autonomously
- **High-precision object protection (HP)** - Designated objects retain 100% geometry; no decimation, welding, or modification
- **Adaptive state detection** - Auto-detects if scene was already processed and skips redundant operations
- **Smart decimation** - Flat objects use DISSOLVE mode (40° threshold), 3D objects use COLLAPSE mode with boundary preservation
- **Bounding box deformation check** - Warns if any object's outline changes >5% after decimation
- **Deep material cleanup** - Removes unused material slots, extra UV channels, vertex colors, and orphan data blocks
- **JSON result report** - Full metrics output for verification

## Quick Start

### Prerequisites

- Blender 4.x or 5.x (tested on 5.2.0 LTS)
- Blender MCP plugin (for AI-driven workflow)
- TRAE or any MCP-compatible AI assistant (optional)

### Standalone Usage (No AI Required)

1. Import your FBX into Blender
2. Edit `blender_optimize_template.py` CONFIG section:
   ```python
   OUTPUT_PATH = r"/path/to/optimized.fbx"
   ORIGINAL_FBX_SIZE_MB = 478.86
   HP_NAMES = ['Building_Main', 'Column_01']  # Objects to protect
   ```
3. Run in Blender's Text Editor:
   ```python
   exec(open(r"/path/to/blender_optimize_template.py").read())
   ```
4. Wait for completion, check the JSON result file

### AI-Driven Usage (with MCP)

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
# Edit config_demo.json to match your project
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
| 1. Memory Safety | Disable undo, viewport rendering, overlays | Same | Same |
| 2. Data Cleaning | Remove non-mesh, unused materials, extra UV/vertex colors | Sub-data only | Full clean + vertex welding |
| 3. Decimation | Decimate modifier | Skipped | COLLAPSE 0.7 / DISSOLVE 40° |
| 4. Export | Binary FBX | Same | Same |
| 5. Report | JSON + done flag | Verify unchanged | Calculate retention |

## Export Parameters

| Parameter | Value | Description |
|-----------|-------|-------------|
| Format | Binary FBX | No ASCII |
| Embed Media | OFF | External textures |
| Object Types | MESH only | No cameras/lights |
| use_tspace | False | No tangent space |
| use_custom_props | False | No custom properties |
| use_metadata | False | No metadata |
| use_triangles | True | Triangulated |
| bake_anim | False | No animation |

## Time Estimation

Based on empirical testing with 672-3125 object scenes:

| Objects | Full Pass (first run) | Decimate-Only (subsequent) |
|---------|----------------------|---------------------------|
| 100 | ~2 min | ~0.5 min |
| 500 | ~6 min | ~2.5 min |
| 1000 | ~11 min | ~6 min |
| 2000 | ~18 min | ~14 min |
| 3000 | ~25 min | ~24 min |

Formula: `time = 2.87 × object_count^0.78` (full pass)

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
| `DECIMATE_RATIO` | 0.7 | Single-pass decimate ratio (>=0.7) |
| `WELD_THRESHOLD` | 0.001 | Vertex merge distance (meters) |
| `TINY_FRAGMENT_SIZE` | 0.05 | Remove objects smaller than this (meters) |
| `HP_NAMES` | [] | High-precision object names to protect |

## FAQ

See [FAQ.md](FAQ.md) for common issues including texture errors, crashes, MCP errors, and file size inflation.

## Technical Documentation

See [skills/blender-bim-optimize/references/tech_doc.md](skills/blender-bim-optimize/references/tech_doc.md) for the full technical design document.

## License

MIT License - see [LICENSE](LICENSE)

## Contributing

1. Fork the repository
2. Create a feature branch
3. Test with `sample_test.fbx`
4. Submit a pull request

## Acknowledgments

- Built and tested with Blender 5.2.0 LTS
- Designed for BIM/architectural models and 3D Tiles workflows
- Timer-based execution pattern solves MCP communication timeout issues
