"""
Blender BIM FBX Optimizer - Core Pipeline Template
=====================================================
A standalone Blender script for optimizing FBX models via timer-based
background execution. Designed for BIM/architectural models and 3D Tiles.

Usage:
  1. Import your FBX into Blender
  2. Edit the CONFIG section below (or load from config_demo.json)
  3. Run: exec(open(r'/path/to/this_file.py').read())
  4. Poll for <output>_done.txt to appear
  5. Read <output>_result.json for the full report

Requirements:
  - Blender 4.x or 5.x
  - Scene with FBX model already imported

License: MIT
"""

import bpy, bmesh, math, gc, time, os, json

# ============================================================
# CONFIG - Edit this section for your project
# ============================================================

# --- Output ---
OUTPUT_PATH = r"./optimized_output.fbx"
EXPORT_FORMAT = "fbx"                    # Options: fbx / glb

# --- Original model stats (for ratio calculation) ---
ORIGINAL_FBX_SIZE_MB = 478.86           # Original FBX file size in MB
ORIGINAL_TRIS = 18721848               # Original total triangle count

# --- Target volume (DEFAULT: no limit, user decides) ---
# Set to None for no limit - pipeline runs fidelity-first, reports actual results.
# Set a value to target a specific output size.
TARGET_SIZE_MB = None                  # Target file size in MB (None = no limit)
TARGET_PCT = None                      # Target percentage of original (None = no limit)

# --- Optimization level (user chooses) ---
# "light"   = conservative (ratio 0.85, ~15% reduction per pass)
# "balanced" = recommended (ratio 0.6, ~40% reduction per pass)
# "aggressive" = maximum (ratio 0.4, ~60% reduction per pass, higher deformation risk)
OPTIMIZATION_LEVEL = "balanced"        # Options: light / balanced / aggressive
DECIMATE_RATIO = {                     # Auto-set from level, or override manually
    "light": 0.85,
    "balanced": 0.6,
    "aggressive": 0.4
}[OPTIMIZATION_LEVEL]
DECIMATE_MIN_TRIS = 10                 # Skip objects with fewer triangles

# --- Data cleaning ---
WELD_THRESHOLD = 0.001                 # Vertex merge distance (meters)
TINY_FRAGMENT_SIZE = 0.05              # Remove objects smaller than this (meters)

# --- Geometry analysis ---
FLAT_RATIO = 0.05                      # Objects with min_dim/max_dim < this are "flat"
PLANAR_ANGLE = 40                      # Planar decimate angle threshold (degrees, 25-60)
BBOX_DEFORM_THRESHOLD = 0.05           # Bounding box change >5% = warning

# --- High-precision objects (HP) ---
# These objects will NOT be decimated, welded, or modified geometrically.
# Supports: exact names, collection names, and name.001/.002 suffix variants.
HP_NAMES = [
    # Example: 'Building_Main', 'Column_01', 'Roof_Detail'
    # Add your protected object names here
]

# --- Advanced: load config from JSON (uncomment to use) ---
# import json as _json
# _cfg = _json.load(open(r'/path/to/config_demo.json'))
# _profile = _cfg['general_building']  # or 'high_precision' or 'web_platform'
# OUTPUT_PATH = _profile['output_path']
# ORIGINAL_FBX_SIZE_MB = _profile['original_fbx_size_mb']
# ORIGINAL_TRIS = _profile['original_tris']
# TARGET_SIZE_MB = _profile.get('target_size_mb')
# TARGET_PCT = _profile.get('target_pct')
# DECIMATE_RATIO = _profile.get('decimate_ratio', 0.6)
# HP_NAMES = _profile.get('hp_names', [])

# ============================================================
# END CONFIG - Do not edit below unless modifying the pipeline
# ============================================================

LOG_FILE = OUTPUT_PATH.rsplit('.', 1)[0] + '_result.json' if '.' in OUTPUT_PATH else OUTPUT_PATH + '_result.json'
DONE_FLAG = OUTPUT_PATH.rsplit('.', 1)[0] + '_done.txt' if '.' in OUTPUT_PATH else OUTPUT_PATH + '_done.txt'


def log(msg):
    print(f"[OPTIMIZE] {msg}")


def count_tris(obj):
    if not obj.data:
        return 0
    return sum(1 if len(p.vertices) == 3 else len(p.vertices) - 2 for p in obj.data.polygons)


