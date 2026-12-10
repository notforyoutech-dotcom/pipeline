"""Telegram notifications. Sends new drafts (images, caption, flags) with a Review button.
Env: TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID. If either is missing, everything here is a no-op."""
import json
import os
import requests

from .config import OUTPUT
from . import store


def _creds():
    token, chat = os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    return (token, chat) if token and chat else (None, None)


def _call(token, method, data, files=None):
    r = requests.post(f"https://api.telegram.org/bot{token}/{method}", data=data, files=files, timeout=60)
    if not r.ok:
        # Never print the URL: it contains the bot token.
        raise RuntimeError(f"Telegram {method} failed: {r.status_code} {r.text[:200]}")
    return r.json()


def review_url(cfg: dict) -> str:
    base = cfg["instagram"]["public_base_url"].rstrip("/")
    return base.rsplit("/output", 1)[0] + "/review/"


def send_text(text: str, cfg: dict | None = None, with_button: bool = False, reply_to: int | None = None):
    """Returns the Telegram message id, or None when Telegram is not configured."""
    token, chat = _creds()
    if not token:
        return None
    data = {"chat_id": chat, "text": text[:4000]}
    if reply_to:
        data["reply_to_message_id"] = reply_to
    if with_button and cfg:
        data["reply_markup"] = json.dumps({"inline_keyboard": [[{"text": "Open review page", "url": review_url(cfg)}]]})
    res = _call(token, "sendMessage", data)
    return res.get("result", {}).get("message_id") or -1


def notify_drafts(cfg: dict) -> int:
    token, chat = _creds()
    if not token:
        print("Telegram not configured; skipping notifications.")
        return 0

    items = store.load()
    sent = 0
    for i in items:
        if i["status"] != "draft" or i.get("notified"):
            continue
        files, media = {}, []
        ids = []
        if i.get("video"):
            with open(OUTPUT / i["id"] / i["video"], "rb") as vf:
                res = _call(token, "sendVideo", {"chat_id": chat, "supports_streaming": "true", "width": 1080, "height": 1920},
                            {"video": vf})
            ids = [res.get("result", {}).get("message_id")]
        else:
            for n, name in enumerate(i["images"][:10]):
                files[f"f{n}"] = open(OUTPUT / i["id"] / name, "rb")
                media.append({"type": "photo", "media": f"attach://f{n}"})
            try:
                if len(media) == 1:  # sendMediaGroup needs 2 to 10 items
                    res = _call(token, "sendPhoto", {"chat_id": chat}, {"photo": files["f0"]})
                    ids = [res.get("result", {}).get("message_id")]
                else:
                    res = _call(token, "sendMediaGroup", {"chat_id": chat, "media": json.dumps(media)}, files)
                    ids = [m["message_id"] for m in res.get("result", [])]
            finally:
                for f in files.values():
                    f.close()

        flags = i.get("flags") or []
        status = "Needs fixes: " + "; ".join(flags) if flags else "All automatic checks passed"
        text = (f"[{i.get('format', 'carousel')}] {i['product_name']}  ${i['price']}\n\n{i['caption']}\n\n{status}"
                "\n\nReply Approve or Deny to this message.")
        mid = send_text(text, cfg, with_button=True)
        i["tg_msgs"] = [m for m in ids + [mid] if m and m > 0]
        i["notified"] = True
        sent += 1

    store.save(items)
    print(f"Sent {sent} draft(s) to Telegram.")
    return sent
