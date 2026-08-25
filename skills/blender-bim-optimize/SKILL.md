---
name: "blender-bim-optimize"
description: "Blender FBX strict lightweight pipeline via MCP timer. Invoke when user wants to optimize/reduce FBX file size, decimate meshes, or lightweight 3D models for 3D Tiles or web display. Supports high-precision object protection, dual-threshold batch processing, contour-preserving decimation, and autonomous background execution. Default: no size limit, user decides optimization target. Saves 80%+ AI tokens vs traditional MCP approaches."
---

# Blender BIM FBX Optimizer Skill

## Overview

A Blender-based FBX model optimization pipeline that runs entirely via `bpy.app.timers` (no AI-Blender round-trips). Processes 3000+ mesh objects autonomously without MCP timeout. All optimization steps are mandatory and cannot be simplified or skipped.

**Token savings**: 80%+ reduction in AI token consumption vs traditional per-batch MCP calls. Real-world test: 200+ MCP calls (1000 credits) → 1 call (~100 credits) for 5 optimization rounds.

**Core priority**: Building outline integrity > compression ratio. Never allow outline distortion, broken faces, or sealed holes.

**Default**: No output size limit. Pipeline runs fidelity-first, reports actual results. User decides if further optimization is needed.

## When to Invoke

- User wants to optimize/reduce an FBX file for 3D Tiles or web display
- User mentions "lightweight", "decimate", "reduce file size", "optimize FBX"
- User has a large FBX imported in Blender and needs it smaller
- Model contains 3000+ meshes or 10M+ triangles requiring batch processing
- User wants to protect specific objects from decimation while reducing others

## Quick Start

1. User imports FBX into Blender
2. Copy `blender_optimize_template.py` and edit CONFIG section
3. Execute via MCP:
   ```python
   exec(open(r'/path/to/blender_optimize_template.py').read())
   ```
4. Poll for `<output>_done.txt` file (see Time Prediction below)
5. Read `<output>_result.json` for report

## Pre-Execution AI-User Interaction (Mandatory)

Before starting Blender code, AI **must** confirm the following with the user:

### 1. Optimization Level (default: balanced)
Ask: "What optimization level do you want? light (15% reduction, max fidelity), balanced (40% reduction, recommended), or aggressive (60% reduction, max compression)? Default: balanced."

| Level | Ratio | Reduction/Pass | Use Case |
|-------|-------|---------------|----------|
| light | 0.85 | ~15% | High-quality archviz, close-range |
| balanced (default) | 0.6 | ~40% | General BIM, 3D Tiles, web |
| aggressive | 0.4 | ~60% | Mobile, low-end devices |

### 2. Output Size Target (default: no limit)
Ask: "Do you want to limit the final FBX file size to a specific value (e.g., <200 MB) or a percentage of the original? If no limit, I will run fidelity-first and report actual results — you decide if further optimization is needed."

- If user specifies → set `TARGET_SIZE_MB` or `TARGET_PCT`
- If no requirement → set `None` (no limit, fidelity-first) **← DEFAULT**

### 3. High-Precision Protection Objects
Ask: "Are there objects that need 100% geometry preservation? (names or list)"

- If user provides → add to `HP_NAMES` list
- If not → default empty (all objects treated as normal)

### 4. Merge Requirements
Ask: "Are there objects that need merging? (e.g., multiple parts of the same building) If not, every object stays independent."

- If user specifies → record merge groups
- If not → **cross-object merging is prohibited**

## Key Design Principles (Mandatory)

### 1. Timer Background Execution (Avoids MCP Timeout)
- Register `bpy.app.timers`, runs full pipeline on Blender main thread
- MCP `execute_blender_code` returns immediately (<1s)
- Blender processes autonomously, writes `_done.txt` flag on completion

### 2. Memory Safety & Batch Processing (Highest Priority)
- **Never load entire scene at once**
- Dual-threshold automatic batch splitting:
  - Max 25 objects per batch
  - Max 1,200,000 triangles per batch
  - Either threshold hit → start new batch
  - Single mesh >500K triangles → independent batch (never share with others)
