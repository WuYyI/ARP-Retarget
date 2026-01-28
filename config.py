import sys
import os
import argparse
import hashlib
import json
from dataclasses import dataclass, field

@dataclass
class RetargetConfig:
    input_blend_path: str
    input_fbx_path: str
    output_dir: str
    preset_name: str
    source_rotation: tuple
    # 不再使用固定的默认值，而是由 __post_init__ 计算
    queue_filename: str = field(init=False)
    job_id: str = field(init=False)

    def __post_init__(self):
        # 1. 生成任务指纹 (Job ID)
        # 即使路径写法的斜杠不同，通过 normpath 和 abspath 保证一致性
        # 只有当 输入Input 或 预设Preset 改变时，才视为不同的任务
        raw_id = (
            f"{os.path.abspath(self.input_blend_path)}|"
            f"{os.path.abspath(self.input_fbx_path)}|"
            f"{self.preset_name}"
        )
        # 生成 MD5 hash 并取前 8 位作为 ID
        self.job_id = hashlib.md5(raw_id.encode('utf-8')).hexdigest()[:8]
        
        # 2. 设置独立的队列文件名
        self.queue_filename = f"batch_queue_{self.job_id}.json"

    @property
    def queue_file_path(self):
        return os.path.join(self.output_dir, self.queue_filename)

def load_json_config():
    """
    Search for config.json in current directory or script directory.
    Returns a dict with config values.
    """
    candidates = [
        os.path.join(os.getcwd(), 'config.json'),
        os.path.join(os.path.dirname(__file__), 'config.json')
    ]
    
    config = {
        "preset_name": "remap_preset_to_smal",
        "source_rotation": [0, 0, 0],
        "input_blend": None,
        "input_fbx": None,
        "output_dir": None
    }
    
    for path in candidates:
        if os.path.exists(path):
            try:
                with open(path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    # Update config with valid keys
                    if "preset_name" in data: config["preset_name"] = data["preset_name"]
                    if "source_rotation" in data: config["source_rotation"] = data["source_rotation"]
                    if "input_blend_default" in data: config["input_blend"] = data["input_blend_default"]
                    if "input_fbx_default" in data: config["input_fbx"] = data["input_fbx_default"]
                    if "output_dir_default" in data: config["output_dir"] = data["output_dir_default"]
                print(f">>> Loaded config from: {path}")
                break
            except Exception as e:
                print(f"!!! Failed to load config file {path}: {e}")
                
    return config

def parse_args() -> RetargetConfig:
    """
    Parse arguments from sys.argv.
    Blender arguments are before '--', script arguments are after.
    """
    # Load defaults from JSON
    json_defaults = load_json_config()

    argv = sys.argv
    
    if "--" in argv:
        # Slice the list to get arguments after '--'
        script_args = argv[argv.index("--") + 1:]
    else:
        # No arguments provided for the script
        script_args = []

    parser = argparse.ArgumentParser(description="Blender Batch Retargeting Tool")
    
    # Make positional args optional if we have defaults
    parser.add_argument("--input_blend", "-i", default=json_defaults["input_blend"], help="Path to .blend file(s)")
    parser.add_argument("--input_fbx", "-f", default=json_defaults["input_fbx"], help="Path to .fbx file(s)")
    parser.add_argument("--output_dir", "-o", default=json_defaults["output_dir"], help="Output directory")
    
    parser.add_argument("--preset", default=json_defaults["preset_name"], help="Auto-Rig Pro preset name")
    parser.add_argument("--rotation", nargs=3, type=float, default=json_defaults["source_rotation"], help="Source rotation offset (X Y Z)")
    
    # Allow legacy positional arguments handling if flags aren't used, but it's tricky with argparse.
    # To keep compatibility with: command <blend> <fbx> <out>
    # We will use parse_known_args or add positional args as optional logic?
    # Simplest way: Add them as positional but with nargs='?'
    parser.add_argument("pos_input_blend", nargs='?', help="Positional Input Blend")
    parser.add_argument("pos_input_fbx", nargs='?', help="Positional Input FBX")
    parser.add_argument("pos_output_dir", nargs='?', help="Positional Output Dir")

    try:
        args = parser.parse_args(script_args)
    except SystemExit:
        print("!!! Script Argument Check Failed.")
        print("Usage: blender -b -P run.py -- [options] <input_blend> <input_fbx> <output_dir>")
        sys.exit(1)

    # Resolve arguments (Positional > Flag > JSON Default)
    # If positional is present, it overrides everything.
    final_blend = args.pos_input_blend if args.pos_input_blend else args.input_blend
    final_fbx = args.pos_input_fbx if args.pos_input_fbx else args.input_fbx
    final_output = args.pos_output_dir if args.pos_output_dir else args.output_dir
    
    if not all([final_blend, final_fbx, final_output]):
        print("Error: Missing required paths. Please provide via CLI arguments or config.json")
        parser.print_help()
        sys.exit(1)

    return RetargetConfig(
        input_blend_path=final_blend,
        input_fbx_path=final_fbx,
        output_dir=final_output,
        preset_name=args.preset,
        source_rotation=tuple(args.rotation)
    )
