"""第4話以降の雛形を作る（episodes/epNN.yaml + assets/epNN/ + feedback/epNN.md）

    python -m pipeline.new_episode 4 --title "地下鉄の停電"
"""
from __future__ import annotations

import argparse

from .common import ROOT, log


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("number", type=int)
    ap.add_argument("--title", default="（仮）")
    a = ap.parse_args()
    nn = f"{a.number:02d}"
    ep = ROOT / "episodes" / f"ep{nn}.yaml"
    if ep.exists():
        raise SystemExit(f"既に存在します: {ep}")
    sub = lambda s: s.replace("__NN__", nn).replace("__N__", str(a.number)).replace("__TITLE__", a.title)
    ep.write_text(sub((ROOT / "episodes" / "_template.yaml").read_text(encoding="utf-8")), encoding="utf-8")
    (ROOT / "assets" / f"ep{nn}").mkdir(parents=True, exist_ok=True)
    (ROOT / "assets" / f"ep{nn}" / ".gitkeep").touch()
    fb = ROOT / "feedback" / f"ep{a.number - 1:02d}.md"
    if not fb.exists():
        fb.write_text(sub((ROOT / "feedback" / "_template.md").read_text(encoding="utf-8")).replace(
            f"第{a.number}話", f"第{a.number - 1}話"), encoding="utf-8")
        log(f"前話の反応メモ: {fb}")
    log(f"作成: {ep}")


if __name__ == "__main__":
    main()