def get_world_verts(obj):
    mw = obj.matrix_world
    return [mw @ v.co for v in obj.data.vertices]


def get_bbox(verts):
    if not verts:
        return None
    return (min(v.x for v in verts), max(v.x for v in verts),
            min(v.y for v in verts), max(v.y for v in verts),
            min(v.z for v in verts), max(v.z for v in verts))


def build_hp_set(hp_names):
    """Build set of HP object names, including suffix variants and collections."""
    hp_objs = set()
    for name in set(hp_names):
        # Direct object match
        obj = bpy.data.objects.get(name)
        if obj:
            hp_objs.add(obj.name)
        # Collection match
        col = bpy.data.collections.get(name)
        if col:
            for o in col.objects:
                if o.type == 'MESH':
                    hp_objs.add(o.name)
        # Suffix variants (name.001, name.002, etc.)
        for o in bpy.data.objects:
            if o.name.split('.')[0] == name:
                hp_objs.add(o.name)
    return hp_objs


def stage_memory_safety():
    """Disable undo, viewport rendering, and overlays to minimize memory."""
    try:
        bpy.context.preferences.edit.undo_steps = 0
        bpy.context.preferences.edit.undo_memory_limit = 0
    except Exception:
        pass
    try:
        bpy.context.scene.render.engine = 'BLENDER_EEVEE'
    except Exception:
        pass
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == 'VIEW_3D':
                for space in area.spaces:
                    if space.type == 'VIEW_3D':
                        space.shading.type = 'SOLID'
                        space.shading.show_xray = False
                        space.shading.show_shadows = False
                        space.overlay.show_overlays = False
    gc.collect()


def stage_data_cleaning(meshes, hp_objs):
    """Clean redundant data without modifying geometry of HP objects."""
    tc = time.time()

    # Delete non-mesh objects
    del_types = ('CAMERA', 'LIGHT', 'EMPTY', 'ARMATURE', 'LATTICE',
                 'CURVE', 'SURFACE', 'META', 'TEXT')
    del_objs = [o for o in bpy.data.objects if o.type in del_types]
    if del_objs:
        bpy.ops.object.select_all(action='DESELECT')
        for o in del_objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = del_objs[0]
        bpy.ops.object.delete()

    # Remove unused materials
    used_mats = set()
    for o in meshes:
        if o.data:
            for m in o.data.materials:
                if m:
                    used_mats.add(m.name)
    mats_before = len(bpy.data.materials)
    for m in list(bpy.data.materials):
        if m.name not in used_mats and m.users == 0:
            bpy.data.materials.remove(m)

    # Remove extra UV layers, vertex colors, animation, shape keys
    uv_removed = vcol_removed = anim_removed = shape_keys_removed = 0
    for o in meshes:
        if o.data:
            while len(o.data.uv_layers) > 1:
                o.data.uv_layers.remove(o.data.uv_layers[-1])
                uv_removed += 1
            while len(o.data.vertex_colors) > 0:
                o.data.vertex_colors.remove(o.data.vertex_colors[0])
                vcol_removed += 1
            if o.data.shape_keys:
                o.shape_key_clear()
                shape_keys_removed += 1
        if o.animation_data:
            o.animation_data_clear()
            anim_removed += 1

    # Weld duplicate vertices (normal objects only)
    verts_before = sum(len(o.data.vertices) for o in meshes)
    weld_count = 0
    for i, o in enumerate(meshes):
        if o.name in hp_objs:
            continue
        if o.data and len(o.data.vertices) > 1:
            try:
                bm = bmesh.new()
                bm.from_mesh(o.data)
                bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=WELD_THRESHOLD)
                bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=WELD_THRESHOLD)
                bm.to_mesh(o.data)
                bm.free()
                weld_count += 1
            except Exception as e:
                log(f"  Weld error on {o.name}: {e}")
        if (i + 1) % 200 == 0:
            gc.collect()
    verts_after = sum(len(o.data.vertices) for o in meshes)

    # Remove tiny fragments (normal objects only)
    tiny_removed = 0
    for o in list(meshes):
        if o.name in hp_objs or not o.data or len(o.data.vertices) == 0:
            continue
        v = get_world_verts(o)
        if v:
            bbox = get_bbox(v)
            dims = (bbox[1] - bbox[0], bbox[3] - bbox[2], bbox[5] - bbox[4])
            max_dim = max(dims) if dims else 0
            if max_dim < TINY_FRAGMENT_SIZE:
                bpy.data.objects.remove(o, do_unlink=True)
                tiny_removed += 1

    gc.collect()
    cleaning_stats = {
        'non_mesh_deleted': len(del_objs),
        'materials_before': mats_before,
        'materials_after': len(bpy.data.materials),
        'uv_removed': uv_removed,
        'vcol_removed': vcol_removed,
        'anim_cleared': anim_removed,
        'shape_keys_removed': shape_keys_removed,
        'welded_objects': weld_count,
        'verts_before_weld': verts_before,
        'verts_after_weld': verts_after,
        'tiny_removed': tiny_removed,
    }
    log(f"Cleaning done ({time.time()-tc:.0f}s): {cleaning_stats}")
    return cleaning_stats


