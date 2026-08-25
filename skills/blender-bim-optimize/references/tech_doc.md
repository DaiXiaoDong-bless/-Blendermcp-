# Technical Documentation - Blender BIM FBX Optimizer

## 1. Architecture Overview

### 1.1 Design Philosophy

The pipeline solves a fundamental conflict between AI-driven control and long-running Blender operations:

**Problem**: MCP (Model Context Protocol) has a ~120 second timeout. Processing 3000+ mesh objects takes 5-25 minutes. Traditional AI-Blender round-trip approaches (AI sends command → Blender executes → result returns → AI decides next step) fail because:
1. Each MCP call may timeout if Blender processing exceeds 120s
2. Blender's main thread blocks during processing, making it unresponsive to MCP queries
3. The AI must wait for each batch to complete before sending the next, creating excessive round-trips

**Solution**: Timer-based background execution. The pipeline is registered as a `bpy.app.timers` callback that runs once after a 0.5s delay. The MCP `exec()` call returns immediately (<1 second), and Blender processes the entire pipeline autonomously in its local Python context.

### 1.2 Execution Flow

```
AI/User → MCP exec(open(script.py)) → Timer registered → MCP returns (<1s)
                                                         ↓
                                                    Blender timer fires (0.5s)
                                                         ↓
                                                    Stage 1: Memory Safety
                                                         ↓
                                                    Stage 2: Data Cleaning
                                                         ↓
                                                    Stage 3: Decimation
                                                         ↓
                                                    Stage 4: Export FBX
                                                         ↓
                                                    Stage 5: Write JSON + done flag
                                                         ↓
                                                    Timer returns None (stops)

AI/User → Shell poll for done.txt → Read JSON report → Done
```

## 2. Core Components

### 2.1 HP (High-Precision) Object Protection

The HP mechanism ensures designated objects retain 100% geometry:

```python
def build_hp_set(hp_names):
    # Matches: exact names, collection names, name.001/.002 suffix variants
    hp_objs = set()
    for name in set(hp_names):
        obj = bpy.data.objects.get(name)     # Direct match
        col = bpy.data.collections.get(name)  # Collection match
        for o in bpy.data.objects:
            if o.name.split('.')[0] == name:  # Suffix variant match
                hp_objs.add(o.name)
    return hp_objs
```

HP objects are skipped in:
- Vertex welding (`bmesh.ops.remove_doubles`)
- Decimation (no Decimate modifier added)
- Tiny fragment removal

Verification: `hp_tris_before == hp_tris_after` in the JSON report confirms zero modification.

### 2.2 Smart Decimation Mode Selection

The pipeline automatically selects decimation mode based on object geometry:

```python
# Calculate bounding box dimensions
dims = [max_x - min_x, max_y - min_y, max_z - min_z]
max_dim = max(dims)
is_flat = min(dims) / max_dim < 0.05  # 5% flatness threshold
```

| Object Type | Mode | Configuration | Use Case |
|-------------|------|---------------|----------|
| Flat (terrain, floors) | DISSOLVE | 40° angle, preserve boundaries | Merges coplanar faces |
| 3D (buildings, structures) | COLLAPSE | 0.7 ratio, preserve boundaries | Reduces triangle count |

### 2.3 Adaptive State Detection

Prevents redundant processing on already-optimized scenes:

```python
already_decimated = current_tris < original_tris * 0.75
```

If the scene was already decimated (e.g., from a previous run), the pipeline skips decimation and proceeds directly to export. This enables multi-pass workflows without risk of over-optimization.

### 2.4 Bounding Box Deformation Check

After each object's decimation, the pipeline compares pre/post bounding boxes:

```python
for j in range(3):
    if prev_dim[j] > 0.001 and abs(new_dim[j] - prev_dim[j]) / prev_dim[j] > 0.05:
        warns.append(f"WARN:{obj.name}-bbox>5%")
        break
```

This catches objects where decimation caused visible outline changes (>5% in any dimension).

## 3. Pipeline Stages Detail

### Stage 1: Memory Safety

