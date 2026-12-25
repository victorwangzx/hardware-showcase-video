---
name: hardware-showcase-video
description: Create 3D hardware product launch showcase videos with a modular workflow — pure Three.js procedural modeling (exterior + exploded internal teardown), a 6-shot cinematic camera/LookDev grammar, copywriting with per-shot Voice-Over in Victor's local Kokoro voice (audio-driven timing), interactive 360° web preview, and clean multi-aspect MP4 delivery with frame-level QA. Use when the user asks to showcase, model, or make a launch ad/video for hardware (phones, earbuds, watches, cameras, robots, gadgets).
license: MIT
metadata:
  version: "1.2.0"
  author: "Victor"
---

# Hardware Showcase Video（3D 硬件新品展示短片）

开始或恢复项目时先读本路由表，再**只读当前阶段板块**（不递归预载全部规则）；阶段完成后按表进入下一板块。本 Skill 的板块内容分别复制改编自 `vibe-marketing-b2b-motion-comic` 的配音/文案/交付规则与 `kids-fun-animation` 的景别节奏和 cinematic-lookdev，改编源冲突时以本 Skill 板块为准并注明出处，两个源 Skill 保持各自权威不回写。

## 阶段 0：现有模型资产预判（开工前必检，禁止重复造轮子）

动手建任何模型或分镜之前，先检索用户提供路径与本地资产库（如 `/Users/admin/Documents/Codex/assets/3d-models/<产品名>/`）是否已有现成 3D 模型文件，按结果路由制作管线：

| 检出情况 | 强制路由 | 禁止事项 |
|---|---|---|
| 已有现成 **`.glb` / `.gltf`**（或权威 `.blend` 旁已配好 `.glb`） | **Three.js 直接用 `GLTFLoader` 加载现成 `.glb`/`.gltf` 制作广告片与交互展厅**，按节点名驱动部件动画，并补充场景道具与特效；不需要改用 Blender 渲染 | 严禁抛开现成模型用 Three.js 基础几何体从零重写近似模型 |
| 仅有 **`.blend`** 尚无 `.glb` | 先从 `.blend` 导出 `.glb`（保留层级与材质，如有需要可烘焙关键动画），再交给 **Three.js `GLTFLoader` 直接加载制作广告片** | 严禁跳过原模型手写近似几何体 |
| **无任何现成 3D 模型**（仅参数/参考图/概念） | 进入纯 Three.js 程序化建模路径 | — |

## 板块地图与阶段门禁

| 阶段 | 板块（必读） | 职责 | 产物 | 进入下一步条件 |
|---|---|---|---|---|
| 0. 资产预判与文案先行 | 本路由表 + [文案板块](rules/copywriting.md) + [配音前准备](rules/pronunciation-preparation.md) | 判别是否复用现成模型；按三大广告套路先定逐镜旁白与 P0 读音 | 管线选型 + `shots.json` | 资产路径确认、`generate_vo.py` 预检通过 |
| 1. 配音录制（Victor 声线） | [配音总纲](rules/voiceover.md) + [气口设计](rules/speech-breath-design.md) | 本地 Kokoro 一次连续录制 → restore-order → 逐镜拆分；以声定画 | 母带 WAV + `audio/vo_manifest.json` | 母带 WAV 本人试听（不代签、不自动 QA） |
| 2. 模型加载或建模 | [建模板块](rules/modeling.md)（仅无现成模型时程序化建模；有 `.blend` 则走 `blender-*` 管线） | 复用现成 `.blend`/`.glb`，或无模型时纯 Three.js 按真实比例建模 | 原资产驱动脚本 / `<project>/index.html` 模型区 | 造型与设定一致、无穿模 |
| 3. 镜头与 Look Dev | [镜头设计板块](rules/shot-design.md) | 按文案反推每镜动作与道具、相机预设校准、光影基线 | 分镜动画 + 首帧画面 | 各镜首帧目检通过（证明点明确、不遮挡） |
| 4. 封面海报设计 | [封面海报板块](rules/cover-design.md) | 准备完整生图 Prompt → ImageGen 整张生成无字海报 → 无底板阿里字体本地排字 → 替换视频第 0 帧 | `final/<产品名>_封面海报_3x4.png` + 同图首帧 | 原尺寸与缩略图目检（身份/悬念/无底板排字）通过 |
| 5. 交付与质检 | [交付质检板块](rules/delivery-qa.md) | 多画幅干净渲染/录制、旁白混音、抽帧与边界同步验收、分目录归档 | `final/` 交付物 + `QA/` 抽帧证据 | 全镜抽帧 + 边界同步 + ffprobe 双流核对 |

## 全局硬纪律（跨板块，任一板块未放行不得跳过）

- **资产预判优先**：已有 `.blend`/`.glb` 必须直接使用现成模型文件，不得用 Three.js 手写几何体替代原模型。
- **文案先行**：先根据产品/角色已确认特点套用广告文案规则（PAS / FAB / 5 拍骨架）定台词，再反推每镜画面动作与道具去证明台词；不编造未确认零件。
- **镜头**：相邻景别必须不同；特写镜必须填证明类型（材质/功能/结构），部件大不等于证明。相机预设按产品真实尺寸首次校准后复用，换产品/画幅重新校准。
- **建模（无现成模型时）**：纯 Three.js 程序化建模，真实比例 `10×` 缩放，正面朝 `+Z`；中空结构件必须真实中空；零件按拆解层唯一归属。
- **配音（硬件固定）**：旁白固定用 **Victor 的音色**（本地 Kokoro，唯一默认声线——见配音总纲第 1 节）；**禁用** edge-tts / macOS say / 远端付费 TTS 作为默认，禁止逐镜逐字调用、逐句变速、后期拉伸和事后插静音凑气口（`calibrate-breaths` 被驱动拒绝）。全部镜次旁白一次连续录制，逐镜音频由母轨整句拆分，并以真实时长回填镜头时长（以声定画）。
- **交付分目录**：最终交付物统一放 `<project>/final/`，质检抽帧、同步探针、音频切句记录与历史版本归档统一放 `<project>/QA/`。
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
