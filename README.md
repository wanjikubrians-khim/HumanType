# HumanType
> **Authentic Keystroke and Document Simulator**  
> Retype documents into Google Docs, Microsoft Word, or any text editor with authentic human typing speed, natural pauses, and self-correcting typos.

---

## The Problem This Solves

When you dictate an essay to an AI (such as Google Gemini) or export an AI-assisted document:
1. **AI Provenance and Badges**: Google Docs and other platforms embed metadata markers indicating *"Created with Help Me Write"* or *"Generated with AI"*.
2. **Paste History and Telemetry Audits**: University systems (Turnitin Draft Coach, Google Docs Version History, Canvas, Proctorio) audit your document's keystroke timeline. If a 1,500-word essay appears in 2 seconds via a bulk paste event or without keystroke telemetry, it gets flagged.

### How HumanType Fixes This:
* **Brand New Clean Document**: You create a fresh, blank Google Doc or Word document.
* **100% Keystroke History**: HumanType simulates hardware-level keystrokes character-by-character directly into your document window.
* **Realistic Human Motor Model**:
  * **Configurable Speed (WPM)**: Choose natural typing rates (e.g., 40-70 WPM).
  * **Gaussian Rhythm Variance**: Familiar syllables (such as `th`, `ing`, `er`) type faster due to muscle memory; capital letters and symbols have natural shift latency.
  * **Natural Typos and Corrections**: Hits adjacent QWERTY keys, hesitates for ~200ms like a human noticing an error, taps `Backspace`, and retypes the correct character.
  * **Cognitive Pauses**: Natural thinking breaks at commas, sentence boundaries (`.`, `!`, `?`), and paragraph breaks.
* **Zero AI Fingerprints**: The resulting document is written entirely through active keystrokes in version history with no metadata connection to the AI.

---

## Quick Start (Interactive Web App)

The application has **zero external dependencies** on Linux/X11 and runs directly with Python 3:

```bash
# 1. Launch the app
./run.sh
# or:
python3 app.py
```

2. Open your browser to **`http://127.0.0.1:8765`**.
3. **Paste** your dictated text or **drag and drop** your `.docx`, `.pdf`, or `.txt` file.
4. Adjust your desired typing speed (WPM), typo rate, and pause settings.
5. Click **"Start Human Typing"**.
6. A countdown will trigger (e.g., 5 seconds) — **switch focus to your blank Google Doc / Word document**.
7. Relax while HumanType naturally types out your entire document.

---

## Command Line (CLI) Usage

For power users who prefer the terminal:

```bash
# Type a document at 55 WPM with 2% self-correcting typos
./cli.py my_essay.docx --wpm 55 --countdown 5

# Options:
#   --wpm FLOAT          Target words per minute (default: 55)
#   --variance FLOAT     Rhythm fluctuation factor (default: 0.35)
#   --typo-rate FLOAT    Chance of realistic typos (default: 0.02)
#   --no-pauses          Disable cognitive pauses
#   --countdown SECONDS  Seconds to switch windows (default: 5)
```

---

## Safety and Emergency Fail-Safe

* **Instant Mouse Abort**: Move your mouse cursor into the **top-left corner of the screen `(0, 0)`** at any point to instantly abort typing.
* **Web Controls**: Live **Pause / Resume** and **Stop / Abort** buttons in the web dashboard.
