"""Publishes approved carousels with the official Instagram Graph API (no scraping, no bots).
Env: IG_USER_ID, IG_ACCESS_TOKEN. Images must be reachable at config instagram.public_base_url."""
import os
import time
import requests


def _post(url, data):
    r = requests.post(url, data=data, timeout=60)
    if not r.ok:
        raise RuntimeError(f"Instagram API error {r.status_code}: {r.text}")
    return r.json()


def publish_carousel(item: dict, cfg: dict, dry_run: bool = True) -> str:
    base = cfg["instagram"]["public_base_url"].rstrip("/")
    ver = cfg["instagram"]["api_version"]
    urls = [f"{base}/{item['id']}/{name}" for name in item["images"]]

    if dry_run:
        print(f"[dry-run] would publish {item['id']} with {len(urls)} images")
        print(f"[dry-run] caption:\n{item['caption']}\n")
        return "dry-run"

    uid, token = os.environ["IG_USER_ID"], os.environ["IG_ACCESS_TOKEN"]
    api = f"https://graph.facebook.com/{ver}/{uid}"

    children = []
    for u in urls:
        res = _post(f"{api}/media", {"image_url": u, "is_carousel_item": "true", "access_token": token})
        children.append(res["id"])

    container = _post(f"{api}/media", {
        "media_type": "CAROUSEL",
        "children": ",".join(children),
        "caption": item["caption"],
        "access_token": token,
    })["id"]

    for _ in range(12):  # wait until the container is ready
        s = requests.get(f"https://graph.facebook.com/{ver}/{container}",
                         params={"fields": "status_code", "access_token": token}, timeout=30).json()
        if s.get("status_code") == "FINISHED":
            break
        time.sleep(5)

    return _post(f"{api}/media_publish", {"creation_id": container, "access_token": token})["id"]


def _wait_ready(container, token, ver, tries=24):
    for _ in range(tries):
        s = requests.get(f"https://graph.facebook.com/{ver}/{container}",
                         params={"fields": "status_code", "access_token": token}, timeout=30).json()
        if s.get("status_code") == "FINISHED":
            return
        if s.get("status_code") == "ERROR":
            raise RuntimeError(f"Instagram could not process the media: {s}")
        time.sleep(5)


def publish_single(item: dict, cfg: dict, dry_run: bool = True) -> str:
    base = cfg["instagram"]["public_base_url"].rstrip("/")
    ver = cfg["instagram"]["api_version"]
    url = f"{base}/{item['id']}/{item['images'][0]}"
    if dry_run:
        print(f"[dry-run] would publish single image {item['id']}\n[dry-run] caption:\n{item['caption']}\n")
        return "dry-run"
    uid, token = os.environ["IG_USER_ID"], os.environ["IG_ACCESS_TOKEN"]
    api = f"https://graph.facebook.com/{ver}/{uid}"
    container = _post(f"{api}/media", {"image_url": url, "caption": item["caption"], "access_token": token})["id"]
    _wait_ready(container, token, ver)
    return _post(f"{api}/media_publish", {"creation_id": container, "access_token": token})["id"]


def publish_reel(item: dict, cfg: dict, dry_run: bool = True) -> str:
    base = cfg["instagram"]["public_base_url"].rstrip("/")
    ver = cfg["instagram"]["api_version"]
    url = f"{base}/{item['id']}/{item['video']}"
    if dry_run:
        print(f"[dry-run] would publish reel {item['id']} from {url}\n[dry-run] caption:\n{item['caption']}\n")
        return "dry-run"
    uid, token = os.environ["IG_USER_ID"], os.environ["IG_ACCESS_TOKEN"]
    api = f"https://graph.facebook.com/{ver}/{uid}"
    container = _post(f"{api}/media", {"media_type": "REELS", "video_url": url, "caption": item["caption"],
                                       "share_to_feed": "true", "access_token": token})["id"]
    _wait_ready(container, token, ver, tries=60)
    return _post(f"{api}/media_publish", {"creation_id": container, "access_token": token})["id"]


def publish_item(item: dict, cfg: dict, dry_run: bool = True) -> str:
    fmt = item.get("format", "carousel")
    if fmt == "reel" and item.get("video"):
        return publish_reel(item, cfg, dry_run)
    if fmt == "single":
        return publish_single(item, cfg, dry_run)
    return publish_carousel(item, cfg, dry_run)
