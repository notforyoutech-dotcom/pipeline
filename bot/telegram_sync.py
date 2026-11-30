"""Reads your Telegram replies ("Approve" / "Deny") and updates the review queue.
Run on a schedule. Only messages from TELEGRAM_CHAT_ID are obeyed.
A reply to a draft's message targets that draft; a plain message targets the newest pending draft."""
import os
import requests

from . import store
from .checks import run_checks
from .notify import _creds, send_text

APPROVE = {"approve", "approved", "yes", "ok", "post it"}
DENY = {"deny", "denied", "reject", "rejected", "no", "skip"}


def _updates(token, offset=None):
    params = {"timeout": 0, "allowed_updates": '["message"]'}
    if offset is not None:
        params["offset"] = offset
    r = requests.get(f"https://api.telegram.org/bot{token}/getUpdates", params=params, timeout=30)
    if not r.ok:
        raise RuntimeError(f"Telegram getUpdates failed: {r.status_code}")
    return r.json().get("result", [])


def _pick(items, reply_to):
    pending = [i for i in items if i["status"] == "draft" and i.get("notified")]
    if reply_to:
        for i in items:
            if reply_to in i.get("tg_msgs", []):
                return i
        return None
    return max(pending, key=lambda i: i["created_at"]) if pending else None


def sync(cfg: dict) -> int:
    token, chat = _creds()
    if not token:
        print("Telegram not configured; skipping.")
        return 0

    updates = _updates(token)
    if not updates:
        print("No new Telegram messages.")
        return 0

    items = store.load()
    changed = 0
    for u in updates:
        m = u.get("message") or {}
        if str(m.get("chat", {}).get("id")) != str(chat):
            continue  # ignore anyone else
        text = (m.get("text") or "").strip().lower().rstrip("!. ")
        if text not in APPROVE and text not in DENY:
            continue
        reply_to = (m.get("reply_to_message") or {}).get("message_id")
        item = _pick(items, reply_to)
        mid = m.get("message_id")
        if not item:
            send_text("No pending draft found for that.", reply_to=mid)
            continue
        if item["status"] != "draft":
            send_text(f"{item['product_name']} is already {item['status']}.", reply_to=mid)
            continue
        if text in DENY:
            item["status"] = "rejected"
            send_text(f"Rejected: {item['product_name']}", reply_to=mid)
            changed += 1
            continue
        flags = run_checks(item, cfg)
        if flags:
            send_text("Can't approve yet. Fix first: " + "; ".join(flags), reply_to=mid)
            continue
        item["status"] = "approved"
        send_text(f"Approved: {item['product_name']}. It posts at the next scheduled slot.", reply_to=mid)
        changed += 1

    if changed:
        store.save(items)
    _updates(token, offset=max(u["update_id"] for u in updates) + 1)  # confirm so they are not read again
    print(f"Processed {len(updates)} message(s), {changed} change(s).")
    return changed
