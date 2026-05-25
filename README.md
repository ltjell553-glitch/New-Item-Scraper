# Item Scraper — Prada Sport / Montbell / Studio Nicholson Alerts

Monitors Doorzo.com every 5 minutes for new listings matching your search terms.
Sends email alerts to ltjell553@gmail.com via Resend.

## Setup

### 1. Get a Resend API key (free)
1. Go to resend.com and sign up
2. Click "API Keys" → "Create API Key"
3. Copy the key — looks like `re_xxxxxxxxxx`

### 2. Deploy to Railway
1. Push this folder to a GitHub repo
2. Go to railway.app → New Project → Deploy from GitHub
3. Under "Variables", add:
   - `RESEND_API_KEY` = your key from step 1
4. Railway will start the worker automatically

## Search terms monitored
- Prada Sport Jacket / Bag / Shirt / Archive
- Burberry Black Label Scarf
- Montbell Superior Down / 2-Tone Down Jacket
- Studio Nicholson Puch Denim / Sorte Pleated

All terms searched in both English and Japanese.

## Notes
- Checks every 5 minutes
- Tracks seen items in seen_items.json to avoid duplicate alerts
- Source platform (Mercari, Rakuten, Yahoo Auctions) shown in each alert