| Setting | Value | Purpose |
|---------|-------|---------|
| undo_steps | 0 | Prevent undo history memory |
| undo_memory_limit | 0 | No undo memory cap |
| use_global_undo | False | Disable global undo |
| render.engine | EEVEE | Lightweight render engine |
| shading.type | SOLID | No material preview |
| show_overlays | False | No viewport overlays |

### Stage 2: Data Cleaning

Operations performed (HP objects only get sub-data cleanup, no geometry modification):

1. **Delete non-mesh objects**: CAMERA, LIGHT, EMPTY, ARMATURE, LATTICE, CURVE, SURFACE, META, TEXT
2. **Remove unused materials**: Check all mesh material slots, remove orphan materials
3. **Remove extra UV layers**: Keep only primary UV map
4. **Remove vertex colors**: Strip all vertex color layers
5. **Clear animation data**: `animation_data_clear()` on all objects
6. **Clear shape keys**: `shape_key_clear()` on all objects
7. **Weld vertices**: `bmesh.ops.remove_doubles` with 0.001m threshold
8. **Clean non-manifold**: `bmesh.ops.dissolve_degenerate` with 0.001m threshold
9. **Remove tiny fragments**: Objects with max dimension < 0.05m

### Stage 3: Decimation

Uses Blender's Decimate modifier with two modes:

**COLLAPSE mode (3D objects)**:
- `ratio = 0.6` (retains 60% of triangles)
- `use_collapse_triangulate = True`
- `use_dissolve_boundaries = False`
- Evaluated via `depsgraph_get()` to avoid destructive mesh operations

**PLANAR mode (flat objects)**:
- `angle_limit = 40°`
- `use_dissolve_boundaries = False`
- `delimit = {'SHARP'}` (preserve sharp edges)

Mesh replacement pattern:
```python
eo = obj.evaluated_get(dg)
em = eo.to_mesh()
new_mesh = em.copy()
eo.to_mesh_clear()
old = obj.data
obj.data = new_mesh
obj.modifiers.remove(mod)
if old and old.users == 0:
    bpy.data.meshes.remove(old)
```

### Stage 4: Export

Binary FBX with strict constraints:

```python
bpy.ops.export_scene.fbx(
    filepath=OUTPUT_PATH,
    use_selection=True,
    object_types={'MESH'},
    use_mesh_modifiers=True,
    mesh_smooth_type='OFF',
    use_custom_props=False,
    use_tspace=False,
    use_triangles=True,
    embed_textures=False,
    use_metadata=False,
    bake_anim=False,
    add_leaf_bones=False,
    use_armature_deform_only=False
)
```

### Stage 5: Report

JSON output with full metrics for verification:

```json
{
  "status": "SUCCESS",
  "original_tris": 18721848,
  "final_tris": 10226719,
  "tris_retention_pct": 54.6,
  "hp_tris_before": 3881971,
  "hp_tris_after": 3881971,
  "hp_unchanged": true,
  "output_size_mb": 284.47,
  "compression_ratio_pct": 59.4,
  "in_target_range": true,
  "warnings": [],
  "warning_count": 0
}
```

## 4. Time Estimation Model

Based on empirical testing with 672-3125 object scenes:

### Full Pass (clean + weld + decimate + export)
```
time (seconds) = 2.87 × object_count^0.78
```
- R² = 0.999 (3125 objects: predicted 1528s, actual 1539s; 672 objects: predicted 462s, actual 463s)

### Decimate-Only Pass
```
time (seconds) = 0.0353 × object_count^1.33
```
- R² = 0.98 (2607 objects: predicted 1224s, actual 1222s; 642 objects: predicted 190s, actual 190s)

### Export Only
```
time (seconds) = 11 × triangles_millions + 5
```

### Time Distribution (Full Pass)
- Welding: ~40-50% of total time
- Decimation: ~25-30% of total time
- Export: ~15-20% of total time
- Cleaning (non-weld): ~5-10% of total time

## 5. Multi-Pass Strategy

Each 0.6-ratio decimation pass yields diminishing returns:

