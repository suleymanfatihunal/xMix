<p align="center">
  <img src="assets/xmix.png" width="110" alt="xMix logo">
</p>
<h1 align="center">xMix</h1>
<p align="center"><a href="README.md">🇹🇷 Türkçe</a> &nbsp;·&nbsp; <b>🇬🇧 English</b></p>
<p align="center">
  <b>Free and open-source projector / second-screen presentation app for Windows</b><br>
  Show images, videos, music, PDF and PowerPoint files full screen on a second monitor or projector with one click.
</p>
<p align="center">
  <a href="https://github.com/suleymanfatihunal/xmix/releases/latest/download/xMix.exe"><img src="https://img.shields.io/badge/Download-xMix.exe-2ea44f?style=for-the-badge" alt="Download xMix.exe"></a>
</p>
<p align="center">
  <img src="https://img.shields.io/badge/platform-Windows%2010%20%7C%2011-0078D6?logo=windows" alt="Windows 10 / 11">
  <img src="https://img.shields.io/badge/license-MIT-green" alt="MIT license">
  <img src="https://img.shields.io/badge/install-not%20needed-blueviolet" alt="No installation needed">
  <img src="https://img.shields.io/badge/language-English%20%7C%20T%C3%BCrk%C3%A7e-orange" alt="English and Turkish interface">
  <img src="https://img.shields.io/badge/Python-PySide6%20(Qt%206)-3776AB?logo=python&logoColor=white" alt="Python + PySide6">
</p>

![xMix interface: preview on the left, program on the right, inputs below](docs/interface_en_v09.png)

Add images, videos, music and presentations as inputs, cue them in the preview on the left, then send them to the
second screen with one key and a transition (Fade, Wipe, Slide, Zoom). Save the project as an `.xmix` file and open it
again later exactly as you left it.

**Who is it for?** Conferences and seminars, school ceremonies and classrooms, weddings and event screens, churches,
mosques and community halls, stage and theatre, meeting rooms, shop and window displays: anyone who wants to show
images, videos and slides on a projector or TV connected to a computer.

## ⬇️ Download
**[xMix.exe (latest version)](https://github.com/suleymanfatihunal/xmix/releases/latest/download/xMix.exe)**:
no installation, just double-click to run. The Releases page always holds only the latest version.

The interface is available in **English and Turkish**. On first start xMix follows your Windows language; you can
switch any time from the **🌐 Dil / Language** menu or the **🌐 EN / TR** button at the top right.

> **If Windows shows "Windows protected your PC":** xMix is a new, unsigned program, so SmartScreen may warn on
> first start. Click **More info → Run anyway**. The full source code is on this page, and the exe is built
> automatically from it by GitHub Actions.

## How does it work?
![How xMix works](docs/how_it_works_en_v09.png)

1. **Add:** Drag and drop image, video, audio, PDF and PowerPoint files onto the window.
2. **Prepare:** Click a tile; it appears in the orange **PREVIEW** on the left.
3. **Go live:** Press Space or a transition button (Fade, Wipe, Slide, Zoom); the content moves to the green
   **PROGRAM** on the right and to the second monitor / projector (turn the output on with FULLSCREEN / F11).
4. **Save:** Ctrl+S saves everything to an `.xmix` project file; it comes back exactly when you open it.

## Screen layout
| Left | Middle | Right |
|---|---|---|
| **PREVIEW** (orange): the input you picked | Transition buttons: Quick Transition, Cut, Fade, Wipe, Slide, Zoom, Black/FTB | **PROGRAM** (green): what the output screen shows |

Inputs sit below as tiles: **click** = send to preview, **double-click / “Quick”** = take live,
**“Cut”** = take live instantly, 🔊 mute/unmute, ⟲ video loop, ⚙ settings (fit, audio, image editing).
Right-click a tile to reorder or remove it.

## Features
### New in v0.9
- **Titles and lower thirds (+ Title):** put a title on screen or build a name / job title strip (lower third). Font,
  size, bold, text and background color, opacity; layout as large centered text, lower third, top band or a corner.
  Editor with live preview.
- **Overlay:** with **▣** on a title, lower third, clock or logo (PNG) tile, put that input on top of the live picture;
  it stays on top while you switch what is underneath. **O** removes it / brings back the last overlay.
  The overlay also shows in preview: drag it to move it, use the wheel to resize it, double-click to reset it.
  A title or clock with a see-through background (opacity under 100%) becomes an overlay automatically when taken live.
- **Clock and countdown (+ Clock):** time of day, countdown (e.g. 05:00, then "Starting now!") or stopwatch. Show it
  full screen or as a corner overlay; ⏮ restart, ⏯ pause (K), −1 / +1 min. Preview, program and overlay share one timer; taking the input live again does not reset it.
- **Video color correction:** brightness, contrast and saturation in the video settings, applied live. Also works for
  camera and screen capture inputs.
- **T-bar:** drag the horizontal slider in the middle column to the right to do the transition by hand at your own speed; stop halfway or
  drag back down to cancel.
- **Camera / capture card (+ Camera):** add a webcam or HDMI capture card as an input, optionally with the capture
  card's / microphone's sound on the program. The same camera can be in preview and program at the same time.
- **Screen capture (+ Screen):** show a whole monitor or a single window (e.g. a browser, Excel) live.
- **Multiple outputs (🖥 Outputs…):** besides the main output, send program or preview to up to 3 more screens at the
  same time (e.g. a second projector, a stage monitor).
- **Phone remote (📱 Remote…):** from the browser of a phone or tablet on the same Wi-Fi, send inputs to preview / live,
  Quick Transition, Cut, FTB, previous / next, playlist and overlays. Optional PIN. Nothing to install; open the
  address xMix shows (e.g. `http://192.168.1.20:8088/`)
  or scan the QR code in the window with the phone camera (it updates by itself if the IP changes). The phone shows small live pictures of the preview and program.

  ![Phone remote: preview and program screens, transition buttons and inputs](docs/remote_en_v09.png)
- **Undo / redo:** Ctrl+Z / Ctrl+Y (and ↶ ↷ in the top bar) undo adding, removing, reordering inputs, settings and
  playlist changes.
- **Input names and color tags:** right-click → **Rename**, **Color tag** (8 colors), **Duplicate**. Use **Show** at
  the bottom to show only the inputs of one color and group your inputs.

### Other features
- **English / Turkish interface:** switch from **🌐 Dil / Language**; xMix restarts in the new language with your open project.
- **Program stays put:** whatever you take live stays on screen until you change it.
- **Playlist page (📋 Playlist…):** pick any inputs, in any order (the same input can appear more than once). Give
  each item its own duration and transition. Start / Stop / Previous / Next, loop, and "start automatically when the
  project opens". The playing item is shown in green. The playlist is off when the program starts.
- **Video control:** play/pause, ±10 s, back to start, drag to seek, elapsed/remaining time. Video goes live from the
  point you sought to in the preview.
- **Audio:** per-input mute and volume, master volume and a program mute button.
- **PDF and PowerPoint (PPTX/PPSX/POTX):** split into pages when added. While live, → / ← or PageDown / PageUp
  (presentation clicker) change the page; after the last page the next input goes live. The 📄 **Pages** window shows
  all pages as thumbnails; click to jump to any page.
  **No PowerPoint needed:** xMix's built-in PPTX reader draws the slides itself (backgrounds, theme colors, shapes,
  text, bullets, pictures, tables, groups). If PowerPoint or LibreOffice is installed, it is used first for the best
  result. Charts and SmartArt only render fully with PowerPoint/LibreOffice. Old .ppt / .odp files need PowerPoint or
  LibreOffice.
