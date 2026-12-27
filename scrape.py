import json, re, urllib.request
from datetime import datetime, timedelta, timezone
from bs4 import BeautifulSoup

CHANNELS = ["techglaredeals", "pricehistory", "BestSavingDeals01", "dealztrendz"]
posts = []
for name in CHANNELS:
    try:
        req = urllib.request.Request("https://t.me/s/" + name, headers={"User-Agent": "Mozilla/5.0"})
        page = BeautifulSoup(urllib.request.urlopen(req, timeout=20).read(), "html.parser")
        found = page.select(".tgme_widget_message[data-post]")
    except Exception as e:
        print(name, "failed:", e)
        continue
    print(name, "posts found:", len(found))
    posts += found
if not posts:
    raise SystemExit("No posts found in any channel")

try:
    deals = json.load(open("deals.json", encoding="utf-8"))["deals"]
except (FileNotFoundError, ValueError, KeyError):
    deals = []
seen = {d["id"] for d in deals}

for m in posts:
    body = m.select_one(".tgme_widget_message_text")
    if m["data-post"] in seen or not body:
        continue
    links = [a["href"] for a in body.select("a[href^=http]")]
    if not links:
        continue
    photo = m.select_one(".tgme_widget_message_photo_wrap")
    img = re.search(r"url\('(.+?)'\)", photo.get("style", "")) if photo else None
    when = m.select_one("time[datetime]")
    deals.append({"id": m["data-post"], "text": body.get_text(" ", strip=True), "link": links[0],
                  "image": img.group(1) if img else None,
                  "posted": when["datetime"] if when else None})

now = datetime.now(timezone.utc)
deals.sort(key=lambda d: d["posted"] or "", reverse=True)
deals = deals[:200]
json.dump({"checked": now.isoformat(), "deals": deals},
          open("deals.json", "w", encoding="utf-8"), ensure_ascii=False)

# Short list for Muse: last 12 hours, 40 deals at most
recent = [d for d in deals if d["posted"] and now - datetime.fromisoformat(d["posted"]) < timedelta(hours=12)]
lines = [re.sub(r"https?://\S+", "", d["text"])[:120].strip() + " | " + d["link"] for d in recent[:40]]
open("latest.txt", "w", encoding="utf-8").write("\n".join(lines) or "NONE")
