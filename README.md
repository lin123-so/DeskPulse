# DeskPulse

DeskPulse 是一个 Windows 桌面系统状态悬浮小部件，使用 Python、PySide6 和 psutil 构建。它以一张紧凑的小卡片显示 CPU、内存、磁盘、网速、电池和温度，卡片旁边有一个会随温度变化形象的小角色。

- 当前版本：**v0.2.1**（2026-12-10）
- 支持系统：Windows 10 / 11 64 位
- 许可证：[MIT](LICENSE)

![DeskPulse 界面预览：70%、100%、150% 三种大小](assets/preview.png)

## 目录

- [功能一览](#功能一览)
- [界面与操作](#界面与操作)
- [主题](#主题)
- [测温说明](#测温说明)
- [快速开始](#快速开始)
- [设置项](#设置项)
- [常见问题](#常见问题)
- [版本记录](#版本记录)
- [配置与隐私](#配置与隐私)
- [参与开发](#参与开发)
- [项目结构](#项目结构)

## 功能一览

**状态监控**

- 显示 CPU 占用、内存占用、固定磁盘已用空间、主网卡的上下行速度、电池电量和系统温度。
- 一次只显示一项，每 3.2 秒自动轮播；鼠标悬停时暂停，移开后继续。
- 也可以点击卡片下方的圆点，手动切到某一项。
- 单击磁盘行可切换到下一块固定盘。
- 没有电池的设备（例如台式机）会自动隐藏电池项。

**主题与形象**

- 内置一个默认主题，并支持从程序旁的 `themes` 文件夹加载主题包。
- 每个主题包含一套配色和一个形象，形象有凉快、正常、高温三种状态。
- 形象会根据温度自动切换状态；点击形象可以查看当前温度、状态和读数来源。
- 可以在设置面板或托盘菜单里随时切换主题，也可以按[主题包格式](docs/THEMES.md)自己制作。

**窗口大小**

- 窗口大小可在 70%–200% 之间调整。
- 小尺寸会自动精简内容，只保留最重要的数字。
- 从 130% 起显示更完整的信息，例如内存的已用和总量、网卡名称，以及标题栏里的温度。

**窗口行为**

- 透明度可在 30%–100% 之间调节，默认 85%。
- 支持鼠标穿透：鼠标事件穿过窗口，不会挡住下面的内容。通过托盘菜单切换。
- 默认置顶，可以自由拖动，并记住上一次的位置。
- 支持多显示器和系统缩放（DPI 感知）。
- 可以设置开机启动，默认关闭。

**快捷操作**

- 一键打开任务管理器。
- 长按 1.5 秒清空回收站，中途松开、移出指针或按 Esc 可以取消。

## 界面与操作

卡片由三部分组成：顶部是标题、温度和“设置”按钮，中间是当前指标和进度条，下方是切换圆点和两个快捷按钮。形象位于卡片右侧，约三分之一压在卡片上。

| 操作 | 效果 |
| --- | --- |
| 拖动卡片空白区域 | 移动悬浮窗，并记住位置 |
| 悬停指标区域 | 暂停自动轮播，移开后继续 |
| 点击下方圆点 | 手动切换到 CPU、内存、磁盘、网络、电池或温度页 |
| 单击磁盘行 | 切换到下一块固定盘 |
| 单击人物形象 | 弹出当前温度、状态和读数来源；按住并拖动可以移动悬浮窗 |
| 单击“设置” | 打开设置面板 |
| 单击“任务管理器” | 打开 Windows 任务管理器 |
| 长按“清空回收站” | 按满 1.5 秒后执行，中途可以取消 |
| 右键托盘图标 | 切换主题、鼠标穿透、置顶、显示或隐藏悬浮窗，打开设置或退出 |
| 双击托盘图标 | 显示或隐藏悬浮窗 |

> **注意：清空回收站不可恢复。** 只有长按满 1.5 秒才会执行，普通单击不会清空。
>
> 开启鼠标穿透后，鼠标事件会穿过整个窗口，窗内的按钮和形象暂时无法点击。右键托盘图标，取消勾选“鼠标穿透（托盘恢复）”即可恢复。

## 主题

DeskPulse 的每个主题由两部分组成：一套配色，以及一个有三种状态的形象。

### 默认主题：小脉

“小脉”是 DeskPulse 的原创形象：一只墨蓝色、圆滚滚的小家伙，头顶有一根信号灯天线，胸口有一条心电图样式的脉冲线。

![小脉的三种状态：凉快、正常、高温](assets/temperature-states.png)

| 状态 | 触发条件（默认阈值） | 形象 |
| --- | --- | --- |
| 凉快 | 温度低于 50°C | 抱着冰袋，身边飘着雪花，脉冲线为绿色 |
| 正常 | 50°C 至 80°C | 挥手微笑，脉冲线为绿色 |
| 高温 | 80°C 及以上 | 脸红冒汗，拿着折扇扇风，脉冲线变成红色 |

小脉使用深墨蓝色卡片，配紫色到青绿色的渐变点缀。

### 角色主题包

除了小脉，DeskPulse 还准备了 7 个角色主题。每个主题同样有凉快、正常、高温三种形象：凉快时抱着冰袋，正常时朝你打招呼，高温时热得脸红，摇着扇子降温。

| 预览 | 主题 | 形象 | 配色 |
| --- | --- | --- | --- |
| <img src="assets/characters/claude.png" alt="Claude 娘" width="60"> | Claude 娘 | 橙色长发，穿深色和服，发间别着橙色小花 | 深棕色卡片，陶土橙到暖金色点缀 |
| <img src="assets/characters/whale.png" alt="鲸鱼娘" width="60"> | 鲸鱼娘 | 深蓝色长发，穿带荷叶边的白色长裙 | 深海蓝色卡片，蓝色到水色渐变 |
| <img src="assets/characters/robot.png" alt="机器人" width="60"> | 机器人 | 白色圆头机器人，面罩是一块显示屏，上面显示脉冲波形 | 深灰蓝色卡片，绿色到青色渐变 |
| <img src="assets/characters/xington.png" alt="星瞳" width="60"> | 星瞳 | 紫蓝色渐变头发，穿深色外套 | 深紫色卡片，紫色到青色渐变 |
| <img src="assets/characters/gemini.png" alt="Gemini 猫娘" width="60"> | Gemini 猫娘 | 紫色猫耳和猫尾，紫蓝色渐变头发 | 浅紫色卡片，蓝色到紫色渐变 |
| <img src="assets/characters/dragon.png" alt="ChatGPT 白龙娘" width="60"> | ChatGPT 白龙娘 | 白色长发，头上有龙角，穿白色长裙 | 近白色的浅色卡片，淡紫到淡青渐变 |
| <img src="assets/characters/nailong.png" alt="奶龙" width="60"> | 奶龙 | 黄色、圆滚滚的小龙 | 深蓝灰色卡片，奶黄色点缀 |

表中为各角色的正常状态形象。

这些角色形象是参考公开形象重新绘制的同人风格插画，与相关公司或作者没有关联，角色版权归原权利人所有。因此，**角色主题包不放在本仓库的源码里**，仓库只包含默认主题“小脉”、制作主题包所需的工具，以及上表中用于预览的小图。

角色主题包作为附件提供：在 [Releases](https://github.com/lin123-so/DeskPulse/releases) 页面打开 v0.2.0 或更新的版本，下载 `DeskPulse-character-themes.zip`，解压后把其中的 7 个文件夹放进程序旁的 `themes` 文件夹，重启程序后即可在设置面板或托盘菜单里看到它们：

```text
DeskPulse.exe
settings.json
themes/
  claude/
    theme.json
    normal.png
    cool.png
    hot.png
  whale/
    ...
```

主题包与内置主题同名时，主题包优先，可以用它替换默认主题。

### 制作自己的主题

主题包只需要三个 PNG 图片和一个 `theme.json` 文件。完整的字段说明见[主题包格式](docs/THEMES.md)。

准备图片时注意以下几点：

- 使用带透明通道的 PNG，高度约 512 px。
- 三个状态使用同一个角色和同一种画风，只改变表情、姿势或身边的小物件，切换时才不会显得突兀。
- 形象会显示在卡片右侧，重要细节不要放在最左侧。

`scripts/make_theme_assets.py` 可以把纯色绿幕背景的人物图抠成透明底，并生成主题包文件夹，使用方法见[参与开发](#参与开发)。

## 测温说明

DeskPulse 默认读取 Windows 的系统热区温度。这个读数来自系统自带的性能计数器，不需要管理员权限。

不同电脑的热区含义并不相同：

- 有的电脑上，它接近 CPU 温度。
- 有的电脑上，它只反映机身温度。
- 个别电脑没有这个计数器，或者固件上报的数值不可信。

遇到后两种情况时，DeskPulse 会改用按 CPU 负载估算的温度，并在界面和气泡里标明“负载估算”。

**DeskPulse 目前不读取 CPU 核心温度。** 如果你发现温度明显偏高或偏低，可以在设置里把温度来源改成“按 CPU 负载估算”，或者调整凉快和高温的阈值。

为避免形象在阈值附近来回闪动，DeskPulse 会对温度读数做平滑处理，并加入回差：达到高温状态后，温度要再下降 5°C 才会离开高温。

## 快速开始

1. 在 [Releases](https://github.com/lin123-so/DeskPulse/releases) 页面下载 `DeskPulse.exe`。
2. 把它放到一个普通可写目录，例如新建的 `DeskPulse` 文件夹。
3. 双击 `DeskPulse.exe` 运行，不需要安装 Python。
4. 右键系统托盘中的 DeskPulse 图标，可以切换鼠标穿透、置顶、显示或隐藏悬浮窗，打开设置或退出。

当前的 EXE 没有数字签名，Windows SmartScreen 可能显示“未知发布者”的提示。

## 设置项

在悬浮窗上单击“设置”，或在托盘菜单里选择“设置”，可以打开设置面板。

| 分类 | 设置项 | 说明 |
| --- | --- | --- |
| 主题 | 主题列表 | 显示所有已加载主题的缩略图，单击即可切换；下方预览所选主题的三种状态 |
| 外观 | 窗口透明度 | 30%–100%，默认 85% |
| 外观 | 窗口大小 | 70%–200%，默认 100%；小尺寸精简显示内容，130% 起显示更完整的信息 |
| 温度 | 温度来源 | 自动（优先硬件温度）、系统热区温度、按 CPU 负载估算 |
| 温度 | 低于此值为凉快 | 默认 50°C |
| 温度 | 达到此值为高温 | 默认 80°C |
| 窗口 | 监控网卡 | 自动识别主网卡，或手动指定一块网卡 |
| 窗口 | 悬浮窗始终置顶 | 默认开启 |
| 窗口 | 登录 Windows 后自动启动 | 默认关闭 |

鼠标穿透和置顶也可以在托盘菜单里切换。

## 常见问题

**点击悬浮窗没有反应，形象也点不了。**
很可能开启了鼠标穿透。右键托盘图标，取消勾选“鼠标穿透（托盘恢复）”。

**形象一直是高温（或一直是凉快）。**
本机的热区读数可能与 CPU 实际温度不一致。可以在设置里调整“达到此值为高温”和“低于此值为凉快”的阈值，或者把温度来源改成“按 CPU 负载估算”。

**放进 `themes` 文件夹的主题没有出现。**
主题包必须同时包含 `theme.json`、`normal.png`、`cool.png` 和 `hot.png` 四个文件。缺少文件或格式不正确的主题包会被跳过，具体原因会显示在设置面板的主题列表下方。放好文件后需要重启程序。

**如何确认主题和温度是否正常？**
在命令行中运行下面的命令，程序会把已加载的主题、主题包文件夹位置和当前温度读数写到程序旁的 `diagnostics.txt`，然后退出：

```powershell
.\DeskPulse.exe --diagnose
```

**设置保存在哪里？**
保存在 `DeskPulse.exe` 同目录的 `settings.json`。

## 版本记录

每个版本都会在 [GitHub Releases](https://github.com/lin123-so/DeskPulse/releases) 和 [Gitee 发行版](https://gitee.com/serfhjk/DeskPulse/releases) 页面发布，页面里附有可直接运行的 `DeskPulse.exe` 和它的 SHA-256 校验值。

### v0.2.1（2026-12-10）

修复任务管理器在某些系统设置下无法打开的问题。

- 在关闭了 UAC 提示的电脑上，单击“任务管理器”会提示“请求的操作需要提升”。现在遇到这种情况会改由 Windows 系统外壳启动任务管理器。
- 打开任务管理器改为在后台执行；如果系统弹出权限确认，悬浮窗不会卡住。
- 构建脚本的输出目录可以通过 `--dist` 指定。

[发行版 v0.2.1](https://github.com/lin123-so/DeskPulse/releases/tag/v0.2.1) · [完整改动 v0.2.0 → v0.2.1](https://github.com/lin123-so/DeskPulse/compare/v0.2.0...v0.2.1)

### v0.2.0（2026-12-10）

主题、测温和窗口大小调节是这个版本的主要内容。

- 新增主题系统：主题包从程序旁的 `themes` 文件夹加载，可在设置面板或托盘菜单中切换。
- 新增默认主题“小脉”和 7 个角色主题。角色主题包以附件形式随发行版提供。
- 新增测温：读取系统热区温度，读不到时按 CPU 负载估算；形象随温度在凉快、正常、高温之间切换。
- 新增窗口大小调节（70%–200%），内容随大小自适应。
- 温度加入轮播，单击形象可查看温度、状态和读数来源。
- 新增 `--diagnose` 命令，用于排查主题和温度问题。
- 新增[主题包格式](docs/THEMES.md)说明和主题包制作脚本。

[发行版 v0.2.0](https://github.com/lin123-so/DeskPulse/releases/tag/v0.2.0) · [完整改动 v0.1.0 → v0.2.0](https://github.com/lin123-so/DeskPulse/compare/v0.1.0...v0.2.0)

### v0.1.0（2026-12-09）

首个版本。

- 紧凑单卡片轮播显示 CPU、内存、磁盘、网速和电池。
- 悬停暂停、圆点手动切换、透明度调节和鼠标穿透。
- 窗口置顶、自由拖动、位置记忆，支持多显示器和系统缩放。
- 一键打开任务管理器，长按清空回收站。
- 可选开机启动。

[发行版 v0.1.0](https://github.com/lin123-so/DeskPulse/releases/tag/v0.1.0)

## 配置与隐私

配置保存在 EXE 同目录的 `settings.json`。如果目录不可写，程序会明确提示，设置仅在本次运行中生效，不会改存到其他位置。

所有数据仅在本机采集和保存。DeskPulse 不包含账号、分析统计或数据上传功能。开机启动仅修改当前用户的 Windows Run 项，不需要管理员权限。

刷新策略：CPU、内存、网速和温度每 1 秒刷新一次；磁盘和电池每 30 秒刷新一次；窗口隐藏到托盘后暂停采集。性能目标为静置时 CPU 平均占用低于 1%、常驻内存低于 150 MB，具体数值以实际设备为准。

## 参与开发

### 从源码运行

需要 Python 3.10 或更高版本。

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -e .
.venv\Scripts\python.exe -m deskpulse
```

### 运行测试

```powershell
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.venv\Scripts\python.exe -m pytest
```

测试中的回收站调用使用模拟对象，不会实际删除文件。

### 构建单文件 EXE

```powershell
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.venv\Scripts\python.exe scripts\generate_icon.py
.venv\Scripts\python.exe scripts\build.py
```

构建产物位于 `dist\DeskPulse.exe`。构建脚本会把默认主题“小脉”打包进 EXE。

如果已经做好了主题包，可以用下面的命令把它们放到 EXE 旁，并打成一个压缩包：

```powershell
.venv\Scripts\python.exe scripts\pack_themes.py --source <主题包所在文件夹> --output dist\themes --zip dist\themes.zip
```

### 抠图并生成主题包素材

`scripts\make_theme_assets.py` 可以把纯色绿幕背景的人物图抠成透明底，并生成主题包文件夹。这一步需要额外安装 `numpy`。

```powershell
.venv\Scripts\python.exe scripts\make_theme_assets.py --help
```

### 更新界面预览图

```powershell
.venv\Scripts\python.exe scripts\capture_preview.py
```

## 项目结构

```text
src/deskpulse/
  __main__.py          命令行入口
  app.py              应用控制器、托盘、分级刷新与后台任务
  widget.py           悬浮窗、人物形象与指标组件
  theme.py            主题包加载、配色与样式
  temperature.py      热区温度读取、负载估算与状态判定
  monitors.py         CPU、内存、磁盘、网络、电池采集
  formatting.py       数值与单位格式化
  settings_dialog.py  设置面板
  config.py           同目录配置持久化
  models.py           指标数据结构
  controls.py         长按按钮与轻提示
  system_actions.py   任务管理器与回收站系统调用
  autostart.py        当前用户开机启动
  win32_window.py     Windows 鼠标穿透
  single_instance.py  单实例运行
  icon.py             托盘图标
assets/
  preview.png                 界面预览图
  temperature-states.png     默认主题的三种状态
  characters/                README 使用的角色主题缩略图
  themes/pip/                内置默认主题“小脉”
docs/
  THEMES.md                   主题包格式说明
scripts/
  build.py                   PyInstaller 构建
  pack_themes.py             把主题包放到 EXE 旁并压缩
  make_theme_assets.py       抠图并生成主题包素材
  generate_icon.py           图标生成
  capture_preview.py         界面预览图生成
  capture_settings.py        设置面板预览图生成
tests/                       核心与交互自动化测试
```

## 许可证

[MIT](LICENSE)