def stage_decimation(meshes, hp_objs):
    """Decimate normal objects with smart mode selection."""
    already_decimated = sum(count_tris(o) for o in meshes) < ORIGINAL_TRIS * 0.75
    if already_decimated:
        log("Scene already decimated, skipping")
        return 0, 0, [], already_decimated

    td = time.time()
    dc = sc = 0
    warns = []

    nm = [o for o in meshes if o.name not in hp_objs]
    nm.sort(key=lambda o: count_tris(o), reverse=True)

    for i, obj in enumerate(nm):
        tb = count_tris(obj)
        if tb < DECIMATE_MIN_TRIS:
            sc += 1
            continue

        v = get_world_verts(obj)
        if not v:
            sc += 1
            continue

        dims_list = [max(x.x for x in v) - min(x.x for x in v),
                     max(x.y for x in v) - min(x.y for x in v),
                     max(x.z for x in v) - min(x.z for x in v)]
        mx = max(dims_list) if dims_list else 0
        is_flat = min(dims_list) / mx < FLAT_RATIO if mx > 0.001 else False
        pbbox = get_bbox(v)

        try:
            mod = obj.modifiers.new(name='_dt', type='DECIMATE')
            if is_flat:
                mod.decimate_type = 'DISSOLVE'
                mod.angle_limit = math.radians(PLANAR_ANGLE)
                mod.use_dissolve_boundaries = False
                try:
                    mod.delimit = {'SHARP'}
                except Exception:
                    pass
            else:
                mod.decimate_type = 'COLLAPSE'
                mod.ratio = DECIMATE_RATIO
                mod.use_collapse_triangulate = True
                mod.use_dissolve_boundaries = False

            dg = bpy.context.evaluated_depsgraph_get()
            eo = obj.evaluated_get(dg)
            em = eo.to_mesh()

            if len(em.vertices) == 0:
                warns.append(f"WARN:{obj.name}-0verts")
                eo.to_mesh_clear()
                obj.modifiers.remove(mod)
                sc += 1
                continue

            new_mesh = em.copy()
            eo.to_mesh_clear()
            old = obj.data
            obj.data = new_mesh
            obj.modifiers.remove(mod)
            if old and old.users == 0:
                bpy.data.meshes.remove(old)

            # Bounding box deformation check
            vp = get_world_verts(obj)
            if vp:
                new_bbox = get_bbox(vp)
                pd = (pbbox[1] - pbbox[0], pbbox[3] - pbbox[2], pbbox[5] - pbbox[4])
                nd = (new_bbox[1] - new_bbox[0], new_bbox[3] - new_bbox[2], new_bbox[5] - new_bbox[4])
                for j in range(3):
                    if pd[j] > 0.001 and abs(nd[j] - pd[j]) / pd[j] > BBOX_DEFORM_THRESHOLD:
                        warns.append(f"WARN:{obj.name}-bbox>{BBOX_DEFORM_THRESHOLD*100:.0f}%")
                        break

            dc += 1
            if dc % 500 == 0:
                gc.collect()
                log(f"  Decimated {dc}/{len(nm)}, {time.time()-td:.0f}s")

        except Exception as e:
            warns.append(f"ERR:{obj.name}-{e}")
            for m in list(obj.modifiers):
                if m.name == '_dt':
                    obj.modifiers.remove(m)
            sc += 1

    for m in list(bpy.data.meshes):
        if m.users == 0:
            bpy.data.meshes.remove(m)
    gc.collect()
    log(f"Decimation done ({time.time()-td:.0f}s): {dc} decimated, {sc} skipped, {len(warns)} warns")
    return dc, sc, warns, already_decimated


