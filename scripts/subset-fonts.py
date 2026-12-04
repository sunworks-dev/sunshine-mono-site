#!/usr/bin/env python3
"""Sunshine Mono 웹폰트를 기본/확장 두 조각으로 나누고 @font-face CSS를 만든다.

기본 조각: ASCII·기호·자모 + 자주 쓰는 한글 2,350자(KS X 1001). 페이지 첫 로딩은 이것만 받는다.
확장 조각: 폰트의 나머지 모든 글자(드문 한글·기호). unicode-range 덕분에 해당 글자가 화면에 나올 때만 받는다.

사용: python scripts/subset-fonts.py <릴리스 폴더>   (예: ../../../../tools/SunshineMono/fonts/releases/0.5.1)
필요: fonttools, brotli
"""
import sys
from pathlib import Path
from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'public/fonts'
WEIGHTS = {'Regular': 400, 'Bold': 700}

HANGUL = range(0xAC00, 0xD7A4)


def is_ksx1001(cp):
    try:
        return len(chr(cp).encode('euc_kr')) == 2
    except UnicodeEncodeError:
        return False


common_hangul = {cp for cp in HANGUL if is_ksx1001(cp)}
# 기본 조각에 넣을 한글 밖 글자: 코드와 한국어 문장에 흔한 블록만. 나머지 기호는 확장 조각으로 간다.
core_blocks = [
    (0x0020, 0x007E), (0x00A0, 0x00FF), (0x2010, 0x206F), (0x2190, 0x21FF),
    (0x2500, 0x257F), (0x3000, 0x303F), (0x3130, 0x318F),
]


def ranges(codepoints):
    cps = sorted(codepoints)
    out, start, prev = [], cps[0], cps[0]
    for cp in cps[1:]:
        if cp != prev + 1:
            out.append((start, prev))
            start = cp
        prev = cp
    out.append((start, prev))
    return ', '.join(f'U+{a:X}' if a == b else f'U+{a:X}-{b:X}' for a, b in out)


def build(source, codepoints, dest):
    cmap = TTFont(source)['cmap'].getBestCmap()
    present = [cp for cp in codepoints if cp in cmap]
    options = subset.Options()
    options.flavor = 'woff2'
    options.layout_features = ['*']  # Fira Code 리거처(calt) 유지
    options.name_IDs = ['*']  # 저작권·OFL 고지 유지
    options.notdef_outline = True
    font = subset.load_font(str(source), options)
    subsetter = subset.Subsetter(options=options)
    subsetter.populate(unicodes=present)
    subsetter.subset(font)
    subset.save_font(font, str(dest), options)
    return present


def main():
    release = Path(sys.argv[1]).resolve()
    core_cps = common_hangul | {cp for a, b in core_blocks for cp in range(a, b + 1)}
    css = ['/* scripts/subset-fonts.py가 만든다. 직접 고치지 않는다. */']
    for style, weight in WEIGHTS.items():
        source = release / f'SunshineMono-{style}.ttf'
        everything = set(TTFont(source)['cmap'].getBestCmap())
        for part, cps in (('core', core_cps), ('ext', everything - core_cps)):
            dest = OUT / f'SunshineMono-{style}-{part}.woff2'
            present = build(source, cps, dest)
            print(f'{dest.relative_to(ROOT)}: {len(present):,}자, {dest.stat().st_size:,} bytes')
            css.append(
                '@font-face {\n'
                '  font-family: "Sunshine Mono";\n'
                f'  src: url("{dest.name}") format("woff2");\n'
                f'  font-weight: {weight};\n'
                '  font-style: normal;\n'
                '  font-display: swap;\n'
                f'  unicode-range: {ranges(present)};\n'
                '}'
            )
    (OUT / 'sunshine-mono.css').write_text('\n'.join(css) + '\n')


if __name__ == '__main__':
    main()