- Before each batch: count triangles, plan processing
- After each batch: release temporary geometry, `gc.collect()`
- Monitor memory: if sustained spike, pause current batch, cache results, continue next

### 3. Progressive Decimation (No Aggressive Single-Pass)
- Single batch Decimate ratio **max 0.6** (never set below 0.3)
- Priority: clean data first → remove internal geometry → simplify surface
- Broken/non-manifold meshes: isolate, auto-fix if possible, otherwise warn and skip
- Never force-process damaged geometry

### 4. Contour Protection Over Compression
- Business priority: **building outline integrity > compression ratio**
- Prefer Planar decimation mode for building surfaces
- **Force-enable Preserve Boundaries**, angle threshold 35-45°
- Protect wall corners, window edges, hard transitions, balcony edges
- Prefer less compression over any visible distortion

### 5. No Unconditional Same-Material Merging
- Only objects belonging to the same building component may merge
- **Different buildings, different independent components: NEVER merge**, even if materials are identical
- Preserve original object hierarchy
- Cross-object merge requires explicit user instruction

## Memory Safety Configuration

| Parameter | Default | Description |
|-----------|---------|-------------|
| `OPTIMIZATION_LEVEL` | balanced | light / balanced / aggressive |
| `DECIMATE_RATIO` | 0.6 (balanced) | Auto-set from level (0.85/0.6/0.4) |
| `EXPORT_FORMAT` | fbx | Output format: fbx or glb |
| `TARGET_SIZE_MB` | None | Target size in MB (None = no limit) |
| `TARGET_PCT` | None | Target percentage (None = no limit) |
| `PLANAR_ANGLE` | 40 | Planar mode angle threshold (25-60°) |
| `WELD_THRESHOLD` | 0.001 | Vertex merge distance (meters) |
| `TINY_FRAGMENT_SIZE` | 0.05 | Remove objects smaller than this (meters) |
| `BBOX_DEFORM_THRESHOLD` | 0.05 | Bounding box change >5% = warning |

## Time Prediction & Polling Strategy

Before polling, calculate wait time based on object count:

### Full Pass (clean + weld + decimate + export)
```
wait_seconds = 2.87 × (object_count ^ 0.78)
```

### Decimate-Only Pass
```
wait_seconds = 0.0353 × (object_count ^ 1.33)
```

