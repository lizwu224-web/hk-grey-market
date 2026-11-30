import json
import os
import re
from datetime import datetime, timezone, timedelta

import requests
from bs4 import BeautifulSoup

URL = "https://www.aastocks.com/tc/stocks/market/ipo/greymarket.aspx"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
}

DATA_FILE = "data.json"


def parse_num(text):
    if not text:
        return None
    text = text.strip().replace(",", "")
    m = re.search(r"[\d.]+", text)
    return float(m.group()) if m else None


def normalize_header(text):
    """去除空白和不可見字符，便於做列名匹配"""
    return re.sub(r"\s+", "", text.strip())


def build_header_map(header_row):
    """
    從表頭行構建「列名 → 索引」映射。
    使用包含匹配（in），避免 AAStocks 在列名中添加括號說明導致完全匹配失敗。
    """
    headers = [normalize_header(th.get_text(strip=True)) for th in header_row.find_all(["th", "td"])]
    col_map = {}

    for idx, h in enumerate(headers):
        h_lower = h.lower()

        # 代號列
        if any(k in h_lower for k in ("代號", "代号", "代码", "symbol", "code")):
            col_map.setdefault("code", idx)

        # 富途價格列：包含“富途”且不包含“成交”
        if "富途" in h and "成交" not in h:
            col_map.setdefault("futu_price", idx)

        # 輝立價格列：包含“輝立”或“辉立”且不包含“成交”
        if ("輝立" in h or "辉立" in h) and "成交" not in h:
            col_map.setdefault("phillip_price", idx)

        # 富途成交列
        if "富途" in h and "成交" in h:
            col_map.setdefault("futu_turnover", idx)

        # 輝立成交列
        if ("輝立" in h or "辉立" in h) and "成交" in h:
            col_map.setdefault("phillip_turnover", idx)

    return col_map


def scrape():
    resp = requests.get(URL, headers=HEADERS, timeout=30)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    rows = []

    for table in soup.find_all("table"):
        header_text = table.get_text(" ", strip=True)
        if "富途" not in header_text or "輝立" not in header_text:
            continue

        header_row = None
        for tr in table.find_all("tr"):
            tr_text = tr.get_text(" ", strip=True)
            if ("富途" in tr_text or "輝立" in tr_text) and ("代號" in tr_text or "代码" in tr_text):
                header_row = tr
                break

        if header_row is None:
            continue

        col_map = build_header_map(header_row)

        required = {"code", "futu_price", "phillip_price", "futu_turnover", "phillip_turnover"}
        if not required.issubset(col_map.keys()):
            print(f"[警告] 表頭缺少必需列，已找到：{col_map}")
            continue

        for tr in table.find_all("tr"):
            tds = tr.find_all("td")
            if len(tds) <= max(col_map.values()):
                continue

            code_text = tds[col_map["code"]].get_text(strip=True)
            code_match = re.search(r"\d{4,5}\.HK", code_text, re.IGNORECASE)
            if not code_match:
                continue

            row = {
                "date": datetime.now(timezone(timedelta(hours=8))).strftime("%Y-%m-%d"),
                "time": datetime.now(timezone(timedelta(hours=8))).strftime("%H:%M"),
                "code": code_match.group().upper(),
                "futu_price": parse_num(tds[col_map["futu_price"]].get_text(strip=True)),
                "phillip_price": parse_num(tds[col_map["phillip_price"]].get_text(strip=True)),
                "futu_turnover": parse_num(tds[col_map["futu_turnover"]].get_text(strip=True)),
                "phillip_turnover": parse_num(tds[col_map["phillip_turnover"]].get_text(strip=True)),
            }

            if row["futu_price"] is not None and row["phillip_price"] is not None:
                row["spread"] = round(row["futu_price"] - row["phillip_price"], 2)
            else:
                row["spread"] = None

            rows.append(row)

        break

    return rows


def main():
    new_rows = scrape()

    existing = []
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            existing = json.load(f)

    # 使用 (日期, 時間, 代號) 作為唯一標識去重
    seen = {(r["date"], r.get("time", ""), r["code"]) for r in existing}
    added = 0
    for r in new_rows:
        key = (r["date"], r.get("time", ""), r["code"])
        if key not in seen:
            existing.append(r)
            seen.add(key)
            added += 1

    existing.sort(key=lambda x: (x["date"], x.get("time", ""), x["code"]))

    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(existing, f, ensure_ascii=False, indent=2)

    print(f"本次新增 {added} 條，累計 {len(existing)} 條")


if __name__ == "__main__":
    main()
