# Reasonix Agent Monitor

> 🇨🇳 [中文](#中文) | 🇺🇸 [English](#english)

---

## 中文

系统托盘 + 悬浮窗工具，实时监控多个 Reasonix AI Agent session 的工作状态。

### 功能

- 🔵 **悬浮窗**：屏幕边缘置顶长条，每个 session 一个蓝色图标 + 项目名
- ⚡ **实时检测**：每 2 秒扫描 session 文件变化
- 💫 **闪烁提醒**：正在思考的 session 图标以 0.5s 显示 / 0.5s 隐藏方式闪烁
- 🖱️ **可拖拽**：悬浮窗可拖动到屏幕任意位置
- 📋 **右键详情**：右键点击图标查看 session 详情（工作目录、模型、最后 prompt）
- 🔵 **系统托盘**：托盘图标保留，用于退出应用

### 安装

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 生成图标（可选）
python create_icon.py

# 3. 启动
python main.py
```

或双击 `install.bat` 一键安装，然后双击 `start.bat` 启动。

### 配置

编辑 `config.json`：

```json
{
  "refresh_interval": 2,       // 刷新间隔（秒）
  "thinking_timeout": 8,       // 判断为"思考中"的时间窗口（秒）
  "active_timeout": 300        // 判断为"活跃"的时间窗口（秒）
}
```

### 检测原理

- **THINKING**（闪烁）：`.jsonl` 文件在 `thinking_timeout` 秒内被写入
- **ACTIVE**（静止亮）：`.jsonl` 文件在 `active_timeout` 秒内被写入
- **IDLE**（静止暗）：超过 `active_timeout` 无写入

### 系统要求

- Windows 10/11
- Python 3.8+
- Reasonix 已安装并有至少一个 session

---

## English

System tray + floating bar tool for real-time monitoring of multiple Reasonix AI Agent sessions.

### Features

- 🔵 **Floating Bar**: Always-on-top sidebar with one blue icon + project name per session
- ⚡ **Real-time Detection**: Scans session files every 2 seconds
- 💫 **Blink Alert**: Thinking sessions flash (0.5s visible / 0.5s hidden)
- 🖱️ **Draggable**: Drag the bar anywhere on screen
- 📋 **Right-click Details**: Right-click an icon to see session details (working directory, model, last prompt)
- 🔵 **System Tray**: Tray icon retained for app exit

### Installation

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Generate icon (optional)
python create_icon.py

# 3. Launch
python main.py
```

Or double-click `install.bat` to set up, then `start.bat` to launch.

### Configuration

Edit `config.json`:

```json
{
  "refresh_interval": 2,       // Polling interval (seconds)
  "thinking_timeout": 8,       // "Thinking" window (seconds)
  "active_timeout": 300        // "Active" window (seconds)
}
```

### Detection Logic

- **THINKING** (blinking): `.jsonl` file written within `thinking_timeout` seconds
- **ACTIVE** (steady bright): `.jsonl` file written within `active_timeout` seconds
- **IDLE** (steady dim): No writes for over `active_timeout` seconds

### Requirements

- Windows 10/11
- Python 3.8+
- Reasonix installed with at least one session

---

## License

MIT
