"""
Blender BIM FBX Optimizer - Addon Package
Package for installation as a Blender addon (Edit > Preferences > Add-ons > Install)
"""

bl_info = {
    "name": "BIM FBX Optimizer",
    "author": "blender-bim-fbx-optimize contributors",
    "version": (1, 3, 1),
    "blender": (4, 0, 0),
    "location": "View3D > Sidebar > Optimize",
    "description": "FBX model lightweight pipeline with timer-based execution, HP protection, and contour-preserving decimation",
    "warning": "",
    "doc_url": "https://github.com/DaiXiaoDong-bless/blender-bim-fbx-optimize",
    "category": "Mesh",
}

import bpy
import os
import re
from bpy.props import (
    StringProperty, FloatProperty, EnumProperty,
    BoolProperty, IntProperty, PointerProperty
)
from bpy.types import Panel, Operator, PropertyGroup


class OptimizerSettings(PropertyGroup):
    output_path: StringProperty(
        name="Output Path",
        description="Output FBX file path",
        default="//optimized.fbx",
        subtype='FILE_PATH'
    )
    optimization_level: EnumProperty(
        name="Optimization Level",
        description="Choose reduction vs. fidelity balance",
        items=[
            ('light', "Light (15%)", "Conservative, max fidelity"),
            ('balanced', "Balanced (40%)", "Recommended for general use"),
            ('aggressive', "Aggressive (60%)", "Maximum compression"),
        ],
        default='balanced'
    )
    decimate_ratio: FloatProperty(
        name="Decimate Ratio",
        description="Manual ratio override (0 = use level preset)",
        default=0.0,
        min=0.0,
        max=0.95
    )
    planar_angle: FloatProperty(
        name="Planar Angle",
        description="Planar mode angle threshold (35-45 degrees)",
        default=40.0,
        min=25.0,
        max=60.0
    )
    weld_threshold: FloatProperty(
        name="Weld Threshold",
        description="Vertex merge distance (meters)",
        default=0.001,
        min=0.0001,
        max=0.01
    )
    fragment_size: FloatProperty(
        name="Fragment Size",
        description="Remove objects smaller than this (meters)",
        default=0.05,
        min=0.01,
        max=1.0
    )
    batch_objects: IntProperty(
        name="Batch Objects",
        description="Max objects per batch",
        default=25,
        min=5,
        max=100
    )
    batch_triangles: IntProperty(
        name="Batch Triangles",
        description="Max triangles per batch",
        default=1200000,
        min=100000,
        max=5000000
    )
    export_format: EnumProperty(
        name="Format",
        description="Output format",
        items=[
            ('FBX', "Binary FBX", "Export as binary FBX"),
            ('GLB', "GLB/glTF", "Export as GLB binary glTF"),
        ],
        default='FBX'
    )
    target_size_mb: FloatProperty(
        name="Target Size (MB)",
        description="Target file size in MB (0 = no limit)",
        default=0.0,
        min=0.0
    )
    hp_names: StringProperty(
        name="HP Objects",
        description="High-precision object names (comma-separated)",
        default="",
        subtype='NONE'
    )
    run_timer: BoolProperty(
        name="Background Timer",
        description="Run via bpy.app.timers (recommended for large models)",
        default=True
    )


