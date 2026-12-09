#!/usr/bin/env python3
"""**整章级**判据（按章参数化 · 2026-11-29 从 ch8 专属版抽出）。

**为什么需要它（2026-11-24 peer 实测抓到的洞）**：
`tracks/check.py` 是**逐切片**跑的 → 各章 rules 的逐场判据也是**逐场**判的。
而「三十年前 A 线整章 ≤1」「林默全章 0」「复仇全章 ≤1」这类口径是**整章**的
→ 作者跨六天写六场、**每场各写一次**时，**每场门禁全绿、整章却超了上限**
→ **跨场必须累加后判**（`<章>_rules.chapter_hits()`）。

**规则由各章的 rules 模块提供**（不在本文件里写死任何一章的期望值）：
    ch8 → tracks/ch8_rules.py ；ch9 → tracks/ch9_rules.py ；ch10 → tracks/ch10_rules.py
每个 rules 模块须提供：`chapter_hits`、`scene_hits`、`ENABLED`、`BROKEN_ENABLED`、
`SELFTEST_CASES`、`CHAPTER_CHECK_SUMMARY`（以及可选的 `ALLOWED_PHRASE`／`ALLOWED_A_MAX`）。
**加一章**＝加一个 rules 模块 ＋ 在 `RULES` 里登记一行，**不改本文件**。

**它查什么**：只查**正文段** —— 写作说明区与顶部抬头一律不入正文段，
否则「禁项复核：无林默」这类说明行会被当成破线 → 罚合格稿。

**用法**：
  python3 tracks/chapter_checks.py --chapter ch9              # 扫 manuscripts/ch9-*.md
  python3 tracks/chapter_checks.py --chapter ch9 --selftest   # 自测（含**跨切片**负向用例）
  python3 tracks/chapter_checks.py --chapter ch9 --prove      # 证明用例能失败（换不查的坏判据）
  python3 tracks/chapter_checks.py --chapter ch9 --nightly    # 夜间槽：**只在破线时说话**（干净 → NO_REPLY）
退出码：0 = 通过；1 = 有破（或 --prove 未变红）；2 = 参数错／本章无整章级判据。
"""

import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tracks"))

import check as ck  # noqa: E402  —— 正文段口径复用（不另起炉灶）
import ch8_rules as ch8r  # noqa: E402
import ch9_rules as ch9r  # noqa: E402
import ch10_rules as ch10r  # noqa: E402
import ch11_rules as ch11r  # noqa: E402

# 章级规则注册表：加一章＝加一行；**别的章照旧跳过**（不会因为表里没有就静默变绿——
# 本脚本对未登记的章**非零退出**，由 `tracks/review_chain.sh` 的 [2b] 判红）。
RULES = {
    "ch8": ch8r,
    "ch9": ch9r,
    "ch10": ch10r,
    "ch11": ch11r,
}

SUPPORTED = tuple(RULES)


def norm_chapter(chapter):
    """章号归一：'9' / 9 / 'ch9' / 'CH9' → 'ch9'。"""
    if chapter is None:
        return None
    s = str(chapter).strip().lower()
    if s.isdigit():
        s = "ch" + s
    return s


def collect(chapter):
    """读该章各切片，取正文段 → [(标签, 正文段, 是否 B 线), ...]"""
    slice_re = re.compile(rf"^{re.escape(chapter)}-[AB]\d+\.md$")
    scenes = []
    mdir = ROOT / "manuscripts"
    for p in sorted(mdir.glob(f"{chapter}-*.md")):
        if not slice_re.match(p.name):
            continue
        text = p.read_text(encoding="utf-8")
        for title, body, _body_no_head in ck.slice_bodies(text):
            is_b = bool(re.match(r"^B", title))
            scenes.append((f"{p.name}·{title}", body, is_b))
    return scenes