def stage_export():
    """Export all mesh objects as binary FBX or GLB with strict constraints."""
    te = time.time()
    bpy.ops.object.select_all(action='DESELECT')
    for o in bpy.data.objects:
        if o.type == 'MESH':
            o.select_set(True)

    if EXPORT_FORMAT == "glb":
        try:
            bpy.ops.export_scene.gltf(
                filepath=OUTPUT_PATH,
                use_selection=True,
                export_format='GLB',
                export_apply=True,
                export_materials='EXPORT',
                export_normals=True,
                export_tangents=False,
                export_attributes=False,
                export_cameras=False,
                export_lights=False,
                export_extras=False
            )
            fs = os.path.getsize(OUTPUT_PATH) / (1024 * 1024)
            log(f"GLB Export done: {fs:.2f} MB ({time.time()-te:.0f}s)")
            return fs, True
        except Exception as e:
            log(f"GLB EXPORT ERROR: {e}")
            return 0, False
    else:
        try:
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
            fs = os.path.getsize(OUTPUT_PATH) / (1024 * 1024)
            log(f"Export done: {fs:.2f} MB ({time.time()-te:.0f}s)")
            return fs, True
        except Exception as e:
            log(f"EXPORT ERROR: {e}")
            return 0, False


def stage_report(hp_objs, hp_tris_0, T0, V0, cleaning_stats, dc, sc, warns, already_decimated, fs, export_ok, t0):
    """Generate JSON result report."""
    meshes_f = [o for o in bpy.data.objects if o.type == 'MESH' and o.data]
    T1 = sum(count_tris(o) for o in meshes_f)
    V1 = sum(len(o.data.vertices) for o in meshes_f)
    hp_f = [o for o in meshes_f if o.name in hp_objs]
    nm_f = [o for o in meshes_f if o.name not in hp_objs]
    hp_tris_1 = sum(count_tris(o) for o in hp_f)
    nm_tris_1 = sum(count_tris(o) for o in nm_f)

    ratio = fs / ORIGINAL_FBX_SIZE_MB * 100 if ORIGINAL_FBX_SIZE_MB > 0 and fs > 0 else 0

    if TARGET_SIZE_MB is not None:
        target_min_mb = TARGET_SIZE_MB * 0.9
        target_max_mb = TARGET_SIZE_MB * 1.1
        in_target = target_min_mb <= fs <= target_max_mb
    elif TARGET_PCT is not None:
        target_min_mb = ORIGINAL_FBX_SIZE_MB * TARGET_PCT / 100 * 0.9
        target_max_mb = ORIGINAL_FBX_SIZE_MB * TARGET_PCT / 100 * 1.1
        in_target = target_min_mb <= fs <= target_max_mb
    else:
        target_min_mb = None
        target_max_mb = None
        in_target = None  # No limit set

    result = {
        "status": "SUCCESS" if export_ok else "EXPORT_FAILED",
        "original_tris": ORIGINAL_TRIS,
        "tris_before_run": T0,
        "final_tris": T1,
        "tris_retention_pct": round(T1 / ORIGINAL_TRIS * 100, 1) if ORIGINAL_TRIS > 0 else 0,
        "original_verts": V0,
        "final_verts": V1,
        "hp_tris_before": hp_tris_0,
        "hp_tris_after": hp_tris_1,
        "hp_unchanged": hp_tris_0 == hp_tris_1,
        "hp_object_count": len(hp_f),
        "normal_tris_before": T0 - hp_tris_0,
        "normal_tris_after": nm_tris_1,
        "normal_retention_pct": round(nm_tris_1 / (T0 - hp_tris_0) * 100, 1) if (T0 - hp_tris_0) > 0 else 0,
        "decimated_count": dc,
        "skipped_count": sc,
        "already_decimated": already_decimated,
        "output_path": OUTPUT_PATH,
        "output_size_mb": round(fs, 2),
        "original_size_mb": ORIGINAL_FBX_SIZE_MB,
        "compression_ratio_pct": round(ratio, 1),
        "target_range_mb": f"{target_min_mb:.1f} ~ {target_max_mb:.1f}" if target_min_mb is not None else "no limit",
        "in_target_range": in_target if in_target is not None else "N/A (no limit set)",
        "warnings": warns[:50],
        "warning_count": len(warns),
        "object_count": len(meshes_f),
        "normal_object_count": len(nm_f),
        "materials_count": len(bpy.data.materials),
        "cleaning": cleaning_stats,
        "timing_sec": round(time.time() - t0, 1),
    }

    with open(LOG_FILE, 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    with open(DONE_FLAG, 'w') as f:
        f.write("DONE")

    log(f"===== COMPLETE =====")
    log(f"Output: {fs:.2f} MB ({ratio:.1f}%)")
    log(f"Tris: {T0} -> {T1} (retention: {T1/ORIGINAL_TRIS*100:.1f}%)" if ORIGINAL_TRIS > 0 else f"Tris: {T0} -> {T1}")
    log(f"HP: {hp_tris_0} -> {hp_tris_1} ({'UNCHANGED' if hp_tris_0 == hp_tris_1 else 'CHANGED!'})")
    log(f"Warnings: {len(warns)}")
    log(f"In target: {in_target if in_target is not None else 'N/A (no limit)'}")
    log(f"Time: {time.time()-t0:.0f}s")
    return result


def run():
    """Main pipeline entry point. Runs once via timer."""
    t0 = time.time()
    log("===== PIPELINE START =====")

    try:
        # Stage 1: Memory safety
        log("Stage 1: Memory safety...")
        stage_memory_safety()

        # Build HP set
        hp_objs = build_hp_set(HP_NAMES)
        log(f"HP objects found: {len(hp_objs)}")

        # Baseline
        meshes = [o for o in bpy.data.objects if o.type == 'MESH' and o.data and len(o.data.vertices) > 0]
        T0 = sum(count_tris(o) for o in meshes)
        V0 = sum(len(o.data.vertices) for o in meshes)
        hp_m = [o for o in meshes if o.name in hp_objs]
        hp_tris_0 = sum(count_tris(o) for o in hp_m)
        log(f"Baseline: {len(meshes)} meshes, {V0} verts, {T0} tris")
        log(f"  HP: {len(hp_m)} objs, {hp_tris_0} tris")
        log(f"  Normal: {len(meshes)-len(hp_m)} objs, {T0-hp_tris_0} tris")

        # Stage 2: Data cleaning
        log("Stage 2: Data cleaning...")
        cleaning_stats = stage_data_cleaning(meshes, hp_objs)

        # Stage 3: Decimation
        log("Stage 3: Decimation...")
        dc, sc, warns, already_decimated = stage_decimation(meshes, hp_objs)

        # Stage 4: Export
        log("Stage 4: Export...")
        fs, export_ok = stage_export()

        # Stage 5: Report
        log("Stage 5: Report...")
        stage_report(hp_objs, hp_tris_0, T0, V0, cleaning_stats, dc, sc, warns,
                     already_decimated, fs, export_ok, t0)

    except Exception as e:
        import traceback
        err_msg = traceback.format_exc()
        log(f"PIPELINE ERROR: {e}")
        log(err_msg)
        try:
            with open(LOG_FILE, 'w', encoding='utf-8') as f:
                json.dump({"status": "ERROR", "error": str(e), "traceback": err_msg,
                           "output_path": OUTPUT_PATH}, f, ensure_ascii=False, indent=2)
            with open(DONE_FLAG, 'w') as f:
                f.write("ERROR")
        except Exception:
            pass

    return None  # Stop timer (run once)


# Register as timer - runs once after 0.5s delay
# This is critical for MCP compatibility: the exec() call returns immediately,
# and the pipeline runs autonomously in Blender's background.
# Timer deduplication: unregister any previous pipeline timer to prevent stacking
_prev_run = bpy.app.driver_namespace.get('_optimize_run', None)
if _prev_run and bpy.app.timers.is_registered(_prev_run):
    bpy.app.timers.unregister(_prev_run)
bpy.app.driver_namespace['_optimize_run'] = run
bpy.app.timers.register(run, first_interval=0.5)
print(f"[OPTIMIZE] Timer registered. Pipeline running in background...")
print(f"[OPTIMIZE] Output: {OUTPUT_PATH}")
print(f"[OPTIMIZE] Done flag: {DONE_FLAG}")
