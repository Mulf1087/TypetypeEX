> [!NOTE]
> **这是 [whynusn/typetype](https://github.com/whynusn/typetype) 的个人改版仓库（TypeTypeEX）**，软件名称为 **TypeType跟打器**。在上游基础上新增了文本难度评级、成绩预测、错慢重打，并调整了跟打界面显示与导航结构。
> 上游文档保留在下方，改动明细见 [本仓库改动](#-本仓库改动)。

## 📦 下载

| 平台 | 架构 | 下载 |
| :--- | :--- | :--- |
| **macOS** | Apple Silicon (arm64) | [typetype-macos-arm64-v0.4.5-ex.2.dmg](https://github.com/Mulf1087/TypetypeEX/releases/latest) |
| Windows | — | 稍后提供 |

当前版本 **v0.4.5-ex.2**，仅支持 Apple Silicon（arm64）、macOS 11.0 及以上。

**macOS 安装：** 双击 `.dmg` 打开，把 `TypeType跟打器.app` 拖进 `Applications` 即可。

> ⚠️ **首次打开提示"无法验证开发者"**：本包为 ad-hoc 签名（未做 Apple 公证）。在 `应用程序` 中**右键 → 打开**，或执行 `xattr -dr com.apple.quarantine "/Applications/TypeType跟打器.app"` 后再启动。
>
> ⚠️ **需要授予输入监控权限**：首次使用全局键盘监听时，到 `系统设置 → 隐私与安全性 → 输入监控` 中勾选 TypeType跟打器。

---

## 🔧 本仓库改动

基于上游 `main` 分支（`5d101c5`），改动集中在跟打界面显示、导航结构、新增功能与 macOS 打包：

### 新增功能

#### 文本难度评级

载文后自动评级，在数据条右侧显示徽标（如 `难度: 水 0.13`）。

- **算法**：Trie 前缀树 + 动态规划最优分词。单字增加难度，多字常用词冲淡难度
- **归一化**：按文本有效字数归一化，评分与文本长度无关
- **评级**：分六档 —— 淼 / 水 / 易 / 普 / 难 / 虐
- **词库**：`resources/difficulty/vocab.json`，由项目自身前/中/后 4500 单字表与常用词表生成

改动位置：`src/backend/domain/services/difficulty_service.py`、`difficulty_adapter.py`、`difficulty_worker.py`

#### 个人成绩预测

载文后按历史打字画像预估用时与速度（如 `预计 5.4s 速 200（把握 0%）`）。

- **贝叶斯收缩**：样本少的字向基线靠拢，避免个别异常样本带偏；基线本身也做收缩
- **把握度**：样本充足的字占全文的比例。历史数据少时把握度低，随跟打积累上升
- **无画像时**：仍会给出基于基线的预测，把握度为 0%

改动位置：`src/backend/domain/services/score_predictor.py`、`score_prediction_adapter.py`、`score_prediction_worker.py`

#### 错慢重打

工具栏新增「错慢重打」按钮，一键生成由本轮错字与慢字组成的重打文本：错字在前、慢字在后、去重保序。

改动位置：`src/backend/domain/services/retype_service.py`、`typing_service.py`

#### 载文菜单移入左侧导航

上游的六个载文来源切换位于载文页顶部，本仓库移入左侧导航「载文」下方，标题前缩进两格：

`本地文库` / `文库仓库` / `练字` / `晴发文` / `AI 生成` / `自定义`

- 左侧菜单可折叠，折叠后以弹出菜单切换来源
- 六项共用同一页面实例，高亮按当前 `currentSource` 互斥，避免同时高亮

改动位置：`RinUI/components/Navigation/NavigationSubItem.qml`、`NavigationItem.qml`、`src/qml/Main.qml`、`src/qml/pages/TextLoadHubPage.qml`

> 上述三项新功能参考开源跟打器的**算法思路**独立实现，未复制其代码或数据（GPL-3.0 与 MIT 许可不兼容）。

### 跟打区着色

| 状态 | 上游 | 本仓库 |
| :--- | :--- | :--- |
| 打对 | 灰色底 | **绿色字** `#1E9E4A`，无底色 |
| 打错 | 纯红底 | **红底红字**：深红字 `#C62828` + 浅粉底 `#FFCDD2` |
| 未打 / 已撤销 | 透明底 | 不设前景背景，继承主题文字色 |

改动位置：`src/backend/presentation/adapters/typing_adapter.py` 的 `_match_color_format()`

### 跟打区排版

| 项 | 上游 | 本仓库 |
| :--- | :--- | :--- |
| 字号 `sharedFontSize` | 40 | **28**（缩小 30%） |
| 上方原文区高度 | 4 行 | **8 行** |
| 下方输入区高度 | 3 行 | **8 行** |
| 数据条位置 | 原文区下方 | **原文区上方** |

同样宽度下每行字数增加约 40%，配合行数翻倍，单屏可见文字约为原来的 3.5 倍。字号仍可用 `+` / `-` 键在 8–72 之间临时微调。

改动位置：`src/qml/pages/TypingPage.qml`

### 软件名称

应用显示名与窗口标题改为 **TypeType跟打器**。

- 新增 `APP_DISPLAY_NAME` 常量供显示使用
- `APP_NAME` 保持 `TypeType` 不变 —— 它决定数据目录 `~/Library/Application Support/TypeType`，改动会导致历史打字数据与配置丢失
- 钥匙串键名同样保持不变

### macOS 应用图标

上游构建产物无图标，本仓库新增 `resources/images/AppIcon.icns`（含 16–1024 全尺寸）与 `AppIcon.png`（1024 原图），打包时通过 `--macos-app-icon` 注入。

### 构建

macOS 打包沿用上游 `.github/workflows/build-release.yml` 的 `build-macos` 流程（PySide6 + Nuitka `--mode=app`），额外附加：

- `--macos-app-icon=resources/images/AppIcon.icns`
- `--macos-app-name="TypeType跟打器"`
- `--output-filename=typetype`（主程序名，默认会用入口模块名 `main`）
- `--output-folder-name=typetype`（产物目录名，默认 `main.app` / `main.dist`）
- `--include-data-dir=resources/difficulty=resources/difficulty`

打包后需修正 `CFBundleIdentifier`（Nuitka 会将其设为中文名，macOS 要求反域名 ASCII 格式）并重签名：

```bash
/usr/libexec/PlistBuddy -c "Set :CFBundleIdentifier com.mulf1087.typetypeex" \
  build-src/deployment/typetype.app/Contents/Info.plist
codesign --force --sign - build-src/deployment/typetype.app
```

本地产物在 `build-src/deployment/typetype.app`（已 gitignore）。

> **排查提示**：打包后资源找不到时，用 `TYPETYPE_LOG_LEVEL=info` 启动可看到资源加载日志。Nuitka 编译后 `__file__` 只是模块相对名，`Path(__file__).resolve()` 会基于当前工作目录解析，双击启动时工作目录为 `/`——定位资源应使用 `sys.executable`。

---

<div align="center">
  <img src="resources/images/TypeTypeLogo.png" alt="TypeType Logo" width="200" />
  <h1>TypeType</h1>
  <p>中文打字练习 & 跟打器 — 支持 <b>码长 / 击键 / 速度 / 键准</b> 统计，<b>Linux Wayland</b> 原生可用</p>
  <p>Chinese typing practice tool with keystroke statistics (码长/击键/键准), native Linux Wayland support via evdev</p>

  [![Python](https://img.shields.io/badge/Python-3.12+-3776AB?logo=python&logoColor=white)](https://www.python.org/)
  [![PySide6](https://img.shields.io/badge/PySide6-QML-41CD52?logo=qt&logoColor=white)](https://www.qt.io/qt-for-python)
  [![License](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
  [![CI](https://img.shields.io/github/actions/workflow/status/whynusn/typetype/ci.yml?branch=main&label=ci)](https://github.com/whynusn/typetype/actions)
  [![Tests](https://img.shields.io/github/actions/workflow/status/whynusn/typetype/multi-platform-tests.yml?branch=main&label=tests)](https://github.com/whynusn/typetype/actions)
  [![Ruff](https://img.shields.io/badge/style-ruff-261230?logo=ruff&logoColor=white)](https://github.com/astral-sh/ruff)
  [![uv](https://img.shields.io/badge/pkg-uv-DE5FE9?logo=python&logoColor=white)](https://github.com/astral-sh/uv)

  [![Linux](https://img.shields.io/badge/Linux-Wayland-449DD1?logo=linux&logoColor=black)](https://github.com/whynusn/typetype)
  [![Linux](https://img.shields.io/badge/Linux-X11-FCC624?logo=linux&logoColor=black)](https://github.com/whynusn/typetype)
  [![macOS](https://img.shields.io/badge/macOS-000000?logo=apple&logoColor=white)](https://github.com/whynusn/typetype)
  [![Windows](https://img.shields.io/badge/Windows-0078D6?logo=windows&logoColor=white)](https://github.com/whynusn/typetype)
  [![Nuitka](https://img.shields.io/badge/pack-Nuitka-2B69C3)](https://github.com/Nuitka/Nuitka)

  ---

</div>

<details>
<summary>📊 统计指标</summary>

| 分类 | 指标 |
|:--- |:--- |
| **会话实时** | 速度（字/分）、击键（击/秒）、码长（击/字）、键准（%）、字准（%）、打词率（%）、错字、回改、退格、标顶、用时（秒）、键数 |
| **峰值** | 峰值速度、峰值击键、峰值码长 |
| **慢字分析** | 慢字（单字符耗时 > 1s 列表） |
| **历史累积** | 今日跟打字数、历史总跟打字数、字符级 SQLite 统计 |

计算公式详见 [typing-metrics.md](docs/reference/typing-metrics.md)。
</details>

> **原理：** 通过 Linux evdev 直接读取内核键盘事件，绕过 Wayland text-input-v3 协议对浏览器/应用层按键事件的屏蔽，实现 Wayland 下的物理击键统计。

---

## 功能概览

- 📊 实时 **速度 / 击键 / 码长 / 键准 / 字准 / 打词率** 统计，配合 **错字 / 回改 / 退格 / 标顶** 分析
- 📈 字符级统计（SQLite 持久化）与薄弱字分析  
- 🏆 本地打字统计（历史 + 字符级 SQLite，分片模式聚合成绩展示）
- 📝 三层文本源：本地文件、开源文库（OTT Repo 订阅）、即时拉取（晴发文 / AI）
- 🪟 跨平台支持（详见 [💻 支持平台](#支持平台)）

---

## 💻 支持平台

| 平台 | 支持状态 | 键盘监听方式 |
| :--- | :--- | :--- |
| **Linux Wayland** | ✅ 原生支持 | `evdev` 直接读取内核事件 |
| **Linux X11** | ✅ 支持 | QML Text 变化统计（`onTextChanged` / `Keys.onPressed`） |
| **macOS** | ✅ 支持 | `Quartz CGEventTap` 全局监听（降级：QML Text 变化统计） |
| **Windows** | ✅ 支持 | QML Text 变化统计（`onTextChanged` / `Keys.onPressed`） |

> 💻 **详细权限配置**：见下方 [Linux Wayland 权限](#linux-wayland-权限) 和 [macOS 输入监控权限](#macos-输入监控权限) 章节。

---

## 为什么 Wayland 下大部分打字工具统计不准？

不了解 Wayland/X11 的区别可以先阅读：[Wayland（Wikipedia）](https://zh.wikipedia.org/wiki/Wayland)。

浏览器（Firefox / Chromium）在 Wayland 下使用 text-input-v3 协议与输入法通信。拼音输入时，**每个按键走 IME composition 流程，浏览器的 keydown/keyup 事件不为拼音按键触发**，只在 compositionend 时提交最终中文字符。因此：

- ❌ 网页版跟打器在 Wayland 上无法统计真实击键数和码长
- ✅ TypeType 使用 **evdev 直接读取 `/dev/input/event*`**，在物理键盘层面计数，不依赖任何显示协议

> 原理：evdev 是 Linux 内核的输入设备接口，在 Wayland 合成器处理键盘事件之前就能拿到原始按键数据。

---

## 快速开始

```bash
uv sync
uv run python main.py
```

> **联网功能说明：** 联网功能包括 **开源文库（OTT Repo 订阅）**、**晴发文** 与 **AI 智能推荐**。开源文库通过订阅源仓库（内置离线源 + 官方默认仓开箱即用）获取文本；晴发文与 AI 为第三方服务，需各自注册账号 / 配置 API Key。仅使用本地打字功能则无需任何联网配置。

### Linux Wayland 权限

全局键盘监听需要读取 `/dev/input/event*`，通常需要将用户加入 `input` 组：

```bash
sudo usermod -aG input $USER
```

重新登录后生效。若没有该权限，部分指标统计会有问题，但不影响基础打字功能。

### macOS 输入监控权限

macOS 下准确统计中文输入法的物理击键需要 Quartz 全局键盘监听。首次运行时，如果系统未授权，程序会降级到 QML 文本变化统计，基础打字仍可用，但码长/击键会按上屏字符估算。

如需准确击键统计，请在系统设置中授予运行 TypeType 的终端或打包应用以下权限后重启程序：

- 隐私与安全性 → 输入监控
- 隐私与安全性 → 辅助功能

---

## 常用命令

```bash
# 运行
uv run python main.py

# 测试
uv run pytest

# 代码检查
uv run ruff check .
uv run ruff format --check .

# 自动格式化
uv run ruff format .
```

---

## 当前技术栈

| 层 | 技术 |
|:--- |:---|
| 桌面 UI | PySide6 + QML + RinUI |
| 后端语言 | Python 3.12+ |
| 架构 | Clean Architecture + Ports & Adapters |
| 本地持久化 | SQLite |
| 网络请求 | httpx |
| 包管理 | uv |
| 击键监听 | evdev（Linux）/ Quartz CGEventTap（macOS） |

---

## 当前项目结构（核心）

```text
typetype/
├── main.py
├── docs/
├── config/
├── resources/
├── src/
│   ├── backend/
│   └── qml/
├── tests/
└── RinUI/
```

### `src/backend/` 分层

```text
presentation/   # Bridge + Adapters，负责 QML/Qt 适配
application/    # UseCases + Gateways，负责编排与边界整合
domain/         # 纯业务逻辑（TypingService 计算码长/击键/键准）
ports/          # 抽象协议（KeyListener、TextProvider 等 Port 定义）
integration/    # Port 实现（GlobalKeyListener 读 evdev、ApiClient 等）
infrastructure/ # 通用基础设施（网络异常模型、加密等）
models/         # Entity / DTO
workers/        # 后台任务（异步加载文本/更新检查/薄弱字等）
config/         # 运行时配置（RuntimeConfig、文本来源配置）
security/       # 加密与安全存储（crypt、secure_storage）
utils/          # 工具类（Logger 等）
```

### 击键统计链路

```text
物理按键 → evdev (/dev/input/event*) → GlobalKeyListener (KeyListener Port 实现)
  → keyPressed 信号 → TypingAdapter.handlePressed()
    → TypingService.accumulate_key() → SessionStat.key_stroke_count
      → 码长 = key_stroke_count / char_count
      → 击键 = key_stroke_count / time
      → 键准 = (key_stroke_count - backspace_count - correction_count × 码长) / key_stroke_count
```

---

## 文本来源

TypeType 的文本来源按**到达方式**（本地 / OTT 订阅 / 独立协议）划分，详见 [ARCHITECTURE.md](docs/ARCHITECTURE.md#文本源三层模型)。

### 加载方式分类

| 路由 | 加载机制 | 适用来源 |
|:--- |:--- |:--- |
| **本地文件** | `QtLocalTextLoader` 直接读取本地文件 | 内置示例、前/中/后五百、打词必备单字、本地文库、练单器、剪贴板、自定义载文 |
| **开源文库（OTT）** | `OttFederationProvider` 读取 OTT Core v1 / OTT Repo v1（`/ott/v1` 或 Static Profile） | 订阅 OTT Repo 源仓库，内置离线默认源，规则/脚本源（沙箱执行） |
| **独立协议** | 各自独立的 Provider + UseCase + Adapter 栈 | 晴发文（第三方 API）、AI 智能推荐（LLM API） |

### 文本来源列表

**本地来源**（离线可用，无需联网）：
- **剪贴板**（Ctrl+V / 工具栏按钮）— 从系统剪贴板读取文本，支持 QQ 跟打发信格式解析
- **自定义载文** — 手动输入或从文本列表中选择
- **内置示例** `builtin_demo` — 演示用短文
- **前五百 / 中五百 / 后五百**（`fst_500` / `mid_500` / `lst_500`）— 高频汉字集
- **打词必备单字** `essential_single_char` — 单字练习
- **本地文库** — 用户本地文本文件浏览与载文，支持分片模式
- **练单器** — 词组分组练习，支持乱序与进度追踪

**联网来源**（需订阅或第三方服务）：
- **开源文库**（OTT Repo 订阅）— 首启自动注入 `file://` 内置仓 + 官方源仓（ott-source-hub）；可手动订阅任意第三方 OTT Repo，支持磁盘缓存与后台刷新、签名与 TOFU 信任、L1 声明式规则源及受信任的 L3 沙箱脚本源
- **晴发文** — 调用 [qingfawen.fcxxz.com](https://qingfawen.fcxxz.com) 第三方 API 获取随机/相邻文本，需注册账号。独立协议栈
- **AI 智能推荐** — 通过 OpenAI / DeepSeek / Anthropic 等兼容 API 生成针对性练习文本，根据薄弱字自动出题。独立协议栈

### 分片机制

所有本地来源 + OTT 订阅共享分片/乱序组件（`TextSessionUseCase` + `FileSegmentProvider` / `InMemorySegmentProvider`）。晴发文在服务端分段，不走客户端分片机制。

### 默认配置

首次启动自动生成 `~/.config/typetype/config.json`（`schema_version=2`），默认 `text_sources` 包含五组本地文件（`builtin_demo` / `fst_500` / `mid_500` / `lst_500` / `essential_single_char`）；`source_repos` 默认订阅内置 file:// 仓与官方源仓。内置静态源离线可用，规则/脚本源是否启用以各 manifest 的 `default_enabled` 与信任策略为准。

---

## 日志开关

默认只输出 warning 及以上日志，可通过环境变量调整：

- `TYPETYPE_DEBUG=1`
- `TYPETYPE_LOG_LEVEL=debug|info|warning|error|none`

示例：

```bash
TYPETYPE_DEBUG=1 uv run python main.py
```

---

## 打包（Nuitka）

```bash
uv run python -m ensurepip --upgrade
uv pip install --upgrade nuitka --index-url https://pypi.org/simple
uv run python -m nuitka main.py \
  --follow-imports \
  --enable-plugin=pyside6 \
  --include-qt-plugins=qml \
  --include-package=RinUI \
  --include-data-dir=RinUI=RinUI \
  --include-data-dir=config=config \
  --output-dir=deployment \
  --quiet \
  --noinclude-qt-translations \
  --standalone \
  --noinclude-dlls=libQt6WebEngine* \
  --include-data-dir=src/qml=src/qml \
  --include-data-dir=resources/texts=resources/texts \
  --include-data-dir=resources/ott-repo=resources/ott-repo \
  --include-data-files=resources/images/TypeTypeLogo.png=resources/images/TypeTypeLogo.png \
  --include-data-files=resources/fonts/HarmonyOS_Sans_SC_Regular-subset.ttf=resources/fonts/HarmonyOS_Sans_SC_Regular-subset.ttf \
  --include-data-files=resources/fonts/LXGWWenKai-Regular-subset.ttf=resources/fonts/LXGWWenKai-Regular-subset.ttf \
  --include-data-dir=resources/trainer=resources/trainer \
  --include-data-dir=resources/ziti=resources/ziti
```

Windows 建议追加：

```text
--assume-yes-for-downloads --windows-console-mode=disable --include-windows-runtime-dlls=yes --noinclude-dlls=Qt6WebEngine*
```

---

## 开发者文档

| 文档 | 面向 | 职责 | 何时读 |
|:--- |:--- |:--- |:---|
| **[docs/ARCHITECTURE.md](./docs/ARCHITECTURE.md)** | 开发者 | 架构事实、分层、数据流 | 理解或修改代码 |
| **[AGENTS.md](./AGENTS.md)** | AI 开发者 | 编码约束、已知陷阱、验证要求 | 让 AI 参与开发 |
| **[docs/guides/](./docs/guides/)** | 开发者/AI | 任务步骤 | 执行具体工作流 |
| **[docs/reference/](./docs/reference/)** | 开发者/AI | 配置、API、QML、指标速查 | 查字段、接口、页面 |
| **[docs/tutorials/](./docs/tutorials/)** | 新贡献者 | 端到端入门教程 | 第一次改代码 |
| **[docs/decisions/](./docs/decisions/)** | 维护者 | 已接受的架构决策 | 理解决策背景 |
| **[docs/history/](./docs/history/)** | 参考 | 旧设计、旧计划、修复记录归档 | 追溯历史 |
| **[docs/meta/README.md](./docs/meta/README.md)** | 维护者 | 文档体系规则 | 调整文档结构 |

---

## 相关搜索关键词

> 中文打字练习, 跟打器, 码长统计, 击键统计, 打字速度测试, Wayland 打字工具, evdev 键盘监听, Linux 中文输入练习, Chinese typing practice, typing tutor, keystroke statistics, code length, typing speed test

---

## 💬 快捷操作（对 AI 说）

在对话中输入「项目概览」「同步文档」「检查文档」「记录决策」「更新 CHANGELOG」等关键词，AI 会自动执行对应操作。完整指令表见 [AGENTS.md](./AGENTS.md) 的「用户快捷操作指令」。

---

## 相关仓库

TypeType 采用三仓模型（ADR-013）：

| 仓库 | 定位 |
|:--- |:--- |
| [whynusn/typetype](https://github.com/whynusn/typetype) | 空壳客户端：读协议、沙箱执行 L3 脚本、本地缓存 |
| [open-typing-texts](https://github.com/whynusn/open-typing-texts) | OTT Core v1 协议规范 + 参考适配器 + schema/fixtures |
| [ott-source-hub](https://github.com/whynusn/ott-source-hub) | 规则/脚本仓库 manifest（内容分发） |

内容三方都不托管：规则/脚本只描述「怎么抓」，正文由客户端解释器/沙箱运行时从第三方 API 拉取。

---

## 致谢

- [RinUI](https://github.com/RinLit-233-shiroko/Rin-UI) — Fluent Design 风格 QML 组件库（MIT License © 2025 RinLit）
- [晴发文](https://qingfawen.fcxxz.com) — 中文随机器文 API 服务，为本项目提供随机/相邻文本来源
- [TypeSunny（a810439322）](https://github.com/a810439322) — macOS 适配贡献者（Quartz CGEventTap 键盘监听），同时维护 [TypeSunny（晴跟打）](https://github.com/a810439322/TypeSunny) 开源跟打器项目

---

## 内容与安全声明

- **工具中立性**：TypeType 是打字练习工具，对用户订阅的开源文库、规则（L1）、脚本（L3）及其内容不承担审核或背书责任。启用联网来源前请自行确认来源可信。
- **无广告、无聚合搜索**：TypeType 不含任何广告，也不提供跨来源的聚合搜索/爬取服务。第三方来源的能力边界以来源自身声明为准。
- **脚本风险提示**：开源文库分发的 `ott-script` 脚本在受限沙箱中执行（AST 白名单检查 + 子进程资源限制，Linux 5.13+ 另加 Landlock 文件系统隔离）。沙箱无绝对安全，Windows 平台默认禁用脚本执行，可在设置页手动开启。

---

<div align="center">

## 许可证

MIT © 2026 [whynusn](https://github.com/whynusn)

</div>
