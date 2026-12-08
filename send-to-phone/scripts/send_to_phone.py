#!/usr/bin/env python3
"""One-shot Telegram sender for the send-to-phone agent skill (stdlib only)."""

from __future__ import annotations

import argparse
import http.client
import json
import mimetypes
import os
import shutil
import socket
import ssl
import sys
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

MAX_TEXT_LEN = 4096
MAX_CAPTION_LEN = 1024
MAX_FILE_BYTES = 50 * 1024 * 1024  # Telegram Bot API 50 MB limit
REQUEST_TIMEOUT_SECONDS = 120


def load_dotenv(env_path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not env_path.is_file():
        return values
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip()
        if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
            val = val[1:-1]
        values[key] = val
    return values


def get_config() -> dict[str, str]:
    skill_dir = Path(__file__).resolve().parent.parent
    env_path = skill_dir / ".env"
    dotenv = load_dotenv(env_path)

    def _get(key: str) -> str:
        return dotenv.get(key) or os.environ.get(key, "")

    token = _get("TG_BOT_TOKEN")
    chat_id = _get("TG_CHAT_ID")

    if not token or not chat_id:
        missing = [
            name
            for name, value in (("TG_BOT_TOKEN", token), ("TG_CHAT_ID", chat_id))
            if not value
        ]
        raise SystemExit(
            f"Error: Missing {', '.join(missing)}. Expected in {env_path}"
        )
    return {
        "TG_BOT_TOKEN": token,
        "TG_CHAT_ID": chat_id,
        "GDRIVE_LOCAL_DIR": _get("GDRIVE_LOCAL_DIR"),
        "GDRIVE_FOLDER_URL": _get("GDRIVE_FOLDER_URL"),
        "ENV_PATH": str(env_path),
    }


def split_message(text: str, limit: int = MAX_TEXT_LEN) -> list[str]:
    if len(text) <= limit:
        return [text]

    chunks: list[str] = []
    remaining = text
    while len(remaining) > limit:
        window = remaining[:limit]
        split_at = window.rfind("\n")
        if split_at < limit // 2:
            split_at = window.rfind(" ")
        if split_at <= 0:
            split_at = limit
        chunk = remaining[:split_at].rstrip()
        if not chunk:
            chunk = remaining[:limit]
            split_at = limit
        chunks.append(chunk)
        remaining = remaining[split_at:].lstrip("\n")
    if remaining:
        chunks.append(remaining)
    return chunks


def truncate_caption(caption: str | None) -> str | None:
    if caption is None:
        return None
    if len(caption) <= MAX_CAPTION_LEN:
        return caption
    return caption[: MAX_CAPTION_LEN - 3] + "..."


def post_json(url: str, payload: dict[str, object]) -> dict[str, object]:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )
    return _execute_request(req)


def post_multipart(
    url: str,
    fields: dict[str, str],
    file_field: str,
    file_path: Path,
) -> dict[str, object]:
    boundary = f"----SendToPhoneBoundary{uuid.uuid4().hex}"
    body = bytearray()

    for name, value in fields.items():
        body.extend(f"--{boundary}\r\n".encode("utf-8"))
        body.extend(
            f'Content-Disposition: form-data; name="{name}"\r\n\r\n'.encode("utf-8")
        )
        body.extend(value.encode("utf-8"))
        body.extend(b"\r\n")

    filename = file_path.name
    ascii_filename = filename.encode("ascii", "replace").decode("ascii").replace('"', "_")
    encoded_filename = urllib.parse.quote(filename, safe="")
    content_type = mimetypes.guess_type(filename)[0] or "application/octet-stream"

    body.extend(f"--{boundary}\r\n".encode("utf-8"))
    body.extend(
        (
            f'Content-Disposition: form-data; name="{file_field}"; '
            f'filename="{ascii_filename}"; filename*=UTF-8\'\'{encoded_filename}\r\n'
        ).encode("utf-8")
    )
    body.extend(f"Content-Type: {content_type}\r\n\r\n".encode("utf-8"))
    body.extend(file_path.read_bytes())
    body.extend(b"\r\n")
    body.extend(f"--{boundary}--\r\n".encode("utf-8"))

    req = urllib.request.Request(
        url,
        data=bytes(body),
        headers={
            "Content-Type": f"multipart/form-data; boundary={boundary}",
            "Content-Length": str(len(body)),
        },
        method="POST",
    )
    return _execute_request(req)


class _IPv4FirstHTTPSConnection(http.client.HTTPSConnection):
    """Prefer IPv4 to avoid hanging on broken IPv6 routes to api.telegram.org."""

    def connect(self) -> None:
        last_err: OSError | None = None
        for family in (socket.AF_INET, socket.AF_INET6):
            try:
                infos = socket.getaddrinfo(
                    self.host, self.port, family, socket.SOCK_STREAM
                )
            except OSError as exc:
                last_err = exc
                continue
            for af, socktype, proto, _, sa in infos:
                sock: socket.socket | None = None
                try:
                    sock = socket.socket(af, socktype, proto)
                    sock.settimeout(self.timeout)
                    sock.connect(sa)
                    self.sock = self._context.wrap_socket(
                        sock, server_hostname=self.host
                    )
                    return
                except OSError as exc:
                    last_err = exc
                    if sock is not None:
                        sock.close()
        if last_err is not None:
            raise last_err
        raise OSError(f"Unable to connect to {self.host}:{self.port}")


class _IPv4FirstHTTPSHandler(urllib.request.HTTPSHandler):
    def https_open(self, req: urllib.request.Request) -> http.client.HTTPResponse:
        return self.do_open(
            _IPv4FirstHTTPSConnection,
            req,
            context=ssl.create_default_context(),
        )


