#!/usr/bin/env python3
"""
Blender BIM FBX Optimizer - Command Line Interface

Usage:
    blender --background --python cli/optimize_cli.py -- --input model.fbx --output optimized.fbx
    blender --background --python cli/optimize_cli.py -- --input model.fbx --output optimized.fbx --ratio 0.6 --format fbx
    blender --background --python cli/optimize_cli.py -- --input model.fbx --output optimized.glb --format glb
    blender --background --python cli/optimize_cli.py -- --config config_demo.json --profile general_building

Options:
    --input PATH         Input FBX file path
    --output PATH        Output file path (.fbx or .glb)
    --ratio FLOAT        Decimate ratio (0.1-0.95, default: 0.6)
    --format FORMAT      Output format: fbx or glb (default: fbx)
    --hp NAMES...        High-precision object names (space-separated)
    --target-mb FLOAT    Target file size in MB (default: no limit)
    --target-pct FLOAT   Target percentage of original (default: no limit)
    --config PATH        Load config from JSON file
    --profile NAME       Config profile name (e.g., general_building)
    --weld FLOAT         Vertex weld threshold (default: 0.001)
    --no-weld            Skip vertex welding
    --batch-objects INT  Max objects per batch (default: 25)
    --batch-tris INT     Max triangles per batch (default: 1200000)
    --help               Show this help message

Examples:
    # Basic optimization
    blender --background --python cli/optimize_cli.py -- --input building.fbx --output optimized.fbx

    # With HP protection and target size
    blender --background --python cli/optimize_cli.py -- --input model.fbx --output out.fbx --hp Column_01 Column_02 --target-pct 60

    # Export as GLB instead of FBX
    blender --background --python cli/optimize_cli.py -- --input model.fbx --output model.glb --format glb

    # Using config file
    blender --background --python cli/optimize_cli.py -- --config config_demo.json --profile web_platform
"""

import sys
import os
import json
import argparse


