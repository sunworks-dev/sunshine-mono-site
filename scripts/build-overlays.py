"""버전 사이 글리프 변경을 겹친 SVG를 만든다.

실제 폰트 윤곽을 같은 좌표계에 겹친다. 이전 = 점선 외곽선, 이후 = 노랑 채움과 잉크 외곽선.
두 윤곽의 XOR(차이 영역)을 구해 바뀐 부위에 주홍 원을 그린다.

실행(fontTools, uharfbuzz, skia-pathops 필요):
  /Users/bryan/MyData/_PROJECT/tools/SunshineMono/.venv/bin/python scripts/build-overlays.py [폰트 저장소 경로]
출력: public/overlays/*.svg
"""
import sys
from pathlib import Path

import pathops
import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
SRC = Path(sys.argv[1] if len(sys.argv) > 1 else "/Users/bryan/MyData/_PROJECT/tools/SunshineMono")
OUT = ROOT / "public" / "overlays"


def rel(v):
    return SRC / "fonts" / "releases" / v / "SunshineMono-Regular.ttf"


B = SRC / "fonts" / "refinement" / "MMCodingB-Regular.ttf"
B2 = SRC / "fonts" / "refinement" / "MMCodingB2-Regular.ttf"

# 카피 문서(docs/copy-v2.md) 6장의 그림 alt를 그대로 쓴다.
FIGS = [
    dict(name="01-zero-one-l", before=B, after=B2, cells=["0", "1", "l"],
         alt="0, 1, l의 변경 전후 겹침. 0에 가운데 점, 1에 아래 받침, l에 오른쪽 꼬리가 생겼다."),
    dict(name="02-batchim-round", before=rel("0.4.0"), after=rel("0.4.1"), cells=["안", "곧", "삶"], inset=True, per_row=2,
         alt="받침 왼쪽 아래 모서리의 0.4.0과 0.4.1 겹침. 0.4.1에서 모서리 반경이 커졌다."),
    dict(name="03-latin-curves", before=rel("0.4.1"), after=rel("0.4.2"), cells=list("ftrjlJ"), per_row=3,
         alt="영문 f, t, r, j, l, J의 0.4.1과 0.4.2 겹침. 0.4.2에서 끝 곡선이 짧고 덜 말렸다."),
    dict(name="04-ligatures", before=rel("0.5.1"), after=rel("0.5.1"), cells=["!=", "=>", "->"], liga=True,
         alt="연산자 !=, =>, -> 의 리거처 끔과 켬 겹침. 이어진 기호도 같은 칸 너비를 차지한다."),
    dict(name="05-small-batchim", before=rel("0.5.0"), after=rel("0.5.1"), cells=["뿔", "뚫"], marks=False,
         alt="뿔, 뚫의 0.5.0과 0.5.1 겹침. 0.5.1에서 받침이 아래로 내려가고 겹받침 좌우 간격이 넓어졌다."),
]

ASC, DESC = 960, -260  # 그림 세로 범위(1000 UPM, 한글 상하단 포함)
GAP = 220  # 칸 사이 여백
PAD = 120


class Font:
    _cache = {}

    def __new__(cls, path):
        if path not in cls._cache:
            o = super().__new__(cls)
            o.tt = TTFont(path, lazy=True)
            o.gs = o.tt.getGlyphSet()
            o.hb = hb.Font(hb.Face(hb.Blob.from_file_path(str(path))))
            cls._cache[path] = o
        return cls._cache[path]

    def shape(self, text, calt):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.hb, buf, {"calt": calt, "liga": calt})
        x, out = 0, []
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
            out.append((self.tt.getGlyphName(info.codepoint), x))
            x += pos.x_advance
        return out, x

    def draw(self, glyphs, dx, dy, pen):
        for name, x in glyphs:
            self.gs[name].draw(TransformPen(pen, (1, 0, 0, 1, dx + x, dy)))


def svg_path(font, glyphs, dx, dy):
    pen = SVGPathPen(font.gs, ntos=lambda v: f"{v:g}")
    font.draw(glyphs, dx, dy, pen)
    return pen.getCommands()


def ops_path(font, glyphs, dx, dy):
    p = pathops.Path()
    font.draw(glyphs, dx, dy, p.getPen(glyphSet=font.gs))
    return p


def change_marks(a, b):
    """XOR 차이 영역을 덩어리로 묶어 (cx, cy, r) 목록으로 돌려준다."""
    diff = pathops.op(a, b, pathops.PathOp.XOR)
    boxes = []
    for c in diff.contours:
        x0, y0, x1, y1 = c.bounds
        area = abs(c.area)
        # TTF 정수 반올림으로 생기는 1 unit 띠는 버린다.
        if area < 150 or area / max(x1 - x0, y1 - y0, 1) < 4:
            continue
        boxes.append([x0, y0, x1, y1])
    merged = True
    while merged:
        merged = False
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                p, q = boxes[i], boxes[j]
                if p[0] - 90 < q[2] and q[0] - 90 < p[2] and p[1] - 90 < q[3] and q[1] - 90 < p[3]:
                    boxes[i] = [min(p[0], q[0]), min(p[1], q[1]), max(p[2], q[2]), max(p[3], q[3])]
                    del boxes[j]
                    merged = True
                    break
            if merged:
                break
    # 글자 전체가 바뀐 덩어리는 원이 글자를 덮기만 하므로 표시하지 않는다.
    return [((x0 + x1) / 2, (y0 + y1) / 2, max(x1 - x0, y1 - y0) / 2 + 55, (x0, y0, x1, y1))
            for x0, y0, x1, y1 in boxes if max(x1 - x0, y1 - y0) < 420]


