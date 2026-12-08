# RelayMo

**In simple words:** RelayMo lets your computer or AI agent send messages and finished files straight to your phone on Telegram.

Whether you're working with an AI agent from a text prompt to a full app build, report, or 3D design, you don't have to sit at your desk waiting or manually email files to yourself. Just tell your agent *"send this to my phone"* (or run one quick command), and RelayMo delivers it to your Telegram chat in seconds.

### What it does (and doesn't do)
- **What it does:** Delivers text messages, links, images, `.apk` builds, `.pdf` reports, `.zip` archives, `.stl` files, and other outputs from your PC or AI agent directly to your phone.
- **What it doesn't do:** RelayMo is a delivery bridge, not a design or file-parsing tool—it doesn't read, preview, or understand `.stl` or design files itself, it simply sends them to you cleanly.
- **Big files handled automatically:** Files up to 50 MB go straight into Telegram. Anything larger than 50 MB is automatically copied to your Google Drive sync folder, and RelayMo sends you a Telegram message with the link.

## Key Features

- **Zero External Dependencies**: Built entirely with the Python 3 standard library (`urllib`, `http.client`, `argparse`, `pathlib`)—no `pip install` required.
- **Smart Text Splitting**: Automatically splits messages exceeding Telegram's 4,096-character limit on clean newline or word boundaries.
- **Native File Delivery (≤ 50 MB)**: Uploads single or multiple files directly via Telegram's `sendDocument` endpoint with optional captions (safely truncated to 1,024 characters).
- **Large File Offloading (> 50 MB)**: Automatically copies files larger than 50 MB to your local Google Drive for Desktop sync folder and sends a Telegram alert with the filename, size, and clickable Drive link.
- **IPv4-First Networking**: Prefers IPv4 connections when talking to `api.telegram.org` to avoid timeouts on broken IPv6 routes.
- **Agent-Ready Skill**: Includes `send-to-phone/SKILL.md` so AI coding agents can invoke it on demand.

## Tech Stack

- **Language**: Python 3 (Standard Library only)
- **Messaging**: Telegram Bot API (`sendMessage`, `sendDocument`)
- **Large File Storage (Optional)**: Google Drive for Desktop
- **Agent Integration**: Markdown Skill Specification (`SKILL.md`)

## Setup & Usage

### 1. Configure Environment Variables

Copy the example environment file and add your credentials:

```bash
cp send-to-phone/.env.example send-to-phone/.env
```

Edit `send-to-phone/.env`:

```env
TG_BOT_TOKEN=your_telegram_bot_token_here
TG_CHAT_ID=your_telegram_chat_id_here

# Optional: for files > 50 MB
GDRIVE_LOCAL_DIR=G:\My Drive\RelayMo
GDRIVE_FOLDER_URL=https://drive.google.com/drive/folders/your_folder_id_here
```

### 2. Run from the CLI

```bash
# Send a text message
python send-to-phone/scripts/send_to_phone.py --text "Build finished!"

# Send one or more files
python send-to-phone/scripts/send_to_phone.py --file path/to/app-release.apk

# Send a file with a caption
python send-to-phone/scripts/send_to_phone.py --file path/to/report.pdf --caption "Latest build report"
```

Successful runs output a JSON summary with `"ok": true`.

## Screenshots

> _Placeholder: Add screenshots of Telegram delivery notifications and CLI output here._
