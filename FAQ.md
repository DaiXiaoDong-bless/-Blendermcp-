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

**Cause**: Tangent space data is disabled in export (`use_tspace = False`) to reduce file size.

**Solution**: If normal mapping is critical, enable tangent space in the export:
```python
use_tspace=True,  # Change from False to True
```
Note: This will increase file size by approximately 15-25%.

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
2. **Close other applications** - Blender needs significant RAM for large meshes
3. **Process in smaller batches** - Split the model into multiple FBX files and process individually
4. **Skip welding** - If crashes occur during welding, comment out the welding section in the pipeline

### Q: Blender becomes unresponsive (not responding)

**Cause**: This is normal during processing. The timer script runs on Blender's main thread.

**Solution**: Wait for completion. Check for the `_done.txt` flag file to confirm. Typical processing times:
- 700 objects: 8-10 minutes
- 3000 objects: 25-30 minutes

### Q: Blender runs out of memory with very large models (5000+ objects)

**Solution**:
- Split the model into multiple files before importing
- Reduce `DECIMATE_RATIO` to 0.85 for the first pass (lighter memory usage)
- Increase system virtual memory / page file
- Use a machine with 32GB+ RAM for models with 2000+ objects

---

## 3. MCP Communication Errors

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
2. Reconnect MCP plugin in Blender (Edit > Preferences > Add-ons)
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
3. **Already optimized** - The pipeline detects if the scene was already decimated and skips. Check the JSON report's `already_decimated` field.
4. **Material overhead** - Many materials with embedded data increase size. Run the deep material cleanup pass.

**Solutions**:
- Check the JSON report: if `decimated_count` is low, most objects were skipped
- Reduce HP list to only truly critical objects
- Run additional decimation passes (the pipeline supports multi-pass)
- Use the deep material cleanup: remove unused material slots from each object

### Q: Output file is larger than expected despite triangle reduction

**Cause**: FBX file size is not solely determined by triangle count. Contributing factors:
- UV coordinate data (proportional to vertex count)
- Material references and slot data
- Custom properties and metadata
- Object hierarchy and naming data

**Solution**: The pipeline already strips most non-geometric data. For further reduction:
- Merge objects with identical materials (if hierarchy preservation is not required)
- Reduce material count through the deep cleanup pass
- Ensure `use_tspace=False`, `use_custom_props=False`, `use_metadata=False`

### Q: File size decreased but not enough (still above target)

**Solution**: Run additional decimation passes. Each pass applies 0.7 ratio:
- Pass 1: 100% → ~77% (-23%)
- Pass 2: ~77% → ~66% (-11%)
- Pass 3: ~66% → ~60% (-6%)
- Pass 4+: ~60% → ~56% (-4%, diminishing returns)

Typically 3-5 passes are needed to reach the 50-65% target range.

---

## 5. High-Precision Object Protection

### Q: HP objects not found / 0 HP objects detected

**Cause**: Object names in the HP list don't match actual names in Blender. This happens when:
- Object names have different naming conventions
- Names have suffix variants (e.g., `GZ_1.001`)
- Chinese characters don't match encoding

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
If `hp_unchanged` is `true`, all HP objects retain their original geometry.

---

## 6. General Questions

### Q: Can I use this without an AI assistant?

Yes. The pipeline is a standalone Python script. Run it directly in Blender's Text Editor or via command line:
```bash
blender --background --python blender_optimize_template.py
```

### Q: What Blender versions are supported?

Tested on Blender 5.2.0 LTS. Should work on 4.x+ (uses standard `bpy`, `bmesh`, `bpy.app.timers` APIs).

### Q: Does it work with non-BIM models?

Yes. While designed for BIM/architectural models, the pipeline works with any FBX containing mesh objects. The decimation parameters may need adjustment for organic meshes (consider increasing `DECIMATE_RATIO`).

### Q: Can I merge same-material objects?

The pipeline does NOT merge objects by default to preserve building component hierarchy. If you want merging:
1. Uncomment the merge section in the script
2. Or add a separate merge pass after decimation
3. Warning: merging large meshes may cause memory issues

### Q: How do I report bugs or contribute?

1. Check if the issue is covered in this FAQ
2. Open a GitHub issue with:
   - Blender version
   - Model stats (object count, triangle count, file size)
   - Error message or JSON report
   - Steps to reproduce
3. For contributions, submit a pull request with tests using `sample_test.fbx`
