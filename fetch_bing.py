#!/usr/bin/env python3
"""
Bing 每日壁纸索引维护（网页壳版）
- 站点只存元数据，图片全部引用 Bing 服务器：预览与下载都走 bing.com 直链
- 调 Bing HPImageArchive 接口（mkt=zh-CN），一次取近 8 天元数据
- 缺失日期补进 public/data/index.json（字段 date/title/copyright/copyrightlink/urlbase）
- 索引按日期倒序；重复运行无副作用（幂等）
- 前端按 urlbase 拼各档地址：_UHD.jpg=4K、_UHD.jpg&w=2560&h=1440=2K、_1920x1080.jpg=1080P
"""
import json
import sys
from pathlib import Path

import requests

BING_API = "https://www.bing.com/HPImageArchive.aspx"
ROOT = Path(__file__).resolve().parent
INDEX = ROOT / "public" / "data" / "index.json"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}


def fetch_metadata(days: int) -> list:
    resp = requests.get(
        BING_API,
        params={"format": "js", "idx": 0, "n": days, "mkt": "zh-CN"},
        headers=HEADERS, timeout=15,
    )
    resp.raise_for_status()
    return resp.json()["images"]


def parse_date(startdate: str) -> str:
    return f"{startdate[:4]}-{startdate[4:6]}-{startdate[6:8]}"


def parse_title(copyright_text: str) -> str:
    # zh-CN 的 copyright 形如「标题 (© 作者)」，取括号前为标题
    return copyright_text.split(" (")[0].strip() or copyright_text.strip()


def main():
    days = int(sys.argv[1]) if len(sys.argv) > 1 else 8
    entries = []
    if INDEX.exists():
        entries = json.loads(INDEX.read_text(encoding="utf-8"))
    known = {e["date"] for e in entries}
    new_count = 0
    for img in fetch_metadata(days):
        date = parse_date(img["startdate"])
        if date in known:
            continue
        entries.append({
            "date": date,
            "title": parse_title(img.get("copyright", "")),
            "copyright": img.get("copyright", ""),
            "copyrightlink": img.get("copyrightlink", ""),
            "urlbase": img.get("urlbase", ""),
        })
        known.add(date)
        new_count += 1
        print(f"[add] {date} {entries[-1]['title']}")
    entries.sort(key=lambda e: e["date"], reverse=True)
    INDEX.parent.mkdir(parents=True, exist_ok=True)
    INDEX.write_text(
        json.dumps(entries, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"[done] 新增 {new_count} 条，索引共 {len(entries)} 条")


if __name__ == "__main__":
    main()
