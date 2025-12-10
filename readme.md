# 🛡️ NetGuard (网络哨兵)

> A lightweight, transparent desktop monitor with military-grade network control.  
> 一个轻量级、透明的桌面悬浮监控条，拥有硬核的底层网络控制能力。

![Python](https://img.shields.io/badge/Python-3.8%2B-blue) ![Platform](https://img.shields.io/badge/Platform-Win7%2F10%2F11-0078D6) ![License](https://img.shields.io/badge/License-MIT-green)

**[English](#english) | [中文](#chinese)**

---

<a name="english"></a>
## 🇬🇧 English Description

**NetGuard** is not just another system monitor. It is a "Task Manager Lite" designed for power users who want instant control over their network traffic.

Born from the nostalgia of classic desktop widgets, NetGuard combines a sleek, transparent UI with powerful **Windows Firewall integration**. It allows you to monitor real-time network speed, CPU, and RAM usage, and **block internet access for any process** with a single click.

### ✨ Key Features v1.0

*   **🎨 True Transparency**:
    *   **Retro Black Glass**: Classic semi-transparent black theme.
    *   **System Integration**: Uses DWM Aero Glass on **Windows 7** and Acrylic style on **Windows 10/11**.
*   **🖱️ Frictionless Interaction**:
    *   **Hover to Expand**: Simply hover over the network speed area to reveal the process list.
    *   **Smart Pinning**: Pin the popup window to keep it open for detailed monitoring.
    *   **Drag & Drop**: Move the popup window anywhere on your screen.
*   **🚫 "Soft Block" Technology**:
    *   **Firewall Based**: Blocks app internet access by creating native Windows Firewall rules. No process killing required.
    *   **Persistent**: Rules remain active even after a reboot until you click "Resume".
    *   **One-Click Toggle**: Switch between "Block" and "Allow" instantly.
*   **📊 Smart Process List**:
    *   **IO Speed Monitoring**: Displays real-time I/O activity for each process.
    *   **Smart Sorting**: Sort by IO Activity, Connection Count, or Name.
    *   **Stable Refresh**: List updates values in-place without annoying jumping/reordering while you are trying to click.
*   **🛠️ Utility Tools**:
    *   **Open Location**: Jump to the exe file folder.
    *   **Rule Details**: View raw firewall rule names and paths.
    *   **One-Click Cleanup**: Safely remove all firewall rules created by NetGuard.

### 🚀 Usage

1.  **Run as Administrator**: This is required to modify Firewall rules.
2.  **Monitor**: Keep an eye on the floating bar at the bottom of your screen.
3.  **Control**:
    *   **Hover** over the network speed text to see who is using bandwidth.
    *   Click **"禁止联网" (Block)** to cut off internet for a specific app.
    *   Click **"结束进程" (Kill)** to terminate a frozen app.

---

<a name="chinese"></a>
## 🇨🇳 中文介绍

**NetGuard (网络哨兵)** 不仅仅是一个系统监控条。它是为极客设计的“轻量级任务管理器”，让你拥有对电脑网络的绝对控制权。

NetGuard 复刻了经典安全软件的悬浮窗体验，结合了现代化的 **Windows 防火墙底层控制**。它不仅能看网速、CPU 和内存，还能**一键切断**任何流氓软件的网络连接。

### ✨ v1.0 核心功能

*   **🎨 极致透明 UI**:
    *   **经典黑透皮肤**: 回归最耐看的黑色半透明风格，高对比度文字。
    *   **全系统兼容**: **Win7** 下自动开启 Aero 毛玻璃特效，**Win10/11** 下使用亚克力磨砂质感。
*   **🖱️ 丝滑交互**:
    *   **悬停即现**: 鼠标悬停在网速区域，自动弹出详细进程列表，无需点击。
    *   **智能钉住**: 点击右上角 📌 按钮，将窗口钉在桌面，方便长时间挂机监控。
    *   **随意拖动**: 弹出窗口支持拖拽，想放哪里放哪里。
*   **🚫 "软断网" 黑科技**:
    *   **防火墙接管**: 通过添加底层防火墙出站规则来实现断网。程序不退出，但发不出任何数据包。
    *   **永久生效**: 规则写入系统，重启电脑依然有效，直到你点击“恢复联网”。
    *   **秒级开关**: 点击按钮立刻生效，对付后台偷跑流量的“毒瘤”极其有效。
*   **📊 智能进程列表**:
    *   **IO 活跃度**: 实时显示每个进程的 IO 读写速度（近似网速）。
    *   **防乱跳设计**: 列表刷新时保持行位置不动，防止误触，指哪打哪。
    *   **多维排序**: 支持按 IO 速度、连接数、名称排序。
*   **🛠️ 贴心工具**:
    *   **一键定位**: 点击 📂 按钮，直接打开程序所在的文件夹。
    *   **规则详情**: 查看底层的防火墙规则名称和路径。
    *   **一键清除**: 提供了“后悔药”功能，一键撤销本软件添加的所有拦截规则。

### 🚀 使用指南

1.  **管理员运行**: 必须以**管理员身份**运行软件，否则无法操作防火墙。
2.  **日常监控**: 软件默认位于屏幕底部中央，不遮挡视线。
3.  **操作演示**:
    *   发现网速异常 -> 鼠标悬停查看列表。
    *   找到占用带宽的程序 -> 点击 **[禁止联网]**。
    *   世界清静了。

---

### 📦 依赖与构建

*   **Requirements**: Python 3.8+ (Win7 建议使用 Python 3.8)
*   **Libraries**: `pip install psutil PyQt5`
*   **Build EXE**:
    ```bash
    pyinstaller -F -w --uac-admin --clean NetGuard.py
    ```

---

Made by **b站up主: 道系青年Lee**

## ☕ Support Me (请我喝咖啡)

If this app helps you become a better version of yourself, you can buy me a coffee to keep my keyboard firing!  
如果这个 App 帮到了你，或者你喜欢我的开发理念，欢迎打赏支持，让我敲代码的手速更快一点！

<p align="center">
  <img src="static/reward.jpg" width="200" alt="Alipay Reward Code" />
</p>

> **Note**: This is purely voluntary. The App will always be free and open source.  
> **注**：打赏纯属自愿。App 永远免费开源，绝无付费墙。