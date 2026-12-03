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
    req = urllib.request.Request(url, headers={
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
    })
    with urllib.request.urlopen(req, context=ctx, timeout=20) as r:
        return r.read().decode('utf-8', errors='ignore')

def get_latest_price(code_suffix):
    """code_suffix 例如 03275.PH 或 03275.FU"""
    url = f"https://ds1.aastocks.com/chart/getWatchList?id={code_suffix}"
    try:
        data = json.loads(fetch(url))
        stocks = data.get("stocks", [])
        if stocks and stocks[0].get("data"):
            # 最後一筆 [timestamp, price]
            return float(stocks[0]["data"][-1][1])
    except Exception as e:
        print(f"取得 {code_suffix} 失敗: {e}")
    return None

def scrape():
    print("正在抓取暗盤頁面...")
    html = fetch("https://www.aastocks.com/tc/stocks/market/ipo/greymarket.aspx")
    
    # 找出今天有暗盤的股票（例如 03275）
    codes = re.findall(r'(\d{4,5})\.(?:PH|FU|HK)', html)
    if not codes:
        print("今天沒有找到暗盤股票")
        return []
    
    code = codes[0]  # 取第一個（通常只有一檔）
    print(f"發現暗盤股票: {code}.HK")
    
    ph_price = get_latest_price(f"{code}.PH")
    fu_price = get_latest_price(f"{code}.FU")
    
    if ph_price is None and fu_price is None:
        print("無法取得價格")
        return []
    
    now = datetime.now(timezone(timedelta(hours=8)))
    row = {
        "date": now.strftime("%Y-%m-%d"),
        "time": now.strftime("%H:%M"),
        "code": f"{code}.HK",
        "futu_price": fu_price or 0,
        "phillip_price": ph_price or 0,
        "futu_turnover": 0,      # 目前這個 API 沒給成交額
        "phillip_turnover": 0,
    }
    row["spread"] = round(row["futu_price"] - row["phillip_price"], 2)
    
    print(f"成功: 富途 {row['futu_price']} / 輝立 {row['phillip_price']}  價差 {row['spread']}")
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
        except:
            pass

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

    print(f"本次新增 {added} 條，累計 {len(existing)} 條")

if __name__ == "__main__":
    main()
