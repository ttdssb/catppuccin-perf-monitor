"""Lightweight bilingual (Chinese / English) localization for PerfLite."""

from __future__ import annotations

_LANG: str = "zh"

STRINGS: dict[str, dict[str, str]] = {
    # Mode labels
    "mode.dock": {"zh": "A 侧栏", "en": "A Dock"},
    "mode.orbital": {"zh": "B 太空站", "en": "B Orbital"},
    "mode.drawer": {"zh": "C 状态条", "en": "C Drawer"},
    "mode.gauges": {"zh": "D 仪表盘", "en": "D Gauges"},
    "mode.hud": {"zh": "E 战术HUD", "en": "E HUD"},
    "mode.island": {"zh": "F 灵动岛", "en": "F Island"},

    "mode.menu.dock": {"zh": "1 · 方案 A · Macchiato 全能侧栏", "en": "1 · Mode A · Macchiato Side Dock"},
    "mode.menu.orbital": {"zh": "2 · 方案 B · 太空站像素终端台", "en": "2 · Mode B · Orbital Pixel-CRT"},
    "mode.menu.drawer": {"zh": "3 · 方案 C · VS Code 状态条 + 抽屉", "en": "3 · Mode C · StatusBar + Drawer"},
    "mode.menu.gauges": {"zh": "4 · 方案 D · 霓虹环形仪表舱", "en": "4 · Mode D · Neon Arc Gauges"},
    "mode.menu.hud": {"zh": "5 · 方案 E · 游戏战术角标 HUD", "en": "5 · Mode E · Tactical Game HUD"},
    "mode.menu.island": {"zh": "6 · 方案 F · 萌猫灵动岛", "en": "6 · Mode F · Kitty Dynamic Island"},

    # Main titlebar & tooltips
    "tip.cycle": {"zh": "一键循环切换 6 套 UI (Ctrl+Tab)", "en": "Cycle all 6 UI modes (Ctrl+Tab)"},
    "tip.mode_menu": {"zh": "选择 UI 风格 (快捷键 1-6)", "en": "Choose UI mode (Keys 1-6)"},
    "tip.mini": {"zh": "折叠/展开侧栏微条 (快捷键 M)", "en": "Toggle mini strip (Key M)"},
    "tip.lang": {"zh": "切换中 / 英文界面 (快捷键 L)", "en": "Switch EN / 中文 (Key L)"},
    "tip.pin": {"zh": "置顶开关 (快捷键 T)", "en": "Toggle Always on Top (Key T)"},
    "tip.settings": {"zh": "透明度、采样与穿透设置", "en": "Opacity, refresh & overlay settings"},
    "tip.hide": {"zh": "隐藏到系统托盘 (Esc)", "en": "Hide to System Tray (Esc)"},
    "tip.close": {"zh": "退出程序", "en": "Quit PerfLite"},
    "btn.mini": {"zh": "微条", "en": "Mini"},
    "btn.expand": {"zh": "展开", "en": "Full"},
    "btn.lang": {"zh": "EN", "en": "中"},
    "title.paused": {"zh": "PerfLite (已暂停)", "en": "PerfLite (Paused)"},

    # Tray & Settings menu
    "menu.cycle": {"zh": "⇄ 循环切换 UI 模式 (Ctrl+Tab)", "en": "⇄ Cycle UI Mode (Ctrl+Tab)"},
    "menu.topmost": {"zh": "窗口置顶 (Always on Top)", "en": "Always on Top"},
    "menu.click_through": {"zh": "鼠标穿透 (Click-Through)", "en": "Click-Through Overlay"},
    "menu.click_through_hint": {"zh": "鼠标穿透 (在托盘右键取消)", "en": "Click-Through (uncheck in Tray)"},
    "menu.pause": {"zh": "暂停采样", "en": "Pause Sampling"},
    "menu.resume": {"zh": "恢复采样", "en": "Resume Sampling"},
    "menu.show_hide": {"zh": "显示 / 隐藏窗口", "en": "Show / Hide Window"},
    "menu.quit": {"zh": "退出 PerfLite", "en": "Quit PerfLite"},
    "menu.opacity": {"zh": "背景透明度", "en": "Opacity"},
    "menu.rate": {"zh": "采样间隔", "en": "Refresh Rate"},
    "menu.rate.500": {"zh": "0.5 秒 (高频)", "en": "0.5s (Fast)"},
    "menu.rate.1000": {"zh": "1.0 秒 (推荐)", "en": "1.0s (Balanced)"},
    "menu.rate.2000": {"zh": "2.0 秒 (省电)", "en": "2.0s (Eco)"},
    "menu.opaque": {"zh": "100% 纯硬件零透明 (极速防掉帧)", "en": "100% Solid GPU Mode (Max FPS)"},
    "menu.language": {"zh": "语言 / Language", "en": "Language / 语言"},
    "menu.lang.zh": {"zh": "简体中文", "en": "简体中文 (Chinese)"},
    "menu.lang.en": {"zh": "English", "en": "English"},
    "menu.theme": {"zh": "配色主题 (快捷键 K)", "en": "Color Theme (Key K)"},
    "theme.macchiato": {"zh": "Catppuccin Macchiato (樱花紫)", "en": "Catppuccin Macchiato"},
    "theme.mocha": {"zh": "Catppuccin Mocha (深邃摩卡)", "en": "Catppuccin Mocha"},
    "theme.latte": {"zh": "Catppuccin Latte (奶油浅色)", "en": "Catppuccin Latte (Light)"},
    "theme.tokyo": {"zh": "Tokyo Night (东京霓虹夜)", "en": "Tokyo Night"},
    "theme.nord": {"zh": "Nord Frost (北欧极光蓝)", "en": "Nord Frost"},
    "theme.gruvbox": {"zh": "Gruvbox Warm (复古暖棕)", "en": "Gruvbox Warm"},
    "tip.theme": {"zh": "切换配色主题 (快捷键 K)", "en": "Switch Color Theme (Key K)"},
    "menu.reset_pos": {"zh": "重置窗口位置到右上角", "en": "Reset Position to Top-Right"},
    "notify.ct_title": {"zh": "PerfLite 已开启鼠标穿透", "en": "PerfLite Click-Through Enabled"},
    "notify.ct_body": {
        "zh": "点击将穿透到桌面/游戏，如需恢复请在右下角托盘图标右键取消勾选。",
        "en": "Mouse clicks now pass through. Right-click the tray icon to disable.",
    },

    # Shared Process Table & Kitty
    "proc.title": {"zh": "进程排行", "en": "Processes"},
    "proc.title_counts": {"zh": "进程排行 ({procs} 进程 · {threads} 线程)", "en": "Procs ({procs} · {threads}T)"},
    "proc.col.name": {"zh": "进程名称", "en": "PROCESS"},
    "proc.col.mem": {"zh": "内存", "en": "MEM"},
    "proc.col.disk": {"zh": "磁盘", "en": "DISK"},
    "kitty.tip": {"zh": "点我摸摸小猫 (=^･ω･^=)", "en": "Click to pet the kitty (=^･ω･^=)"},

    # Mode A: Dock
    "dock.tile.ctx": {"zh": "上下文切换", "en": "Ctx Sw/s"},
    "dock.tile.irq": {"zh": "硬件中断", "en": "IRQs/s"},
    "dock.threads_init": {"zh": "32 线程混合热力条 (粉=P核 / 蓝=E核)", "en": "Thread Heatmap (Pink=P / Blue=E)"},
    "dock.threads_pe": {"zh": "{n} 线程热力条 (P均{p:.0f}% / E均{e:.0f}%)", "en": "{n}T Heatmap (P:{p:.0f}% / E:{e:.0f}%)"},
    "dock.threads_all": {"zh": "{n} 线程实时热力条", "en": "{n}T Live Heatmap"},
    "dock.btn.wave": {"zh": "切曲线", "en": "Wave"},
    "dock.btn.threads": {"zh": "切线程", "en": "Cores"},
    "dock.vram": {"zh": "显存 VRAM", "en": "VRAM"},
    "dock.tile.gclk": {"zh": "核心频率", "en": "Core Clk"},
    "dock.tile.mclk": {"zh": "显存频率", "en": "Mem Clk"},
    "dock.tile.enc": {"zh": "编/解码", "en": "Enc/Dec"},
    "dock.tile.pstate": {"zh": "性能状态", "en": "P-State"},
    "dock.igpu_title": {"zh": "● 集成显卡", "en": "● Integrated GPU"},
    "dock.shared": {"zh": "共享 {gb:.2f} GB", "en": "Shared {gb:.2f} GB"},
    "dock.ram_title": {"zh": "● 内存 & 虚拟内存", "en": "● Memory & Swap"},
    "dock.ram_detail": {
        "zh": "活跃 {used:.1f}G · 缓存 {stby:.1f}G · 提交 {com:.1f}G · 分页 {swap:.1f}G",
        "en": "Use {used:.1f}G · Stby {stby:.1f}G · Com {com:.1f}G · Swap {swap:.1f}G",
    },
    "dock.disk_title": {"zh": "NVMe 磁盘", "en": "NVMe SSD"},
    "dock.net_foot": {"zh": "累计 {rx:.1f}G/{tx:.1f}G · TCP {tcp}", "en": "Tot {rx:.1f}G/{tx:.1f}G · TCP {tcp}"},

    # Mode B: Orbital
    "orb.crt_on": {"zh": "CRT 扫描线: 开", "en": "CRT Scan: ON"},
    "orb.crt_off": {"zh": "CRT 扫描线: 关", "en": "CRT Scan: OFF"},

    # Mode C: Drawer
    "drw.collapse": {"zh": "收起抽屉 ▴", "en": "Collapse ▴"},
    "drw.expand": {"zh": "展开抽屉 ▾", "en": "Expand ▾"},
    "drw.tab.0": {"zh": "全量总览", "en": "Overview"},
    "drw.tab.1": {"zh": "CPU 32线程", "en": "CPU Threads"},
    "drw.tab.2": {"zh": "双显卡与散热", "en": "GPU / Thermal"},
    "drw.tab.3": {"zh": "进程与 I/O", "en": "Procs / I/O"},
    "drw.uptime": {"zh": "{host} · 运行 {up} · {procs} 进程 · {threads} 线程", "en": "{host} · Up {up} · {procs} procs · {threads} thr"},
    "drw.kpi.gpu": {"zh": "独立显卡", "en": "Discrete GPU"},
    "drw.kpi.ram": {"zh": "内存 RAM", "en": "Memory RAM"},
    "drw.kpi.ssd": {"zh": "NVMe 磁盘", "en": "NVMe Disk"},
    "drw.kpi.net": {"zh": "网络 Wi-Fi", "en": "Network"},
    "drw.kpi.sys": {"zh": "电池与系统", "en": "Power & Sys"},
    "drw.chart_title": {"zh": "同步实时负载曲线", "en": "Synchronized Load Curves"},
    "drw.ram_sub": {"zh": "缓存 {stby:.1f}G · 提交 {com:.1f}G", "en": "Stby {stby:.1f}G · Com {com:.1f}G"},
    "drw.bat": {"zh": "电池", "en": "BAT"},
    "drw.procs_unit": {"zh": "{n} 进程", "en": "{n} procs"},
    "drw.sys_sub": {"zh": "句柄 {h:.1f}k · 线程 {t}", "en": "Handles {h:.1f}k · Thr {t}"},
    "drw.c.clk": {"zh": "P/E 核心频率", "en": "P/E Core Clocks"},
    "drw.c.temp": {"zh": "CPU 温度", "en": "CPU Temp"},
    "drw.c.ctx": {"zh": "上下文切换", "en": "Ctx Switches"},
    "drw.c.irq": {"zh": "硬件中断", "en": "Interrupts"},
    "drw.c.hdr_pe": {
        "zh": "{cpu} · {n} 线程 (P核均 {p:.0f}% / E核均 {e:.0f}%)",
        "en": "{cpu} · {n} Threads (P-Avg {p:.0f}% / E-Avg {e:.0f}%)",
    },
    "drw.c.hdr_all": {"zh": "{cpu} · {n} 线程实时占用", "en": "{cpu} · {n} Logical Threads"},
    "drw.g.title1": {"zh": "独立显卡 · {name}", "en": "dGPU · {name}"},
    "drw.g.k0": {"zh": "核心 / 显存控制器", "en": "Core / Mem Ctrl"},
    "drw.g.k1": {"zh": "显存占用 VRAM", "en": "VRAM Usage"},
    "drw.g.k2": {"zh": "核心 / 显存频率", "en": "Core / Mem Clock"},
    "drw.g.k3": {"zh": "GPU 温度 / 功耗", "en": "GPU Temp / Power"},
    "drw.g.k4": {"zh": "编码 / 解码引擎", "en": "Video Enc / Dec"},
    "drw.g.title2": {"zh": "核显与散热供电", "en": "iGPU & Power/Thermal"},
    "drw.g.r0": {"zh": "集成显卡占用", "en": "iGPU Utilization"},
    "drw.g.r1": {"zh": "共享显存占用", "en": "Shared GPU Mem"},
    "drw.g.r2": {"zh": "CPU 热区温度", "en": "CPU Thermal Zone"},
    "drw.g.r3": {"zh": "电池电量与状态", "en": "Battery Status"},
    "drw.g.r4": {"zh": "性能状态 P-State", "en": "GPU P-State"},
    "drw.g.ac": {"zh": "交流供电", "en": "AC Power"},
    "drw.g.disch": {"zh": "放电 {w:.1f}W", "en": "Discharging {w:.1f}W"},
    "drw.g.nobat": {"zh": "台式机 / 无电池", "en": "Desktop / No Battery"},
    "drw.g.temp_chart": {"zh": "实时温度曲线 (30°C – 100°C)", "en": "Live Thermal Curves (30°C – 100°C)"},
    "drw.p.top6": {"zh": "高占用进程实时排行 (Top 6)", "en": "Top Resource Processes (Top 6)"},
    "drw.p.disk_t": {"zh": "磁盘分区与 I/O", "en": "Partitions & Disk I/O"},
    "drw.p.net_t": {"zh": "网络与套接字", "en": "Network & Sockets"},
    "drw.p.nopart": {"zh": "无可用分区", "en": "No partitions"},
    "drw.p.disk_io": {
        "zh": "活跃 {act:.0f}% · R {r} ({ri} IOPS) · W {w} ({wi} IOPS) · {lat:.1f}ms",
        "en": "Act {act:.0f}% · R {r} ({ri} IOPS) · W {w} ({wi} IOPS) · {lat:.1f}ms",
    },
    "drw.p.net_tot_ping": {
        "zh": "累计 ↓{rx:.2f}G ↑{tx:.2f}G · TCP {tcp} / UDP {udp} · Ping {ping:.0f}ms",
        "en": "Tot ↓{rx:.2f}G ↑{tx:.2f}G · TCP {tcp} / UDP {udp} · Ping {ping:.0f}ms",
    },
    "drw.p.net_tot": {
        "zh": "累计 ↓{rx:.2f}G ↑{tx:.2f}G · TCP {tcp} / UDP {udp}",
        "en": "Tot ↓{rx:.2f}G ↑{tx:.2f}G · TCP {tcp} / UDP {udp}",
    },

    # Mode D: Gauges
    "gauges.trend": {"zh": "实时核心趋势", "en": "Live Telemetry Trend"},
    "gauges.disk": {"zh": "● NVMe 磁盘", "en": "● NVMe Storage"},
    "gauges.disk_sub": {"zh": "活跃 {act:.0f}% · {lat:.1f}ms · {iops} IOPS", "en": "Act {act:.0f}% · {lat:.1f}ms · {iops} IOPS"},
    "gauges.net_tot": {"zh": "累计 ↓{rx:.1f}G ↑{tx:.1f}G", "en": "Tot ↓{rx:.1f}G ↑{tx:.1f}G"},
    "gauges.top3": {"zh": "● Top 3 热点进程", "en": "● Top 3 Processes"},
    "gauges.foot": {"zh": "运行 {up} · {procs} 进程", "en": "Up {up} · {procs} procs"},
    "gauges.ram_foot": {"zh": "缓存 {stby:.1f}G · 提交 {com:.0f}G", "en": "Stby {stby:.1f}G · Com {com:.0f}G"},
    "gauges.shared": {"zh": "共享 {gb:.1f}G", "en": "Shared {gb:.1f}G"},

    # Mode E: Tactical HUD
    "hud.to_horiz": {"zh": "切横条", "en": "Strip"},
    "hud.to_vert": {"zh": "切竖版", "en": "Corner"},
    "hud.ram2": {"zh": "缓存 {stby:.1f}G · 提交 {com:.0f}G", "en": "Stby {stby:.1f}G · Com {com:.0f}G"},
    "hud.shared": {"zh": "共享显存 {gb:.2f} GB", "en": "Shared VRAM {gb:.2f} GB"},

    # Mode F: Kitty Dynamic Island
    "isl.init": {"zh": "小猫正在巡逻系统状态…", "en": "Kitty patrolling system vitals..."},
    "isl.tip_exp": {"zh": "展开/收起灵动岛详情 (快捷键 M)", "en": "Expand/collapse island (Key M)"},
    "isl.curve": {"zh": "核心活力曲线", "en": "Core Activity Curve"},
    "isl.ram": {"zh": "内存", "en": "RAM"},
    "isl.vram": {"zh": "显存", "en": "VRAM"},
    "isl.top3": {"zh": "最忙的 3 个小进程", "en": "Top 3 Busy Processes"},
    "isl.shared": {"zh": "共享 {gb:.2f} GB", "en": "Shared {gb:.2f} GB"},
    "isl.mood.hot": {"zh": "有点烫啦 ({temp}) · 注意散热哦!", "en": "Getting toasty ({temp}) · Watch temps!"},
    "isl.mood.gpu": {"zh": "显卡火力全开 ({pct:.0f}%) · 冲鸭!", "en": "GPU full throttle ({pct:.0f}%) · Go!"},
    "isl.mood.cpu": {"zh": "核心狂奔中 ({pct:.0f}%) · 努力干活!", "en": "Cores sprinting ({pct:.0f}%) · Busy!"},
    "isl.mood.idle": {"zh": "惬意摸鱼中 · 核心凉爽 {temp}", "en": "Cozy idle · Cool {temp}"},
    "isl.mood.active": {"zh": "轻快运转中 · {ghz:.1f} GHz", "en": "Cruising smoothly · {ghz:.1f} GHz"},
    "isl.pet.0": {"zh": "喵呜~ 谢谢摸头 ♥", "en": "Meow~ Thanks for the pets ♥"},
    "isl.pet.1": {"zh": "呼噜呼噜… 运行顺滑 ♥", "en": "Purr~ Running silky smooth ♥"},
    "isl.pet.2": {"zh": "贴贴！状态一切正常 ♥", "en": "Snuggle! All systems nominal ♥"},
    "isl.pet.3": {"zh": "已经摸了 {n} 次啦 ♥", "en": "Petted {n} times already ♥"},
}


def get_lang() -> str:
    return _LANG


def set_lang(lang: str) -> str:
    global _LANG
    _LANG = "en" if str(lang).lower().startswith("en") else "zh"
    return _LANG


def tr(key: str, **kwargs) -> str:
    entry = STRINGS.get(key)
    if entry is None:
        return key
    text = entry.get(_LANG) or entry.get("zh") or key
    if kwargs:
        try:
            return text.format(**kwargs)
        except Exception:
            return text
    return text
