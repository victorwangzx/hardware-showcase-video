# 配音独立板块：本地 Kokoro 集中录制 → 本人审核

本文件是 `hardware-showcase-video` 的配音单一入口。内容复制并改编自 `vibe-marketing-b2b-motion-comic` v10.6.9 的配音环节（`rules/character-python-speech.md`、`rules/capsules/audio.md`、`checklist` 等），针对硬件 showcase 的**单旁白人、6 镜各一句**场景收敛；动态漫画多角色对白仍以 comic skill 原板块为准，本板块不替代它。

**配音前必须完整读取本板块三件套**：本文件（总纲与执行入口）、[配音前准备（P0）](pronunciation-preparation.md)、[气口设计](speech-breath-design.md)。

## 1. 唯一默认引擎：本地 Kokoro（免费、离线、已授权）

- 默认使用工作区既有本地 Kokoro 环境，**不自动安装、不切换到远端付费 TTS、不使用 edge-tts / macOS say 作为默认**。**硬件 showcase 旁白固定使用 Victor 音色（用户 2026-12-25 确认），这是本 Skill 的唯一默认声线**：不因项目类型、试听偏好或方便程度自行换声线、挑音色；仅当用户明确指令为新角色建立同接口配音程序时，才可通过 `--role-py` 替换。
  - 角色配音入口（固定）：`/Users/admin/Documents/Codex/assets/characters/victor/voice/Victor_配音方案.py`（`role_id='victor'`，完整参考向量与目标字速以角色卡为唯一来源）
  - 共用执行器：`/Users/admin/Documents/Codex/tools/video-generation/character_speech_driver.py`
  - Markdown 编译器：`/Users/admin/Documents/Codex/tools/video-generation/speech_markdown.py`
  - 既有 Python 环境：`/Users/admin/Documents/Codex/tools/video-generation/.venv/bin/python`（已含 Kokoro 模型与依赖；`py` 不会下载任何依赖）
- 其他声线只有在该角色卡、`_配音方案.py` 与完整参考向量已实际建立、且用户明确指令替换时才能使用（同接口传入 `--role-py`）；不预先猜参数、不继承他人声线、不假称已具备。本机无 Victor 声线或 Kokoro 环境不可用时停下报告，不擅自换引擎。

## 2. 一份权威配音稿，JSON 只是自动生成的中间文件

- 全片只维护**一份权威配音 MD**（`speech-markdown-v1`，由 `shots.json` 的 P0 字段生成，见 `scripts/generate_vo.py`），加既有角色配置。自动编译生成的 JSON 是执行中间文件：**不手改、不从历史 MD 补读**；MD 改动后必须重新 `compile`，旧 JSON 失效后重新生成，不能修补其 hash 维持旧录音声明。
- 生成命令（`generate_vo.py --synthesize` 等价于以下三步，手工执行时照此）：

```sh
Python=<venv python>  # /Users/admin/Documents/Codex/tools/video-generation/.venv/bin/python
RolePy=/Users/admin/Documents/Codex/assets/characters/victor/voice/Victor_配音方案.py

# 1) compile：仅编译与生成前输入检查（P0/气口/容量在此拒绝不合格输入，不合成）
$Python $RolePy compile --script <权威配音.md> --revision <唯一批次名> --project <项目>

# 2) synthesize：先编译再实际完整录制（同角色一次连续录制，整段统一倍率）
$Python $RolePy synthesize --script <同一权威配音.md> --revision <另一唯一批次名> --project <项目>

# 3) restore-order：按已核实的整句剪辑点恢复影片对白顺序，填充句整句删除
$Python $RolePy restore-order --manifest <notes/<批次>-source-recordings.json> \
  --edits <整句剪辑点.json> --output <narrator_film_order.wav>
```

- `calibrate-breaths`（录完再插静音凑气口）**被共用驱动直接拒绝，禁止使用**。气口在写稿时用标点设计、留在录音里（见气口设计板块）。不得离开主稿和角色程序另做一套子程序；禁止半句/半段解码、逐字改帧、按气口逐镜调用 TTS、逐句变速、后期拉伸或拼合不同 take 的合适部分。
- 编译器会在每个解码批次正片前自动加入三段无关完整句作填充，录音开头的慢速落在填充句上，`restore-order` 整句删除——正片第一句不直接放在一次解码的开头。

