# RelayMo

<p align="center">
  <img src="docs/relaymo-cli.png" alt="RelayMo CLI help and usage output" width="760" />
</p>

**In plain English:** A lightweight helper that sends text messages and finished files (APKs, PDFs, images, STLs, zips) straight from your PC or AI agent to your phone on Telegram.

> Built with AI agents.

## Features

- **Zero External Dependencies:** Pure Python 3 standard library (`urllib`, `http.client`, `argparse`, `pathlib`) — no `pip install` needed.
- **Direct Delivery (≤ 50 MB):** Uploads single or multiple files via Telegram's `sendDocument` API with optional captions.
- **Large File Offload (> 50 MB):** Automatically copies larger files to your local Google Drive for Desktop sync folder and sends a Telegram alert with filename and size.
- **Smart Text Splitting:** Splits messages longer than Telegram's 4,096-character limit on clean line or word boundaries.
- **IPv4-First Networking:** Avoids timeouts on broken IPv6 routes when talking to `api.telegram.org`.
- **Agent-Ready Skill:** Includes `send-to-phone/SKILL.md` so AI coding agents can run it directly.

## Tech Used

- Python 3 (standard library only)
- Telegram Bot API (`sendMessage`, `sendDocument`)
- Optional Google Drive for Desktop sync folder

## Setup

1. Copy `send-to-phone/.env.example` to `send-to-phone/.env` and add your Telegram bot token and chat ID.
2. Run:

```bash
python send-to-phone/scripts/send_to_phone.py --text "Build finished!"
python send-to-phone/scripts/send_to_phone.py --file path/to/app-release.apk --caption "Latest build"
```
