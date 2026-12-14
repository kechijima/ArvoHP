#!/usr/bin/env python3
"""ARVO HP のページ生成スクリプト.

src/page.html（共通テンプレート）から、ファーストビューだけを差し替えた
3つのページを作ります。

  index.html   ① 全年齢パターン        https://arvo-fitness.web.app/
  30s40s.html  ② 30〜40代向けパターン  https://arvo-fitness.web.app/30s40s
  50s.html     ③ 50代以上向けパターン  https://arvo-fitness.web.app/50s

  fasting-site/index.html  パルスファスティング  https://fast-fasting-fitness.web.app/
                           （元ファイル: src/fasting.html）

日本語の文章は BudouX（pip install budoux）で文節ごとに区切り、
文節の切れ目にだけ <wbr> を入れます。CSS の word-break:keep-all と組み合わせて、
「コントロー｜ル」のような単語の途中での改行を防ぎます。

使い方:  python3 tools/build.py
"""
import hashlib
import html as htmllib
import re
from pathlib import Path

import budoux

ROOT = Path(__file__).resolve().parent.parent
CHECK = '<svg aria-hidden="true"><use href="#i-check"/></svg>'

PAGES = {
    # ① 全年齢
    "index.html": dict(
        PATH="",
        TITLE="女性専用フィットネス・ピラティス | ARVO和歌山",
        DESC="和歌山市・オークワセントラルシティ内の女性専用フィットネス「ARVO」。ピラティス・ヨガ・ダンス系レッスンとマシンピラティスのパーソナル。平日は夜21:15まで。ピラティスパーソナル体験1回4,400円。ご予約はLINEから。",
        OG_DESC="女性だけのスタジオで、自分のペースで。平日は夜21:15まで。ピラティスパーソナル体験1回4,400円。",
        HERO_TAG="和歌山市の女性専用フィットネス",
        H1='女性だけの空間で、<br><span class="nw"><em>自分のペース</em>で。</span>',
        LEAD="ピラティス・ヨガ・ダンス。<br>はじめての方も、久しぶりの方も。",
        HERO_IMG="hero-pilates.webp", HERO_ALT="マシンピラティスで身体を伸ばす女性", HERO_W=1333, HERO_H=2000, HERO_POS="45% 45%",
        CHIPS=["女性だけのスタジオ", "はじめてでも大丈夫", "平日は夜21:15まで", "オークワセントラルシティ内"],
    ),
    # ② 30〜40代
    "30s40s.html": dict(
        PATH="30s40s",
        TITLE="仕事帰りに通える女性専用ピラティス | ARVO和歌山",
        DESC="和歌山市・オークワセントラルシティ内の女性専用フィットネス「ARVO」。平日は夜21:15まで、仕事帰りにマシンピラティス。姿勢もボディラインも。ピラティスパーソナル体験1回4,400円。ご予約はLINEから。",
        OG_DESC="仕事帰りの1時間で、自分を整える。平日は夜21:15まで。ピラティスパーソナル体験1回4,400円。",
        HERO_TAG="平日は夜21:15まで｜女性専用",
        H1='仕事帰りの1時間で、<br><span class="nw"><em>自分を整える</em>。</span>',
        LEAD="マシンピラティスで、姿勢もボディラインも。<br>夜の時間を、自分のために。",
        HERO_IMG="hero-group.webp", HERO_ALT="グループでマシンピラティスをする女性たち", HERO_W=1000, HERO_H=1125, HERO_POS="60% 40%",
        CHIPS=["女性だけのスタジオ", "平日は夜21:15まで", "マシンピラティス対応", "お買い物ついでに通える"],
    ),
    # ③ 50代以上
    "50s.html": dict(
        PATH="50s",
        TITLE="50代からはじめる、女性専用ピラティス | ARVO和歌山",
        DESC="和歌山市・オークワセントラルシティ内の女性専用フィットネス「ARVO」。50代からでも無理なくはじめられるピラティス・ヨガ。平日は夜21:15まで、仕事帰りにも通えます。ピラティスパーソナル体験1回4,400円。ご予約はLINEから。",
        OG_DESC="いまの私に、ちょうどいい運動を。平日は夜21:15まで。ピラティスパーソナル体験1回4,400円。",
        HERO_TAG="和歌山市の女性専用フィットネス",
        H1='50代からの私に、<br><span class="nw"><em>ちょうどいい運動</em>を。</span>',
        LEAD="肩こり、姿勢、体力の変化。<br>ピラティスで、やさしく整えませんか。",
        HERO_IMG="hero-pilates.webp", HERO_ALT="マシンピラティスで身体を伸ばす女性", HERO_W=1333, HERO_H=2000, HERO_POS="45% 45%",
        CHIPS=["女性だけのスタジオ", "運動が久しぶりでも大丈夫", "マシンピラティス対応", "オークワセントラルシティ内"],
    ),
}


