# Stablecoin Rulebook

Source for https://stablecoinrulebook.com, published by Rulebook Research.

- `content/posts/` – articles (Markdown with a short front-matter block)
- `content/pages/` – About, Contact, Disclaimer, Privacy
- `static/` – CSS, favicon.ico, robots.txt, ads.txt, _headers (copied as-is)
- `functions/` – Cloudflare Pages middleware (www host 301 to the apex)
- `build.py` – builds the static site into `public/`, including `/llms.txt`, `/llms-full.txt` and `/.well-known/agent-card.json`

Build locally:

    pip install -r requirements.txt
    python build.py

Information only; not legal, tax or investment advice.