STYLE = """
.bg{fill:var(--ov-bg,#fffaf0)}
.cell{fill:none;stroke:var(--ov-grid,#d8ccb6);stroke-width:1;vector-effect:non-scaling-stroke}
.base{stroke:var(--ov-grid,#d8ccb6);stroke-width:1;stroke-dasharray:2 4;vector-effect:non-scaling-stroke}
.after{fill:var(--ov-after,#ffd84b);stroke:var(--ov-ink,#24211d);stroke-width:1.2;vector-effect:non-scaling-stroke}
.before{fill:none;stroke:var(--ov-before,#5f5649);stroke-width:2;stroke-dasharray:6 4;vector-effect:non-scaling-stroke}
.mark{fill:none;stroke:var(--ov-mark,#c4501a);stroke-width:2.5;vector-effect:non-scaling-stroke}
.frame{fill:none;stroke:var(--ov-mark,#c4501a);stroke-width:2;vector-effect:non-scaling-stroke}
"""


def build(fig):
    fb, fa = Font(fig["before"]), Font(fig["after"])
    liga = fig.get("liga", False)
    per_row = fig.get("per_row", 99)  # 좁은 화면에서도 글자가 작아지지 않게 줄을 나눈다
    h = ASC - DESC
    parts, marks, cells, rows = [], [], [], []
    x, dy, width = PAD, 0, 0
    for i, text in enumerate(fig["cells"]):
        if i and i % per_row == 0:
            rows.append((dy, x - GAP))
            x, dy = PAD, dy - (h + GAP)
        gb, wb = fb.shape(text, calt=False if liga else True)
        ga, wa = fa.shape(text, calt=True)
        assert wb == wa, (text, wb, wa)  # 칸 너비가 같아야 겹친다
        parts.append((svg_path(fa, ga, x, dy), svg_path(fb, gb, x, dy)))
        # 칸 하나 = 영문 550 units. 리거처 그림은 칸 수가 같다는 걸 보여 준다.
        unit = 550
        cells += [(x + k * unit, dy, unit) for k in range(round(wa / unit))]
        if not liga and fig.get("marks", True):
            marks += change_marks(ops_path(fb, gb, x, dy), ops_path(fa, ga, x, dy))
        x += wa + GAP
    inset = ""
    if fig.get("inset") and marks:
        # 첫 글자의 가장 왼쪽 아래 변경 부위를 4배로 키워 다음 칸에 붙인다.
        first = min(marks, key=lambda m: (m[1] < DESC - GAP, m[0]))  # 첫 줄의 가장 왼쪽
        marks.remove(first)
        cx, cy = first[0], first[1]
        s, side = 4, 260
        sx, sy = cx - side / 2, cy - side / 2
        box = side * s
        if len(fig["cells"]) % per_row == 0:
            rows.append((dy, x - GAP))
            x, dy = PAD, dy - (h + GAP)
        ix, iy = x, dy + DESC + (h - box) / 2
        inset = (
            f'<rect class="frame" x="{sx:g}" y="{sy:g}" width="{side}" height="{side}"/>'
            f'<clipPath id="ic"><rect x="{sx:g}" y="{sy:g}" width="{side}" height="{side}"/></clipPath>'
            f'<g transform="translate({ix:g} {iy:g}) scale({s}) translate({-sx:g} {-sy:g})">'
            f'<use href="#glyphs" clip-path="url(#ic)"/></g>'
            f'<rect class="frame" x="{ix:g}" y="{iy:g}" width="{box}" height="{box}"/>'
        )
        x += box + GAP
    rows.append((dy, x - GAP))
    width = max(r[1] for r in rows) + PAD
    body = [f'<rect class="cell" x="{cx:g}" y="{cy + DESC:g}" width="{w}" height="{h}"/>' for cx, cy, w in cells]
    body += [f'<path class="base" d="M{PAD} {ry:g}H{rx:g}"/>' for ry, rx in rows]
    body.append('<g id="glyphs">')
    body += [f'<path class="after" d="{a}"/>' for a, _ in parts]
    body += [f'<path class="before" d="{b}"/>' for _, b in parts]
    body.append("</g>")
    body += [f'<circle class="mark" cx="{cx:g}" cy="{cy:g}" r="{r:g}"/>' for cx, cy, r, _ in marks]
    total_h = len(rows) * h + (len(rows) - 1) * GAP
    vb_y = -(ASC + PAD)
    vb_h = total_h + 2 * PAD
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 {vb_y} {width:g} {vb_h}" role="img" aria-labelledby="t">'
        f'<title id="t">{fig["alt"]}</title><style>{STYLE}</style>'
        f'<rect class="bg" x="0" y="{vb_y}" width="{width:g}" height="{vb_h}"/>'
        # 폰트 좌표는 y가 위로 커지므로 뒤집는다.
        f'<g transform="scale(1 -1)">{"".join(body)}{inset}</g></svg>\n'
    )
    out = OUT / f"{fig['name']}.svg"
    out.write_text(svg, encoding="utf-8")
    print(f"{out.relative_to(ROOT)}  {len(svg) // 1024}KB  marks={len(marks)}  viewBox={width:g}x{vb_h:g}")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for f in FIGS:
        build(f)
