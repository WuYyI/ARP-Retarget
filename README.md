# Blender Batch Retargeting Tool v2.0

A robust, modular, and process-safe tool for batch retargeting animations from FBX files to Blender characters using Auto-Rig Pro.

## ✨ Features

- **Robust Process Isolation**: Uses `os.execv` to spawn fresh Blender processes for each unique character file. This completely eliminates memory leaks, UI version conflicts, and scene contamination that typically occur when switching `.blend` files in a single session.
- **Smart Resume (Fingerprinting)**: Generates a unique Job ID based on input paths and parameters. Different tasks running in parallel won't conflict, and interrupted tasks can automatically resume from where they left off.
- **Modular Architecture**: Clean separation of concerns (Config, Scheduler, Queue Manager, Engine).
- **Flexible Configuration**: Supports command-line arguments, JSON configuration, or a mix of both.

## 🚀 Usage

### Prerequisites
- Blender 3.0+ (Tested on 4.x)
- **Auto-Rig Pro** addon installed and enabled in Blender.

### Command Line Interface

The script is executed via Blender's python interface.

**Standard Syntax:**

```bash
blender -b -P /path/to/retarget/run.py -- [OPTIONS]
```

**Options:**

- `-i`, `--input_blend`: Path to a single `.blend` file or a directory containing them.
- `-f`, `--input_fbx`: Path to a single `.fbx` file or a directory structure containing them.
- `-o`, `--output_dir`: Directory where the retargeted blend files will be saved.
- `--preset`: Name of the ARP retargeting preset (must be located in Blender's preset path). Default: `remap_preset_to_smal`.
- `--rotation`: Source armature rotation offset (X Y Z) in degrees. Default: `0 0 0`.

### Examples

**1. Explicit Arguments (Recommended):**

```bash
blender -b -P run.py -- \
  -i "/home/user/Characters" \
  -f "/home/user/Animations" \
  -o "/home/user/Output" \
  --rotation 90 0 0
```

**2. Positional Arguments (Quick):**

Order: `Input Blend` -> `Input FBX` -> `Output Dir`

```bash
blender -b -P run.py -- "/home/user/Char.blend" "/home/user/Anim.fbx" "./out"
```

## ⚙️ Configuration (config.json)

You can define defaults in `config.json` inside the script directory to avoid typing long paths.

```json
{
    "preset_name": "remap_preset_to_smal",
    "source_rotation": [0, 0, 0],
    "input_blend_default": "/path/to/default/blend",
    "input_fbx_default": "/path/to/default/fbx",
    "output_dir_default": "/path/to/default/output"
}
```

If defaults are set, you can simply run:
```bash
blender -b -P run.py
```

## 🛠 Project Structure

- `run.py`: Entry point. Parses args and bootstraps the scheduler.
- `config.py`: Configuration handling and Job ID generation.
- `scheduler.py`: Manages the process lifecycle (forking/execv) and job execution loop.
- `queue_manager.py`: Handles file scanning, queue generation, and disk persistence.
- `engine.py`: Contains the core Blender API and Auto-Rig Pro retargeting logic.

## 📝 Notes

- **Parallel Execution**: Because each task generates a unique Hash ID for its queue file (`batch_queue_<id>.json`), you can safe run multiple instances of this script in different terminals targeting the same output folder (provided they are working on different input sets).
- **Interruption**: You can stop the process with `Ctrl+C` at any time. Re-running the exact same command will resume progress.
