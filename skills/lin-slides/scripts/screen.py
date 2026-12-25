#!/usr/bin/env python3
"""Compare whitespace and balance on locally rendered, full-slide images.
Read-only. No requests, OCR, uploads or changes to source images. Python 3.9+, Pillow, NumPy.
"""
import argparse
import json
import re
from pathlib import Path
from statistics import median
try:
    from PIL import Image
    import numpy as np
except ImportError as ex:
    raise SystemExit("此可选检查需要 Pillow 和 NumPy。也可按 references/review.md 直接目视审读。") from ex


def values(img, top=0.13, bottom=0.926):
    if img.mode in ("P", "RGBA", "LA") or "transparency" in img.info:
        background = Image.new("RGB", img.size, "white")
        rgba = img.convert("RGBA")
        background.paste(rgba, mask=rgba.getchannel("A"))
        img = background
    w, h = img.size
    a, b = int(h * top), int(h * bottom)
    cols = max(1, round(36 * w / h))
    rows = 28
    if w < cols or b-a < rows:
        raise ValueError("图片区域过小，请用完整幻灯片的放映画面")
    arr = np.asarray(img.crop((0, a, w, b)).convert("L"), dtype=np.float32) / 255.0
    signal = np.clip((.8 - arr) / .8, 0, 1)
    p = np.pad(signal, 1, mode="edge")
    gx = (p[:-2, 2:] + 2*p[1:-1, 2:] + p[2:, 2:]
          - p[:-2, :-2] - 2*p[1:-1, :-2] - p[2:, :-2])
    gy = (p[2:, :-2] + 2*p[2:, 1:-1] + p[2:, 2:]
          - p[:-2, :-2] - 2*p[:-2, 1:-1] - p[:-2, 2:])
    mark = (signal > .29) | (np.hypot(gx, gy) > 1.4)
    y = np.arange(b-a) * rows // (b-a)
    x = np.arange(w) * cols // w
    ids = (y[:, None] * cols + x[None, :]).ravel()
    occ = np.bincount(ids, weights=mark.ravel()) / np.bincount(ids)
    mass = signal * .55 + mark * .45
    total = mass.sum(dtype=np.float64)
    cx = cy = None
    if total > 0:
        cx = round(float(np.dot(mass.sum(0), np.arange(w) + .5) / total / w * 100), 1)
        cy = round(float(np.dot(mass.sum(1), np.arange(b-a) + a + .5) / total / h * 100), 1)
    return {"width": w, "height": h, "grid": [cols, rows],
            "quiet_pct": round(float((occ <= .025).mean()) * 100, 1),
            "marked_pct": round(float(mark.mean()) * 100, 1),
            "center_x_pct": cx, "center_y_pct": cy}


def parse_pages(value):
    selected = set()
    for part in value.split(","):
        m = re.fullmatch(r"(\d+)(?:-(\d+))?", part.strip())
        if not m:
            raise argparse.ArgumentTypeError("页码写成 2-5,8,10")
        lo, hi = int(m[1]), int(m[2] or m[1])
        if not (1 <= lo <= hi <= 9999):
            raise argparse.ArgumentTypeError("页码范围错误")
        selected.update(range(lo, hi+1))
    return selected


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("folder", type=Path, help="含 01.png、slide-02.png 或 幻灯片3.JPG 的文件夹")
    ap.add_argument("--pages", type=parse_pages, help="要纳入的页码，例 2-6,8,11")
    ap.add_argument("--crop", nargs=2, type=float, default=(.13, .926), metavar=("TOP", "BOTTOM"))
    ap.add_argument("--json", type=Path, help="可选，新建 JSON，不覆盖已有文件")
    args = ap.parse_args()
    if not args.folder.is_dir():
        ap.error("未找到放映画面目录")
    if not 0 <= args.crop[0] < args.crop[1] <= 1:
        ap.error("裁切保留范围须为 0 ≤ 顶边 < 底边 ≤ 1")
    pages = {}
    for f in args.folder.iterdir():
        if not f.is_file() or f.suffix.lower() not in (".png", ".jpeg", ".jpg", ".webp"):
            continue
        match = re.fullmatch(r"(?:(?:slides?|幻灯片|page)[-_ ]*)?(\d{1,4})", f.stem, flags=re.I)
        if not match:
            continue
        number = int(match[1])
        if args.pages and number not in args.pages:
            continue
        if number in pages:
            ap.error(f"发现同一页的多张画面，请先选定版本。第 {number} 页")
        pages[number] = f
    if args.pages and args.pages - pages.keys():
        ap.error(f"缺少指定页 {sorted(args.pages - pages.keys())}")
    if not pages:
        ap.error("未找到按页码命名的放映画面。请检查 --help")
    out = []
    print("页码   低信息格占比   深色或边缘占比    重心横坐标    重心纵坐标")
    for i, f in sorted(pages.items()):
        try:
            with Image.open(f) as img:
                record = values(img, *args.crop)
        except (OSError, ValueError) as ex:
            ap.error(f"{f.name}，{ex}")
        out.append({"page": i, "file": f.name, **record})
        def fmt(x):
            return f"{x:.1f}%" if x is not None else "—"
        print(f"{i:>4}   {fmt(record['quiet_pct']):>8}      {fmt(record['marked_pct']):>8}"
              f"        {fmt(record['center_x_pct']):>8}      {fmt(record['center_y_pct']):>8}")
    if len({(v['width'], v['height']) for v in out}) > 1:
        print("各页画幅或导出分辨率不同，建议分组比较或统一导出。")
    mid = round(median(v["quiet_pct"] for v in out), 2)
    print(f"低信息格占比中位数 {mid:g}%。照片与稀疏折线图的差异很大，应在相似版式内比较。")
    if args.json:
        try:
            with args.json.open("x", encoding="utf-8") as f:
                json.dump({"crop": args.crop, "median_quiet_pct": mid, "slides": out},
                          f, ensure_ascii=False, indent=2, allow_nan=False)
        except OSError as ex:
            ap.error(str(ex))


if __name__ == "__main__":
    main()
