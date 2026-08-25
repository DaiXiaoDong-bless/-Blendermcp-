# FAQ - Frequently Asked Questions

## 1. Texture/Material Issues

### Q: Textures are missing or broken after optimization

**Cause**: The pipeline exports with `Embed Media = OFF` (external textures). The FBX references texture files by relative path.

**Solution**:
- Keep texture files in the same relative directory as the original FBX
- Or place them in the same folder as the output FBX
- If textures are embedded in the original FBX, extract them first using Blender's FBX import (check "Embed Textures" on import), then run the pipeline

### Q: Materials look different / colors shifted

**Cause**: The pipeline removes extra UV channels, keeping only the primary UV map. If secondary UV channels were used for lightmaps or special effects, those mappings are lost.

**Solution**: If your project relies on multiple UV channels, edit the CONFIG:
```python
# In blender_optimize_template.py, comment out the UV removal:
# while len(o.data.uv_layers) > 1:
#     o.data.uv_layers.remove(o.data.uv_layers[-1])
```

### Q: Normal maps not working after optimization

**Cause**: Tangent space data is disabled in export (`use_tspace = False`) to reduce file size. Tangent space data can inflate FBX size by 15-25%.

**Solution**: If normal mapping is critical, enable tangent space in the export:
```python
use_tspace=True,  # Change from False to True
```
Note: This will increase file size by approximately 15-25%.

### Q: File size actually increased after optimization

**Cause**: The most common cause is tangent space data being exported. Even if `use_tspace=False` in the script, verify in Blender's FBX export panel that the "Tangent Space" checkbox is unchecked. Other causes include: too many HP objects (little can be decimated), or the scene was already optimized (adaptive detection kicks in).

**Solution**: Check the JSON report's `already_decimated` field and `compression_ratio_pct`. If ratio >90%, verify tangent space is off and run a deep material cleanup pass.

---

## 2. Crashes / OOM

### Q: Blender crashes during processing

**Cause**: Large models (2000+ objects, 10M+ triangles) can exhaust memory, especially during vertex welding.

**Solutions**:
1. **Ensure memory safety is active** - The pipeline disables undo stack and viewport rendering. Verify these lines execute:
   ```python
   bpy.context.preferences.edit.undo_steps = 0
   bpy.context.preferences.edit.use_global_undo = False
   ```
2. **Reduce batch size** - Lower `BATCH_OBJECTS_MAX` from 25 to 15
3. **Close other applications** - Blender needs significant RAM for large meshes
4. **Process in smaller batches** - Split the model into multiple FBX files and process individually
5. **Skip welding** - If crashes occur during welding, comment out the welding section in the pipeline

### Q: Blender becomes unresponsive (not responding)

**Cause**: This is normal during processing. The timer script runs on Blender's main thread.

**Solution**: Wait for completion. Check for the `_done.txt` flag file to confirm. Typical processing times:
- 700 objects: 8-10 minutes
- 3000 objects: 25-30 minutes

### Q: Blender runs out of memory with very large models (5000+ objects)

**Solution**:
- Split the model into multiple files before importing
- Reduce `DECIMATE_RATIO` to 0.85 for the first pass (lighter memory usage)
- Reduce `BATCH_OBJECTS_MAX` to 15
- Increase system virtual memory / page file
- Use a machine with 32GB+ RAM for models with 2000+ objects
- Enable the large mesh isolation (>500K triangles gets independent batch) - this is on by default

### Q: Processing stalls on a specific object

**Cause**: The object may have broken geometry, non-manifold edges, or extremely dense meshes.

**Solution**: The pipeline auto-detects broken/non-manifold meshes and skips them with a warning. Check the JSON report's `warnings` list for the object name. If a specific object consistently causes issues, add it to `HP_NAMES` to skip all processing, or manually inspect/fix it in Blender before running the pipeline.

---

## 3. Blender MCP Installation & Errors

### Q: What is the Blender MCP addon and where do I get it?

