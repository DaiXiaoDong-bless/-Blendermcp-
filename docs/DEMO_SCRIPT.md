# Demo Video Script - Blender BIM FBX Optimizer

## Video Specs
- **Duration**: 2-3 minutes
- **Resolution**: 1920x1080 (1080p)
- **Language**: English subtitles, Chinese voiceover optional
- **Platform**: YouTube, Bilibili

---

## Scene 1: Problem (0:00-0:20)

**Visual**: Screen recording of a massive FBX file (478 MB) causing lag in a 3D Tiles viewer.

**Voiceover**: "Working with large BIM models? 478 MB FBX files cause lag, crashes, and slow loading in web platforms and 3D Tiles viewers."

**Text overlay**: "478 MB FBX → Lag, crashes, slow loading"

---

## Scene 2: Solution Intro (0:20-0:35)

**Visual**: Logo animation, then show the GitHub repo page.

**Voiceover**: "Introducing Blender BIM FBX Optimizer — an open-source pipeline that reduces file size while preserving building outlines."

**Text overlay**: "Blender BIM FBX Optimizer — Open Source (MIT)"

---

## Scene 3: Quick Start (0:35-1:00)

**Visual**: Screen recording showing:
1. Import FBX into Blender
2. Open `blender_optimize_template.py`
3. Edit CONFIG section (highlight OUTPUT_PATH and HP_NAMES)
4. Run script

**Voiceover**: "Just three steps: import your FBX, edit the config, and run. The pipeline handles everything else automatically."

**Text overlay**: "3 Steps: Import → Configure → Run"

---

## Scene 4: Timer Execution (1:00-1:20)

**Visual**: Show MCP calling the script, then Blender processing in background. Terminal polling for done.txt.

**Voiceover**: "The timer-based design runs entirely in Blender's background — no MCP timeouts, even with 3000+ objects. Just poll for the done flag."

**Text overlay**: "Timer-based: No MCP timeout, even 3000+ objects"

---

## Scene 5: HP Protection (1:20-1:40)

**Visual**: Show HP objects highlighted in Blender, then the JSON report confirming hp_unchanged: true.

**Voiceover**: "Need to protect specific objects? High-precision mode preserves 100% geometry — verified by triangle count comparison."

**Text overlay**: "HP Protection: 100% geometry verified"

---

## Scene 6: Results (1:40-2:00)

**Visual**: Before/after comparison table. Show optimized model loading smoothly in a 3D Tiles viewer.

**Voiceover**: "Results: 478 MB reduced to 284 MB — that's 59.4% of original size, with zero deformation warnings."

**Text overlay**: "478 MB → 284 MB (59.4%) | 0 warnings"

---

## Scene 7: CLI & Addon (2:00-2:20)

**Visual**: Terminal showing CLI usage, then Blender addon panel.

**Voiceover**: "Prefer command line? Use the CLI. Prefer a UI? Install the Blender addon panel. Three ways to use it."

**Text overlay**: "3 Ways: Script | CLI | Blender Addon"

---

## Scene 8: Call to Action (2:20-2:40)

**Visual**: GitHub repo page with star button highlighted.

**Voiceover**: "Open source, MIT licensed. Star the repo, try it with your models, and contribute!"

**Text overlay**: "Star ⭐ | Fork 🍴 | Contribute"
"github.com/DaiXiaoDong-bless/blender-bim-fbx-optimize"

---

## Recording Tips

1. **Use OBS Studio** for screen recording (free, open source)
2. **Record at 30fps** minimum
3. **Use a clean Blender theme** (dark, minimal)
4. **Zoom in** on important config values
5. **Add background music** (royalty-free, low volume)
6. **Export as MP4** for YouTube compatibility

## Bilibili-specific Notes

- Upload both Chinese and English versions
- Add tags: Blender, BIM, 3D Tiles, 模型优化, 减面, 轻量化
- Title: "Blender FBX模型轻量化流水线 - 开源工具 | MCP Timer后台执行 | 高精度构件保护"
- Cover image: use the social_preview.jpg
