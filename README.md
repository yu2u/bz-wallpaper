# 每日壁纸（bz）

Bing 每日壁纸自动归档站，线上地址：https://bz.aabbbcc.cc.cd

实现方式学自 [DailyWallpaperHub](https://github.com/Hana19951208/DailyWallpaperHub) 并精简：

- `fetch_bing.py`：调 Bing `HPImageArchive` 接口（mkt=zh-CN），一次取近 8 天；每张存原图（1920×1080）、缩略图（400×225）与 `meta.json` 到 `public/wallpapers/bing/YYYY-MM-DD/`，并重建 `public/data/index.json`
- `.github/workflows/daily.yml`：GitHub Actions 每天自动运行抓取脚本，有新图时提交回仓库
- `public/index.html`：静态画廊（今日大图 + 历史网格 + 大图/下载原图），部署在 Cloudflare Pages
- 抓取脚本幂等：已归档日期自动跳过，重复运行无副作用

本地运行：

```bash
pip install -r requirements.txt
python fetch_bing.py 8        # 回填/补齐近 8 天
python3 -m http.server -d public 8080
```

壁纸版权归微软 Bing 所有，本站仅作个人归档展示。
