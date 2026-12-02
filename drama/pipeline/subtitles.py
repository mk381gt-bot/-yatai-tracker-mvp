"""YouTube Shorts セーフゾーン対応の縦型字幕（ASS）とSRT出力

- セリフ字幕：下部UI（タイトル・説明文）より上、右側アイコン列を避けた領域の中央
- 話数テロップ「【第N話】」：上部セーフゾーン直下の左寄せ
- SRT：YouTubeに字幕ファイルとしてアップする用（焼き込みと同内容）
"""
from __future__ import annotations

from pathlib import Path


def _ts_ass(t: float) -> str:
    t = max(0.0, t)
    h, rem = divmod(t, 3600)
    m, s = divmod(rem, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


def _ts_srt(t: float) -> str:
    ms = int(round(max(0.0, t) * 1000))
    h, ms = divmod(ms, 3600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def wrap_ja(text: str, max_chars: int) -> str:
    """日本語を句読点・空白優先で max_chars ごとに改行（ASSの \\N）"""
    if len(text) <= max_chars:
        return text
    lines, cur = [], ""
    for chunk in text.replace("　", " ").split(" "):
        if cur and len(cur) + len(chunk) + 1 > max_chars:
            lines.append(cur)
            cur = chunk
        else:
            cur = f"{cur} {chunk}".strip()
    lines.append(cur)
    out = []
    for ln in lines:
        while len(ln) > max_chars:
            out.append(ln[:max_chars])
            ln = ln[max_chars:]
        out.append(ln)
    return r"\N".join(out)


def build_ass(events: list[dict], series: dict, W: int, H: int, telop: str | None,
              telop_span: tuple[float, float] = (0.2, 4.0)) -> str:
    sz = series["safe_zone"]
    st = series["subtitle"]
    font = st.get("font", "IPAGothic")
    # セリフ領域：左右マージンを右アイコン列ぶん非対称に
    ml, mr = sz["left"] + 16, sz["right"] + 16
    mv = int(st.get("dialog_y_from_bottom", sz["bottom"] + 80))
    usable_w = W - ml - mr
    max_chars = max(6, int(usable_w / (st["dialog_size"] * 1.02)))

    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Dialog,{font},{st['dialog_size']},&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,-1,0,0,0,100,100,2,0,1,{st['outline']},2,2,{ml},{mr},{mv},1
Style: Telop,{font},{st['telop_size']},&H00FFFFFF,&H00FFFFFF,&H00101010,&H00000000,-1,0,0,0,100,100,4,0,1,{st['outline'] + 1},0,7,{sz['left'] + 8},{mr},{sz['top'] + 40},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    rows = []
    if telop:
        a, b = telop_span
        # 爆発の白飛びに負けないよう赤縁＋フェード
        rows.append(f"Dialogue: 1,{_ts_ass(a)},{_ts_ass(b)},Telop,,0,0,0,,"
                    f"{{\\fad(150,400)\\3c&H1A1AD0&}}{telop}")
    for ev in events:
        color = series["characters"].get(ev.get("speaker"), {}).get("color", "&H00FFFFFF")
        text = wrap_ja(ev["text"], max_chars)
        rows.append(f"Dialogue: 0,{_ts_ass(ev['start'])},{_ts_ass(ev['end'])},Dialog,,0,0,0,,"
                    f"{{\\fad(80,120)\\1c{color}}}{text}")
    return head + "\n".join(rows) + "\n"


def build_srt(events: list[dict]) -> str:
    out = []
    for i, ev in enumerate(events, 1):
        out.append(f"{i}\n{_ts_srt(ev['start'])} --> {_ts_srt(ev['end'])}\n{ev['text']}\n")
    return "\n".join(out)


def write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path
