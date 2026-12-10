"""Generates a static link-in-bio page (output/linkinbio/index.html) from published items.
Host it anywhere static (GitHub Pages, Netlify, Cloudflare Pages) and put the URL in your bio."""
import html
from .config import DOCS
from . import store


def build(cfg: dict) -> str:
    items = [i for i in store.load() if i["status"] in ("published", "approved")]
    items.sort(key=lambda i: i.get("published_at") or i["created_at"], reverse=True)
    cards = ""
    for i in items:
        cards += f"""
    <a class="card" href="{html.escape(i['affiliate_link'])}" rel="sponsored noopener" target="_blank">
      <img src="output/{i['id']}/{i['images'][0]}" alt="">
      <div><strong>{html.escape(i['product_name'])}</strong>
      <span>${html.escape(str(i['price']))} when checked</span></div>
    </a>"""
    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(cfg['brand_name'])} picks</title>
<style>
body{{margin:0;background:#0F1115;color:#F5F5F2;font:16px/1.5 system-ui,sans-serif}}
main{{max-width:480px;margin:0 auto;padding:32px 20px}}
h1{{font-size:22px;margin:0 0 6px}} p.d{{color:#8A8F98;font-size:13px;margin:0 0 24px}}
.card{{display:flex;gap:14px;align-items:center;background:#181B21;border-radius:14px;padding:12px;margin-bottom:12px;text-decoration:none;color:inherit}}
.card img{{width:72px;height:90px;object-fit:cover;border-radius:8px}}
.card span{{display:block;color:#8A8F98;font-size:13px}}
</style></head><body><main>
<h1>{html.escape(cfg['brand_name'])}</h1>
<p class="d"><b>As an Amazon Associate I earn from qualifying purchases.</b><br>Affiliate disclosure: I earn a commission if you buy through these links, at no extra cost to you. Prices change; check the store for the current price.</p>{cards}
</main></body></html>"""
    DOCS.mkdir(parents=True, exist_ok=True)
    (DOCS / "index.html").write_text(page)
    return str(DOCS / "index.html")
