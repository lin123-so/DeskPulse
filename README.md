# DeskPulse

DeskPulse 是一个 Windows 桌面系统状态悬浮小部件，使用 Python、PySide6 和 psutil 构建。

![DeskPulse 界面预览：70%、100%、150% 三种大小](assets/preview.png)

## 功能

- 主题系统：每个主题包含一套配色和一个形象，可在设置面板或托盘菜单中随时切换，也可自行制作主题包。
- 测温：读取系统热区温度，读不到时按 CPU 负载估算并标明来源；形象随温度在凉快、正常、高温三种状态间自动切换。
- 温度阈值可调（默认低于 50°C 凉快、80°C 起高温），带防抖，避免在阈值附近来回闪动。
- 窗口大小可在 70%–200% 之间调整，小尺寸自动精简内容，130% 起显示更完整的信息。
- 紧凑单卡片轮播显示 CPU、内存、固定磁盘、主网卡上下行速度、电池状态和温度，一次只显示一项。
- 每 3.2 秒自动轮播，鼠标悬停暂停，也可点击圆点手动切换。
- 单击磁盘行切换固定盘；无电池设备自动隐藏电池行。
- 自动识别主网卡，也可在设置中手动选择。
- 一键打开任务管理器。
- 长按 1.5 秒清空回收站，松开、移出指针或按 Esc 可取消。
- 30%–100% 透明度调节，默认 85%。
- 交互/鼠标穿透双模式，通过系统托盘切换。
- 默认置顶、自由拖动、位置记忆、多显示器与 DPI 感知。
- 可选开机启动，默认关闭。
- 窗口隐藏到托盘后暂停监控采集。

## 主题

程序内置默认主题“小脉”，并把程序旁 `themes` 文件夹里的每个子文件夹当作一个主题包加载：

```text
DeskPulse.exe
settings.json
themes/
  my-theme/
    theme.json
    normal.png
    cool.png
    hot.png
```

主题包的格式和配色字段见 [主题包格式](docs/THEMES.md)。

> 本仓库只包含默认主题“小脉”和主题包的制作工具，不附带任何其他角色形象。

## 关于温度读数

温度来自 Windows 的系统热区计数器，读取它不需要管理员权限。不同电脑的热区含义不同，有的接近 CPU 温度，有的只反映机身温度，个别电脑没有这个计数器，或固件上报的数值不可信。遇到后两种情况时，DeskPulse 会改用按 CPU 负载估算的温度，并在界面和气泡里标明“负载估算”。你也可以在设置里手动指定温度来源。

DeskPulse 目前不读取 CPU 核心温度。

## 直接体验

1. 将 `DeskPulse.exe` 放到一个普通可写目录，例如新建的 `DeskPulse` 文件夹。
2. 双击 `DeskPulse.exe`，无需安装 Python。
3. 右键系统托盘中的 DeskPulse 图标，可切换鼠标穿透、置顶、显隐、设置或退出。

支持 **Windows 10 / 11 64 位**。当前 EXE 没有数字签名，SmartScreen 可能显示未知发布者提示。

> **注意：清空回收站不可恢复。** 只有长按满 1.5 秒才会执行；普通单击不会清空。

## 操作说明

| 操作 | 效果 |
| --- | --- |
| 拖动卡片空白区域 | 移动悬浮窗并记住位置 |
| 悬停指标区域 | 暂停自动轮播，移开后继续 |
| 点击下方圆点 | 手动切换 CPU、内存、磁盘、网络、电池或温度页面 |
| 单击磁盘行 | 切换到下一个固定盘 |
| 单击人物形象 | 弹出当前温度、状态和读数来源；按住拖动可移动悬浮窗 |
| 单击“设置” | 切换主题，调整大小、透明度、温度阈值、网卡、置顶和开机启动 |
| 单击“任务管理器” | 打开 Windows 任务管理器 |
| 长按“清空回收站” | 1.5 秒后执行，中途可取消 |
| 右键托盘图标 | 切换主题、穿透、置顶、显隐、设置或退出 |
| 双击托盘图标 | 显示或隐藏悬浮窗 |

穿透模式下鼠标事件会穿过整个窗口，因此窗内按钮和人物形象暂时不可点击；右键托盘图标取消“鼠标穿透”即可恢复。

## 配置与隐私

配置保存在 EXE 同目录的 `settings.json`。如果目录不可写，程序会明确提示，设置仅在本次运行中生效，不会静默改存其他位置。

所有数据仅在本机采集和保存，不包含账号、分析统计或数据上传功能。开机启动仅修改当前用户的 Windows Run 项，不需要管理员权限。

刷新策略：CPU、内存、网速、温度每 1 秒；磁盘和电池每 30 秒；窗口隐藏时暂停。性能目标为静置 CPU 平均低于 1%、常驻内存低于 150 MB，具体数据以实际设备为准。

## 从源码运行

需要 Python 3.10 或更高版本。

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -e .
.venv\Scripts\python.exe -m deskpulse
```

## 测试

```powershell
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.venv\Scripts\python.exe -m pytest
```

测试中的回收站调用使用模拟对象，不会实际删除文件。

## 构建单文件 EXE

```powershell
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.venv\Scripts\python.exe scripts\generate_icon.py
.venv\Scripts\python.exe scripts\build.py
```

产物位于 `dist\DeskPulse.exe`。已有主题包时，可以用下面的命令把它们放到 EXE 旁并打成一个压缩包：

```powershell
.venv\Scripts\python.exe scripts\pack_themes.py --source <主题包所在文件夹> --output dist\themes --zip dist\themes.zip
```

## 制作主题

主题包格式见 [主题包格式](docs/THEMES.md)。`scripts\make_theme_assets.py` 可以把纯色绿幕背景的人物图抠成透明底，并生成主题包文件夹，需要额外安装 `numpy`。

## 项目结构

```text
src/deskpulse/
  app.py             应用控制器、托盘、分级刷新与后台任务
  monitors.py        CPU、内存、磁盘、网络、电池采集
  temperature.py     热区温度读取、负载估算与状态判定
  widget.py          悬浮窗、人物形象与指标组件
  theme.py           主题包加载、配色与样式
  controls.py        长按按钮与轻提示
  settings_dialog.py 设置面板
  config.py          同目录配置持久化
  system_actions.py  任务管理器与回收站系统调用
  autostart.py       当前用户开机启动
  win32_window.py    Windows 鼠标穿透
assets/themes/pip/   内置默认主题
docs/THEMES.md       主题包格式说明
scripts/
  build.py           PyInstaller 构建
  pack_themes.py     把主题包放到 EXE 旁并压缩
  make_theme_assets.py 抠图并生成主题包素材
  generate_icon.py   图标生成
  capture_preview.py 界面预览生成
tests/               核心与交互自动化测试
```

## 许可证

[MIT](LICENSE)
