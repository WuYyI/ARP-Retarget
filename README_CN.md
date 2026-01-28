# Blender 批量重定向工具 (Blender Batch Retargeting Tool v2.0)

这是一个健壮、模块化且进程安全的工具，用于基于 Auto-Rig Pro 插件将 FBX 动画文件批量重定向到 Blender 角色文件中。

## ✨ 核心特性

- **健壮的进程隔离 (Robust Process Isolation)**: 使用 `os.execv` 为每个独特的角色文件启动全新的 Blender 进程。这彻底消除了在单次会话中切换 `.blend` 文件时常见的内存泄漏、UI 版本冲突和场景污染问题。
- **智能断点续传 (Smart Resume)**: 根据输入路径和参数生成唯一的任务指纹 ID (Hash)。即使多个任务并行运行也不会冲突，且中断的任务可以自动从上次停止的地方继续执行。
- **模块化架构**: 清晰的功能分离（配置、调度、队列管理、引擎核心）。
- **灵活配置**: 支持命令行参数、JSON 配置文件，或两者混合使用。

## 🚀 使用指南

### 前置要求
- Blender 3.0+ (已在 4.x 版本测试通过)
- **Auto-Rig Pro** 插件已安装并启用。

### 命令行接口 (CLI)

该脚本通过 Blender 的 Python 接口运行。

**标准语法:**

```bash
blender -b -P /path/to/retarget/run.py -- [选项]
```

**选项参数:**

- `-i`, `--input_blend`: 单个 `.blend` 文件路径或包含它们的文件夹路径。
- `-f`, `--input_fbx`: 单个 `.fbx` 文件路径或包含它们的文件夹结构。
- `-o`, `--output_dir`: 重定向结果的保存目录。
- `--preset`: ARP 重定向预设名称（必须位于 Blender 的预设路径下）。默认值: `remap_preset_to_smal`。
- `--rotation`: 源骨架的旋转修正偏移量 (X Y Z)，单位为度。默认值: `0 0 0`。

### 运行示例

**1. 显式参数模式（推荐，清晰明确）：**

```bash
blender -b -P run.py -- \
  -i "/home/user/Characters" \
  -f "/home/user/Animations" \
  -o "/home/user/Output" \
  --rotation 90 0 0
```

**2. 位置参数模式（快捷方式）：**

顺序必须为: `输入 Blend` -> `输入 FBX` -> `输出目录`

```bash
blender -b -P run.py -- "/home/user/Char.blend" "/home/user/Anim.fbx" "./out"
```

## ⚙️ 配置文件 (config.json)

您可以在脚本目录下的 `config.json` 中定义默认值，以避免重复输入长路径。

```json
{
    "preset_name": "remap_preset_to_smal",
    "source_rotation": [0, 0, 0],
    "input_blend_default": "/path/to/default/blend",
    "input_fbx_default": "/path/to/default/fbx",
    "output_dir_default": "/path/to/default/output"
}
```

如果设置了默认值，您可以直接以最简方式运行：
```bash
blender -b -P run.py
```

## 🛠 项目结构

- `run.py`: 程序入口。负责解析参数和引导调度器启动。
- `config.py`: 处理配置加载和任务 ID (Hash) 生成。
- `scheduler.py`: 管理进程生命周期（Forking/execv）和任务执行循环。
- `queue_manager.py`: 负责文件扫描、任务队列生成和磁盘持久化。
- `engine.py`: 包含核心的 Blender API 操作和 Auto-Rig Pro 重定向逻辑。

## 📝 注意事项

- **并行执行**: 由于每个任务都会根据其配置哈希值生成独立的队列文件（如 `batch_queue_<id>.json`），您可以安全地在不同的终端中运行多个实例来处理不同的输入集，即使它们输出到同一个文件夹也不会相互干扰。
- **中断与恢复**: 您可以随时使用 `Ctrl+C` 停止当前进程。重新运行完全相同的命令将自动识别旧队列并从断点出继续执行。
