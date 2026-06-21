#!/usr/bin/env python3
"""
Reasonix Agent Monitor v3 - 悬浮窗 + 系统托盘
每个 session 一个图标，思考中闪烁（0.5s 显示 / 0.5s 隐藏）
"""

import json
import os
import sys
import io
import glob
import time
import threading
import psutil
import tkinter as tk
from datetime import datetime
from pathlib import Path

os.chdir(os.path.dirname(os.path.abspath(__file__)))

if sys.platform == 'win32' and hasattr(sys.stdout, 'buffer'):
    try:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')
    except:
        pass

try:
    import pystray
    from pystray import MenuItem, Icon
    from PIL import Image, ImageDraw, ImageFont
except ImportError as e:
    print(f"错误: 缺少依赖库 - {e}")
    print("请运行: pip install -r requirements.txt")
    sys.exit(1)


# ============================================================
#  SessionInfo
# ============================================================
class SessionInfo:
    def __init__(self):
        self.project = ""
        self.project_path = ""
        self.process_cwd = ""
        self.model = ""
        self.status = "idle"
        self.last_active = ""
        self.age_seconds = 0
        self.jsonl_size = 0
        self.user_prompt = ""


# ============================================================
#  SessionMonitor
# ============================================================
class SessionMonitor:
    def __init__(self, config_path="config.json"):
        self.config = self._load_config(config_path)
        self.sessions = []
        self.last_update = 0
        self.lock = threading.Lock()
        self.size_snapshots = {}

    @staticmethod
    def _load_config(path):
        try:
            with open(path, 'r', encoding='utf-8') as f:
                cfg = json.load(f)
            cfg['session_paths'] = [
                os.path.expandvars(os.path.expanduser(p))
                for p in cfg.get('session_paths', [])
            ]
            return cfg
        except Exception:
            return {
                "refresh_interval": 2,
                "thinking_timeout": 8,
                "active_timeout": 300,
                "session_paths": [
                    os.path.expandvars("%APPDATA%/reasonix/projects")
                ]
            }

    @staticmethod
    def _decode_project_name(folder_name):
        parts = folder_name.split('-')
        if len(parts) <= 3:
            return folder_name
        for i, p in enumerate(parts):
            if p in ('C', '') and i < 2:
                continue
            if p.isdigit() and len(p) >= 4:
                return '-'.join(parts[i + 1:])
        return '-'.join(parts[3:])

    def _get_reasonix_process_cwds(self):
        cwd_map = {}
        projects_dir = os.path.join(
            os.path.expandvars("%APPDATA%"), "reasonix", "projects"
        )
        if not os.path.exists(projects_dir):
            return cwd_map
        folder_to_decoded = {}
        for folder in os.listdir(projects_dir):
            if os.path.isdir(os.path.join(projects_dir, folder)):
                parts = folder.split('-', 1)
                if len(parts) >= 2 and len(parts[0]) == 1:
                    decoded = parts[0] + ':\\' + parts[1].replace('-', '\\')
                    folder_to_decoded[folder] = decoded
        for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
            try:
                info = proc.info
                cmd = ' '.join(info.get('cmdline') or [])
                name = info.get('name', '')
                if 'reasonix' not in cmd.lower() and 'reasonix' not in name.lower():
                    continue
                try:
                    cwd = proc.cwd()
                except Exception:
                    continue
                if not cwd or cwd == os.path.expanduser('~'):
                    continue
                cwd_n = os.path.normcase(os.path.normpath(cwd))
                for folder, decoded in folder_to_decoded.items():
                    if cwd_n == os.path.normcase(os.path.normpath(decoded)):
                        cwd_map[folder] = cwd
                        break
            except Exception:
                continue
        return cwd_map

    @staticmethod
    def _read_last_user_prompt(path):
        try:
            last = ""
            with open(path, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        obj = json.loads(line)
                        if obj.get('role') == 'user' and obj.get('content'):
                            c = obj['content']
                            last = (c[:57] + "...") if len(c) > 60 else c
                    except Exception:
                        continue
            return last
        except Exception:
            return ""

    def scan_sessions(self):
        sessions = []
        now = time.time()
        new_snapshots = {}
        cwd_map = self._get_reasonix_process_cwds()
        tw = self.config.get('thinking_timeout', 8)
        aw = self.config.get('active_timeout', 300)
        projects_dir = os.path.join(
            os.path.expandvars("%APPDATA%"), "reasonix", "projects"
        )
        if not os.path.exists(projects_dir):
            return sessions
        for project_dir in os.listdir(projects_dir):
            sessions_dir = os.path.join(projects_dir, project_dir, "sessions")
            if not os.path.isdir(sessions_dir):
                continue
            project_display = self._decode_project_name(project_dir)
            jsonl_files = [
                f for f in glob.glob(os.path.join(sessions_dir, "*.jsonl"))
                if not f.endswith('.meta')
            ]
            for jsonl_path in jsonl_files:
                try:
                    mtime = os.path.getmtime(jsonl_path)
                    age = now - mtime
                    size = os.path.getsize(jsonl_path)
                    old_size = self.size_snapshots.get(jsonl_path, -1)
                    new_snapshots[jsonl_path] = size

                    meta_path = jsonl_path + '.meta'
                    model = "unknown"
                    if os.path.exists(meta_path):
                        try:
                            with open(meta_path, 'r', encoding='utf-8') as fp:
                                meta = json.load(fp)
                                if meta.get('model'):
                                    model = meta['model'].split('/')[-1]
                        except Exception:
                            pass
                    if model == "unknown":
                        fname = os.path.basename(jsonl_path)
                        parts = fname.replace('.jsonl', '').split('-', 3)
                        if len(parts) >= 4:
                            model = parts[3]

                    if age < tw:
                        status = "thinking"
                    elif age < aw:
                        status = "active"
                    else:
                        status = "idle"

                    user_prompt = self._read_last_user_prompt(jsonl_path)
                    tmp_files = glob.glob(os.path.join(sessions_dir, ".session.*.tmp"))

                    # 只保留最近一小时活跃的 session
                    if age > 3600:
                        continue

                    sess = SessionInfo()
                    sess.project = project_display
                    sess.project_path = os.path.join(projects_dir, project_dir)
                    sess.process_cwd = cwd_map.get(project_dir, "")
                    sess.model = model
                    sess.status = status
                    sess.last_active = datetime.fromtimestamp(mtime).strftime('%H:%M:%S')
                    sess.age_seconds = int(age)
                    sess.jsonl_size = size
                    sess.user_prompt = user_prompt
                    sessions.append(sess)
                except Exception:
                    continue
        self.size_snapshots = new_snapshots
        return sessions

    def update(self):
        with self.lock:
            self.sessions = self.scan_sessions()
            self.last_update = time.time()
        return self.sessions

    def get_summary(self):
        with self.lock:
            thinking = [s for s in self.sessions if s.status == 'thinking']
            active = [s for s in self.sessions if s.status == 'active']
            idle = [s for s in self.sessions if s.status == 'idle']
            return {
                'total': len(self.sessions),
                'thinking': len(thinking),
                'active': len(active),
                'idle': len(idle),
                'thinking_sessions': thinking,
                'active_sessions': active,
                'idle_sessions': idle,
                'all': self.sessions,
            }


# ============================================================
#  悬浮窗 UI
# ============================================================
class FloatingBar:
    """长条悬浮窗：每个 session 一个蓝色圆圈，thinking 时闪烁"""

    ICON_SIZE = 22          # 图标直径
    ROW_HEIGHT = 28         # 每行高度
    BAR_PAD_X = 10          # 左右内边距
    BAR_PAD_Y = 8           # 上下内边距
    TEXT_OFFSET = 6          # 图标和文字之间的间距
    MAX_TEXT_LEN = 35        # 项目名最大显示字符数
    BG_COLOR = "#1e1e2e"
    BORDER_COLOR = "#3b3b5c"

    # 状态颜色
    COLORS = {
        'thinking': '#0078ff',
        'active':   '#1e90dc',
        'idle':     '#4682b4',
        'error':    '#dc3232',
        'none':     '#8ca0b4',
    }

    def __init__(self, monitor):
        self.monitor = monitor
        self.root = tk.Tk()
        self.root.title("Reasonix Monitor")
        self.root.overrideredirect(True)          # 无边框
        self.root.attributes('-topmost', True)    # 置顶
        self.root.attributes('-alpha', 0.92)      # 略微透明
        self.root.configure(bg=self.BG_COLOR)

        # 拖动状态
        self._drag_data = {'x': 0, 'y': 0}

        # canvas
        self.canvas = tk.Canvas(
            self.root, bg=self.BG_COLOR,
            highlightthickness=0,
        )
        self.canvas.pack(fill=tk.BOTH, expand=True)

        # session 图标映射: {session_key: canvas_item_id}
        self._icons = {}          # key -> {'oval': id, 'text': id, 'sess': obj}
        self._flash_state = True  # 闪烁开关

        # 拖动事件
        self.canvas.bind('<Button-1>', self._on_press)
        self.canvas.bind('<B1-Motion>', self._on_drag)
        self.canvas.bind('<Button-3>', self._on_right_click)

        # 初始位置：屏幕右下角上方
        self.root.update_idletasks()
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        self.root.geometry(f"+{sw - 300}+{sh - 80}")

    # ---- 拖动 ----
    def _on_press(self, event):
        self._drag_data['x'] = event.x
        self._drag_data['y'] = event.y

    def _on_drag(self, event):
        dx = event.x - self._drag_data['x']
        dy = event.y - self._drag_data['y']
        x = self.root.winfo_x() + dx
        y = self.root.winfo_y() + dy
        self.root.geometry(f"+{x}+{y}")

    # ---- 右键菜单 ----
    def _on_right_click(self, event):
        # 找到点击了哪个图标
        clicked = self.canvas.find_closest(event.x, event.y)
        target_sess = None
        for key, info in self._icons.items():
            if clicked[0] in (info['oval'], info['text'], info['name']):
                target_sess = info['sess']
                break

        menu = tk.Menu(self.root, tearoff=0)
        if target_sess:
            name = self._display_name(target_sess)
            menu.add_command(
                label=f"[{target_sess.status}] {name}  [{target_sess.model}]",
                state='disabled'
            )
            if target_sess.process_cwd:
                menu.add_command(
                    label=f"Folder: {target_sess.process_cwd}",
                    state='disabled'
                )
            if target_sess.user_prompt:
                menu.add_command(
                    label=f"Last: {target_sess.user_prompt}",
                    state='disabled'
                )
            menu.add_separator()

        summary = self.monitor.get_summary()
        menu.add_command(
            label=f"Thinking: {summary['thinking']}  Active: {summary['active']}  Idle: {summary['idle']}",
            state='disabled'
        )
        menu.add_separator()
        menu.add_command(label="Refresh", command=lambda: self._refresh_now())
        menu.add_command(label="Quit", command=self.quit)
        menu.tk_popup(event.x_root, event.y_root)

    def _display_name(self, s):
        if s.process_cwd:
            return os.path.basename(s.process_cwd)
        return s.project

    def _refresh_now(self):
        self.monitor.update()
        self._rebuild_icons()

    # ---- 构建/更新图标 ----
    def _session_key(self, s):
        """为每个 session 生成唯一 key"""
        return s.project_path + "|" + (s.jsonl_path if hasattr(s, 'jsonl_path') else s.model + s.last_active)

    def _rebuild_icons(self):
        """根据当前 sessions 重建所有图标：每行 = 图标 + 项目名"""
        summary = self.monitor.get_summary()
        all_sessions = summary['all']

        # 按状态排序：thinking > active > idle
        order = {'thinking': 0, 'active': 1, 'idle': 2}
        all_sessions.sort(key=lambda s: (order.get(s.status, 9), -s.age_seconds))

        self.canvas.delete('all')
        self._icons.clear()

        n = max(len(all_sessions), 1)
        total_h = self.BAR_PAD_Y * 2 + n * self.ROW_HEIGHT

        # 先算最宽的文字以确定窗口宽度
        max_name_w = 0
        for sess in all_sessions:
            name = self._display_name(sess)
            if len(name) > self.MAX_TEXT_LEN:
                name = name[:self.MAX_TEXT_LEN - 1] + "…"
            # 粗略估算宽度（每个字符约 7px）
            max_name_w = max(max_name_w, len(name) * 7)
        total_w = self.BAR_PAD_X * 2 + self.ICON_SIZE + self.TEXT_OFFSET + max_name_w + 20

        y = self.BAR_PAD_Y
        r = self.ICON_SIZE // 2

        if not all_sessions:
            # 占位
            x_center = self.BAR_PAD_X + r
            y_center = y + r
            self.canvas.create_oval(
                self.BAR_PAD_X, y,
                self.BAR_PAD_X + self.ICON_SIZE, y + self.ICON_SIZE,
                fill='#3b3b5c', outline='#555577', width=1
            )
            self.canvas.create_text(
                x_center, y_center, text="—", fill='#777799', font=('Arial', 9)
            )
            self.canvas.create_text(
                self.BAR_PAD_X + self.ICON_SIZE + self.TEXT_OFFSET,
                y_center, anchor='w',
                text="No active sessions", fill='#777799', font=('Arial', 9)
            )
        else:
            for sess in all_sessions:
                color = self.COLORS.get(sess.status, self.COLORS['none'])
                x_center = self.BAR_PAD_X + r
                y_center = y + r

                # 圆形图标
                oval = self.canvas.create_oval(
                    self.BAR_PAD_X, y,
                    self.BAR_PAD_X + self.ICON_SIZE, y + self.ICON_SIZE,
                    fill=color, outline='#555577', width=1
                )
                # 图标中心的 "R"
                label = self.canvas.create_text(
                    x_center, y_center, text="R", fill='white',
                    font=('Arial', 9, 'bold')
                )
                # 项目名称
                name = self._display_name(sess)
                if len(name) > self.MAX_TEXT_LEN:
                    name = name[:self.MAX_TEXT_LEN - 1] + "…"
                text_color = '#ccccdd' if sess.status != 'idle' else '#8888aa'
                name_item = self.canvas.create_text(
                    self.BAR_PAD_X + self.ICON_SIZE + self.TEXT_OFFSET,
                    y_center, anchor='w',
                    text=name, fill=text_color, font=('Arial', 9)
                )

                key = id(sess)
                self._icons[key] = {
                    'oval': oval, 'text': label, 'name': name_item, 'sess': sess
                }
                y += self.ROW_HEIGHT

        # 调整窗口大小和位置（保持右下角）
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        cur_x = self.root.winfo_x()
        cur_y = self.root.winfo_y()
        new_w = total_w
        new_h = total_h
        if cur_x + new_w > sw:
            cur_x = sw - new_w - 10
        if cur_y + new_h > sh:
            cur_y = sh - new_h - 10
        self.root.geometry(f"{new_w}x{new_h}+{cur_x}+{cur_y}")

    def _tick_flash(self):
        """闪烁计时器：每 0.5 秒切换 thinking 图标和名称的可见性"""
        self._flash_state = not self._flash_state
        for key, info in self._icons.items():
            sess = info['sess']
            if sess.status == 'thinking':
                state = 'normal' if self._flash_state else 'hidden'
                self.canvas.itemconfigure(info['oval'], state=state)
                self.canvas.itemconfigure(info['text'], state=state)
                self.canvas.itemconfigure(info['name'], state=state)
            else:
                self.canvas.itemconfigure(info['oval'], state='normal')
                self.canvas.itemconfigure(info['text'], state='normal')
                self.canvas.itemconfigure(info['name'], state='normal')

    def update_loop(self):
        """后台数据更新线程"""
        # 基线采集
        self.monitor.update()
        time.sleep(1)
        self.monitor.update()

        while True:
            try:
                self.root.after(0, self._rebuild_icons)
                time.sleep(self.monitor.config.get('refresh_interval', 2))
                self.monitor.update()
            except Exception:
                time.sleep(3)

    def flash_loop(self):
        """闪烁线程"""
        while True:
            time.sleep(0.5)
            try:
                self.root.after(0, self._tick_flash)
            except Exception:
                break

    def quit(self):
        self.root.destroy()
        os._exit(0)

    def run(self):
        # 初始构建
        self.monitor.update()
        self._rebuild_icons()

        # 启动后台线程
        t1 = threading.Thread(target=self.update_loop, daemon=True)
        t1.start()
        t2 = threading.Thread(target=self.flash_loop, daemon=True)
        t2.start()

        self.root.mainloop()


# ============================================================
#  系统托盘（后台保底，右键可退出）
# ============================================================
def create_tray_icon(floating_bar):
    """创建一个最小化的系统托盘图标"""
    def _make_image():
        img = Image.new('RGBA', (64, 64), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        draw.ellipse([8, 8, 56, 56], fill=(0, 120, 255, 30), outline=(0, 120, 255), width=3)
        try:
            font = ImageFont.truetype("arialbd.ttf", 24)
        except Exception:
            font = ImageFont.load_default()
        draw.text((20, 16), "R", fill=(0, 120, 255), font=font)
        return img

    def on_quit(icon, item):
        icon.stop()
        floating_bar.quit()

    menu = pystray.Menu(
        MenuItem("Show/Hide Bar", lambda i, it: None),
        MenuItem("Quit", on_quit),
    )
    tray = Icon("reasonix_monitor", _make_image(), "Reasonix Monitor", menu)
    tray.run()


# ============================================================
#  Main
# ============================================================
def main():
    monitor = SessionMonitor()
    bar = FloatingBar(monitor)

    # 系统托盘在单独线程
    tray_thread = threading.Thread(
        target=create_tray_icon, args=(bar,), daemon=True
    )
    tray_thread.start()

    bar.run()


if __name__ == "__main__":
    main()