The Blender MCP addon is a **third-party open-source plugin** by [ahujasid/blender-mcp](https://github.com/ahujasid/blender-mcp) (MIT licensed). It allows AI assistants to communicate with Blender via the Model Context Protocol (MCP).

**This project does NOT include or redistribute the addon.** You must install it separately.

**Installation steps**:
1. Download `addon.py` from the [blender-mcp repository](https://github.com/ahujasid/blender-mcp)
2. Open Blender → Edit → Preferences → Add-ons
3. Click "Install..." and select the downloaded `addon.py`
4. Enable the addon (checkbox)
5. In the addon settings, click "Start Server" or "Connect"
6. In your AI assistant (TRAE, Cursor, Claude Desktop, etc.), connect to the MCP server

### Q: Do I need the MCP addon to use this pipeline?

**No.** The pipeline works in two modes:

| Mode | MCP Addon Required | How to Run |
|------|-------------------|------------|
| **Standalone** | No | Run `blender_optimize_template.py` in Blender's Text Editor |
| **AI-driven** | Yes | AI generates config, executes via MCP `execute_blender_code` |

Standalone mode gives you the same optimization results. MCP is only needed if you want the AI to interactively configure and monitor the pipeline.

### Q: MCP server won't start / "No data received" error

**Possible causes**:
1. Addon not enabled in Blender Preferences
2. Port conflict (another process using the same port)
3. Firewall blocking local connection
4. Blender version incompatibility (requires 4.x+)

**Solutions**:
1. Verify addon is enabled: Edit > Preferences > Add-ons → search "MCP"
2. Restart Blender after enabling the addon
3. Check if the MCP server port is available
4. Ensure Blender version is 4.0 or higher

### Q: MCP returns "REQUEST_TIMEOUT" or empty response

**Cause**: Blender is busy processing the timer script and cannot respond to MCP queries. MCP has a ~120 second timeout.

**Solution**: This is expected behavior. The timer-based design means:
1. The initial `exec(open(...).read())` call returns immediately
2. Blender processes autonomously in the background
3. Do NOT send MCP queries while processing is running
4. Poll for the `_done.txt` flag file using shell commands instead

### Q: MCP connection drops during processing

**Cause**: Extended processing time causes the MCP connection to timeout and disconnect.

**Solution**:
1. The timer script continues running even if MCP disconnects
2. Reconnect MCP plugin in Blender (Edit > Preferences > Add-ons → MCP → Start Server)
3. Check for the `_done.txt` flag file to see if processing completed
4. Read the `_result.json` file for the full report

### Q: How long should I wait before checking results?

Use this formula based on object count:
- Full pass (first run): `wait = 2.87 × object_count^0.78 × 0.8` seconds
- Decimate-only pass: `wait = 0.0353 × object_count^1.33 × 0.7` seconds

Quick reference:
| Objects | Wait before first check |
|---------|------------------------|
| 500 | 5 min |
| 1000 | 8 min |
| 2000 | 14 min |
| 3000 | 20 min |

---

## 4. File Size Issues

### Q: File size barely decreased after optimization

**Possible causes**:
1. **Tangent space data** - Even with `use_tspace=False`, some tangent data may remain. Verify in export settings.
2. **Too many HP objects** - If most objects are in the HP list, little can be decimated
3. **Already optimized** - The pipeline detects if the scene was already decimated (current tris < 75% of original) and skips. Check the JSON report's `already_decimated` field.
4. **Material overhead** - Many materials with embedded data increase size. Run the deep material cleanup pass.

**Solutions**:
- Check the JSON report: if `decimated_count` is low, most objects were skipped
- Reduce HP list to only truly critical objects
- Run additional decimation passes (the pipeline supports multi-pass)
- Use the deep material cleanup: remove unused material slots from each object
- Verify `use_tspace=False`, `use_custom_props=False`, `use_metadata=False`

### Q: Output file is larger than expected despite triangle reduction

**Cause**: FBX file size is not solely determined by triangle count. Contributing factors:
- UV coordinate data (proportional to vertex count)
- Material references and slot data
- Custom properties and metadata
- Object hierarchy and naming data
- Tangent space data (major factor: 15-25% size increase)

**Solution**: The pipeline already strips most non-geometric data. For further reduction:
- Merge objects with identical materials (only if hierarchy preservation is not required and user explicitly approves)
- Reduce material count through the deep cleanup pass
- Ensure `use_tspace=False`, `use_custom_props=False`, `use_metadata=False`

### Q: File size decreased but not enough (still above target)

**Solution**: Run additional decimation passes. With 0.6 ratio per pass:
- Pass 1: 100% → ~60% (-40%)
- Pass 2: ~60% → ~36% (-24%)
- Pass 3: ~36% → ~22% (-14%, diminishing returns)

Typically 2-4 passes are needed to reach common targets. If the target is very aggressive (e.g., <30% of original), the pipeline may report it as unachievable without unacceptable deformation.

### Q: What if I don't set a target size?

By default (`TARGET_SIZE_MB = None`, `TARGET_PCT = None`), the pipeline runs in fidelity-first mode: it cleans redundant data, performs one decimation pass at 0.6 ratio, and reports the actual result. This is recommended when you want to see how much reduction is safely achievable without risking deformation.

---

## 5. High-Precision Object Protection (HP)

### Q: How does the AI know which objects to protect?

When using AI-driven mode, the AI will ask before starting:
> "Are there objects that need 100% geometry preservation? (names or list)"

Provide object names, and they will be added to `HP_NAMES`. In standalone mode, edit `HP_NAMES` in the CONFIG section.

### Q: HP objects not found / 0 HP objects detected

**Cause**: Object names in the HP list don't match actual names in Blender. This happens when:
- Object names have different naming conventions
- Names have suffix variants (e.g., `Building_01.001`)
- Collection names vs object names are confused

**Solution**:
1. Check actual object names in Blender's Outliner panel
2. The script matches `name.001`, `name.002` variants automatically
3. Collection names are also matched (all mesh objects in that collection)
4. For debugging, run this in Blender's Python console:
   ```python
   for o in bpy.data.objects:
       if o.type == 'MESH':
           print(o.name)
   ```

### Q: How do I verify HP objects were not modified?

Check the JSON result file:
```json
{
  "hp_tris_before": 3881971,
  "hp_tris_after": 3881971,
  "hp_unchanged": true
}
```
If `hp_unchanged` is `true`, all HP objects retain their original geometry. If `false`, stop and inspect - do not use the output file.

### Q: What exactly is skipped for HP objects?

HP objects are protected from ALL geometry modifications:
- No vertex welding (`bmesh.ops.remove_doubles` skipped)
- No decimation (no Decimate modifier added)
- No tiny fragment removal
- No internal geometry removal
- No shape key clearing (only animation data is cleared, which doesn't affect geometry)

Only sub-data cleanup is performed: removing unused materials, extra UV channels (keeping primary), and vertex colors from the mesh data - none of which changes vertex positions or face topology.

---

## 6. Batch Processing & Memory

### Q: How does the dual-threshold batch system work?

The pipeline splits objects into batches using two limits:
- Max 25 objects per batch
- Max 1,200,000 triangles per batch
- Whichever limit is hit first triggers a new batch
- Single meshes with >500,000 triangles get their own batch (never shared)

This prevents memory spikes when processing large scenes.

### Q: What happens if memory spikes during a batch?

The pipeline monitors memory usage. If a sustained spike is detected:
1. Current batch processing is paused
2. Already-processed results are cached
3. The pipeline moves to the next batch
4. No data is lost

### Q: Can I adjust batch sizes?

Batch thresholds are defined in `config_demo.json` profiles and referenced by the CLI/Addon. The pipeline processes objects sequentially with periodic garbage collection. For low-RAM machines:
```python
# In blender_optimize_template.py CONFIG:
DECIMATE_MIN_TRIS = 10  # Skip objects with fewer triangles (reduce to skip more)
# For CLI/addon, pass via config_demo.json:
#   "batch_objects_max": 15      (default: 25)
#   "batch_triangles_max": 800000 (default: 1200000)
```

---

## 7. Decimation & Contour Protection

### Q: Why does the pipeline prefer Planar mode?

Planar mode (angle threshold 35-45°) is ideal for architectural models because:
- It merges coplanar faces (walls, floors) without affecting edges
- It preserves sharp features (corners, window frames) via boundary protection
- It produces cleaner topology than Collapse mode for flat surfaces

For 3D/organic objects where Planar is ineffective, the pipeline falls back to DISSOLVE mode, then COLLAPSE mode.

### Q: What if decimation causes visible deformation?

The pipeline auto-detects deformation by comparing pre/post bounding boxes:
- If any dimension changes >5%, it's flagged as a warning
- The pipeline retries with a reduced ratio (minus 0.05), up to 2 retries
- If deformation persists, the object is skipped and kept at original geometry
- A warning is added to the JSON report

### Q: How do I choose an optimization level?

Three levels are available, balancing reduction vs. fidelity:

| Level | Ratio | Reduction/Pass | Best For |
|-------|-------|---------------|----------|
| `light` | 0.85 | ~15% | High-quality archviz, close-range inspection |
| `balanced` (default) | 0.6 | ~40% | General BIM, 3D Tiles, web display |
| `aggressive` | 0.4 | ~60% | Mobile, low-end devices, maximum compression |

```python
# In CONFIG:
OPTIMIZATION_LEVEL = "aggressive"  # When maximum reduction is needed
```

**Default is balanced (0.6)** — a safe ratio for architectural models. Higher reduction (lower ratio) causes more detail loss but may be acceptable for web/mobile targets. Multiple passes achieve progressive reduction (0.6 → 0.36 → 0.22).

### Q: Does the pipeline remove internal/hidden geometry?

Yes, for normal objects the pipeline attempts to identify and remove internal invisible geometry before surface simplification. HP objects are not affected - their internal geometry is preserved.

---

## 8. Merging Behavior

### Q: Can I merge same-material objects?

**No, not by default.** The pipeline strictly prohibits cross-object merging:
- Different buildings, different independent components: NEVER merge, even if materials are identical
- Only objects belonging to the same building component may merge
- Cross-object merge requires explicit user instruction

**If you want merging**, tell the AI during the pre-execution questions, or manually merge objects in Blender before running the pipeline. The pipeline itself does not provide a merge toggle — this is a deliberate design choice to protect BIM object hierarchy.

### Q: Why is merging disabled by default?

Merging destroys object hierarchy, which is critical for:
- BIM workflows where each object represents a building component
- 3D Tiles where objects may be individually culled
- Later editing where individual components need to be selected
- Asset management where object naming/metadata is important

---

## 9. Token Savings & AI Cost

### Q: How much token does this pipeline save compared to traditional MCP?

**80%+ reduction in token consumption.** Based on real-world testing:

| Approach | MCP Calls | Token Cost | Optimization Rounds |
|----------|-----------|------------|---------------------|
| Traditional (per-batch AI↔Blender) | 200+ | ~1000 credits | 2 rounds |
| **This pipeline (timer-based)** | **1 per round** | **~100 credits** | **5 rounds** |

**5x more optimization for 10x less token.**

### Q: Why does the timer approach save so much token?

Traditional MCP workflow: AI generates code for each batch → Blender executes → result returns to AI → AI parses result → AI generates next batch code → repeat 200+ times. Each round-trip consumes tokens for code generation, result parsing, and decision-making.

**This pipeline**: AI sends ONE `exec()` call with the full script → Blender runs autonomously via `bpy.app.timers` → writes JSON result to file → AI reads the result file. **Zero intermediate round-trips.**

### Q: Does "no size limit" mean the pipeline does less work?

No — it means the pipeline runs **fidelity-first**: clean data, decimate at the chosen level, export, and report the actual result. The user then decides if the result is satisfactory or if another round is needed. This avoids unnecessary aggressive optimization that the user didn't ask for.

### Q: What if I want a specific target size?

Set it explicitly:
```python
TARGET_SIZE_MB = 200     # Target 200 MB
TARGET_PCT = 50         # Target 50% of original
```
The pipeline will run multiple decimation passes to approach the target (while respecting the decimate ratio and deformation checks).

---

## 10. General Questions

### Q: Can I use this without an AI assistant?

Yes. The pipeline is a standalone Python script. Run it directly in Blender's Text Editor or via command line:
```bash
blender --background --python blender_optimize_template.py
```

### Q: What Blender versions are supported?

Tested on Blender 5.2.0 LTS. Should work on 4.x+ (uses standard `bpy`, `bmesh`, `bpy.app.timers` APIs).

### Q: Does it work with non-BIM models?

Yes. While designed for BIM/architectural models, the pipeline works with any FBX containing mesh objects. The decimation parameters may need adjustment for organic meshes (consider using `OPTIMIZATION_LEVEL = "light"` or setting `DECIMATE_RATIO` to 0.7-0.8).

### Q: How do I report bugs or contribute?

1. Check if the issue is covered in this FAQ
2. Open a GitHub issue with:
   - Blender version
   - Model stats (object count, triangle count, file size)
   - Error message or JSON report
   - Steps to reproduce
3. For contributions, submit a pull request with tests using `sample_test.fbx`
