---
name: "blender-bim-optimize"
description: "FBX model lightweight pipeline for Blender via MCP timer. Invoke when user wants to optimize/reduce FBX file size, decimate meshes, or lightweight 3D models for 3D Tiles or web display. Supports high-precision object protection and batch decimation."
---

# Blender BIM FBX Optimizer Skill

## Overview

A Blender-based FBX model optimization pipeline that runs entirely via `bpy.app.timers` (no AI-Blender round-trips). Processes 3000+ mesh objects autonomously without MCP timeout.

## When to Invoke

- User wants to optimize/reduce an FBX file for 3D Tiles or web display
- User mentions "lightweight", "decimate", "reduce file size", "optimize FBX"
- User has a large FBX imported in Blender and needs it smaller
- User wants to protect specific objects from decimation while reducing others

## Quick Start

1. User imports FBX into Blender
2. Copy `blender_optimize_template.py` and edit CONFIG section
3. Execute via MCP:
   ```python
   exec(open(r'/path/to/blender_optimize_template.py').read())
   ```
4. Poll for `<output>_done.txt` file
5. Read `<output>_result.json` for report

## Time Prediction & Polling Strategy

Before polling, calculate wait time based on object count:

### Full Pass (clean + weld + decimate + export)
```
wait_seconds = 2.87 × (object_count ^ 0.78) × 0.8
```

### Decimate-Only Pass
```
wait_seconds = 0.0353 × (object_count ^ 1.33) × 0.7
```

### Quick Lookup

| Objects | Full Pass | Decimate-Only | Poll Interval |
|---------|-----------|---------------|---------------|
| 100 | 2 min | 1 min | 60s |
| 500 | 5 min | 2 min | 60s |
| 1000 | 8 min | 4 min | 120s |
| 2000 | 14 min | 10 min | 120s |
| 3000 | 20 min | 17 min | 120s |

### Pass Count Estimation
- Pass 1: 100% → ~77% (-23%)
- Pass 2: ~77% → ~66% (-11%)
- Pass 3: ~66% → ~60% (-6%)
- Pass 4+: diminishing (-4%)
- Typically 3-5 passes to reach 50-65% target

## Pipeline Stages

### Stage 1: Memory Safety
- Disable undo stack, viewport rendering, overlays
- Set render engine to EEVEE (lightweight)

### Stage 2: Data Cleaning (geometry-preserving)
- Delete non-mesh objects (cameras, lights, empties)
- Remove unused materials, extra UV channels, vertex colors
- Clear animation data, shape keys, armatures
- Weld duplicate vertices (normal objects only)
- Remove tiny fragments (<0.05m)

### Stage 3: Decimation (normal objects only)
- Auto-detect if already decimated
- Flat objects: DISSOLVE mode, 40° threshold
- 3D objects: COLLAPSE mode, 0.7 ratio
- Bounding box deformation check (>5% = warning)

### Stage 4: Export
- Binary FBX, Embed Media OFF, MESH only
- use_tspace=False, use_custom_props=False, use_metadata=False
- use_triangles=True, bake_anim=False

### Stage 5: Report
- JSON output with all metrics
- HP verification (tris before == tris after)

## Export Constraints

| Parameter | Value |
|-----------|-------|
| Format | Binary FBX |
| Embed Media | OFF |
| Object Types | MESH only |
| use_tspace | False |
| use_custom_props | False |
| use_metadata | False |
| use_triangles | True |
| bake_anim | False |

## Troubleshooting

### MCP Timeout
Blender is processing in background. Wait for `_done.txt` flag file. Do NOT send MCP queries during processing.

### HP Objects Not Found
Check exact names in Blender Outliner. Script matches `.001` suffix variants and collection names.

### Output Too Large
Decrease `DECIMATE_RATIO` (min 0.7), reduce HP list, or run additional passes.

### Output Too Small
Increase `DECIMATE_RATIO`, add more objects to HP list.

## Technical Reference

See [references/tech_doc.md](references/tech_doc.md) for full technical design documentation.
