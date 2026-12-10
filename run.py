#!/usr/bin/env python3
"""Commands:
  python run.py ideas                 trending ideas (suggestions only)
  python run.py generate              nightly job: build drafts into the review queue
  python run.py notify                send new drafts to Telegram
  python run.py telegram-sync         apply your Telegram Approve/Deny replies
  python run.py review                your 10-minute review (approve / reject / skip)
  python run.py publish [--live]      post approved items (dry-run unless --live)
  python run.py linkinbio             rebuild the link-in-bio page
"""
import os
import re
import sys
import uuid
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from bot import store, research, draft, render, checks, publish, linkinbio, affiliate, notify, telegram_sync, formats, voice
from bot.config import load_config, OUTPUT

_ROTATION = formats._ROTATION


def _adapt_caption(caption: str, fmt: str) -> str:
    """Draft captions say 'swipe'. Fix that for formats that cannot be swiped."""
    if fmt == "reel":
        return caption.replace("Swipe for", "Watch for")
    if fmt == "single":
        parts = re.split(r"(?<=[.!?])\s+", caption)
        return " ".join(x for x in parts if not x.lower().startswith("swipe"))
    return caption


def _should_generate(cfg, items) -> bool:
    """Scheduled runs only draft for tomorrow's post day, once. Manual runs always draft."""
    if os.environ.get("GITHUB_EVENT_NAME") == "workflow_dispatch" or "--force" in sys.argv:
        return True
    days = cfg.get("preferred_days")
    if not days:
        return True
    now = datetime.now(ZoneInfo(cfg["timezone"]))
    if (now + timedelta(days=1)).weekday() not in days:
        print(f"no post day tomorrow ({(now + timedelta(days=1)).strftime('%A')}); nothing to draft")
        return False
    tomorrow = (now + timedelta(days=1)).date().isoformat()
    if any(i.get("for_date") == tomorrow for i in items):
        print(f"already drafted for {tomorrow}")
        return False
    return True


def _render_item(d, item_id, p, cfg, fmt):
    """Returns (images, video). Reels fall back to a carousel if rendering fails."""
    out = OUTPUT / item_id
    brand = cfg["brand_name"]
    if fmt == "single":
        return formats.render_single(d, item_id, brand, out), None, "single"
    if fmt == "reel":
        try:
            from bot import reel
            use_voice = cfg.get("reel_voice") and voice.available()
            fn = reel.render_reel_vo if use_voice else reel.render_reel_motion
            try:
                video = fn(d, item_id, brand, out)
            except Exception as e:
                if not use_voice:
                    raise
                print(f"  narration failed ({e}); silent reel instead")
                video = reel.render_reel_motion(d, item_id, brand, out)
            for f in out.glob(f"{item_id}_*"):      # keep the mp4 and the poster frame only
                if f.name not in (video, f"{item_id}_m0_0.png"):
                    f.unlink()
            return [f"{item_id}_m0_0.png"], video, "reel"
        except Exception as e:
            print(f"  reel render failed ({e}); using carousel instead")
    return render.render_carousel(d, item_id, brand, out), None, "carousel"


def cmd_generate(cfg):
    items = store.load()
    if not _should_generate(cfg, items):
        return
    fmt = os.environ.get("FORCE_FORMAT") or _ROTATION[len(items) % len(_ROTATION)]
    tomorrow = (datetime.now(ZoneInfo(cfg["timezone"])) + timedelta(days=1)).date().isoformat()
    only = os.environ.get("FORCE_PRODUCT")
    picks = [q for q in research.load_products() if q["id"] == only] if only else research.pick_products(1)
    for p in picks:
        d = draft.make_draft(p, cfg)
        try:
            age_h = (datetime.now() - datetime.fromisoformat(p["price_checked"])).total_seconds() / 3600
        except Exception:
            age_h = 1e9
        if age_h > cfg["rules"]["max_price_age_hours"]:   # never show a stale price
            d["slides"][0]["body"] = d["slides"][0]["body"].split("\n")[0]
        d["caption"] = _adapt_caption(d["caption"], fmt)
        item_id = datetime.now().strftime("%Y%m%d") + "-" + p["id"] + "-" + uuid.uuid4().hex[:4]
        images, video, fmt_used = _render_item(d, item_id, p, cfg, fmt)
        item = {
            "id": item_id,
            "product_id": p["id"],
            "product_name": p["name"],
            "price": p["price"],
            "price_checked": p["price_checked"],
            "affiliate_link": affiliate.build_link(p, cfg),
            "slides": d["slides"],
            "caption": draft.final_caption(d, cfg),
            "images": images,
            "format": fmt_used,
            "for_date": tomorrow,
            "status": "draft",
            "created_at": datetime.now().isoformat(timespec="seconds"),
        }
        if video:
            item["video"] = video
        item["flags"] = checks.run_checks(item, cfg)
        items.append(item)
        print(f"drafted {item_id} ({fmt_used})  flags={item['flags'] or 'none'}")
    store.save(items)


def cmd_review(cfg):
    items = store.load()
    todo = [i for i in items if i["status"] == "draft"]
    if not todo:
        print("Nothing to review.")
        return
    for n, i in enumerate(todo, 1):
        i["flags"] = checks.run_checks(i, cfg)  # re-check (prices age)
        print("=" * 60)
        print(f"[{n}/{len(todo)}] {i['product_name']}  ${i['price']} (checked {i['price_checked']})")
        print(f"link: {i['affiliate_link']}")
        print(f"images: output/{i['id']}/")
        for s in i["slides"]:
            print(f"  - {s['title']}: {s['body'].replace(chr(10), ' | ')}")
        print(f"\ncaption:\n{i['caption']}\n")
        print("FLAGS:", i["flags"] or "none")
        while True:
            a = input("[a]pprove  [r]eject  [s]kip > ").strip().lower()
            if a == "a":
                if i["flags"]:
                    print("Fix the flags first (edit data/products.csv or config.yaml, then regenerate).")
                    continue
                i["status"] = "approved"
                break
            if a == "r":
                i["status"] = "rejected"
                break
            if a == "s":
                break
    store.save(items)


def cmd_publish(cfg, live, limit=None):
    items = store.load()
    posted = 0
    for i in items:
        if i["status"] != "approved":
            continue
        if limit is not None and posted >= limit:
            break
        posted += 1
        if live and checks.run_checks(i, cfg):
            print(f"skip {i['id']}: failed re-check {checks.run_checks(i, cfg)}")
            continue
        media_id = publish.publish_item(i, cfg, dry_run=not live)
        if live:
            i["status"] = "published"
            i["published_at"] = datetime.now().isoformat(timespec="seconds")
            i["media_id"] = media_id
            try:
                notify.send_text(f"Posted: {i['product_name']}")
            except Exception as e:
                print(f"telegram notice failed: {e}")
    store.save(items)
    if live:
        print("rebuilt", linkinbio.build(cfg))


def main():
    cfg = load_config()
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "ideas":
        print("\n".join(research.trending_ideas()) or "No feed reachable.")
    elif cmd == "generate":
        cmd_generate(cfg)
    elif cmd == "notify":
        notify.notify_drafts(cfg)
    elif cmd == "telegram-sync":
        telegram_sync.sync(cfg)
    elif cmd == "review":
        cmd_review(cfg)
    elif cmd == "publish":
        limit = int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else None
        cmd_publish(cfg, live="--live" in sys.argv, limit=limit)
    elif cmd == "linkinbio":
        print(linkinbio.build(cfg))
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
