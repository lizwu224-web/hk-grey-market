import json
import os
import re
import urllib.request
import ssl
from datetime import datetime, timezone, timedelta

DATA_FILE = "data.json"

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

def fetch(url):
    req = urllib.request.Request(
        url,
        headers={
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        }
    )
    with urllib.request.urlopen(req, context=ctx, timeout=25) as response:
        return response.read().decode('utf-8', errors='ignore')

def get_latest_price(code_suffix):
    url = f"https://ds1.aastocks.com/chart/getWatchList?id={code_suffix}"
    try:
        data = json.loads(fetch(url))
        stocks = data.get("stocks", [])
        if stocks and stocks[0].get("data"):
            return float(stocks[0]["data"][-1][1])
    except Exception as e:
        print(f"❌ 取得 {code_suffix} 失敗: {e}")
    return None

def scrape():
    print("🌐 正在抓取暗盤頁面...")
    html = fetch("https://www.aastocks.com/tc/stocks/market/ipo/greymarket.aspx")
    
    codes = re.findall(r'(\d{4,5})\.(?:PH|FU|HK)', html)
    if not codes:
        print("⚠️ 今天沒有找到暗盤股票")
        return []
    
    code = codes[0]
    print(f"✅ 發現暗盤股票: {code}.HK")
    
    ph_price = get_latest_price(f"{code}.PH")   # 輝立
    fu_price = get_latest_price(f"{code}.FU")   # 富途
    
    if ph_price is None and fu_price is None:
        print("❌ 無法取得任何價格")
        return []
    
    now = datetime.now(timezone(timedelta(hours=8)))
    row = {
        "date": now.strftime("%Y-%m-%d"),
        "time": now.strftime("%H:%M"),
        "code": f"{code}.HK",
        "futu_price": round(fu_price or 0, 3),
        "phillip_price": round(ph_price or 0, 3),
        "futu_turnover": 0,
        "phillip_turnover": 0,
    }
    row["spread"] = round(row["futu_price"] - row["phillip_price"], 3)
    
    print(f"🎉 成功 → 富途: {row['futu_price']}  輝立: {row['phillip_price']}  價差: {row['spread']}")
    return [row]

def main():
    new_rows = scrape()
    
    existing = []
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                loaded = json.load(f)
                if isinstance(loaded, list):
                    existing = [r for r in loaded if isinstance(r, dict)]
        except Exception as e:
            print(f"⚠️ 讀取 data.json 失敗: {e}")

    seen = {(r.get("date", ""), r.get("time", ""), r.get("code", "")) for r in existing}
    added = 0
    for r in new_rows:
        key = (r["date"], r["time"], r["code"])
        if key not in seen:
            existing.append(r)
            seen.add(key)
            added += 1

    existing.sort(key=lambda x: (x.get("date", ""), x.get("time", ""), x.get("code", "")))

    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(existing, f, ensure_ascii=False, indent=2)

    print(f"📊 本次新增 {added} 條，累計共 {len(existing)} 條")

if __name__ == "__main__":
    main()
