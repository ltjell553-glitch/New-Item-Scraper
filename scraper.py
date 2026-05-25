import requests
from bs4 import BeautifulSoup
import json
import time
import os
import hashlib
from datetime import datetime
import re

# ── Config ─────────────────────────────────────────────────────────────────
RECIPIENT_EMAIL = "ltjell553@gmail.com"
RESEND_API_KEY  = os.environ.get("RESEND_API_KEY", "")
CHECK_INTERVAL  = 300  # 5 minutes
SEEN_FILE       = "seen_items.json"
DOORZO_BASE     = "https://doorzo.com/en/search"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                  "AppleWebKit/537.36 (KHTML, like Gecko) "
                  "Chrome/120.0.0.0 Safari/537.36",
    "Accept-Language": "en-US,en;q=0.9,ja;q=0.8",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Referer": "https://doorzo.com/",
}

# ── Search terms (EN + JP) ─────────────────────────────────────────────────
SEARCH_TERMS = [
    ("Prada Sport Jacket",               "プラダスポーツ ジャケット"),
    ("Prada Sport Bag",                  "プラダスポーツ バッグ"),
    ("Prada Sport Shirt",                "プラダスポーツ シャツ"),
    ("Prada Sport Archive",              "プラダスポーツ アーカイブ"),
    ("Burberry Black Label Scarf",       "バーバリーブラックレーベル スカーフ"),
    ("Montbell Superior Down Jacket",    "モンベル スペリオダウン ジャケット"),
    ("Montbell 2-Tone Down Jacket",      "モンベル 2トーン ダウンジャケット"),
    ("Studio Nicholson Puch Denim",      "スタジオニコルソン プーチ デニム"),
    ("Studio Nicholson Sorte Pleated",   "スタジオニコルソン ソルテ プリーツ"),
]

# ── Doorzo scraper ─────────────────────────────────────────────────────────
def search_doorzo(label, term):
    items = []
    try:
        params = {
            "keyword": term,
            "sort":    "created_at",
            "order":   "desc",
        }
        resp = requests.get(
            DOORZO_BASE, params=params, headers=HEADERS, timeout=20
        )
        if resp.status_code != 200:
            print(f"[WARN] {resp.status_code} for '{term}'")
            return items

        soup = BeautifulSoup(resp.text, "lxml")

        # Real selectors from inspected HTML
        cards = soup.select("a.goods-item")

        if not cards:
            print(f"[WARN] No cards found for '{term}' — page may have changed")
            # Debug: print first 500 chars of HTML to help diagnose
            print(f"[DEBUG] HTML snippet: {resp.text[:500]}")
            return items

        for card in cards[:20]:
            try:
                # Title
                title_el = card.select_one("div.name")
                title = title_el.get_text(strip=True) if title_el else ""

                # Price — prefer "Current" price box, fall back to first price
                price_box = card.select_one("div.price-now p.price-com")
                if not price_box:
                    price_box = card.select_one("p.price-com")
                if price_box:
                    # Strip the ¥ unit span and get the number
                    unit = price_box.select_one("span.unit")
                    if unit:
                        unit.decompose()
                    price = "¥" + price_box.get_text(strip=True).replace("<!---->", "").strip()
                else:
                    price = "N/A"

                # Link
                href = card.get("href", "")
                if href and not href.startswith("http"):
                    link = "https://doorzo.com" + href
                else:
                    link = href

                # Image
                img_el = card.select_one("img.goods-img")
                image = img_el.get("src", "") if img_el else ""

                # Time left (bonus info)
                time_el = card.select_one("div.time div.value")
                time_left = time_el.get_text(strip=True) if time_el else ""

                if title and link:
                    item_id = hashlib.md5(link.encode()).hexdigest()
                    items.append({
                        "id":         item_id,
                        "label":      label,
                        "title":      title,
                        "price":      price,
                        "link":       link,
                        "image":      image,
                        "time_left":  time_left,
                        "found":      datetime.now().isoformat(),
                    })
            except Exception as e:
                print(f"[WARN] Card parse error: {e}")
                continue

    except Exception as e:
        print(f"[ERROR] Search failed for '{term}': {e}")

    return items


# ── Seen items (file-based, Railway-safe with env var seed) ────────────────
def load_seen():
    if os.path.exists(SEEN_FILE):
        with open(SEEN_FILE) as f:
            return set(json.load(f))
    return set()

def save_seen(seen):
    with open(SEEN_FILE, "w") as f:
        json.dump(list(seen), f)


