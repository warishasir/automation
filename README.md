# BytePlus Automation

Automates BytePlus account creation — signup, email OTP verification, and API key extraction — using Playwright and a temporary email service.

---

## Prerequisites

- **Python 3.8+** — [Download](https://www.python.org/downloads/)
- **Git** — [Download](https://git-scm.com/downloads)

---

## Setup

### 1. Clone the repo

```bash
git clone https://github.com/warishasir/automation.git
cd automation
```

### 2. Create a virtual environment (recommended)

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Install Playwright browsers

Playwright needs browser binaries to run. Install them with:

```bash
playwright install
```

> **Note:** This downloads Chromium, Firefox, and WebKit (~400 MB). You only need to do this once.

---

## Usage

Run the automation:

```bash
python main.py
```

### What it does (step by step)

1. **Creates a temporary email** using an online temp-mail service.
2. **Generates random credentials** (username & password).
3. **Fills the BytePlus signup form** in a browser (via Playwright).
4. **Waits for the OTP email**, extracts the 6-digit verification code.
5. **Enters the OTP** to complete signup.
6. **Extracts the API key** from the BytePlus console.
7. **Saves everything** to `api_key.txt` (email, username, password, API key).

---

## Project Structure

```
├── main.py                 # Entry point — runs the full automation
├── byteplus_automator.py   # Browser automation (signup, OTP, API key)
├── email_handler.py        # Temp email creation & OTP polling
├── requirements.txt        # Python dependencies
├── .gitignore              # Git ignore rules
└── api_key.txt             # Output — saved credentials & API key
```

---

## Troubleshooting

| Issue | Fix |
|---|---|
| `playwright install` fails | Run as admin / use `sudo` |
| OTP not received | Temp email service may be down — retry |
| Browser crashes | Try `headless=True` in `main.py` |
| Rate limited by BytePlus | Wait a few minutes and retry |
