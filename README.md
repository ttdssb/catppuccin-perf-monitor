<p align="center">
  <img src="assets/perflite_cat.png" alt="PerfLite Cat Icon" width="110" />
</p>

<h1 align="center">PerfLite · Catppuccin Macchiato</h1>

<p align="center">
  轻量级 Windows 11 桌面全量性能监视器 · 6 套配色主题 + 6 套 UI 形态 + 中英双语实时切换
</p>

---

## 特性亮点

- **六套差异化 UI 一键切换**：顶部栏内置 **`⇄`** 循环切换键、直达/下拉选择键、快捷键 `1`–`6` 及托盘右键随时换着玩：
  - **方案 A · Macchiato 全能侧栏 (`dock`)**：一屏呈现 CPU 混合架构逐线程热力条（悬停看单线程占用、可切曲线）、双显卡、内存三段分布、NVMe 分区与吞吐、网络双曲线及 Top 5 进程排行；支持一键折成单行「微条」。
  - **方案 B · 太空站像素终端台 (`orbital`)**：像素 CRT 风格线框、可开关 CRT 扫描线、随温度/负载变表情的 ASCII 小猫、分段柱状图、P/E 核心分组条及含 PID 的 6 行进程表。
  - **方案 C · VS Code 状态条 + 抽屉 (`drawer`)**：樱花粉顶边状态栏（可收起为单行零遮挡），点击展开「全量总览 / CPU 线程明细 / 双显卡与散热 / 进程与 I/O」4 标签深度面板。
  - **方案 D · 霓虹环形仪表舱 (`gauges`)**：4 个高精度发光 240° 弧形表盘（CPU / GPU / VRAM / RAM）+ 实时趋势曲线 + 底部磁盘/网络/热点进程三联舱。
  - **方案 E · 游戏战术角标 (`hud`)**：高对比零冗余战术叠层（适合搭配鼠标穿透），支持一键切换「竖版角标」与「超窄横版顶条」。
  - **方案 F · 萌猫灵动岛 (`island`)**：内置实时动效 Catppuccin 粉色小猫（随负载和温度切换卖萌/努力/流汗表情，**点击小猫还能摸头冒爱心 ♥**），支持胶囊微态与详情展开双态。
- **Windows 11 原生硬件加速拖动**：使用 `DWMWA_WINDOW_CORNER_PREFERENCE` 原生硬件圆角、`DWMWA_BORDER_COLOR` 原生边框、`WM_NCHITTEST → HTCAPTION` 内核级拖动，拖动期间自动暂停后台采样避免掉帧。
- **零管理员权限采集全量真实指标**：
  - **CPU**：自动通过 `GetLogicalProcessorInformationEx` 识别混合架构 P-Core / E-Core 线程拓扑；原生 Windows PDH 读取实时动态睿频、热区高精度温度、上下文切换与硬件中断/s。
  - **双显卡**：直连 NVIDIA NVML 读取独显核心/显存控制器占用、VRAM、温度、功耗、核心/显存频率、编解码引擎与 P-State，并结合 Windows PDH 读取核显与单进程 GPU 占用。
  - **内存 / 磁盘 / 网络 / 电池**：Win32 `GetPerformanceInfo` 活跃/备用缓存/已修改/提交/分页内存；PDH 物理盘 IOPS 与平均延迟；自动过滤 WinTUN/VPN 等虚拟网卡避免双倍计速；原生 `CallNtPowerInformation` 读取笔记本电池与供电状态。
- **6 套精选配色主题热切换**：在 `⚙` 设置菜单、托盘右键或按快捷键 **`K`** 即可无重启切换（含深浅自适应 Windows 11 原生 DWM 边框与小猫毛色联动）：
  - **Catppuccin Macchiato**（樱花紫，默认）
  - **Catppuccin Mocha**（深邃摩卡）
  - **Catppuccin Latte**（奶油浅色）
  - **Tokyo Night**（东京霓虹夜）
  - **Nord Frost**（北欧极光蓝）
  - **Gruvbox Warm**（复古暖棕）
