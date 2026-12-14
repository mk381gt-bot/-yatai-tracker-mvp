#!/usr/bin/env python3
"""モーション・パラメータJSONの形式チェック（元ID: VT004, VT006）

決めた形式（docs/motion-params-schema.md）に沿っているかを確認する。外部ライブラリ不要。
使い方: python3 scripts/validate_params.py motion/params/<名前>.json
終了コード 0=OK / 1=NG
"""
import json, sys

EASINGS = {"linear", "ease-in", "ease-out", "ease-in-out", "spring", "overshoot", "step"}


def check(doc):
    errs = []
    def need(obj, key, typ, where):
        if key not in obj:
            errs.append(f"{where}: '{key}' がない"); return None
        if not isinstance(obj[key], typ):
            errs.append(f"{where}: '{key}' の型が違う（{typ}）"); return None
        return obj[key]
    need(doc, "source", str, "root")
    fps = need(doc, "fps", (int, float), "root")
    size = need(doc, "size", list, "root")
    if size is not None and (len(size) != 2 or not all(isinstance(x, int) for x in size)):
        errs.append("root: size は [幅, 高さ] の整数2つ")
    els = need(doc, "elements", list, "root") or []
    ids = set()
    for i, e in enumerate(els):
        w = f"elements[{i}]"
        eid = need(e, "id", str, w)
        if eid in ids: errs.append(f"{w}: id '{eid}' が重複")
        ids.add(eid)
        need(e, "role", str, w)
        kfs = need(e, "keyframes", list, w) or []
        last = -1
        for j, k in enumerate(kfs):
            kw = f"{w}.keyframes[{j}]"
            t = need(k, "t", (int, float), kw)
            if t is not None:
                if t < last: errs.append(f"{kw}: t が時刻順になっていない")
                last = t
            for key in ("x", "y"):
                need(k, key, (int, float), kw)
            ez = k.get("easing", "linear")
            if ez not in EASINGS: errs.append(f"{kw}: easing '{ez}' は {sorted(EASINGS)} のどれか")
            for key in ("scale", "opacity", "rotate"):
                if key in k and not isinstance(k[key], (int, float)):
                    errs.append(f"{kw}: {key} は数値")
            if "color" in k and not (isinstance(k["color"], str) and k["color"].startswith("#")):
                errs.append(f"{kw}: color は #RRGGBB")
    return errs


def main():
    if len(sys.argv) < 2:
        print(__doc__); return 2
    bad = 0
    for path in sys.argv[1:]:
        try:
            doc = json.load(open(path, encoding="utf-8"))
        except Exception as ex:
            print(f"NG {path}: JSONとして読めない ({ex})"); bad += 1; continue
        errs = check(doc)
        if errs:
            bad += 1; print(f"NG {path}"); [print("  -", e) for e in errs]
        else:
            print(f"OK {path}（要素 {len(doc['elements'])} 個）")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