_OPENER = urllib.request.build_opener(_IPv4FirstHTTPSHandler())


def _execute_request(req: urllib.request.Request) -> dict[str, object]:
    try:
        with _OPENER.open(req, timeout=REQUEST_TIMEOUT_SECONDS) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            return json.loads(raw)
    except urllib.error.HTTPError as exc:
        err_body = exc.read().decode("utf-8", errors="replace")
        try:
            parsed = json.loads(err_body)
            desc = parsed.get("description", err_body)
        except json.JSONDecodeError:
            desc = err_body
        raise SystemExit(f"Telegram API error (HTTP {exc.code}): {desc}") from exc
    except urllib.error.URLError as exc:
        raise SystemExit(f"Network error contacting Telegram API: {exc.reason}") from exc


def send_text(token: str, chat_id: str, text: str) -> list[dict[str, object]]:
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    results: list[dict[str, object]] = []
    for chunk in split_message(text):
        resp = post_json(url, {"chat_id": chat_id, "text": chunk})
        if not resp.get("ok"):
            raise SystemExit(f"Telegram sendMessage failed: {json.dumps(resp)}")
        results.append(resp)
    return results


def copy_to_gdrive(file_path: Path, gdrive_local_dir: str, env_path: str) -> Path:
    if not gdrive_local_dir:
        raise SystemExit(
            f"Error: GDRIVE_LOCAL_DIR is not configured in {env_path}."
        )
    dest_dir = Path(gdrive_local_dir)
    if not dest_dir.exists() or not dest_dir.is_dir():
        raise SystemExit(
            f"Error: Google Drive folder not found at '{dest_dir}'. "
            "Please make sure Google Drive for Desktop is running and mounted."
        )
    dest_path = dest_dir / file_path.name
    if file_path.resolve() != dest_path.resolve():
        shutil.copy2(file_path, dest_path)
    return dest_path


def send_files(
    config: dict[str, str],
    file_paths: list[str],
    caption: str | None = None,
) -> tuple[list[dict[str, object]], list[dict[str, str]]]:
    token = config["TG_BOT_TOKEN"]
    chat_id = config["TG_CHAT_ID"]
    gdrive_local_dir = config["GDRIVE_LOCAL_DIR"]
    gdrive_folder_url = config["GDRIVE_FOLDER_URL"]
    env_path = config["ENV_PATH"]

    resolved: list[Path] = []
    for raw_path in file_paths:
        path = Path(raw_path).expanduser()
        if not path.exists():
            raise SystemExit(f"Error: File not found: {path}")
        if not path.is_file():
            raise SystemExit(f"Error: Path is not a file: {path}")
        resolved.append(path)

    url = f"https://api.telegram.org/bot{token}/sendDocument"
    safe_caption = truncate_caption(caption)
    results: list[dict[str, object]] = []
    gdrive_saved: list[dict[str, str]] = []

    for idx, path in enumerate(resolved):
        size = path.stat().st_size
        file_caption = safe_caption if idx == 0 else None

        if size <= MAX_FILE_BYTES:
            fields = {"chat_id": chat_id}
            if file_caption:
                fields["caption"] = file_caption
            resp = post_multipart(url, fields, "document", path)
            if not resp.get("ok"):
                raise SystemExit(
                    f"Telegram sendDocument failed for '{path.name}': {json.dumps(resp)}"
                )
            results.append(resp)
        else:
            if not gdrive_folder_url:
                raise SystemExit(
                    f"Error: GDRIVE_FOLDER_URL is not configured in {env_path}."
                )
            size_mb = size / (1024 * 1024)
            dest_path = copy_to_gdrive(path, gdrive_local_dir, env_path)
            lines = [f"📦 {path.name} ({size_mb:.1f} MB)"]
            if file_caption:
                lines.append(file_caption)
            lines.append("Saved to Google Drive (RelayMo):")
            lines.append(f"🔗 {gdrive_folder_url}")
            results.extend(send_text(token, chat_id, "\n".join(lines)))
            gdrive_saved.append(
                {
                    "file": path.name,
                    "path": str(dest_path),
                    "url": gdrive_folder_url,
                }
            )

    return results, gdrive_saved


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Send text messages or files to your phone via Telegram."
    )
    parser.add_argument(
        "--text",
        help="Text message to send (auto-splits if over 4096 characters).",
    )
    parser.add_argument(
        "--file",
        dest="files",
        nargs="+",
        action="extend",
        help="One or more file paths to send (<= 50 MB via Telegram sendDocument; > 50 MB via Google Drive RelayMo folder).",
    )
    parser.add_argument(
        "--caption",
        help="Optional caption for the sent file (truncated to 1024 characters).",
    )
    args = parser.parse_args(argv)
    if not args.text and not args.files:
        parser.error("Provide at least --text or --file.")
    return args


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

    args = parse_args(argv if argv is not None else sys.argv[1:])
    config = get_config()
    token = config["TG_BOT_TOKEN"]
    chat_id = config["TG_CHAT_ID"]

    responses: list[dict[str, object]] = []
    gdrive_saved: list[dict[str, str]] = []
    if args.text:
        responses.extend(send_text(token, chat_id, args.text))
    if args.files:
        file_responses, gdrive_saved = send_files(
            config, args.files, caption=args.caption
        )
        responses.extend(file_responses)

    summary: dict[str, object] = {
        "ok": all(bool(r.get("ok")) for r in responses),
        "sent_count": len(responses),
        "message_ids": [
            r["result"]["message_id"]
            for r in responses
            if isinstance(r.get("result"), dict) and "message_id" in r["result"]
        ],
    }
    if gdrive_saved:
        summary["gdrive"] = gdrive_saved
    print(json.dumps(summary, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
