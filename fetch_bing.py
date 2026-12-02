#!/usr/bin/env python3
"""
Bing 每日壁纸索引维护（网页壳版）
- 站点只存元数据，图片全部引用 Bing 服务器：预览与下载都走 bing.com 直链
- 调 Bing HPImageArchive 接口（mkt=zh-CN），取近 8 天（传 16 时约 16 天）元数据
- 日期按北京时间换算（fullstartdate 为 UTC）；缺失日期补进、同日期图不符就地修正
  public/data/index.json（字段 date/title/copyright/copyrightlink/urlbase）
- 索引按日期倒序；重复运行无副作用（幂等）
- 前端按 urlbase 拼各档地址：_UHD.jpg=4K、_UHD.jpg&w=2560&h=1440=2K、_1920x1080.jpg=1080P
"""
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

CN_TZ = timezone(timedelta(hours=8))

BING_API = "https://www.bing.com/HPImageArchive.aspx"
ROOT = Path(__file__).resolve().parent
INDEX = ROOT / "public" / "data" / "index.json"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}


def fetch_metadata(days: int) -> list:
    # idx=0 取最近 8 天；days>8 时再取 idx=7 窗口，合计覆盖约 16 天
    windows = [(0, 8)] if days <= 8 else [(0, 8), (7, 8)]
    images, seen = [], set()
    for idx, n in windows:
        resp = requests.get(
            BING_API,
            params={"format": "js", "idx": idx, "n": n, "mkt": "zh-CN"},
            headers=HEADERS, timeout=15,
        )
        resp.raise_for_status()
        for img in resp.json()["images"]:
            if img["urlbase"] not in seen:
                seen.add(img["urlbase"])
                images.append(img)
    return images


def parse_date(fullstartdate: str) -> str:
    # fullstartdate 是 UTC 时间戳（如 202611301600）；zh-CN 壁纸日以北京时间
    # 00:00 为界（= UTC 前一日 16:00），必须换算到北京时间再取日期，
    # 直接用 UTC 日期会整体差一天（2026-12-02 实测教训）
    dt = datetime.strptime(fullstartdate, "%Y%m%d%H%M").replace(
        tzinfo=timezone.utc)
    return dt.astimezone(CN_TZ).strftime("%Y-%m-%d")


def parse_title(copyright_text: str) -> str:
    # zh-CN 的 copyright 形如「标题 (© 作者)」，取括号前为标题
    return copyright_text.split(" (")[0].strip() or copyright_text.strip()


def main():
    days = int(sys.argv[1]) if len(sys.argv) > 1 else 8
    entries = []
    if INDEX.exists():
        entries = json.loads(INDEX.read_text(encoding="utf-8"))
    by_date = {e["date"]: e for e in entries}
    new_count = fix_count = 0
    for img in fetch_metadata(days):
        date = parse_date(img["fullstartdate"])
        fresh = {
            "date": date,
            "title": parse_title(img.get("copyright", "")),
            "copyright": img.get("copyright", ""),
            "copyrightlink": img.get("copyrightlink", ""),
            "urlbase": img.get("urlbase", ""),
        }
        old = by_date.get(date)
        if old is None:
            entries.append(fresh)
            by_date[date] = fresh
            new_count += 1
            print(f"[add] {date} {fresh['title']}")
        elif old.get("urlbase") != fresh["urlbase"]:
            # 同日期图对不上：以 Bing 接口为准就地修正（防日期错位残留）
            old.update(fresh)
            fix_count += 1
            print(f"[fix] {date} {fresh['title']}")
    entries.sort(key=lambda e: e["date"], reverse=True)
    INDEX.parent.mkdir(parents=True, exist_ok=True)
    INDEX.write_text(
        json.dumps(entries, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"[done] 新增 {new_count} 条、修正 {fix_count} 条，索引共 {len(entries)} 条")


if __name__ == "__main__":
    main()