- **中 / 英文实时双语切换**：顶部栏一键点 **`EN` / `中`**（或快捷键 `L`、`⚙` 设置、托盘右键、启动参数 `--lang en`），6 套 UI、托盘菜单与小猫台词全部即时切换，自动记忆。
- **贴心桌面体验**：置顶开关、65%–100% 透明度调节、鼠标穿透（托盘右键随时取消）、采样频率切换（`0.5s / 1s / 2s`）、系统托盘图标、边缘磁吸与配置持久化。

---

## 快速开始（Windows 10 / 11）

推荐使用 [`uv`](https://docs.astral.sh/uv/)（或标准 Python 3.11+ `venv`）：

```powershell
git clone https://github.com/ttdssb/catppuccin-perf-monitor.git
cd catppuccin-perf-monitor

# 使用 uv 创建虚拟环境并安装依赖
uv venv --python 3.12 .venv
uv pip install --python .venv\Scripts\python.exe -r requirements.txt

# 运行（也可直接双击 launch_silent.vbs 或 start.bat 无黑框启动）
.venv\Scripts\python.exe main.py
```

命令行指定初始模式：

```powershell
.venv\Scripts\python.exe main.py --mode dock     # 方案 A：全能侧栏
.venv\Scripts\python.exe main.py --mode orbital  # 方案 B：像素终端控制台
.venv\Scripts\python.exe main.py --mode drawer   # 方案 C：状态条 + 全量抽屉
.venv\Scripts\python.exe main.py --mode gauges   # 方案 D：霓虹环形仪表舱
.venv\Scripts\python.exe main.py --mode hud      # 方案 E：游戏战术角标 HUD
.venv\Scripts\python.exe main.py --mode island   # 方案 F：萌猫灵动岛
.venv\Scripts\python.exe main.py --mode island --lang en --theme latte  # 浅色英文模式启动萌猫灵动岛
```

---

## 快捷键（窗口聚焦时）

| 快捷键 | 功能 |
| :--- | :--- |
| `Ctrl+Tab` / `Tab` | 循环切换 6 套 UI 模式（A → F） |
| `1` – `6` | 直达方案 A / B / C / D / E / F |
| `K` | 循环切换 6 套配色主题（Macchiato / Mocha / Latte / Tokyo Night / Nord / Gruvbox） |
| `L` | 实时切换中文 / English 界面 |
| `M` | 切换当前模式紧凑态（侧栏微条 / 抽屉收起 / HUD 横竖 / 灵动岛折叠） |
| `T` | 切换窗口置顶 |
| `Space` | 暂停 / 恢复实时采样 |
| `Esc` | 隐藏到系统托盘 |

---

## 项目结构

```text
catppuccin-perf-monitor/
├── main.py                # 程序入口
├── launch_silent.vbs      # 无控制台静默启动器
├── start.bat              # 批处理启动器
├── assets/
│   ├── build_icon.py      # 矢量小猫图标生成脚本
│   ├── perflite_cat.ico   # 多尺寸 Windows 图标
│   └── perflite_cat.png   # 高清预览图
└── src/
    ├── app.py             # 主窗口、模式切换器、托盘与原生 DWM 拖动
    ├── telemetry.py       # 后台实时硬件采集线程
    ├── win_native.py      # Win32 PDH / PerformanceInfo / 电池 / DWM API
    ├── widgets.py         # 高 DPI 自定义图表与进程表组件
    ├── mode_dock.py       # 方案 A：全能侧栏
    ├── mode_orbital.py    # 方案 B：像素终端控制台
    ├── mode_drawer.py     # 方案 C：状态条 + 4 标签全量抽屉
    ├── mode_gauges.py     # 方案 D：霓虹环形仪表舱
    ├── mode_hud.py        # 方案 E：游戏战术角标 HUD
    ├── mode_island.py     # 方案 F：萌猫灵动岛
    ├── i18n.py            # 中 / 英文实时双语本地化模块
    └── theme.py           # 6 套配色主题注册表与字体工具
```

---

## License

[MIT](LICENSE)
