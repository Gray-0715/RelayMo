---
name: send-to-phone
description: Send any file (.apk, .pdf, .zip, images, docs, builds) or text message directly to the user's phone via their Telegram bot (@RelayMo_Bot). Use whenever the user says "send to my phone", "send this to my phone", "send to Telegram", "send this APK/PDF/file", "message my phone", or asks to push a file, link, summary, or build artifact to their phone.
---

# Send to Phone (Telegram `@RelayMo_Bot`)

One-shot CLI tool to send text messages and files directly to the user's phone via Telegram bot `@RelayMo_Bot`. No background or polling server is used.

## When to Use

Use this skill immediately whenever the user asks to send a file, build artifact, image, document, link, or text message to their phone or Telegram. Do not ask for credentials—`TG_BOT_TOKEN` and `TG_CHAT_ID` are already stored in this skill's `.env` file.

## CLI Usage

Run from any working directory (requires Python 3, standard library only):

```bash
# Send a text message (auto-splits cleanly if > 4096 characters)
python "~/.agents/skills/send-to-phone/scripts/send_to_phone.py" --text "Build finished!"

# Send one or more files (<= 50 MB native to Telegram; > 50 MB copied to Google Drive RelayMo folder)
python "~/.agents/skills/send-to-phone/scripts/send_to_phone.py" --file "C:/path/to/app-release.apk"
python "~/.agents/skills/send-to-phone/scripts/send_to_phone.py" --file "C:/path/with spaces/report.pdf" "C:/path/to/archive.zip"

# Send a file with a caption (safely truncated to 1024 characters)
python "~/.agents/skills/send-to-phone/scripts/send_to_phone.py" --file "C:/path/to/report.pdf" --caption "Latest build report"
```

## Notes

- `.env` is loaded relative to `scripts/send_to_phone.py`, so the command works regardless of the current working directory.
- Files up to 50 MB are sent natively via Telegram `sendDocument`.
- Files over 50 MB are copied to the local Google Drive `RelayMo` sync folder (`GDRIVE_LOCAL_DIR`) and a Telegram message with the filename, size, optional caption, and clickable Google Drive folder link (`GDRIVE_FOLDER_URL`) is sent.
- Confirm `"ok": true` in the command output before telling the user it was sent.