### Export Only
```
wait_seconds = 11 × triangles_millions + 5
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
Each 0.6-ratio pass yields diminishing returns:
- Pass 1: 100% → ~60% (-40%)
- Pass 2: ~60% → ~36% (-24%)
- Pass 3: ~36% → ~22% (-14%, diminishing)
- Typically 2-4 passes to reach common targets

### Multi-Pass with Target
If user sets `TARGET_SIZE_MB` or `TARGET_PCT`, the script runs progressive passes:
1. Apply 0.6 ratio decimation
2. Export and measure size
3. If not at target and no deformation → repeat
4. If deformation detected → reduce ratio, retry (max 2 retries)
5. If still not at target → report achievable range to user

## Pipeline Stages

### Stage 0: Environment Preparation & Batch Planning
- Disable undo stack (`undo_steps=0`, `undo_memory_limit=0`)
- Disable viewport rendering, overlays, shading
- Set render engine to EEVEE (lightweight)
- Scan all mesh objects, calculate per-object triangle count
- Split into batches using dual-threshold (25 objects / 1.2M triangles)
- Isolate large meshes (>500K triangles) into independent batches

### Stage 1: Data Cleaning (Geometry-Preserving, No Deformation)
- Delete non-mesh objects (cameras, lights, empties, armatures, lattices, curves)
- Remove unused materials and orphan data blocks
- Delete extra UV channels (keep primary UV only)
- **Remove tangent space data** (prevents FBX size inflation)
- Remove vertex colors
- Clear animation data, shape keys, armatures (if no animation)
- Weld duplicate vertices (normal objects only, threshold 0.001m)
- Remove tiny fragments (<0.05m max dimension)
- Detect and report broken/non-manifold meshes: auto-fix if possible, otherwise isolate and warn

### Stage 2: Geometry Optimization (Batch Execution, HP Objects Skipped)

For each batch of normal objects:

1. **Remove internal invisible geometry** (if identifiable)
2. **Apply Decimate modifier**:
   - Mode priority: **Planar** (flat objects) / **Collapse** (3D objects)
   - Ratio: set by `DECIMATE_RATIO` (0.85/0.6/0.4 based on level)
   - **Force `preserve_boundaries=True`**, angle threshold `PLANAR_ANGLE` (40°)
3. **Batch self-check**:
   - Compare pre/post bounding box dimensions
   - Check if window/door holes remain intact (not sealed)
   - If deformation >5% in any dimension → reduce ratio by 0.05, retry (max 2)
   - If still deformed → skip object, keep original geometry, output warning
4. **HP objects**: completely skip this stage, original geometry unchanged

### Stage 3: Export (Hard Constraints)

| Parameter | Value | Description |
|-----------|-------|-------------|
| Format | Binary FBX or GLB | Set via `EXPORT_FORMAT` |
| Embed Media | OFF | External textures only |
| Object Types | MESH only | No cameras/lights/aux |
| use_tspace | False | No tangent space (FBX) |
| use_custom_props | False | No custom properties (FBX) |
| use_metadata | False | No metadata (FBX) |
| use_triangles | True | Triangulated (FBX) |
| bake_anim | False | No animation (FBX) |
| export_tangents | False | No tangents (GLB) |
| export_cameras/lights | False | No cameras/lights (GLB) |
| Coordinate System | Original | Unchanged |

### Stage 4: Report Generation

JSON output with full metrics:

```json
{
  "status": "SUCCESS",
  "original_tris": 18721848,
  "final_tris": 10226719,
  "tris_retention_pct": 54.6,
  "original_size_mb": 478.86,
  "output_size_mb": 284.47,
  "compression_ratio_pct": 59.4,
  "hp_tris_before": 3881971,
  "hp_tris_after": 3881971,
  "hp_unchanged": true,
  "in_target_range": true,
  "warnings": [],
  "warning_count": 0,
  "batch_details": [...],
  "timing_sec": 1539.0
}
```

## HP Object Matching

HP matching supports three patterns:
1. **Exact name**: `Building_Main` matches object named `Building_Main`
2. **Collection name**: `Buildings` matches all mesh objects in collection `Buildings`
3. **Suffix variants**: `Column_01` matches `Column_01`, `Column_01.001`, `Column_01.002`, etc.

Verification: `hp_tris_before == hp_tris_after` in JSON report confirms zero modification.

## Adaptive State Detection

```python
already_decimated = current_tris < original_tris * 0.75
```

If scene was already decimated (from a previous run), the pipeline skips decimation and proceeds directly to export. This enables multi-pass workflows without over-optimization.

## Troubleshooting

### MCP Timeout
Blender is processing in background. Wait for `_done.txt` flag file. Do NOT send MCP queries during processing. Use shell polling instead.

### HP Objects Not Found
Check exact names in Blender Outliner. Script matches `.001` suffix variants and collection names. For debugging:
```python
for o in bpy.data.objects:
    if o.type == 'MESH':
        print(o.name)
```

### Output Too Large
- Decrease `DECIMATE_RATIO` (min 0.3)
- Reduce HP list to truly critical objects
- Run additional decimation passes
- Enable deep material cleanup (remove unused material slots)
- Verify `use_tspace=False` (tangent space causes 15-25% size increase)

### Output Too Small / Over-Optimized
- Increase `DECIMATE_RATIO` toward 0.85
- Add more objects to HP list
- Set `TARGET_PCT` to a higher value

### Blender Crash / OOM
- Ensure memory safety is active (undo disabled, overlays off)
- Reduce `BATCH_OBJECTS_MAX` to 15
- Process model in multiple FBX files
- Skip welding (comment out in script)
- Use machine with 32GB+ RAM for 2000+ object models

### MCP Connection Lost
Pipeline continues autonomously. Reconnect MCP plugin, check `_done.txt` flag.

## Technical Reference

See [references/tech_doc.md](references/tech_doc.md) for full technical design documentation including:
- Architecture overview and execution flow
- Core component API reference
- Time estimation model derivation
- Memory management strategy
- Failure modes and recovery
- Configuration parameter reference
