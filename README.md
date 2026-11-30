# Tech Affiliate Instagram Pipeline

Runs in the cloud on GitHub Actions. No laptop needed. You review drafts on your phone (about 10 minutes a day).

## How it runs
- **9pm Pacific nightly:** Actions generates drafts, renders slides, commits them to the repo.
- **Morning:** you open the review page on your phone, swipe the slides, edit the caption, tap Approve or Reject.
- **9am and 6pm Pacific:** Actions posts ONE approved item per run through the official Instagram API, then rebuilds your link-in-bio page. Nothing approved means nothing posts.
- If a run fails, GitHub emails you.

Times are set in UTC in `.github/workflows/*.yml` and shift by an hour when daylight saving changes.

## One-time setup (needs your identity, so I can't do these for you)
1. **GitHub:** create a PUBLIC repo (free Pages needs public), push this folder, then Settings > Pages > Deploy from branch `main`, folder `/docs`.
   Note: public means your queue, captions and affiliate links are visible. Your affiliate tag is public in every link anyway.
2. **Config:** edit `config.yaml` (brand name, `amazon_tag`, `public_base_url` = `https://YOURUSER.github.io/YOURREPO/output`).
3. **Amazon Associates:** apply, add your Instagram profile as a site. Amazon needs qualifying sales within 180 days of joining. Add other programs under `affiliate.programs`.
4. **Instagram:** Professional account, linked Facebook Page, Meta developer app with `instagram_basic` and `instagram_content_publish`. Get `IG_USER_ID` and an access token. Check Meta's docs for token lifetime and set a reminder to renew if it expires.
5. **Repo secrets** (Settings > Secrets > Actions): `IG_USER_ID`, `IG_ACCESS_TOKEN`, and optional `ANTHROPIC_API_KEY`.
6. **Review page token:** GitHub > Settings > Developer settings > Fine-grained tokens. Select only this repo, permission Contents: read and write. Open `https://YOURUSER.github.io/YOURREPO/review/` on your phone, enter username, repo, token. It is stored on that phone only.
7. **Products:** add rows to `data/products.csv`. Specs, pros, cons and price must come from the product page. Update `price_checked` when you re-verify. Drafts with prices older than 48h get flagged and can't be approved.
8. In the Actions tab, run **generate-drafts** once by hand to test, then approve something and run **publish-approved**.

## Safeguards
- Missing "#ad" or "affiliate" wording, hype words, stale prices, or placeholder data block approval. Checks run again right before posting.
- Facts come only from your CSV, so the AI can't invent specs.
- Official API only. No scraping, no fake engagement.

## Local commands (optional)
```
pip install -r requirements.txt
python run.py generate | review | publish [--live] [--limit N] | linkinbio | ideas
```

## Known limits
Carousels only (no Reels yet). No click analytics. You must keep `products.csv` stocked: when it runs out of fresh rows, posts repeat.
