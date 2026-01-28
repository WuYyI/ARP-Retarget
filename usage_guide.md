# Blender ARP 批量动作迁移工具使用指南

## 1. 工具简介 (Introduction)

本工具旨在自动化处理从 `.fbx` 动作文件到 Blender 角色文件的批量重定向（Retargeting）流程。它核心依赖于 **Auto-Rig Pro (ARP)** 插件的重定向引擎，通过 Python 脚本实现无人值守的批量处理。

**核心解决的问题：**
*   **批量化**：自动遍历文件夹中的所有 FBX 动作，依次应用到多个 Blender 角色上。
*   **进程隔离**：为每个角色文件启动独立的 Blender 进程，彻底杜绝内存泄漏和场景污染。
*   **断点续传**：任务中断后，再次运行可自动跳过已完成的文件。

## 2. 环境前置要求 (Prerequisites)

在运行脚本之前，请确保运行环境满足以下条件：

*   **软件版本**：
    *   Blender 3.0 或更高版本 (建议 3.6 LTS 或 4.x)。
*   **插件要求**：
    *   **Auto-Rig Pro (ARP)**：必须已安装并启用。
    *   (可选) 确保 ARP 的 Remap 功能在手动模式下可以使用。
*   **文件准备**：
    *   **角色文件 (.blend)**：包含目标骨架（Target Armature）的 Blender 文件。
    *   **动作文件 (.fbx)**：包含源骨架和动作数据的 FBX 文件（如 Mixamo 导出的动作）。
    *   **重定向预设 (.bmap)**：这是关键，必须预先在 Blender 中配置好并保存。

## 3. 准备重定向预设 (Crucial Step: Setup ARP Preset)

脚本运行依赖于预先配置好的 ARP 映射预设。这意味着脚本**不会**自动猜测骨骼映射关系，而是加载你保存好的配置。

**制作预设步骤：**
1. 打开 Blender，加载你的目标角色 (Target)。
2. 导入一个典型的源 FBX 动作文件 (Source)。
3. 打开 Auto-Rig Pro 的 **Remap** 面板。
4. 设置 Source Armature 和 Target Armature。
5. 点击 **Build Bones List**。
6. 手动检查并修正骨骼映射关系（Hips 对 Hips, Spine 对 Spine 等）。
7. 点击 **Export Config** (导出配置) 或 **Save Preset**。
    *   **注意**：脚本默认调用的预设名称参数需要与你保存的文件名一致。
    *   建议将预设保存在 ARP 默认的预设路径下，名称建议为简单英文，例如 `mixamo_to_mychar`。

## 4. 脚本参数详解 (Arguments)

脚本通过 Blender 的命令行模式运行。

**基础语法：**
```bash
blender -b -P run.py -- [参数选项]
```

**参数列表：**

| 参数标志 (Flag) | 全称 (Long Flag) | 必填 | 说明 | 示例 |
| :--- | :--- | :--- | :--- | :--- |
| `-i` | `--input_blend` | ✅ | **输入角色**：单个 `.blend` 文件路径，或包含多个角色文件的**文件夹路径**。 | `/assets/chars/` |
| `-f` | `--input_fbx` | ✅ | **输入动作**：单个 `.fbx` 文件路径，或包含动作文件的**文件夹路径**。 | `/assets/anims/` |
| `-o` | `--output_dir` | ✅ | **输出目录**：结果保存路径。脚本会自动创建此目录。 | `/output/result/` |
| (无) | `--preset` | ❌ | **ARP 预设名**：第3步中保存的预设名称。默认为 `remap_preset_to_smal`。 | `mixamo_to_ue4` |
| (无) | `--rotation` | ❌ | **源旋转修正**：修正导入 FBX 的朝向 (X Y Z 度数)。默认为 `0 0 0`。通常 Mixamo 动作需要 `0 0 0` 或 `90 0 0`。 | `90 0 0` |

## 5. 使用场景与示例 (Examples)

假设你的目录结构如下：
*   脚本位置：`/Code/retarget/run.py`
*   角色文件夹：`/Project/Chars` (里面有 `Hero.blend`, `Enemy.blend`)
*   动作文件夹：`/Project/Motions` (里面有 `Run.fbx`, `Jump.fbx`)
*   输出位置：`/Project/Output`

### 场景 A：批量处理所有角色和动作
这是最常用的模式。脚本会将 `/Motions` 下的**每一个**动作，迁移到 `/Chars` 下的**每一个**角色上。

```bash
blender -b -P /Code/retarget/run.py -- \
  -i "/Project/Chars" \
  -f "/Project/Motions" \
  -o "/Project/Output" \
  --preset "mixamo_standard"
```

### 场景 B：针对单个角色测试单个动作
适用于调试特定文件是否出错。

```bash
blender -b -P /Code/retarget/run.py -- \
  -i "/Project/Chars/Hero.blend" \
  -f "/Project/Motions/Run.fbx" \
  -o "/Project/Output/Debug" \
  --preset "mixamo_standard"
```

### 场景 C：修正倒下的骨骼 (旋转修正)
如果导入的动作在 Blender 中是躺在地上的，添加 `--rotation` 参数修正 X 轴。

```bash
blender -b -P /Code/retarget/run.py -- \
  -i "/Project/Chars" \
  -f "/Project/Motions" \
  -o "/Project/Output" \
  --rotation 90 0 0
```

## 6. 输出结果说明 (Output)

脚本运行完成后，在输出目录中会生成新的 `.blend` 文件。

*   **命名规则**：通常保持原角色文件名，或根据逻辑生成 `[角色名]_[动作名].blend` (具体视内部逻辑而定，当前版本如果是全量处理，通常会保存包含了新动作的角色文件)。
*   **内容**：打开输出的 `.blend` 文件，选择骨架，进入 **Pose Mode**，在该骨架的 **Action Editor** 下拉菜单中，你将看到新增加的动作片段（Action）。

## 7. 常见问题 (FAQ)

**Q1: 报错 `ModuleNotFoundError: No module named 'engine'`**
*   **原因**：Blender 的 Python 环境没有正确找到脚本所在的目录。
*   **解决**：确保你在脚本根目录下运行命令，或者脚本内部正确处理了 `sys.path`。目前的 `run.py` 应该已经包含了当前路径的引用。

**Q2: 动作迁移后扭曲严重**
*   **原因**：ARP 预设 (`.bmap`) 不匹配，或者源骨架与预设中的骨骼命名不一致（例如带有 `Namespace:` 前缀）。
*   **解决**：脚本内置了去除 `Namespace:` 的功能。请检查你的预设文件是否是在标准骨骼名称下制作的（例如 `Hips` 而不是 `Mixamo:Hips`）。建议重新制作一个通用的预设。

**Q3: 运行速度慢**
*   **原因**：每处理一个角色文件，脚本都会重启一次 Blender 进程以确保安全。
*   **优化**：这是设计特性。如果不仅要安全还要速度，可以考虑手动开启多终端并发运行（将 Input 分成多份），因为脚本支持多个实例同时运行（依赖操作系统的文件锁机制）。

---

### 附录：技术细节 (Dev Notes)
*   **引擎入口**: `engine.py` -> `RetargetEngine.process_job`
*   **ARP 调用**: `bpy.ops.arp.retarget`
*   **日志**: 运行过程中的详细信息会输出在终端 stdout 中，建议重定向到文件以供排查： `... > retarget.log 2>&1`
