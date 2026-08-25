# Blender BIM FBX Optimizer

A Blender-based FBX model lightweight pipeline for 3D Tiles, web platforms, and real-time rendering. Reduces file size while preserving building outlines and structural integrity.

基于 Blender 的 FBX 模型轻量化流水线，适用于 3D Tiles、网页展示和实时渲染。在缩减文件体积的同时保持建筑轮廓和结构完整性。

[![CI](https://github.com/DaiXiaoDong-bless/blender-bim-fbx-optimize/actions/workflows/ci.yml/badge.svg)](https://github.com/DaiXiaoDong-bless/blender-bim-fbx-optimize/actions)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Blender](https://img.shields.io/badge/Blender-4.x%2B-green)](https://www.blender.org/)
[![Python](https://img.shields.io/badge/Python-3.11+-blue)](https://www.python.org/)
[![Stars](https://img.shields.io/github/stars/DaiXiaoDong-bless/blender-bim-fbx-optimize)](https://github.com/DaiXiaoDong-bless/blender-bim-fbx-optimize)

---

## Token Savings | Token 消耗对比

**The #1 reason to use this pipeline: reduces AI token consumption by 80%+ compared to traditional MCP round-trip approaches.**

**核心优势：相比传统 MCP 频繁调用方式，Token 消耗降低 80% 以上。**

| Approach | MCP Calls | Token Cost | 5-Round Optimization |
|----------|-----------|------------|----------------------|
| Traditional (AI↔Blender per batch) | 200+ | ~1000+ credits | 2 rounds only |
| **This pipeline (timer-based)** | **1** | **~100 credits** | **5 rounds, same cost** |

### How it works | 原理

Traditional MCP workflow: AI sends command → Blender executes → result returns → AI analyzes → AI sends next command → repeat 200+ times. Each round-trip consumes tokens for code generation, result parsing, and decision-making.

**This pipeline**: AI sends ONE `exec()` call → Blender runs the entire pipeline autonomously via `bpy.app.timers` → writes JSON result → AI reads result. **No round-trips, no per-batch token waste.**

传统 MCP 工作流：AI 发送指令 → Blender 执行 → 结果返回 → AI 分析 → AI 发送下一指令 → 重复 200+ 次。每次往返都消耗 token。

**本流水线**：AI 只需发送一次 `exec()` 调用 → Blender 通过定时器自主运行完整流水线 → 写入 JSON 结果 → AI 读取结果。**零往返，零分批 token 浪费。**

### Real-world test data | 实测数据

```
Traditional approach (frequent MCP calls):
  2 rounds of optimization = 200+ MCP calls = ~1000 credits

This pipeline (timer-based):
  5 rounds of optimization = 1 MCP call per round = ~100 credits total

Result: 5x more optimization rounds for 10x less token cost.
结果：10 倍更少的 Token 成本，完成 5 倍的优化轮次。
```

---

## Optimization Level | 优化幅度可选

**Default: no output size limit. The pipeline runs fidelity-first and reports actual results. User decides if further optimization is needed.**

**默认：不设置导出体积限制。流水线以保真优先模式运行，报告实际优化结果。用户决定是否需要进一步优化。**

Three optimization levels let users choose the balance between reduction and fidelity:

| Level | Decimate Ratio | Reduction/Pass | Deformation Risk | Use Case |
|-------|---------------|---------------|-----------------|----------|
| `light` | 0.85 | ~15% | Minimal | High-quality archviz, close-range inspection |
| `balanced` (default) | 0.6 | ~40% | Low | General BIM, 3D Tiles, web display |
| `aggressive` | 0.4 | ~60% | Medium | Mobile, low-end devices, maximum compression |

```python
# In blender_optimize_template.py CONFIG:
OPTIMIZATION_LEVEL = "balanced"  # light / balanced / aggressive
```

**No size limit by default** — unless the user explicitly sets one:
```python
TARGET_SIZE_MB = None    # None = no limit (default)
TARGET_PCT = None        # None = no limit (default)
# Or set a target:
TARGET_SIZE_MB = 200     # Target 200 MB output
TARGET_PCT = 50         # Target 50% of original size
```

---

## Results | 优化效果

| Model | Objects | Original | Optimized | Ratio | HP Protected | Token Cost |
|-------|---------|----------|-----------|-------|-------------|------------|
| Sample A | 3125 | 478.86 MB | 163.52 MB | 34.2% | 76 objects, 0 changes | ~20 credits |
| Sample B | 672 | 478.86 MB | 158.47 MB | 33.1% | N/A | ~15 credits |

**478 MB → 163 MB, zero deformation warnings, ~20 credits.**

---

## Features | 特性

- **80%+ token savings** — Timer-based execution eliminates MCP round-trips; 1 call replaces 200+
  节省 80%+ Token，定时器执行消除 MCP 往返，1 次调用替代 200+ 次
- **No size limit by default** — Fidelity-first; user decides target
  默认无体积限制，保真优先，用户决定目标
- **3 optimization levels** — light / balanced / aggressive, user chooses
  三档优化幅度可选：轻度 / 均衡 / 激进
- **Timer-based background execution** — Processes 3000+ objects autonomously
  基于定时器的后台执行，自主处理 3000+ 物体
- **Dual-threshold batch processing** — Auto-splits batches (≤25 objects / ≤1.2M triangles)
  双阈值分批处理，大网格自动隔离
- **High-precision (HP) protection** — Designated objects retain 100% geometry
  高精度构件保护，指定物体几何零改动
- **Contour-preserving decimation** — Planar mode priority (35-45°) with forced boundary preservation
  轮廓保真减面，Planar 模式优先，强制保留边界
- **3 ways to use** — Python script, CLI, or Blender addon panel
  三种使用方式：Python 脚本、命令行、Blender 插件面板
- **GLB/glTF export** — Export as GLB in addition to FBX
  支持 GLB/glTF 导出
- **Adaptive state detection** — Skips if scene already processed
  自适应状态检测，避免重复处理
- **Time prediction model** — Empirical formulas for estimating processing time
  时间预测模型，基于经验数据的幂律公式

---

## Quick Start | 快速开始

### Prerequisites | 前置要求

- **Blender 4.x or 5.x** (tested on 5.2.0 LTS) — [Download](https://www.blender.org/download/)
- **Blender MCP addon** (only for AI-driven mode) — [ahujasid/blender-mcp](https://github.com/ahujasid/blender-mcp) (MIT, NOT included here)
- **No MCP required for standalone mode**

### Option 1: Python Script (Easiest) | 方式一：Python 脚本

1. Import your FBX into Blender
2. Edit `blender_optimize_template.py` CONFIG section:
   ```python
   OUTPUT_PATH = r"/path/to/optimized.fbx"
   EXPORT_FORMAT = "fbx"  # "fbx" or "glb"
   HP_NAMES = ['Building_Main', 'Column_01']  # Objects to protect
   TARGET_SIZE_MB = None  # None = no limit (default)
   OPTIMIZATION_LEVEL = "balanced"  # light / balanced / aggressive
   ```
3. Run in Blender's Text Editor:
   ```python
   exec(open(r"/path/to/blender_optimize_template.py").read())
   ```

### Option 2: Command Line (CLI) | 方式二：命令行

```bash
# Basic optimization (balanced, no size limit)
blender --background --python cli/optimize_cli.py -- --input model.fbx --output optimized.fbx

# Aggressive optimization with target size
blender --background --python cli/optimize_cli.py -- --input model.fbx --output out.fbx --ratio 0.4 --target-pct 50

# Light optimization with HP protection
blender --background --python cli/optimize_cli.py -- --input model.fbx --output out.fbx --ratio 0.85 --hp Column_01

# Export as GLB
blender --background --python cli/optimize_cli.py -- --input model.fbx --output model.glb --format glb
```

### Option 3: Blender Addon Panel | 方式三：Blender 插件面板

1. In Blender: Edit > Preferences > Add-ons > Install
2. Select `blender_addon/__init__.py`
3. Enable the addon
4. Open Sidebar (N key) > "Optimize" tab
5. Choose optimization level and click "Run Pipeline"

### Option 4: AI-Driven (with MCP) | 方式四：AI 驱动

The AI asks 3 questions before starting:
1. **Optimization level?** (light / balanced / aggressive — default: balanced)
2. **Target size?** (default: no limit — pipeline reports actual results)
3. **HP objects?** (objects needing 100% preservation)

Then executes via ONE MCP call with timer-based background processing. **No size limit unless user specifies.**

---

## File Structure | 文件结构

```
blender-bim-fbx-optimize/
├── README.md                    # This file
├── LICENSE                      # MIT License
├── CHANGELOG.md                 # Version history
├── CONTRIBUTING.md              # Contribution guide
├── FAQ.md                       # Common issues & solutions
├── blender_optimize_template.py # Core pipeline script (CONFIG + logic)
├── config_demo.json             # Three example configs
├── sample_test.fbx              # Small test model
├── cli/
│   └── optimize_cli.py          # Command-line interface
├── blender_addon/
│   └── __init__.py              # Blender addon panel
├── docs/
│   ├── social_preview.jpg       # Social media banner
│   ├── DEMO_SCRIPT.md           # Demo video script
│   └── PROMOTION_STRATEGY.md    # Star growth roadmap
└── skills/
    └── blender-bim-optimize/
        ├── SKILL.md             # AI Skill definition (YAML frontmatter)
        └── references/
            └── tech_doc.md      # Full technical documentation
```

---

## Pipeline Stages | 流水线阶段

| Stage | Operations | HP Objects | Normal Objects |
|-------|-----------|------------|----------------|
| 0. Env & Batch Planning | Disable undo/overlays, split into batches | Same | Same |
| 1. Data Cleaning | Remove non-mesh, unused materials, extra UV/vertex colors, tangent space | Sub-data only | Full clean + vertex welding |
| 2. Decimation | Decimate modifier with contour protection | Skipped | Planar 40° → DISSOLVE → COLLAPSE (level-dependent) |
| 3. Export | Binary FBX or GLB, no tangent space, no metadata | Same | Same |
| 4. Report | JSON + done flag | Verify unchanged | Calculate retention |

---

## Time Estimation | 时间预测

Based on empirical testing with 672-3125 object scenes:

| Objects | Full Pass | Decimate-Only |
|---------|-----------|---------------|
| 100 | ~2 min | ~1 min |
| 500 | ~5 min | ~2 min |
| 1000 | ~8 min | ~4 min |
| 2000 | ~14 min | ~10 min |
| 3000 | ~20 min | ~17 min |

Formula: `time = 2.87 × object_count^0.78` (full pass)

---

## Configuration | 配置参数

| Parameter | Default | Description |
|-----------|---------|-------------|
| `OUTPUT_PATH` | - | Output file path |
| `EXPORT_FORMAT` | fbx | Output format: `fbx` or `glb` |
| `TARGET_SIZE_MB` | None | Target size in MB (None = no limit) |
| `TARGET_PCT` | None | Target percentage (None = no limit) |
| `OPTIMIZATION_LEVEL` | balanced | light / balanced / aggressive |
| `DECIMATE_RATIO` | 0.6 | Auto-set from level, or manual override |
| `HP_NAMES` | [] | High-precision object names |
| `WELD_THRESHOLD` | 0.001 | Vertex merge distance (meters) |
| `TINY_FRAGMENT_SIZE` | 0.05 | Remove objects smaller than this (meters) |

---

## Documentation | 文档

- [FAQ.md](FAQ.md) — Common issues and solutions
- [CHANGELOG.md](CHANGELOG.md) — Version history
- [CONTRIBUTING.md](CONTRIBUTING.md) — How to contribute
- [Tech Doc](skills/blender-bim-optimize/references/tech_doc.md) — Full technical design
- [Demo Script](docs/DEMO_SCRIPT.md) — Demo video recording guide
- [Promotion Strategy](docs/PROMOTION_STRATEGY.md) — Star growth roadmap

---

## Dependencies | 依赖

This project has **zero bundled dependencies** — the pipeline script uses only Blender's built-in Python API (`bpy`, `bmesh`, `bpy.app.timers`).

本项目**零捆绑依赖**，仅使用 Blender 内置 Python API。

For AI-driven mode only, the [Blender MCP addon](https://github.com/ahujasid/blender-mcp) (MIT licensed) is required as a separate installation.

---

## License | 许可证

MIT License — see [LICENSE](LICENSE)

---

## Contributing | 贡献

See [CONTRIBUTING.md](CONTRIBUTING.md). Welcome issues, PRs, and stars!

---

## Acknowledgments | 致谢

- [Blender](https://www.blender.org/) — the foundation of this pipeline
- [ahujasid/blender-mcp](https://github.com/ahujasid/blender-mcp) — Blender MCP addon
- Built and tested with Blender 5.2.0 LTS
- Time estimation model derived from empirical testing (672-3125 objects)