- **Always-on-top output:** the fullscreen output does not disappear on Win+D (show desktop) or minimize, does not
  appear as a separate window in the taskbar or Alt+Tab, the Windows taskbar cannot cover it, and it does not flicker
  when you switch to the control window. Close it with F11 or the FULLSCREEN button.
- **Audio / music (MP3, WAV, FLAC, M4A, AAC, OGG, OPUS, WMA):** two ways to play:
  **🖼♫ Play with visual** (shows the cover art, or a black screen) or **♫ Audio only** (the picture on screen stays,
  the audio plays in the background, e.g. background music under images/video). When audio is in the preview, two
  big buttons appear. The music bar has pause/stop, seek, loop, its own volume and mute (N: pause/resume).
  Video audio (M / "Video audio") and music audio are independent. Audio inputs play to the end in the playlist.
- **Drag and drop:** drop files anywhere in the window; drag tiles to reorder them or into the Playlist window.
- **Image editing:** crop with the mouse, 90° rotate, flip, brightness, contrast, saturation, sharpness (the original
  file is never changed).
- **Fit to screen:** Fit / Fill / Stretch. **Solid color** inputs.
- **Output screen selection** and fullscreen (F11, Esc on the output closes it).
- **Project file (.xmix):** inputs, order, edits, audio settings, transition type/time and output screen are saved.
  If you move the folder, media files are found by relative path. Recent projects menu.

## Keyboard shortcuts
| Key | Action |
|---|---|
| 1-9 | Send that input to preview |
| Ctrl+1-9 | Take that input live directly |
| Space | Quick Transition (preview → program) |
| Enter | Cut |
| F / W / S / Z | Fade / Wipe / Slide / Zoom |
| B | Black screen (FTB) on/off |
| → / ← | Take the next / previous input live (pages first if a document is live) |
| PageDown / PageUp | Next / previous page of the live PDF/PPTX |
| K | Pause/play the live video (or countdown) |
| O | Remove the overlay / bring back the last overlay |
| N | Pause/resume background music |
| M | Mute/unmute the live video (music is not affected) |
| F11 | Fullscreen output |
| Ctrl+S / Ctrl+O / Ctrl+N | Save / Open / New |
| Ctrl+Z / Ctrl+Y | Undo / Redo |
| Ctrl+T | Add title / lower third |

## For developers
```bash
pip install -r requirements.txt
python main.py               # or: python main.py project.xmix
```
Icon: regenerate into `assets/` with `python tools/make_icon.py`.
On Windows, `calistir.bat` (run with Python) and `exe_olustur.bat` (build the exe locally) are ready to use.
On every push to `main`, GitHub Actions builds a single-file `xMix.exe` and publishes it to Releases.
Translations live in `xmix/i18n.py` (Turkish source text → English); force a language with `XMIX_LANG=en` or `tr`.

Tech: Python + [PySide6 (Qt 6)](https://doc.qt.io/qtforpython-6/) (UI, multi-monitor, FFmpeg-based video),
[Pillow](https://python-pillow.org/) (image editing), [python-pptx](https://python-pptx.readthedocs.io/) (built-in PowerPoint reader).

## Bug reports and ideas
Found a problem or want a new feature? Open an [issue](https://github.com/suleymanfatihunal/xmix/issues).
If you like xMix, press the ⭐ **Star** button at the top right to help more people find it.

## License
[MIT](LICENSE): free to use, modify and distribute.
