#!/usr/bin/env python3
"""Build a native, empty or text-seeded PPTX from the bundled layouts. Python 3.9+."""
import argparse
import io
import json
import re
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

ASSETS = Path(__file__).resolve().parents[1] / "assets"
P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
L = "{http://schemas.openxmlformats.org/package/2006/relationships}"
CT = "{http://schemas.openxmlformats.org/package/2006/content-types}"
MAIN = "application/vnd.openxmlformats-officedocument.presentationml."
for prefix, ns in [("p", P), ("a", A), ("r", R)]:
    ET.register_namespace(prefix, ns[1:-1])


def xml(element):
    # Use the same unprefixed OPC elements as Office, including in relationships.
    if element.tag in (CT + "Types", L + "Relationships"):
        ET.register_namespace("", element.tag[1:].split("}", 1)[0])
    return ET.tostring(element, encoding="utf-8", xml_declaration=True)


def catalog(ratio):
    with zipfile.ZipFile(ASSETS / ("lin-slides-" + ratio + ".potx")) as archive:
        data = {k: archive.read(k) for k in archive.namelist()}
    layouts = {}
    for k, raw in data.items():
        if not re.fullmatch(r"ppt/slideLayouts/slideLayout\d+\.xml", k):
            continue
        cs = ET.fromstring(raw).find(P + "cSld")
        code, label = cs.get("name").split(" ", 1)
        fields = {}
        for obj in cs.iter(P + "sp"):
            ph = obj.find(".//" + P + "ph")
            if ph is None:
                continue
            tag = obj.find(".//" + P + "cNvPr")
            loc = obj.find(".//" + A + "off")
            ext = obj.find(".//" + A + "ext[@cx]")
            bounds = [int(el.get(attr)) / 12700 for el, attr in
                      ((loc, "x"), (loc, "y"), (ext, "cx"), (ext, "cy"))]
            size = int(obj.find(".//" + A + "defRPr").get("sz")) / 100
            fields[tag.get("name")] = (ph.get("type"), ph.get("idx", "0"),
                                       tag.get("descr", ""), bounds, size)
        layouts[code] = (k, label, fields)
    return data, layouts


ACCENTS = {"red": "9E0000", "blue": "0000FF"}


def validate_emphasis(em, fields, values):
    """A plan may select one exact text span. The author must verify the visual result."""
    if not isinstance(em, dict):
        raise ValueError("emphasis 只接受一个对象，每页只突出一个重点")
    extra = set(em) - {"point", "field", "phrase", "color", "size_pt", "bold"}
    if extra:
        raise ValueError(f"emphasis 中有未知字段 {sorted(extra)}")
    for k in ("point", "field", "phrase"):
        if not isinstance(em.get(k), str) or not em[k].strip():
            raise ValueError(f"emphasis.{k} 应为非空字符串")
    name, phrase = em["field"], em["phrase"]
    if name not in values or not isinstance(values[name], str):
        raise ValueError("emphasis.field 应指向 text 中已填入的文字字段")
    text = values[name]
    if ("\n" in phrase or "\r" in phrase or text.find(phrase) < 0
            or text.find(phrase) != text.rfind(phrase)):
        raise ValueError("emphasis.phrase 必须在指定字段中精确出现一次且不能跨行")
    if "color" in em and em["color"] not in ("red", "blue"):
        raise ValueError("强调色只能是 red（北大红）或 blue（正蓝）。使用纯黑时省略 color")
    if "bold" in em and not isinstance(em["bold"], bool):
        raise ValueError("emphasis.bold 应为 true 或 false")
    if "size_pt" in em:
        size = em["size_pt"]
        if (type(size) not in (int, float) or not fields[name][4] < size <= 4000
                or size * 2 != round(size * 2)):
            raise ValueError("size_pt 使用大于原字号的整磅或半磅")
    if not (em.get("bold") or "color" in em or "size_pt" in em):
        raise ValueError("请指定强调色、加粗或放大字号中的至少一项")


def write_run(paragraph, text, active=None):
    if not text:
        return
    run = ET.SubElement(paragraph, A + "r")
    style = ET.SubElement(run, A + "rPr")
    if active:
        if "bold" in active:
            style.set("b", "1" if active["bold"] else "0")
        if "size_pt" in active:
            style.set("sz", str(round(active["size_pt"] * 100)))
    # Use an explicit black default even when a pasted text run acquires another theme.
    color = ACCENTS[active["color"]] if active and "color" in active else "000000"
    solid = ET.SubElement(style, A + "solidFill")
    ET.SubElement(solid, A + "srgbClr", val=color)
    ET.SubElement(style, A + "ea", typeface="Microsoft YaHei")
    ET.SubElement(run, A + "t").text = text