JP = re.compile(r"[\u3040-\u30ff\u3400-\u9fff\uff01-\uff5e]")
SKIP = {"head", "script", "style", "svg", "title", "textarea"}
_parser = budoux.load_default_japanese_parser()


def add_phrase_breaks(doc: str) -> str:
    """本文中の日本語テキストの文節の切れ目に <wbr> を入れる."""
    out, stack = [], []
    for part in re.split(r"(<!--.*?-->|<[^>]+>)", doc, flags=re.S):
        if part.startswith("<!--"):
            out.append(part)
            continue
        if part.startswith("<"):
            m = re.match(r"<(/?)([a-zA-Z0-9]+)", part)
            if m:
                name = m.group(2).lower()
                if name in SKIP:
                    if m.group(1):
                        if stack and stack[-1] == name:
                            stack.pop()
                    elif not part.endswith("/>"):
                        stack.append(name)
            out.append(part)
            continue
        if stack or not JP.search(part):
            out.append(part)
            continue
        lead = part[: len(part) - len(part.lstrip())]
        trail = part[len(part.rstrip()):]
        text = htmllib.unescape(part.strip())
        phrases = _parser.parse(text)
        out.append(lead + "<wbr>".join(htmllib.escape(p, quote=False) for p in phrases) + trail)
    return "".join(out)


def bust_cache(doc: str, base: Path) -> str:
    """css/js の読み込みに内容のハッシュを付け、更新時にブラウザのキャッシュを使わせない."""
    for rel in ("css/style.css", "js/main.js"):
        f = base / rel
        if f.exists():
            v = hashlib.md5(f.read_bytes()).hexdigest()[:8]
            doc = re.sub(rf'"{re.escape(rel)}(\?v=[0-9a-f]+)?"', f'"{rel}?v={v}"', doc)
    return doc


def main():
    tpl = (ROOT / "src" / "page.html").read_text(encoding="utf-8")
    for name, v in PAGES.items():
        html = tpl
        for key, val in v.items():
            if key == "CHIPS":
                val = "\n".join(f"      <li>{CHECK}{c}</li>" for c in val)
            html = html.replace("{{" + key + "}}", str(val))
        assert "{{" not in html, f"{name}: 未置換のプレースホルダがあります"
        (ROOT / name).write_text(bust_cache(add_phrase_breaks(html), ROOT), encoding="utf-8")
        print("built", name)
    fasting = (ROOT / "src" / "fasting.html").read_text(encoding="utf-8")
    (ROOT / "fasting-site" / "index.html").write_text(bust_cache(add_phrase_breaks(fasting), ROOT / "fasting-site"), encoding="utf-8")
    print("built fasting-site/index.html")
    links = ROOT / "links.html"  # 手書きのページは読み込みのバージョンだけ更新
    links.write_text(bust_cache(links.read_text(encoding="utf-8"), ROOT), encoding="utf-8")
    print("updated links.html")


if __name__ == "__main__":
    main()