## 3. 集中连续录制与逐镜拆分（本板块对 showcase 的关键适配）

- 6 个镜头的旁白是**同一旁白人的一次连续发言**，不是 6 次独立合成请求：先按镜头顺序写成 6 句完整句（每句以 `。？！` 结尾），一次解码、一个语速。镜头、字幕条或气口不得自动成为独立 TTS 请求。
- 编译器按实际 G2P 实测 510 音素容量（含垫句、分隔符与全部对白的完整解码请求，不能用分测相减代替）；只有实际超限时才按完整语义最少分批，不按气口逐段切。
- 录制完成后用 `restore-order` 得到影片顺序母轨。逐镜 MP3/WAV 由 `generate_vo.py` 从母轨中按**已核实的整句末非语音边界**拆出（自动检测只可作候选：静音区间数量必须与预期句末数严格一致，不一致即停并要求人工给出剪辑点，不得按字数比例、token 或 ASR 估计冒充安全切点）。拆出的逐镜文件只是母轨的片段，不意味着逐镜重新生成。
- 拆分后的逐镜音频回填 `audio/vo_manifest.json` 作为最终剪辑时长依据（以声定画）：每镜时长取拆分片段真实时长（按需在片尾追加统一留白，记为 `pad_sec`），Three.js 展厅切镜与 MP4 混音共用同一清单。

## 4. 制作后直接交本人审核，不做合成后配音 QA

与 comic skill 2026-12-03 指令一致：**取消合成后配音 QA**。

- 生成后不做自动/代理语速、音量、气口、读音、听感 QA，不出 “配音 passed” 报告，不把输入一致性或脚本通过当作声音合格。技术检查只允许核对切点真实性、文件 SHA 与时长对齐（制作证据），不冒充听审结论。
- `restore-order` 母轨生成后**直接把 WAV 文件本身交本人试听，不只给路径**；同一试听文件只提示一次，用户未回复不追问、不自动代签、不冻结。
- 本人反馈后按原音色/完整参考向量/已选语速策略修订：错音、断句或语调问题回到配音前准备修改受影响完整句的设计后**整段重读**（见气口设计板块修复顺序），不靠切词、插静音或逐字拼接修补。
- 本人认可后保存反馈原话、认可范围与精确 WAV 的 SHA，再冻结母带并进入逐镜拆分与视频合成；未获本人认可不代签、不冻结、不宣称通过。

## 5. 配音前准备与气口的硬门槛（摘要，细则见分册）

合成前（P0）不通过的输入在 `compile` 阶段即被拒绝，禁止绕过：

1. 一份权威 MD 中每句台词保留全部标点与气口标记（`ˑ／｜‖┆■`），每处标点必须有显式标记，标记不朗读、不显示（见气口设计）。
2. 每句的逐字读音（带调拼音）完整覆盖每个汉字；主/次重音、轻读、保护词、连读词必须是句中完整原词，互不冲突（见配音前准备）。
3. 送入 Kokoro 的台词里**不得残留英文字母或阿拉伯数字**：英文一律按语境中文释义，数字与单位按语境展开为中文读法，画面保留原写法（见配音前准备硬规则）。编译器对不支持字符直接报错，不得塞拼音/括号/SSML 后声称生效。
4. 术语读音表只列本稿实际出现的词，其 `surfacePinyin` 必须与各句逐字读音切片一致；实际 G2P 消费须与人工审阅的 P0 一致（编译时核对），脚本通过不认证读法真伪。

## 6. 与本 Skill 其他阶段的交接

- 阶段 3（文案与配音前准备）产出 `shots.json` 时必须同步完成 P0 字段（`vo`、`pinyin`、重音、保护词、核心信息等），只有 P0 就绪的句子才能进入编译。
- 阶段 4（配音录制）读本板块三件套 → `generate_vo.py` 预检 → `compile` → `synthesize` → `restore-order` → 逐镜拆分 → 交本人审核 WAV。
- 本人认可的母带与逐镜片段是阶段 5（交付质检）的唯一声音依据；更换台词、读法、声线或覆盖配置后，须撤销受影响拆分与试听状态，重新编译并整段重录，不得在冻结音频下偷偷替换。