def add_text(obj, value, emphasis=None):
    if not isinstance(value, str) or re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", value):
        raise ValueError("文本和备注须为普通字符串，换行请使用 \\n")
    body = obj.find(P + "txBody")
    if body is not None:
        obj.remove(body)
    body = ET.SubElement(obj, P + "txBody")
    ET.SubElement(body, A + "bodyPr")
    ET.SubElement(body, A + "lstStyle")
    for line in value.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        p = ET.SubElement(body, A + "p")
        if emphasis and emphasis["phrase"] in line:
            before, target, after = line.partition(emphasis["phrase"])
            write_run(p, before)
            write_run(p, target, emphasis)
            write_run(p, after)
        else:
            write_run(p, line)


def rels(*targets):
    r = ET.Element(L + "Relationships")
    for n, (kind, dest) in enumerate(targets, 1):
        ET.SubElement(r, L + "Relationship", Id="rId%d" % n,
                      Type=R[1:-1] + "/" + kind, Target="/" + dest)
    return xml(r)


def make_page(fields, values, hidden, emphasis=None):
    if not isinstance(values, dict):
        raise ValueError("text 应为字段名到字符串的映射")
    if not isinstance(hidden, bool):
        raise ValueError("hidden 须为 true 或 false")
    for k in values:
        if k not in fields:
            raise ValueError("此版式没有字段 " + k)
        if fields[k][0] not in {"title", "subTitle", "body"}:
            raise ValueError(k + " 是图或表的占位符，请在编辑器中插入相应对象")
    if emphasis is not None:
        validate_emphasis(emphasis, fields, values)
    s = ET.Element(P + "sld", {} if not hidden else {"show": "0"})
    tree = ET.SubElement(ET.SubElement(s, P + "cSld"), P + "spTree")
    root_nv = ET.SubElement(tree, P + "nvGrpSpPr")
    ET.SubElement(root_nv, P + "cNvPr", id="1", name="")
    ET.SubElement(root_nv, P + "cNvGrpSpPr")
    ET.SubElement(root_nv, P + "nvPr")
    ET.SubElement(tree, P + "grpSpPr")
    for j, (key, (type_, idx, desc, _, _)) in enumerate(fields.items(), 2):
        obj = ET.SubElement(tree, P + "sp")
        nv = ET.SubElement(obj, P + "nvSpPr")
        ET.SubElement(nv, P + "cNvPr", id=str(j), name=key, descr=desc)
        ET.SubElement(ET.SubElement(nv, P + "cNvSpPr"), A + "spLocks", noGrp="1")
        ET.SubElement(ET.SubElement(nv, P + "nvPr"), P + "ph", type=type_, idx=idx)
        ET.SubElement(obj, P + "spPr")
        if type_ in {"title", "subTitle", "body", "obj"}:
            mark = emphasis if emphasis and emphasis["field"] == key else None
            add_text(obj, values.get(key, ""), mark)
    return xml(s)