# ── Email via Resend ───────────────────────────────────────────────────────
def send_email(new_items):
    if not RESEND_API_KEY:
        print("[ERROR] RESEND_API_KEY not set — skipping email")
        return

    # Group by label
    grouped = {}
    for item in new_items:
        grouped.setdefault(item["label"], []).append(item)

    html_parts = [f"""
    <html><body style="font-family:Arial,sans-serif;max-width:640px;margin:auto;color:#1A2B4A;">
    <div style="background:#1A2B4A;padding:14px 18px;border-radius:6px 6px 0 0;">
        <h2 style="color:white;margin:0;font-size:16px;">🛍️ New Item Alert — {len(new_items)} item(s)</h2>
        <p style="color:#A0B8C8;margin:4px 0 0;font-size:11px;">
            {datetime.now().strftime("%d %b %Y, %H:%M")}
        </p>
    </div>
    """]

    for label, items in grouped.items():
        html_parts.append(f"""
        <h3 style="color:#1A2B4A;border-bottom:2px solid #007B8A;
                   padding:8px 0 4px;margin:16px 0 8px;font-size:13px;">
            {label} &nbsp;<span style="color:#888;font-weight:normal;">
            ({len(items)} new)</span>
        </h3>
        """)
        for item in items:
            img_html = (
                f'<img src="{item["image"]}" '
                f'style="width:90px;height:90px;object-fit:cover;'
                f'border-radius:4px;flex-shrink:0;" />'
            ) if item["image"] else ""

            time_html = (
                f'<span style="color:#888;font-size:10px;margin-left:8px;">'
                f'⏱ {item["time_left"]} left</span>'
            ) if item["time_left"] else ""

            html_parts.append(f"""
            <div style="display:flex;gap:12px;padding:10px;margin-bottom:6px;
                        background:#f8f9fa;border-radius:6px;
                        border-left:4px solid #007B8A;align-items:flex-start;">
                {img_html}
                <div style="flex:1;min-width:0;">
                    <div style="font-size:12px;color:#1A2B4A;font-weight:bold;
                                margin-bottom:4px;line-height:1.3;">
                        {item['title'][:120]}{'...' if len(item['title'])>120 else ''}
                    </div>
                    <div style="font-size:15px;color:#E07B39;font-weight:bold;">
                        {item['price']} {time_html}
                    </div>
                    <a href="{item['link']}"
                       style="display:inline-block;margin-top:6px;padding:4px 12px;
                              background:#1A2B4A;color:white;text-decoration:none;
                              border-radius:4px;font-size:11px;">
                        View Item →
                    </a>
                </div>
            </div>
            """)

    html_parts.append("</body></html>")
    html = "".join(html_parts)

    try:
        resp = requests.post(
            "https://api.resend.com/emails",
            headers={
                "Authorization": f"Bearer {RESEND_API_KEY}",
                "Content-Type":  "application/json",
            },
            json={
                "from":    "Item Alerts <onboarding@resend.dev>",
                "to":      [RECIPIENT_EMAIL],
                "subject": f"🛍️ {len(new_items)} new item(s) — "
                           f"{datetime.now().strftime('%d %b %H:%M')}",
                "html":    html,
            },
            timeout=15,
        )
        if resp.status_code in (200, 201):
            print(f"[OK] Email sent — {len(new_items)} items")
        else:
            print(f"[ERROR] Resend {resp.status_code}: {resp.text}")
    except Exception as e:
        print(f"[ERROR] Email failed: {e}")


# ── Main loop ──────────────────────────────────────────────────────────────
def run():
    print(f"[START] Scraper running — {len(SEARCH_TERMS)} terms, "
          f"checking every {CHECK_INTERVAL}s")
    print(f"[INFO]  Alerts → {RECIPIENT_EMAIL}")

    while True:
        seen     = load_seen()
        new_items = []

        for label, jp_term in SEARCH_TERMS:
            # Search Japanese term (more results on Japanese platforms)
            print(f"[SEARCH] {label} ({jp_term})")
            results = search_doorzo(label, jp_term)

            # Also search English term
            results += search_doorzo(label, label)

            for item in results:
                if item["id"] not in seen:
                    new_items.append(item)
                    seen.add(item["id"])

            time.sleep(3)  # polite delay

        if new_items:
            print(f"[ALERT] {len(new_items)} new item(s) — sending email")
            send_email(new_items)
        else:
            print(f"[OK] No new items — sleeping {CHECK_INTERVAL}s")

        save_seen(seen)
        time.sleep(CHECK_INTERVAL)


if __name__ == "__main__":
    run()