def parse_args():
    # Blender passes args after -- as script args
    if "--" in sys.argv:
        args = sys.argv[sys.argv.index("--") + 1:]
    else:
        args = sys.argv[1:]

    parser = argparse.ArgumentParser(
        description="Blender BIM FBX Optimizer CLI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )
    parser.add_argument("--input", required=False, help="Input FBX file path")
    parser.add_argument("--output", required=False, help="Output file path")
    parser.add_argument("--ratio", type=float, default=0.6, help="Decimate ratio (default: 0.6)")
    parser.add_argument("--format", choices=["fbx", "glb"], default="fbx", help="Output format")
    parser.add_argument("--hp", nargs="*", default=[], help="HP object names")
    parser.add_argument("--target-mb", type=float, default=None, help="Target size in MB")
    parser.add_argument("--target-pct", type=float, default=None, help="Target percentage")
    parser.add_argument("--config", help="Config JSON file path")
    parser.add_argument("--profile", default="general_building", help="Config profile name")
    parser.add_argument("--weld", type=float, default=0.001, help="Weld threshold")
    parser.add_argument("--no-weld", action="store_true", help="Skip welding")
    parser.add_argument("--batch-objects", type=int, default=25, help="Max objects per batch")
    parser.add_argument("--batch-tris", type=int, default=1200000, help="Max triangles per batch")
    parser.add_argument("--import-only", action="store_true", help="Import FBX and exit (for inspection)")

    return parser.parse_args(args)


def load_config(config_path, profile_name):
    with open(config_path, 'r', encoding='utf-8') as f:
        config = json.load(f)
    if profile_name not in config:
        raise ValueError(f"Profile '{profile_name}' not found in {config_path}. Available: {list(config.keys())}")
    return config[profile_name]


def generate_pipeline_script(args, config=None):
    """Generate the pipeline script with config injected."""
    # Use config values if provided, otherwise use CLI args
    if config:
        output_path = args.output or config.get("output_path", "./optimized_output.fbx")
        original_size = config.get("original_fbx_size_mb", 0)
        original_tris = config.get("original_tris", 0)
        decimate_ratio = config.get("decimate_ratio", args.ratio)
        weld_threshold = config.get("weld_threshold", args.weld)
        hp_names = config.get("hp_names", [])
        target_mb = config.get("target_size_mb", args.target_mb)
        target_pct = config.get("target_pct", args.target_pct)
        batch_objects = config.get("batch_objects_max", args.batch_objects)
        batch_tris = config.get("batch_triangles_max", args.batch_tris)
    else:
        output_path = args.output or "./optimized_output.fbx"
        original_size = 0
        original_tris = 0
        decimate_ratio = args.ratio
        weld_threshold = args.weld
        hp_names = args.hp
        target_mb = args.target_mb
        target_pct = args.target_pct
        batch_objects = args.batch_objects
        batch_tris = args.batch_tris

    output_format = args.format

    # Fix output extension to match format
    if output_format == "glb" and output_path.lower().endswith('.fbx'):
        output_path = output_path.rsplit('.', 1)[0] + '.glb'
    elif output_format == "fbx" and output_path.lower().endswith('.glb'):
        output_path = output_path.rsplit('.', 1)[0] + '.fbx'

    # Import the original template and override config
    import bpy

    # Import FBX if input provided
    if args.input:
        input_path = os.path.abspath(args.input)
        if not os.path.exists(input_path):
            print(f"ERROR: Input file not found: {input_path}")
            sys.exit(1)

        print(f"[CLI] Importing FBX: {input_path}")
        bpy.ops.import_scene.fbx(filepath=input_path)
        file_size = os.path.getsize(input_path) / (1024 * 1024)
        print(f"[CLI] Original file size: {file_size:.2f} MB")
        if original_size == 0:
            original_size = file_size
        # Count triangles from scene if not set by config
        if original_tris == 0:
            mesh_objs = [o for o in bpy.data.objects if o.type == 'MESH' and o.data]
            original_tris = sum(
                len(o.data.polygons) if all(len(p.vertices) == 3 for p in o.data.polygons)
                else sum(1 if len(p.vertices) == 3 else len(p.vertices) - 2 for p in o.data.polygons)
                for o in mesh_objs
            )
            print(f"[CLI] Original triangles: {original_tris}")

    if args.import_only:
        print(f"[CLI] Import-only mode. {len(bpy.data.objects)} objects loaded.")
        for o in bpy.data.objects:
            if o.type == 'MESH':
                print(f"  {o.name}: {len(o.data.vertices)} verts, {len(o.data.polygons)} faces")
        return

    # Set config values on the template
    template_path = os.path.join(os.path.dirname(__file__), "..", "blender_optimize_template.py")
    template_path = os.path.abspath(template_path)

    # Read template and inject config
    with open(template_path, 'r', encoding='utf-8') as f:
        template_code = f.read()

    # Override config values using regex for robust multi-line replacement
    import re

    # Single-line overrides (safe for simple values)
    single_line_overrides = {
        "OUTPUT_PATH": repr(output_path),
        "EXPORT_FORMAT": repr(output_format),
        "ORIGINAL_FBX_SIZE_MB": str(original_size),
        "ORIGINAL_TRIS": str(original_tris),
        "WELD_THRESHOLD": str(weld_threshold),
        "TARGET_SIZE_MB": repr(target_mb),
        "TARGET_PCT": repr(target_pct),
    }

    # Optional config overrides
    if config and "planar_angle_limit" in config:
        single_line_overrides["PLANAR_ANGLE"] = str(config["planar_angle_limit"])

    for key, value in single_line_overrides.items():
        pattern = rf'^({key}\s*=\s*).*$'
        template_code = re.sub(pattern, rf'\g<1>{value}', template_code, count=1, flags=re.MULTILINE)

    # Multi-line overrides: HP_NAMES (list) and DECIMATE_RATIO (dict)
    # HP_NAMES: match from "HP_NAMES = [" to the closing "]"
    template_code = re.sub(
        r'HP_NAMES\s*=\s*\[[^\]]*\]',
        f'HP_NAMES = {repr(hp_names)}',
        template_code,
        count=1,
        flags=re.DOTALL
    )

    # DECIMATE_RATIO: match the entire OPTIMIZATION_LEVEL + DECIMATE_RATIO block
    template_code = re.sub(
        r'OPTIMIZATION_LEVEL\s*=\s*.*\nDECIMATE_RATIO\s*=\s*\{[^}]*\}\[OPTIMIZATION_LEVEL\]',
        f'OPTIMIZATION_LEVEL = "custom"\nDECIMATE_RATIO = {decimate_ratio}',
        template_code,
        count=1,
        flags=re.DOTALL
    )

    # Execute modified template with explicit globals so timer functions
    # can access template variables (OUTPUT_PATH, stage_export, etc.)
    exec_globals = {'__name__': '__main__', '__file__': template_path}
    exec(compile(template_code, template_path, 'exec'), exec_globals)


def main():
    args = parse_args()

    if args.config:
        config = load_config(args.config, args.profile)
        print(f"[CLI] Using profile: {args.profile}")
    else:
        config = None

    # If input provided, import and run pipeline
    if args.input:
        generate_pipeline_script(args, config)
    elif args.config:
        # Config-only mode: import nothing, use current scene
        generate_pipeline_script(args, config)
    else:
        print("ERROR: Either --input or --config must be provided")
        print("Run with --help for usage")
        sys.exit(1)

    print("[CLI] Done!")


if __name__ == "__main__":
    main()
