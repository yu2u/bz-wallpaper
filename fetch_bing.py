#!/usr/bin/env python3
"""
Bing 每日壁纸归档（精简版，学 DailyWallpaperHub 的实现方式）
- 调 Bing HPImageArchive 接口（mkt=zh-CN），一次取近 8 天
- 每张存：原图 image.jpg（1920x1080）、缩略图 thumb.jpg（400x225）、meta.json
- 重新生成 public/data/index.json 供画廊读取
- 已归档的日期跳过下载，重复运行无副作用（幂等）
"""
import json
import sys
from pathlib import Path

import requests
from PIL import Image

BING_API = "https://www.bing.com/HPImageArchive.aspx"
BING_BASE = "https://www.bing.com"
THUMB_SIZE = (400, 225)
ROOT = Path(__file__).resolve().parent
OUT = ROOT / "public" / "wallpapers" / "bing"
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


def download(url: str, path: Path):
    r = requests.get(url, headers=HEADERS, timeout=60)
    r.raise_for_status()
    path.write_bytes(r.content)


def make_thumb(image_path: Path, thumb_path: Path):
    with Image.open(image_path) as img:
        img = img.convert("RGB")
        img.thumbnail(THUMB_SIZE, Image.Resampling.LANCZOS)
        img.save(thumb_path, "JPEG", quality=85)


def rebuild_index():
    entries = []
    for meta_path in sorted(OUT.glob("*/meta.json"), reverse=True):
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        d = meta["date"]
        entries.append({
            "date": d,
            "title": meta["title"],
            "copyright": meta["copyright"],
            "copyrightlink": meta.get("copyrightlink", ""),
            "image": f"wallpapers/bing/{d}/image.jpg",
            "thumb": f"wallpapers/bing/{d}/thumb.jpg",
        })
    data_dir = ROOT / "public" / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    (data_dir / "index.json").write_text(
        json.dumps(entries, ensure_ascii=False, indent=1), encoding="utf-8")
    return entries


def main():
    days = int(sys.argv[1]) if len(sys.argv) > 1 else 8
    images = fetch_metadata(days)
    new_count = 0
    for img in images:
        date = parse_date(img["startdate"])
        day_dir = OUT / date
        image_path = day_dir / "image.jpg"
        if image_path.exists() and (day_dir / "meta.json").exists():
            print(f"[skip] {date} 已归档")
            continue
        day_dir.mkdir(parents=True, exist_ok=True)
        full_url = BING_BASE + img["urlbase"] + "_1920x1080.jpg"
        print(f"[fetch] {date} {parse_title(img.get('copyright', ''))}")
        download(full_url, image_path)
        make_thumb(image_path, day_dir / "thumb.jpg")
        meta = {
            "date": date,
            "title": parse_title(img.get("copyright", "")),
            "copyright": img.get("copyright", ""),
            "copyrightlink": img.get("copyrightlink", ""),
            "url": full_url,
            "urlbase": img.get("urlbase", ""),
            "startdate": img.get("startdate", ""),
            "enddate": img.get("enddate", ""),
        }
        (day_dir / "meta.json").write_text(
            json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
        new_count += 1
    entries = rebuild_index()
    print(f"[done] 新增 {new_count} 张，归档共 {len(entries)} 张")


if __name__ == "__main__":
    main()
