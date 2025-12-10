import sys
import psutil
import platform
import subprocess
import os
import ctypes
from ctypes import windll, byref, c_int, Structure

from PyQt5.QtWidgets import (QApplication, QMainWindow, QLabel, QHBoxLayout, 
                             QWidget, QProgressBar, QMenu, QAction, 
                             QMessageBox, QVBoxLayout, QTableWidget, 
                             QDialog, QPushButton, QHeaderView, QComboBox, QToolButton)
from PyQt5.QtCore import Qt, QTimer, QPoint, QEvent
from PyQt5.QtGui import QFont, QColor, QCursor

# ==========================================
# 1. 核心：防火墙管理器
# ==========================================
class FirewallManager:
    def __init__(self):
        self.prefix = "NetGuard_Block_"

    def _run(self, args):
        startupinfo = subprocess.STARTUPINFO()
        startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        try:
            subprocess.run(args, startupinfo=startupinfo, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return True
        except:
            return False

    def get_rule_name(self, exe_path):
        return f"{self.prefix}{os.path.basename(exe_path)}"

    def is_blocked(self, exe_path):
        if not exe_path: return False
        rule_name = self.get_rule_name(exe_path)
        cmd = ["netsh", "advfirewall", "firewall", "show", "rule", f"name={rule_name}", "dir=out"]
        return self._run(cmd)

    def block_app(self, exe_path):
        if not exe_path: return False
        rule_name = self.get_rule_name(exe_path)
        self.unblock_app(exe_path)
        cmd = ["netsh", "advfirewall", "firewall", "add", "rule", f"name={rule_name}", "dir=out", "action=block", f"program={exe_path}", "enable=yes"]
        return self._run(cmd)

    def unblock_app(self, exe_path):
        if not exe_path: return False
        rule_name = self.get_rule_name(exe_path)
        cmd = ["netsh", "advfirewall", "firewall", "delete", "rule", f"name={rule_name}"]
        return self._run(cmd)

    def open_system_firewall(self):
        try: subprocess.Popen("wf.msc", shell=True)
        except: pass

    def clear_all_rules_logic(self, known_paths=None):
        try:
            ps_cmd = f"Remove-NetFirewallRule -DisplayName '{self.prefix}*'"
            subprocess.run(["powershell", "-Command", ps_cmd], 
                           creationflags=subprocess.CREATE_NO_WINDOW, check=True)
            return True, "成功：已清除所有由 [NetGuard] 添加的规则。"
        except:
            count = 0
            if known_paths:
                for path in known_paths:
                    if self.unblock_app(path): count += 1
            return True, f"兼容模式：已针对列表中 {count} 个程序执行解封。"

# ==========================================
# 2. Win7 透明修复
# ==========================================
try:
    class MARGINS(Structure):
        _fields_ = [("cxLeftWidth", c_int), ("cxRightWidth", c_int), ("cyTopHeight", c_int), ("cyBottomHeight", c_int)]
    def extend_frame_into_client_area(hwnd):
        margins = MARGINS(-1, -1, -1, -1)
        windll.dwmapi.DwmExtendFrameIntoClientArea(hwnd, byref(margins))
except:
    def extend_frame_into_client_area(hwnd): pass

# ==========================================
# 3. 详情弹窗
# ==========================================
class RuleDetailDialog(QDialog):
    def __init__(self, name, exe_path, is_blocked, parent=None):
        super().__init__(parent, Qt.Popup) 
        self.setStyleSheet("background-color: #1a1a1a; color: white; border: 1px solid #444;")
        self.resize(500, 240)
        layout = QVBoxLayout(self)
        title = QLabel("🛡️ 规则详情")
        title.setStyleSheet("font-weight: bold; font-size: 11pt; color: #00FF00; margin-bottom: 5px;")
        layout.addWidget(title)
        
        def add_row(label, val):
            l = QLabel(f"<b>{label}:</b> <span style='color:#DDD'>{val}</span>")
            l.setWordWrap(True)
            l.setTextInteractionFlags(Qt.TextSelectableByMouse)
            layout.addWidget(l)

        add_row("程序名称", name)
        add_row("执行路径", exe_path)
        add_row("规则名称", f"NetGuard_Block_{os.path.basename(exe_path)}")
        status = "<span style='color:#FF4444'>🚫 已禁止联网</span>" if is_blocked else "<span style='color:#44FF44'>✅ 正常联网中</span>"
        add_row("当前状态", status)
        layout.addStretch()

# ==========================================
# 4. 列表行控件
# ==========================================
class ProcessRowWidget(QWidget):
    def __init__(self, pid, name, exe_path, count, io_speed, fw_mgr, parent_table):
        super().__init__()
        self.pid = pid
        self.name = name
        self.exe_path = exe_path
        self.fw = fw_mgr
        self.is_blocked = self.fw.is_blocked(self.exe_path)
        
        layout = QHBoxLayout(self)
        layout.setContentsMargins(5, 2, 5, 2)
        layout.setSpacing(10)

        info_layout = QVBoxLayout()
        info_layout.setSpacing(2)
        
        # 保存 label 引用以便后续更新
        self.name_lbl = QLabel(f"{name} ({pid})")
        self.name_lbl.setStyleSheet("font-weight: bold; color: white; font-size: 10pt;")
        
        self.detail_lbl = QLabel("")
        self.detail_lbl.setStyleSheet("color: #AAA; font-size: 9pt;")
        self.update_stats(count, io_speed)
        
        info_layout.addWidget(self.name_lbl)
        info_layout.addWidget(self.detail_lbl)
        layout.addLayout(info_layout, stretch=1)

        self.btn_toggle = QPushButton()
        self.btn_toggle.setFixedSize(70, 26)
        self.btn_toggle.clicked.connect(self.on_toggle)
        self.update_btn_style()
        layout.addWidget(self.btn_toggle)

        self.btn_kill = QPushButton("结束进程")
        self.btn_kill.setFixedSize(70, 26)
        self.btn_kill.setStyleSheet("QPushButton{background:#d32f2f; color:white; border-radius:3px; font-weight:bold;} QPushButton:hover{background:#b71c1c;}")
        self.btn_kill.clicked.connect(self.kill_proc)
        layout.addWidget(self.btn_kill)

        self.btn_rule = QPushButton("查看规则")
        self.btn_rule.setFixedSize(60, 26)
        self.btn_rule.setStyleSheet("QPushButton{background:#444; color:#CCC; border-radius:3px;} QPushButton:hover{background:#555; color:white;}")
        self.btn_rule.clicked.connect(self.show_detail)
        layout.addWidget(self.btn_rule)
        
        self.btn_open = QPushButton("📂")
        self.btn_open.setFixedSize(26, 26)
        self.btn_open.setToolTip("打开文件所在位置")
        self.btn_open.setStyleSheet("QPushButton{background:transparent; border:1px solid #555; color:#CCC; border-radius:3px;} QPushButton:hover{background:#555; color:white;}")
        self.btn_open.clicked.connect(self.open_folder)
        layout.addWidget(self.btn_open)

    def update_stats(self, count, io_speed):
        spd_str = f"{io_speed/1024:.1f} KB/s" if io_speed < 1024*1024 else f"{io_speed/1024/1024:.1f} MB/s"
        if io_speed == 0: spd_str = "0"
        self.detail_lbl.setText(f"IO活跃: {spd_str}  |  连接: {count}")

    def update_btn_style(self):
        if self.is_blocked:
            self.btn_toggle.setText("恢复联网")
            self.btn_toggle.setStyleSheet("QPushButton{background:#2E7D32; color:white; border-radius:3px; font-weight:bold;} QPushButton:hover{background:#1B5E20;}")
        else:
            self.btn_toggle.setText("禁止联网")
            self.btn_toggle.setStyleSheet("QPushButton{background:#E64A19; color:white; border-radius:3px; font-weight:bold;} QPushButton:hover{background:#BF360C;}")

    def on_toggle(self):
        if not self.exe_path: return
        
        # 1. 增加确认弹窗
        action_str = "恢复联网" if self.is_blocked else "禁止联网"
        warn_str = "该程序将立刻无法访问网络，可能导致掉线或下载中断。" if not self.is_blocked else "该程序将恢复网络连接。"
        
        reply = QMessageBox.question(self.window(), "确认操作", 
                                     f"确定要对 [{self.name}] 执行 [{action_str}] 吗？\n\n{warn_str}", 
                                     QMessageBox.Yes | QMessageBox.No)
        
        if reply != QMessageBox.Yes:
            return

        if self.is_blocked:
            if self.fw.unblock_app(self.exe_path): self.is_blocked = False
        else:
            if self.fw.block_app(self.exe_path): self.is_blocked = True
        self.update_btn_style()

    def show_detail(self):
        dlg = RuleDetailDialog(self.name, self.exe_path, self.is_blocked, self.window())
        dlg.move(QCursor.pos())
        dlg.exec_()

    def kill_proc(self):
        reply = QMessageBox.question(self.window(), "确认", f"确定要结束 {self.name} 吗？", QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            try: psutil.Process(self.pid).kill()
            except: pass

    def open_folder(self):
        if self.exe_path:
            cmd = f'explorer /select,"{self.exe_path}"'
            subprocess.Popen(cmd)

# ==========================================
# 5. 管理列表窗口
# ==========================================
class NetManagerWindow(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.fw = FirewallManager()
        self.setFixedSize(620, 500)
        self.setStyleSheet("background-color: #1a1a1a; border: 1px solid #444;")
        self.prev_io_data = {} 
        self.collected_paths = set()
        self.is_pinned = False 
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # --- 顶部工具栏 ---
        toolbar = QWidget()
        toolbar.setStyleSheet("background-color: #252525; border-bottom: 1px solid #444;")
        tb_layout = QHBoxLayout(toolbar)
        
        title = QLabel("网络进程管理")
        title.setStyleSheet("color: #00FF00; font-weight: bold; font-size: 10pt;")
        tb_layout.addWidget(title)
        
        # 排序
        self.sort_combo = QComboBox()
        self.sort_combo.addItems(["按 IO活跃度 排序", "按 连接数 排序", "按 名称 排序"])
        self.sort_combo.setStyleSheet("""
            QComboBox { background: #333; color: white; border: 1px solid #555; padding: 2px; }
            QComboBox::drop-down { border: none; }
            QComboBox QAbstractItemView { background-color: #333; color: white; selection-background-color: #555; }
        """)
        # 切换排序时强制刷新
        self.sort_combo.currentIndexChanged.connect(lambda: self.refresh_list(force=True, sort_changed=True))
        tb_layout.addWidget(self.sort_combo)
        
        tb_layout.addStretch()
        
        btn_style = "QPushButton{background:#444; color:white; border:none; padding:4px 8px; border-radius:3px;} QPushButton:hover{background:#555;}"
        
        # 一键清除
        btn_clear = QPushButton("🧹 一键清除规则")
        btn_clear.clicked.connect(self.clear_rules_action)
        btn_clear.setStyleSheet(btn_style)
        tb_layout.addWidget(btn_clear)

        # 系统防火墙
        btn_sys = QPushButton("🛡️ 系统防火墙")
        btn_sys.clicked.connect(self.fw.open_system_firewall)
        btn_sys.setStyleSheet(btn_style)
        tb_layout.addWidget(btn_sys)

        # 关于按钮
        btn_about = QPushButton("关于")
        btn_about.clicked.connect(self.show_about)
        btn_about.setStyleSheet(btn_style)
        tb_layout.addWidget(btn_about)

        tb_layout.addSpacing(10)

        # 钉住按钮
        self.btn_pin = QPushButton("📌")
        self.btn_pin.setFixedSize(30, 24)
        self.btn_pin.setToolTip("钉住窗口 (保持常驻不自动关闭)")
        self.btn_pin.clicked.connect(self.toggle_pin)
        self.update_pin_style()
        tb_layout.addWidget(self.btn_pin)

        # 关闭按钮
        btn_close = QPushButton("✖")
        btn_close.setFixedSize(30, 24)
        btn_close.setToolTip("关闭窗口")
        btn_close.setStyleSheet("QPushButton{background:transparent; color:#AAA; border:none; font-weight:bold;} QPushButton:hover{background:#d32f2f; color:white;}")
        btn_close.clicked.connect(self.hide)
        tb_layout.addWidget(btn_close)
        
        layout.addWidget(toolbar)

        self.table = QTableWidget()
        self.table.setColumnCount(1)
        self.table.horizontalHeader().setVisible(False)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.table.setStyleSheet("QTableWidget { border: none; background-color: #1a1a1a; }")
        layout.addWidget(self.table)
        
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh_list)
        self.current_pids = [] # 记录当前列表顺序

    def showEvent(self, event):
        self.prev_io_data = {} 
        self.refresh_list(force=True, sort_changed=True)
        self.timer.start(2000) 

    def hideEvent(self, event):
        self.timer.stop()

    def show_about(self):
        QMessageBox.about(self, "关于本软件", "NetGuard v1.0\n\n一款轻量级网络监控与防火墙控制工具。\n\n作者：b站up主  道系青年Lee")

    def toggle_pin(self):
        self.is_pinned = not self.is_pinned
        self.update_pin_style()

    def update_pin_style(self):
        if self.is_pinned:
            self.btn_pin.setStyleSheet("QPushButton{background:#2E7D32; color:white; border:none; border-radius:3px;}") 
        else:
            self.btn_pin.setStyleSheet("QPushButton{background:#444; color:#AAA; border:none; border-radius:3px;} QPushButton:hover{color:white;}")

    def clear_rules_action(self):
        info = QMessageBox(self)
        info.setWindowTitle("功能说明")
        info.setText("此功能将删除所有由 [NetGuard] 添加的防火墙拦截规则。\n\n(前缀为 'NetGuard_' 的规则)\n这不会影响您系统中的其他防火墙设置。")
        info.setIcon(QMessageBox.Information)
        ok_btn = info.addButton(QMessageBox.Ok)
        ok_btn.setText("下一步")
        info.exec_()

        reply = QMessageBox.question(self, "严重警告", "是否确认清除？\n\n注意：被本软件禁止联网的所有程序将立刻恢复网络！", 
                                     QMessageBox.Yes | QMessageBox.No)
        
        if reply == QMessageBox.Yes:
            success, msg = self.fw.clear_all_rules_logic(self.collected_paths)
            QMessageBox.information(self, "操作结果", msg)
            self.refresh_list(force=True, sort_changed=True)

    def refresh_list(self, force=False, sort_changed=False):
        # 收集新数据
        new_data = {} # {pid: {data}}
        try:
            net_pids = set()
            for conn in psutil.net_connections(kind='inet'):
                if conn.status == 'ESTABLISHED' and conn.pid:
                    net_pids.add(conn.pid)
            
            for pid in net_pids:
                try:
                    p = psutil.Process(pid)
                    conns = len([c for c in p.net_connections() if c.status == 'ESTABLISHED'])
                    
                    io_speed = 0
                    try:
                        io = p.io_counters()
                        total_bytes = io.read_bytes + io.write_bytes
                        if pid in self.prev_io_data:
                            prev_bytes = self.prev_io_data[pid]
                            io_speed = total_bytes - prev_bytes
                            if io_speed < 0: io_speed = 0
                        self.prev_io_data[pid] = total_bytes
                    except: pass
                    
                    exe_path = p.exe()
                    if exe_path: self.collected_paths.add(exe_path)

                    new_data[pid] = {'pid': pid, 'name': p.name(), 'exe': exe_path, 'count': conns, 'speed': io_speed}
                except: continue
        except: pass

        # 核心修复逻辑：防跳动
        # 如果不是强制重排(如切换排序方式)，则尽量保持原有列表结构
        
        current_pid_set = set(new_data.keys())
        old_pid_set = set(self.current_pids)
        
        # 1. 如果有新进程 or 有进程消失 or 强制排序 -> 全量重排重绘
        if sort_changed or (current_pid_set != old_pid_set):
            procs = list(new_data.values())
            sort_idx = self.sort_combo.currentIndex()
            if sort_idx == 0: procs.sort(key=lambda x: x['speed'], reverse=True)
            elif sort_idx == 1: procs.sort(key=lambda x: x['count'], reverse=True)
            else: procs.sort(key=lambda x: x['name'].lower())
            
            self.table.setRowCount(0)
            self.current_pids = []
            for item in procs:
                row = self.table.rowCount()
                self.table.insertRow(row)
                widget = ProcessRowWidget(item['pid'], item['name'], item['exe'], item['count'], item['speed'], self.fw, self.table)
                self.table.setCellWidget(row, 0, widget)
                self.table.setRowHeight(row, 50)
                self.current_pids.append(item['pid'])
        else:
            # 2. 列表结构没变，只更新数值，不改变行位置！
            # 遍历当前表格行，更新数据
            for row in range(self.table.rowCount()):
                widget = self.table.cellWidget(row, 0)
                if widget and widget.pid in new_data:
                    d = new_data[widget.pid]
                    widget.update_stats(d['count'], d['speed'])

    # ============================
    # 窗口拖动逻辑
    # ============================
    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton: self.old_pos = e.globalPos()
    def mouseMoveEvent(self, e):
        if getattr(self, 'old_pos', None):
            self.move(self.pos() + e.globalPos() - self.old_pos)
            self.old_pos = e.globalPos()
    def mouseReleaseEvent(self, e): self.old_pos = None

# ==========================================
# 6. 主悬浮气泡
# ==========================================
class FloatingBubble(QMainWindow):
    def __init__(self):
        super().__init__()
        self.manager = NetManagerWindow() 
        self.init_ui()
        self.init_metrics()
        
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_metrics)
        self.timer.start(1000)
        
        # 延迟关闭定时器 (0.8秒)
        self.hide_timer = QTimer()
        self.hide_timer.setInterval(800) # 800ms 容错时间
        self.hide_timer.setSingleShot(True)
        self.hide_timer.timeout.connect(self.real_hide_manager)

        self.check_timer = QTimer()
        self.check_timer.setInterval(200)
        self.check_timer.timeout.connect(self.check_hover_state)
        self.check_timer.start()
        
        self.is_hovering_bubble = False

    def init_ui(self):
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        
        if platform.release() == "7":
            self.setStyleSheet("background: black;") 
            extend_frame_into_client_area(int(self.winId()))
        else:
            self.setStyleSheet("background: rgba(0, 0, 0, 180); border-radius: 4px;")
            
        self.setGeometry(100, 100, 320, 26) 
        
        # 初始位置：屏幕底部中央
        screen = QApplication.primaryScreen().geometry()
        x = (screen.width() - 320) // 2
        y = screen.height() - 80 
        self.move(x, y)
        
        central = QWidget()
        self.setCentralWidget(central)
        layout = QHBoxLayout(central)
        layout.setContentsMargins(5, 0, 5, 0)
        layout.setSpacing(2) 
        
        lbl_style = "color: white; font-weight: bold; font-size: 8pt; background: transparent;"
        
        layout.addWidget(QLabel("内存:", styleSheet=lbl_style))
        self.mem_bar = self.create_bar()
        layout.addWidget(self.mem_bar)
        
        layout.addSpacing(5)
        
        layout.addWidget(QLabel("网络:", styleSheet=lbl_style))
        self.net_lbl = QLabel("↑0 ↓0")
        self.net_lbl.setFixedSize(100, 20)
        self.net_lbl.setAlignment(Qt.AlignCenter)
        self.net_lbl.setStyleSheet("""
            QLabel { color: #00FF00; font-weight: bold; background: transparent; 
            border: 1px solid #444; border-radius: 2px; } 
            QLabel:hover { background: #333; }
        """)
        self.net_lbl.setCursor(Qt.PointingHandCursor)
        self.net_lbl.installEventFilter(self)
        layout.addWidget(self.net_lbl)
        
        layout.addSpacing(5)
        
        layout.addWidget(QLabel("CPU:", styleSheet=lbl_style))
        self.cpu_bar = self.create_bar()
        layout.addWidget(self.cpu_bar)
        
        self.setWindowOpacity(1.0)
        
        self.setStyleSheet(self.styleSheet() + """
            QMessageBox { background-color: #333; }
            QMessageBox QLabel { color: white; font-size: 11pt; }
            QMessageBox QPushButton {
                background-color: #555;
                color: white;
                border: 1px solid #777;
                border-radius: 3px;
                padding: 6px 12px;
                min-width: 80px;
                min-height: 25px;
                font-size: 10pt;
            }
            QMessageBox QPushButton:hover { background-color: #666; }
            QMessageBox QPushButton:pressed { background-color: #444; }
        """)

    def create_bar(self):
        b = QProgressBar()
        b.setFixedSize(50, 14)
        b.setStyleSheet("""
            QProgressBar{background:#333; border:none; border-radius:2px; color: white; text-align: center; font-size: 9px;} 
            QProgressBar::chunk{background:#4CAF50; border-radius:2px;}
        """)
        b.setTextVisible(True) 
        b.setFormat("%p%") 
        return b

    def eventFilter(self, obj, event):
        if obj == self.net_lbl:
            if event.type() == QEvent.Enter:
                self.is_hovering_bubble = True
                QTimer.singleShot(250, self.try_show_manager)
            elif event.type() == QEvent.Leave:
                self.is_hovering_bubble = False
            elif event.type() == QEvent.MouseButtonPress:
                self.show_manager()
        return super().eventFilter(obj, event)

    def try_show_manager(self):
        if self.is_hovering_bubble: self.show_manager()

    def show_manager(self):
        if self.manager.isVisible(): return
        # 停止隐藏倒计时
        self.hide_timer.stop()
        
        bubble_geo = self.geometry()
        x = bubble_geo.x() + (bubble_geo.width() - self.manager.width()) // 2
        y = bubble_geo.y() - self.manager.height() - 5
        if x < 0: x = 0
        if y < 0: y = bubble_geo.y() + bubble_geo.height() + 5
        self.manager.move(x, y)
        self.manager.show()

    def check_hover_state(self):
        # 状态检查逻辑优化
        if not self.manager.isVisible(): return
        if self.manager.is_pinned: 
            self.hide_timer.stop()
            return
        
        on_bubble = self.geometry().contains(QCursor.pos())
        on_manager = self.manager.geometry().contains(QCursor.pos())

        if on_bubble or on_manager:
            # 只要鼠标在任何一个上面，就停止倒计时
            self.hide_timer.stop()
        else:
            # 鼠标都离开了，且没有开始倒计时，则启动
            if not self.hide_timer.isActive():
                self.hide_timer.start()

    def real_hide_manager(self):
        # 真正执行隐藏
        self.manager.hide()

    def init_metrics(self):
        self.old_io = psutil.net_io_counters()

    def update_metrics(self):
        self.mem_bar.setValue(int(psutil.virtual_memory().percent))
        self.cpu_bar.setValue(int(psutil.cpu_percent()))
        new_io = psutil.net_io_counters()
        sent = (new_io.bytes_sent - self.old_io.bytes_sent) / 1024
        recv = (new_io.bytes_recv - self.old_io.bytes_recv) / 1024
        self.old_io = new_io
        def fmt(n): return f"{n/1024:.1f}M" if n>1024 else f"{n:.0f}K"
        self.net_lbl.setText(f"↑{fmt(sent)} ↓{fmt(recv)}")

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton: self.old_pos = e.globalPos()
        elif e.button() == Qt.RightButton:
            menu = QMenu()
            menu.setStyleSheet("QMenu{background:#222; color:white; border:1px solid #444;} QMenu::item:selected{background:#444;}")
            quit_act = menu.addAction("退出程序")
            if menu.exec_(QCursor.pos()) == quit_act:
                self.close()

    def mouseMoveEvent(self, e):
        if getattr(self, 'old_pos', None):
            self.move(self.pos() + e.globalPos() - self.old_pos)
            self.old_pos = e.globalPos()
    
    def mouseReleaseEvent(self, e): self.old_pos = None

if __name__ == "__main__":
    if not windll.shell32.IsUserAnAdmin():
        ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, " ".join(sys.argv), None, 1)
        sys.exit()

    app = QApplication(sys.argv)
    
    # 样式修正
    app.setStyleSheet("""
        QMessageBox { background-color: #333; }
        QMessageBox QLabel { color: white; font-size: 11pt; }
        QMessageBox QPushButton {
            background-color: #555;
            color: white;
            border: 1px solid #777;
            border-radius: 3px;
            padding: 6px 12px;
            min-width: 80px;
            min-height: 25px;
            font-size: 10pt;
        }
        QMessageBox QPushButton:hover { background-color: #666; }
        QMessageBox QPushButton:pressed { background-color: #444; }
    """)

    win = FloatingBubble()
    win.show()
    sys.exit(app.exec_())