class OPTIMIZER_OT_run(Operator):
    bl_idname = "optimizer.run"
    bl_label = "Run Optimizer"
    bl_description = "Run the FBX lightweight pipeline"
    bl_options = {'REGISTER'}

    def execute(self, context):
        settings = context.scene.optimizer_settings

        hp_list = [n.strip() for n in settings.hp_names.split(',') if n.strip()]
        output_path = bpy.path.abspath(settings.output_path)

        # Fix output extension to match format
        fmt = settings.export_format.lower()
        if fmt == "glb" and output_path.lower().endswith('.fbx'):
            output_path = output_path.rsplit('.', 1)[0] + '.glb'
        elif fmt == "fbx" and output_path.lower().endswith('.glb'):
            output_path = output_path.rsplit('.', 1)[0] + '.fbx'

        level_ratios = {'light': 0.85, 'balanced': 0.6, 'aggressive': 0.4}
        if settings.decimate_ratio > 0:
            ratio = settings.decimate_ratio
        else:
            ratio = level_ratios.get(settings.optimization_level, 0.6)

        addon_dir = os.path.dirname(__file__)
        template_path = os.path.join(addon_dir, "..", "blender_optimize_template.py")
        template_path = os.path.abspath(template_path)

        if not os.path.exists(template_path):
            self.report({'ERROR'}, f"Template not found: {template_path}")
            return {'CANCELLED'}

        with open(template_path, 'r', encoding='utf-8') as f:
            template_code = f.read()

        # Single-line overrides (safe for simple values)
        single_line_overrides = {
            "OUTPUT_PATH": repr(output_path),
            "EXPORT_FORMAT": repr(fmt),
            "WELD_THRESHOLD": str(settings.weld_threshold),
            "TINY_FRAGMENT_SIZE": str(settings.fragment_size),
            "PLANAR_ANGLE": str(settings.planar_angle),
            "TARGET_SIZE_MB": repr(settings.target_size_mb if settings.target_size_mb > 0 else None),
            "TARGET_PCT": repr(None),
        }

        # Calculate original stats from current scene if not set by user
        mesh_objs = [o for o in bpy.data.objects if o.type == 'MESH' and o.data]
        scene_tris = sum(
            len(o.data.polygons) if all(len(p.vertices) == 3 for p in o.data.polygons)
            else sum(1 if len(p.vertices) == 3 else len(p.vertices) - 2 for p in o.data.polygons)
            for o in mesh_objs
        ) if mesh_objs else 0
        single_line_overrides["ORIGINAL_TRIS"] = str(scene_tris)
        # Estimate file size from triangle count (rough: ~0.025 MB per 1000 tris)
        if scene_tris > 0:
            single_line_overrides["ORIGINAL_FBX_SIZE_MB"] = str(round(scene_tris * 0.0000255, 2))

        for key, value in single_line_overrides.items():
            pattern = rf'^({key}\s*=\s*).*$'
            template_code = re.sub(pattern, rf'\g<1>{value}', template_code, count=1, flags=re.MULTILINE)

        # Multi-line override: HP_NAMES (list)
        template_code = re.sub(
            r'HP_NAMES\s*=\s*\[[^\]]*\]',
            f'HP_NAMES = {repr(hp_list)}',
            template_code,
            count=1,
            flags=re.DOTALL
        )

        # Multi-line override: DECIMATE_RATIO (dict)
        template_code = re.sub(
            r'OPTIMIZATION_LEVEL\s*=\s*.*\nDECIMATE_RATIO\s*=\s*\{[^}]*\}\[OPTIMIZATION_LEVEL\]',
            f'OPTIMIZATION_LEVEL = "custom"\nDECIMATE_RATIO = {ratio}',
            template_code,
            count=1,
            flags=re.DOTALL
        )

        try:
            exec_globals = {'__name__': '__main__', '__file__': template_path}
            exec(compile(template_code, template_path, 'exec'), exec_globals)
            if settings.run_timer:
                self.report({'INFO'}, f"Pipeline started. Check: {output_path}_done.txt")
            else:
                self.report({'INFO'}, "Pipeline completed.")
        except Exception as e:
            self.report({'ERROR'}, f"Pipeline error: {e}")
            return {'CANCELLED'}

        return {'FINISHED'}


class OPTIMIZER_OT_import(Operator):
    bl_idname = "optimizer.import_fbx"
    bl_label = "Import FBX"
    bl_description = "Import an FBX file for optimization"
    bl_options = {'REGISTER'}

    filepath: StringProperty(subtype='FILE_PATH')

    def execute(self, context):
        bpy.ops.import_scene.fbx(filepath=self.filepath)
        obj_count = len([o for o in bpy.data.objects if o.type == 'MESH'])
        self.report({'INFO'}, f"Imported: {obj_count} mesh objects")
        return {'FINISHED'}

    def invoke(self, context, event):
        context.window_manager.fileselect_add(self)
        return {'RUNNING_MODAL'}


class OPTIMIZER_PT_panel(Panel):
    bl_label = "BIM FBX Optimizer"
    bl_idname = "OPTIMIZER_PT_panel"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'Optimize'

    def draw(self, context):
        layout = self.layout
        settings = context.scene.optimizer_settings

        # Import section
        box = layout.box()
        box.label(text="Import", icon='IMPORT')
        box.operator("optimizer.import_fbx", text="Import FBX", icon='FILEBROWSER')

        # Config section
        box = layout.box()
        box.label(text="Settings", icon='MODIFIER')
        box.prop(settings, "output_path")
        box.prop(settings, "export_format")
        box.prop(settings, "optimization_level")

        # Manual ratio override
        row = box.row()
        row.prop(settings, "decimate_ratio")
        if settings.decimate_ratio == 0:
            row.label(text="(using preset)", icon='INFO')

        box.prop(settings, "planar_angle")
        box.prop(settings, "weld_threshold")
        box.prop(settings, "fragment_size")

        # Advanced
        row = box.row()
        row.prop(settings, "batch_objects")
        row.prop(settings, "batch_triangles")

        # HP
        box.prop(settings, "hp_names", text="HP Objects")

        # Target
        box.prop(settings, "target_size_mb")

        # Run
        box = layout.box()
        box.prop(settings, "run_timer")
        box.operator("optimizer.run", text="Run Pipeline", icon='PLAY')


classes = (
    OptimizerSettings,
    OPTIMIZER_OT_run,
    OPTIMIZER_OT_import,
    OPTIMIZER_PT_panel,
)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)
    bpy.types.Scene.optimizer_settings = PointerProperty(type=OptimizerSettings)


def unregister():
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
    del bpy.types.Scene.optimizer_settings


if __name__ == "__main__":
    register()
