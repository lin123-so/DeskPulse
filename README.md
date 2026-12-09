# DeskPulse

DeskPulse 是一个 Windows 桌面系统状态悬浮小部件，使用 Python、PySide6 和 psutil 构建。

![DeskPulse 界面预览](assets/preview.png)

## 功能

- 紧凑单卡片轮播显示 CPU、内存、固定磁盘、主网卡上下行速度和电池状态，一次只显示一项。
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
| 点击下方圆点 | 手动切换 CPU、内存、磁盘、网络或电池页面 |
| 单击磁盘行 | 切换到下一个固定盘 |
| 单击“设置” | 调整透明度、网卡、置顶和开机启动 |
| 单击“任务管理器” | 打开 Windows 任务管理器 |
| 长按“清空回收站” | 1.5 秒后执行，中途可取消 |
| 右键托盘图标 | 切换穿透、置顶、显隐、设置或退出 |
| 双击托盘图标 | 显示或隐藏悬浮窗 |

穿透模式下鼠标事件会穿过整个窗口，因此窗内按钮暂时不可用；右键托盘图标取消“鼠标穿透”即可恢复。

## 配置与隐私

配置保存在 EXE 同目录的 `settings.json`。如果目录不可写，程序会明确提示，设置仅在本次运行中生效，不会静默改存其他位置。

所有数据仅在本机采集和保存，不包含账号、分析统计或数据上传功能。开机启动仅修改当前用户的 Windows Run 项，不需要管理员权限。

刷新策略：CPU、内存、网速每 1 秒；磁盘和电池每 30 秒；窗口隐藏时暂停。性能目标为静置 CPU 平均低于 1%、常驻内存低于 150 MB，具体数据以实际设备为准。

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

产物位于 `dist\DeskPulse.exe`。

## 项目结构

```text
src/deskpulse/
  app.py             应用控制器、托盘、分级刷新与后台任务
  monitors.py        CPU、内存、磁盘、网络、电池采集
  widget.py          悬浮窗与指标组件
  controls.py        长按按钮与轻提示
  settings_dialog.py 设置面板
  config.py          同目录配置持久化
  system_actions.py  任务管理器与回收站系统调用
  autostart.py       当前用户开机启动
  win32_window.py    Windows 鼠标穿透
scripts/
  build.py           PyInstaller 构建
  generate_icon.py   图标生成
  capture_preview.py 界面预览生成
tests/               核心与交互自动化测试
```

## 许可证

[MIT](LICENSE)