def run(chapter, verbose=True):
    rules = RULES[chapter]
    scenes = collect(chapter)
    errs, warns = rules.chapter_hits(scenes)
    if verbose:
        print(f"=== {chapter} 整章级判据（{rules.CHAPTER_CHECK_SUMMARY}）===")
        if not scenes:
            print(f"  [ERROR] 没有 {chapter}-*.md 切片 → 无可聚合的正文段"
                  "（**零切片 ≠ 通过**，ch7 G3 同款）")
        for label, _body, is_b in scenes:
            print(f"  · {label}（{'B' if is_b else 'A'} 线）")
        phrase = getattr(rules, "ALLOWED_PHRASE", None)
        if phrase:
            a_max = getattr(rules, "ALLOWED_A_MAX", 1)
            b_max = getattr(rules, "ALLOWED_B_MAX", 0)
            a_span = sum(b.count(phrase) for _l, b, is_b in scenes if not is_b)
            b_span = sum(b.count(phrase) for _l, b, is_b in scenes if is_b)
            print(f"  整章 A 线「{phrase}」合计 {a_span} 次（上限 {a_max}）·"
                  f" B 线 {b_span} 次（上限 {b_max}）")
        for e in errs:
            print(f"  [ERROR] {e}")
        for w in warns:
            print(f"  [WARN] {w}")
        if not errs and scenes:
            print("  [OK] 整章级判据通过")
    if not scenes:
        errs = errs or [f"零切片：没有 {chapter}-*.md → 无可聚合的正文段（判红）"]
    return errs


def nightly(chapter, verbose=True):
    """夜间槽口径：**只在破线时说话**（干净 → 印 NO_REPLY＝静默）。"""
    rules = RULES[chapter]
    scenes = collect(chapter)
    errs, warns = rules.chapter_hits(scenes)
    if not scenes:
        # 零切片：**不假警报**（夜里 22:05 若一章都还没交，交付检查会报，不必这里再报一次）
        if verbose:
            print("NO_REPLY")
        return []
    if not errs:
        if verbose:
            print("NO_REPLY")
        return []
    if verbose:
        for e in errs:
            print(f"[ERROR] {e}")
        for w in warns:
            print(f"[WARN] {w}")
    return errs


def selftest(chapter, verbose=True):
    rules = RULES[chapter]
    failed = []
    for name, scenes, expect_err in rules.SELFTEST_CASES:
        errs, _w = rules.chapter_hits(scenes)
        got = bool(errs)
        if verbose:
            print(f"  [{'OK  ' if got == expect_err else 'FAIL'}] {name}"
                  + ("" if got == expect_err else f" —— 实际报错={errs}"))
        if got != expect_err:
            failed.append(name)
    if verbose:
        print("全部通过" if not failed else f"失败 {len(failed)} 条")
    return failed


def prove(chapter):
    """换成「不查」的坏判据 → 用例必须变红（证明用例真在检验）。"""
    rules = RULES[chapter]
    original = rules.ENABLED
    try:
        rules.ENABLED = rules.BROKEN_ENABLED
        failed = selftest(chapter, verbose=False)
        print(f"  旧判据（整章不查）下失败用例数：{len(failed)}")
        if not failed:
            print("  [FAIL] 换成坏判据后用例仍全绿 → 用例是摆设！")
            return 1
        print(f"  [OK  ] 用例会变红（如：{failed[0]}）——证明跨切片用例真在检验")
        return 0
    finally:
        rules.ENABLED = original


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    chapter = None
    rest = []
    i = 0
    while i < len(args):
        a = args[i]
        if a in ("-c", "--chapter"):
            if i + 1 >= len(args):
                print("参数错：--chapter 后面缺少章号", file=sys.stderr)
                return 2
            chapter = args[i + 1]
            i += 2
            continue
        if a.startswith("--chapter="):
            chapter = a.split("=", 1)[1]
            i += 1
            continue
        rest.append(a)
        i += 1

    chapter = norm_chapter(chapter)
    if chapter is None:
        print(f"参数错：必须给 --chapter（可选：{', '.join(SUPPORTED)}）", file=sys.stderr)
        return 2
    if chapter not in RULES:
        # **不静默放行**：本章没有整章级判据 → 非零退出（`review_chain.sh` [2b] 据此判红）
        print(f"本章无整章级判据：{chapter}（已登记：{', '.join(SUPPORTED)}）", file=sys.stderr)
        return 2

    if "--prove" in rest:
        print(f"=== 证明 {chapter} 整章级用例「能失败」===")
        return prove(chapter)
    if "--nightly" in rest:
        nightly(chapter)
        return 0
    if "--selftest" in rest:
        print(f"=== {chapter} 整章级判据自测 ===")
        return 0 if not selftest(chapter) else 1
    errs = run(chapter)
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
