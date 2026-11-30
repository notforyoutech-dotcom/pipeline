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
import sys
import uuid
from datetime import datetime, timedelta

from bot import store, research, draft, render, checks, publish, linkinbio, affiliate, notify, telegram_sync
from bot.config import load_config, OUTPUT


def cmd_generate(cfg):
    picks = research.pick_products(cfg["posts_per_day"])
    items = store.load()
    for p in picks:
        d = draft.make_draft(p, cfg)
        item_id = datetime.now().strftime("%Y%m%d") + "-" + p["id"] + "-" + uuid.uuid4().hex[:4]
        images = render.render_carousel(d, item_id, cfg["brand_name"], OUTPUT / item_id)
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
            "status": "draft",
            "created_at": datetime.now().isoformat(timespec="seconds"),
        }
        item["flags"] = checks.run_checks(item, cfg)
        items.append(item)
        print(f"drafted {item_id}  flags={item['flags'] or 'none'}")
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
        media_id = publish.publish_carousel(i, cfg, dry_run=not live)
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
