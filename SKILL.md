---
name: hardware-showcase-video
description: Create 3D hardware product launch showcase videos with a modular workflow — pure Three.js procedural modeling (exterior + exploded internal teardown), a 6-shot cinematic camera/LookDev grammar, copywriting with per-shot Voice-Over in Victor's local Kokoro voice (audio-driven timing), interactive 360° web preview, and clean multi-aspect MP4 delivery with frame-level QA. Use when the user asks to showcase, model, or make a launch ad/video for hardware (phones, earbuds, watches, cameras, robots, gadgets).
license: MIT
metadata:
  version: "1.0.0"
  author: "Victor"
---

# Hardware Showcase Video（Three.js 3D 硬件新品展示短片）

开始或恢复项目时先读本路由表，再**只读当前阶段板块**（不递归预载全部规则）；阶段完成后按表进入下一板块。本 Skill 的板块内容分别复制改编自 `vibe-marketing-b2b-motion-comic` 的配音/文案/交付规则与 `kids-fun-animation` 的景别节奏和 cinematic-lookdev，改编源冲突时以本 Skill 板块为准并注明出处，两个源 Skill 保持各自权威不回写。

## 板块地图与阶段门禁

| 阶段 | 板块（必读） | 职责 | 产物 | 进入下一步条件 |
|---|---|---|---|---|
| 1. 产品建模 | [建模板块](rules/modeling.md) | 纯 Three.js 按真实比例建模：中空外壳、内部构造分层 `Layer_*`、Canvas 丝印 | `<project>/index.html` 模型区 | 比例正确、中框真实中空、拆解无穿模 |
| 2. 镜头与 Look Dev | [镜头设计板块](rules/shot-design.md) | 6 镜语法、相机预设首次校准、Three.js 光影基线 | `SHOTS` 预设 + 首帧画面 | 各镜首帧目检通过（冷暖/分离/不死黑黑曝） |
| 3. 文案与配音前准备 | [文案板块](rules/copywriting.md) + [配音前准备](rules/pronunciation-preparation.md) | 三层文案、口语化旁白、P0 逐字读音/重音/英文与数字展开 | `shots.json`（模板见下） | `generate_vo.py` 预检通过 |
| 4. 配音录制（Victor 声线） | [配音总纲](rules/voiceover.md) + [气口设计](rules/speech-breath-design.md) | 本地 Kokoro 一次连续录制 → restore-order → 逐镜拆分；以声定画 | 母带 WAV + `audio/vo_manifest.json` | 母带 WAV 本人试听（不代签、不自动 QA） |
| 5. 交付与质检 | [交付质检板块](rules/delivery-qa.md) | 多画幅干净录制、旁白混音、抽帧验收、清理归档 | 各画幅 MP4 + 抽帧证据 | 亮屏/拆解/遮挡抽帧 + ffprobe 双流核对 |

## 全局硬纪律（跨板块，任一板块未放行不得跳过）

- **镜头**：相邻景别必须不同；特写镜必须填证明类型（材质/功能/结构），部件大不等于证明。相机预设按产品真实尺寸首次校准后复用，换产品/画幅重新校准。
- **建模**：纯 Three.js 程序化建模，真实验比例 `10×` 缩放，正面朝 `+Z`；中空结构件必须真实中空；零件按拆解层唯一归属。
- **配音（硬件固定）**：旁白固定用 **Victor 的音色**（本地 Kokoro，唯一默认声线——见配音总纲第 1 节）；**禁用** edge-tts / macOS say / 远端付费 TTS 作为默认，禁止逐镜逐字调用、逐句变速、后期拉伸和事后插静音凑气口（`calibrate-breaths` 被驱动拒绝）。6 镜旁白是一次连续录制的 6 个完整句，逐镜音频由母轨整句拆分，并以真实时长回填镜头时长（以声定画）。
- **文本**：一份权威配音 MD（`speech-markdown-v1`）唯一维护，JSON 只自动生成不手改；`display` 保留英文型号与参数原文，送入 Kokoro 的台词里不得残留英文字母或阿拉伯数字（按语境展开为中文，见配音前准备）。
- **审核归属**：生成后不做合成后配音 QA、不宣称 passed；把母带 WAV **文件本身**交本人试听，只提示一次，不代签、不冻结未认可音频。
- **验收证据**：配置/脚本退出码通过不等于画面通过；交付前必须抽真实帧目检（屏幕与丝印方向、字幕遮挡、曝光、穿模），未抽帧就如实写未验收。失败保留上一可交付版本，不覆盖。

## 脚本与模板入口

```sh
# 阶段 3–4：P0 预检 + 生成权威配音 MD + compile 检查（不合成）
python3 scripts/generate_vo.py --shots <project>/shots.json --project <project> --out <project>/audio

# 阶段 4：完整录制（compile → Kokoro synthesize → restore-order → 整句拆分 → vo_manifest.json）
python3 scripts/generate_vo.py --shots <project>/shots.json --project <project> --out <project>/audio --synthesize

# 已有真人/既有逐镜录音时：跳过合成，仅按真实时长建清单
python3 scripts/generate_vo.py --shots <project>/shots.json --project <project> --out <project>/audio --use-existing

# 阶段 5：多画幅干净成片 + 按 vo_manifest 精确混入逐镜旁白
python3 scripts/render_showcase.py --url http://127.0.0.1:<port>/ \
  --manifest <project>/audio/vo_manifest.json --out-dir <project> --name <产品名>
```

- `templates/shots.example.json`：iPhone 4s 六镜完整 P0 示例（逐字拼音、重音、保护词、术语表），新项目复制改字段，不得删 P0 字段绕过预检。
- `scripts/generate_vo.py` 默认调用工作区既有 Kokoro 环境（`.venv` + Victor `_配音方案.py`），不安装任何依赖、不可用时停下报告。
- 本地参考实现（相机预设、拆解偏移量、录制参数的实测来源）：`/Users/admin/Documents/Codex/outputs/iphone4s-showcase/`（`index.html`、`record_showcase.py`），新产品以本 Skill 板块为准按其尺寸重新校准，不照抄参数。

## 交付清单（细则与门禁见交付质检板块）

1. 在线交互展厅链接；2. 各画幅带配音 MP4；3. 亮屏帧 + 内部拆解帧预览；4. 配音母带 WAV 本身及本人审核状态。