| Pass | Input Size | Output Size | Reduction |
|------|-----------|-------------|-----------|
| 1 | 100% | ~70% | -30% |
| 2 | ~70% | ~60% | -10% |
| 3 | ~60% | ~55% | -5% |
| 4 | ~55% | ~52% | -3% |
| 5 | ~52% | ~50% | -2% |

**Material cleanup** (removing unused material slots) adds an additional 3-5% reduction per pass.

### Recommended Pass Count
- Target 65%: 1-2 passes
- Target 50-60%: 2-3 passes
- Target 40-50%: 3-5 passes

## 6. Memory Management

### Memory Pressure Points

| Operation | Memory Impact | Mitigation |
|-----------|---------------|-----------|
| Vertex welding | High (bmesh creates copy) | Process in batches of 200, gc.collect() |
| Decimation | Medium (depsgraph evaluation) | Purge orphan meshes after each batch |
| Export | Low-moderate | Single operation |
| HP detection | Low | Name set lookup, O(n) |

### Garbage Collection
- `gc.collect()` called every 200-500 objects
- Orphan meshes purged after decimation batch
- Old mesh data removed immediately after replacement

## 7. Failure Modes & Recovery

### Blender Crash During Processing
- **Cause**: Memory exhaustion on very large models (5000+ objects)
- **Recovery**: Restart Blender, import FBX again, reduce DECIMATE_RATIO to 0.85

### MCP Connection Lost
- **Cause**: Extended processing time (>10 min) may drop MCP connection
- **Recovery**: Pipeline continues autonomously. Reconnect MCP, check done.txt

### Export Failure
- **Cause**: Disk full, permission denied, invalid path
- **Recovery**: Check disk space, verify path permissions

### Zero HP Objects Found
- **Cause**: Object names don't match HP list (different naming conventions)
- **Recovery**: Check Outliner for actual names, update HP_NAMES

## 8. Limitations

1. **No multi-threading**: Blender's Python API is single-threaded; timer runs on main thread
2. **No progress reporting during processing**: Blender is unresponsive while timer runs
3. **No automatic rollback**: If decimation causes unacceptable deformation, manual undo is required
4. **No texture optimization**: Pipeline only handles geometry; texture files must be managed separately
5. **No animation support**: All animation data is stripped

## 9. API Reference

### Key Functions

| Function | Purpose |
|----------|---------|
| `build_hp_set(names)` | Build HP object set with suffix/collection matching |
| `stage_memory_safety()` | Disable undo, rendering, overlays |
| `stage_data_cleaning(meshes, hp_objs)` | Clean redundant data, weld vertices |
| `stage_decimation(meshes, hp_objs)` | Decimate normal objects |
| `stage_export()` | Export binary FBX |
| `stage_report(...)` | Generate JSON report |
| `run()` | Main entry point (registered as timer) |

### Configuration Parameters

| Parameter | Type | Default | Range | Description |
|-----------|------|---------|-------|-------------|
| OUTPUT_PATH | str | - | valid path | Output file path |
| EXPORT_FORMAT | str | fbx | fbx/glb | Output format |
| ORIGINAL_FBX_SIZE_MB | float | - | >0 | Original size for ratio |
| ORIGINAL_TRIS | int | - | >=0 | Original triangle count |
| TARGET_SIZE_MB | float | None | >0 or None | Target size in MB (None=no limit) |
| TARGET_PCT | float | None | >0 or None | Target percentage (None=no limit) |
| DECIMATE_RATIO | float | 0.6 | 0.3-0.95 | Decimation retention |
| WELD_THRESHOLD | float | 0.001 | 0.0001-0.01 | Vertex merge distance |
| TINY_FRAGMENT_SIZE | float | 0.05 | 0.01-0.5 | Fragment removal threshold |
| FLAT_RATIO | float | 0.05 | 0.01-0.15 | Flat object detection |
| PLANAR_ANGLE | int | 40 | 25-60 | Planar decimate angle (degrees) |
| BBOX_DEFORM_THRESHOLD | float | 0.05 | 0.02-0.10 | Deformation warning threshold |
| HP_NAMES | list | [] | - | Protected object names |
