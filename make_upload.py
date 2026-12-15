#!/usr/bin/env python3
"""docs/ を GitHub のサイトからアップロードしやすい束（各100ファイル未満）に分けて upload/ に置く。
使い方: python3 build.py のあとに python3 make_upload.py"""
import shutil
from pathlib import Path
D, U = Path("docs"), Path("upload")
BATCHES = {
 "1_日本語_商品": ["item"],
 "2_日本語_店と駅と用途": ["spot", "station", "scene"],
 "3_日本語_そのほか": ["assets", "img", "tokyo", "osaka", "chains", "about", "privacy", "list", "index.html", "404.html", "sitemap.xml", "robots.txt", "CNAME", ".nojekyll"],
 "4_韓国語_商品": ["ko/item"],
 "5_韓国語_店と駅と用途": ["ko/spot", "ko/station", "ko/scene"],
 "6_韓国語_そのほか": ["ko/tokyo", "ko/osaka", "ko/about", "ko/privacy", "ko/list", "ko/index.html"],
}
if U.exists():
    shutil.rmtree(U)
used = set()
for name, parts in BATCHES.items():
    for part in parts:
        src, dst = D / part, U / name / part
        if not src.exists():
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        (shutil.copytree if src.is_dir() else shutil.copy)(src, dst)
        used.update(str(x.relative_to(D)) for x in ([src] if src.is_file() else src.rglob("*")) if x.is_file())
    n = sum(1 for x in (U / name).rglob("*") if x.is_file())
    print(f"{name}: {n}ファイル" + ("  ※100を超えています" if n >= 100 else ""))
missing = sorted({str(x.relative_to(D)) for x in D.rglob("*") if x.is_file()} - used)
if missing:
    print("束に入っていないファイル:", missing)