def produce(data, layouts, plan, dest):
    if not isinstance(plan, list) or not plan:
        raise ValueError("计划须为非空 JSON 数组")
    if dest.suffix.lower() != ".pptx":
        raise ValueError("请指定新的 .pptx 文件")
    if dest.exists():
        raise ValueError("输出文件已存在，换一个文件名")
    if not any(isinstance(row, dict) and row.get("hidden") is not True for row in plan):
        raise ValueError("至少保留一张可放映的幻灯片")
    ct = ET.fromstring(data["[Content_Types].xml"])
    root = ET.fromstring(data["ppt/presentation.xml"])
    slides = root.find(P + "sldIdLst")
    slides.clear()
    pr = ET.fromstring(data["ppt/_rels/presentation.xml.rels"])
    for r in list(pr):
        if r.get("Type").endswith("/slide"):
            pr.remove(r)
    for item in list(ct):
        k = item.get("PartName", "")
        if k.startswith(("/ppt/slides/", "/ppt/notesSlides/")):
            ct.remove(item)
        if k == "/ppt/presentation.xml":
            item.set("ContentType", MAIN + "presentation.main+xml")
    note_model = data["ppt/notesSlides/notesSlide1.xml"]
    for n, row in enumerate(plan, 1):
        if not isinstance(row, dict) or not isinstance(row.get("layout"), str):
            raise ValueError(f"第 {n} 页须有 layout 版式编号")
        extra = set(row) - {"layout", "hidden", "text", "notes", "emphasis"}
        if extra:
            raise ValueError(f"第 {n} 页无法识别的字段 {sorted(extra)}")
        code = row["layout"].strip().upper()
        if code not in layouts:
            raise ValueError(f"第 {n} 页版式编号不正确 {code}")
        path, _, fields = layouts[code]
        slide = f"ppt/slides/slide{n}.xml"
        note = f"ppt/notesSlides/notesSlide{n}.xml"
        try:
            data[slide] = make_page(fields, row.get("text", {}), row.get("hidden", False),
                                    row.get("emphasis"))
            nr = ET.fromstring(note_model)
            for sp in nr.iter(P + "sp"):
                ph = sp.find(".//" + P + "ph")
                if ph is not None and ph.get("type") == "body":
                    add_text(sp, row.get("notes", ""))
            for fld in nr.iter(A + "fld"):
                if fld.get("type") == "slidenum" and fld.find(A + "t") is not None:
                    fld.find(A + "t").text = str(n)
            data[note] = xml(nr)
        except ValueError as ex:
            raise ValueError(f"第 {n} 页 {code}，{ex}") from ex
        rid = f"rIdTalk{n}"
        ET.SubElement(slides, P + "sldId", {"id": str(255 + n), R + "id": rid})
        ET.SubElement(pr, L + "Relationship", Id=rid, Type=R[1:-1] + "/slide", Target="/" + slide)
        for part, kind in ((slide, "slide"), (note, "notesSlide")):
            ET.SubElement(ct, CT + "Override", PartName="/" + part, ContentType=MAIN + kind + "+xml")
        data[f"ppt/slides/_rels/slide{n}.xml.rels"] = rels(("slideLayout", path), ("notesSlide", note))
        data[f"ppt/notesSlides/_rels/notesSlide{n}.xml.rels"] = rels(
            ("slide", slide), ("notesMaster", "ppt/notesMasters/notesMaster1.xml"))
    data["[Content_Types].xml"] = xml(ct)
    data["ppt/presentation.xml"] = xml(root)
    data["ppt/_rels/presentation.xml.rels"] = xml(pr)
    ap = ET.fromstring(data["docProps/app.xml"])
    for key, val in (("Slides", len(plan)), ("Notes", len(plan)),
                     ("HiddenSlides", sum(bool(r.get("hidden")) for r in plan))):
        ap.find("{*}" + key).text = str(val)
    data["docProps/app.xml"] = xml(ap)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, mode="w", compression=zipfile.ZIP_DEFLATED) as z:
        for k, value in data.items():
            z.writestr(k, value)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open("xb") as f:
        f.write(buf.getvalue())
    print(f"已创建 {len(plan)} 页工作稿。图表、表格和图片保留为原生占位符。")
    print(dest.resolve())


def unique_keys(pairs):
    obj = {}
    for k, v in pairs:
        if k in obj:
            raise ValueError(f"JSON 里有重复的字段名 {k}")
        obj[k] = v
    return obj


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ratio", choices=["16x9", "4x3", "16:9", "4:3"], default="16x9")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--list", action="store_true", help="列出版式编号与名称")
    mode.add_argument("--describe", metavar="ID", help="列出字段、类型、坐标与字号")
    mode.add_argument("--layouts", help="按逗号分隔的版式编号建立空白工作稿")
    mode.add_argument("--plan", type=Path, help="UTF-8 JSON 数组，含版式、文字、可选强调及备注")
    parser.add_argument("--output", "-o", type=Path, help="新 .pptx 文件名")
    args = parser.parse_args()
    data, layouts = catalog(args.ratio.replace(":", "x"))
    if args.list:
        for k in sorted(layouts):
            print(k, layouts[k][1])
        return
    if args.describe is not None:
        key = args.describe.upper()
        if key not in layouts:
            parser.error("未找到版式 " + key)
        print(key, layouts[key][1], "各项位置为左、上、宽、高，单位为磅")
        for name, (kind, idx, desc, bounds, size) in layouts[key][2].items():
            pts = " ".join(f"{p:g}" for p in bounds)
            font = f"{size:g} pt" if kind in ("title", "subTitle", "body") else "—"
            print(f"{name:12} {kind:9} {pts:26} {font}  {desc}")
        return
    if not args.output:
        parser.error("建立工作稿时需指定 --output")
    try:
        if args.plan is not None:
            plan = json.loads(args.plan.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_keys)
        else:
            plan = [{"layout": code} for code in args.layouts.split(",")]
        produce(data, layouts, plan, args.output)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
