# ⚡ SoloCast HDMI — Single App & Tab Presenter for Windows

> **Never share your entire desktop again.** Present or stream **ONLY** one selected app or browser tab to your connected HDMI display (projector, TV, or external monitor) — while keeping all your personal notes, chats, email, and desktop completely private!

---

## 🌟 Why SoloCast?

Normally on Windows, when you connect an HDMI cable to a TV or projector:
- **Duplicate (`Win + P` -> Duplicate)** mirrors your *entire* screen. Every private notification, WhatsApp message, email, or tab switch is visible to the audience.
- **Extend (`Win + P` -> Extend)** requires you to drag the window across screens, resize it, maximize it, and struggle to see what's on the projector behind you.

**SoloCast solves this permanently:**
1. Keep your Windows display setting on **Extend** (`Win + P`).
2. Open **SoloCast**.
3. Pick the exact app or browser tab you want to share.
4. Click **🎬 Project to HDMI (Live Mirror)**.

✨ **Done!** The HDMI display shows a pristine, borderless fullscreen feed of **ONLY that selected app or tab**. You can keep working, typing, or reading notes on your main laptop screen without leaking anything to the audience!

---

## 🚀 Key Features

- **⚡ Hardware-Accelerated (0% CPU, 60+ FPS)**:
  Powered by the native Windows Desktop Window Manager (DWM) GPU compositor. Zero lag, buttery smooth 60fps video playback and scrolling.
- **🛡️ 100% Leak-Proof Privacy**:
  Even if other windows, popups, Slack/WhatsApp notifications appear on top of your app on your primary screen, the HDMI display **never** shows them — it only composites the selected target app!
- **🌐 Single Browser Tab Sharing**:
  Easily isolate a single tab (Google Slides, YouTube, dashboard, PDF) and project only that tab.
- **✨ Clean View Mode (Client Area Only)**:
  Option to automatically strip away the browser's address bar, bookmarks, tabs, and OS title bar so the audience sees a clean presentation view.
- **📐 Auto Aspect Ratio (No Distortion)**:
  Smart letterbox/pillarbox with deep black background ensures your app fits any 16:9, 16:10, or 4:3 projector without being stretched.
- **⏸️ Freeze Frame / Pause (`P` / `Space`)**:
  Pause the projector image anytime with 1 click so you can switch documents or check presenter notes in private.
- **⬛ Blackout Privacy Shield (`B`)**:
  Instantly blank the projector screen when needed.
- **🚀 Send & Recall Mode**:
  Prefer to physically move the real window to the HDMI screen? Use "Send App to HDMI" and bring it back with "Recall App" in 1 click.
- **🧪 Windowed Test Mode**:
  Test all projection features on your screen right now before plugging in any HDMI cable!

---

## 🖥️ Quick Start Guide

### 1. Connect HDMI
Plug your HDMI cable into your laptop/PC and the projector or TV.

### 2. Set Display to "Extend"
Press the Windows shortcut:
```
Win + P
```
Select **Extend**. (This gives you an external desktop workspace).

### 3. Launch SoloCast
Double-click:
```
Launch SoloCast.bat
```
*(Or run `python solocast.py` / double-click `Launch Silent.vbs`)*.

### 4. How to Share ONLY One Browser Tab
1. In your browser (Chrome, Edge, Firefox, Brave):
   - Simply click and drag the desired tab downwards out of the tab bar (or right-click the tab and select **"Move tab to new window"**).
2. In SoloCast, click **🔄 Refresh Apps** and select that tab from the list.
3. Click **🎬 Project to HDMI**.

---

## ⌨️ Shortcuts on the Projector Screen

When projecting to the HDMI screen:
| Key | Action |
|---|---|
| `Esc` | Stop projection and close HDMI display window |
| `P` or `Space` | Freeze / Unfreeze the live projection frame |
| `B` | Blackout / Unblank the HDMI screen |
| `F11` | Toggle borderless fullscreen |

---

## 📁 Project Structure

- `solocast.py`: Complete core application with modern dark-theme UI.
- `Launch SoloCast.bat`: Quick launcher for Windows Explorer.
- `Launch Silent.vbs`: Background launcher without any black command prompt window.
- `test_solocast.py`: Test suite verifying DWM structures, categories, and aspect-ratio math.
- `README.md`: Documentation and quick reference guide.

---

## 🛠️ Requirements

- **Operating System**: Windows 10 or Windows 11 (64-bit)
- **Python**: Python 3.10+ (Standard library `ctypes` & `tkinter` + `psutil`)
