#!/usr/bin/env python3
"""全书体量投影（2026-11-18 立）——**用脚本算，不许口算**。

为什么有它（Mico 2026-11-18 00:10 的血训）：
    Mico 把全书投影口算成「≈ 16.8 万」，实算是 **16.16 万**（差 6,400 字）→
    结论没变（都超 plan-v2 §8「13–16 万」上沿），但**数字错了**。
    这与 2026-11-13「体量必须用各章实测值、不能拿一章章长套全书」是同一族错误，
    只是这次错在**加总环节**而不是取值环节。
    → 与 R48 同族：**红线与算术必须落在仓库侧的脚本里**，不能活在任何人的脑子/聊天里。

口径（与 `tracks/check.py` 完全一致，**同函数复用**，不另起炉灶）：
    正文汉字（U+4E00–U+9FFF）＝ `check.py` 的正文段切法（切片/分线标题行 → 「## 写作说明」前）。
    ch1–ch5 取已定稿合成稿 `manuscripts/ch<N>-sample.md`；
    ch6 取 `manuscripts/ch6-sample.md`（合成后）；未合成时退回**六场切片正文合计**并标注。
    未来章（未交付章）按**地板** 8,400/章（`line_rules.FLOORS['ch6']['total']`）。

🔴 **「已交付 / 已认可」不再写死章号**（2026-12-05 修 · owner 问「全书进度多少了」时发现）：
    旧口径把 `i <= 6` 写成「已定稿」→ **ch7／ch8／ch9 明明已认可，却被标成「未来章，按地板推算」**，
    「已定稿章合计」只算 6 章 44,036 → **报给 owner 的进度少算了三章 26,054 字**（地板投影也因此偏低 854）。
    现口径（**按数据，不按章号**）：
      · **已交付章** ＝ 已入库**合成稿** `manuscripts/ch<N>-sample.md`（只有切片、未合成的 → 不算交付，仍按地板算）；
      · **已认可章** ＝ 另有 `tracks/ch<N>-v1.0-acceptance.md`（认可记录）→ 行尾标「（已认可）」；
      · 其余章＝未来章，按地板 8,400/章。
    → 以后章节定稿/认可后**不用再改脚本**，它自己会跟上。

带子（上下沿）**从 `outline/plan-v2.md` §8 现场解析**，不写死 → owner 改带子后脚本自动跟随：
    「20 章 × 6–8 千字 ≈ 13–16 万字」 → 130,000–160,000。

用法（在项目根目录）：
    python3 tracks/projection.py             # 打印全部投影（退出码 0；超带子只报 WARN）
    python3 tracks/projection.py --strict    # 超带子 → 退出码 1（作闸门用）

退出码：0 = 正常（可能带 WARN：超带子）；1 = 仅在 --strict 且超带子时。
"""

import pathlib
import re
import statistics
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import check as ck  # noqa: E402  —— 复用正文段切法与汉字口径（唯一定义在 check.py）
import line_rules as lr  # noqa: E402  —— 地板口径

ROOT = pathlib.Path(__file__).resolve().parent.parent
PLAN = ROOT / "outline" / "plan-v2.md"
TOTAL_CHAPTERS = 20
# 节奏投影只用「双线成型的近端章」（ch1 1,869／ch2 5,769 是短篇集结构，不属常态节奏）
RHYTHM_CHAPTERS = ["ch3", "ch4", "ch5", "ch6"]


def body_hanzi(path):
    """单文件正文汉字合计（与 check.py 同口径）。"""
    text = pathlib.Path(path).read_text(encoding="utf-8")
    return sum(len(ck.HANZI.findall(body)) for _, body, _ in ck.slice_bodies(text))


def measure_chapter(chapter):
    """实测一章的字数。返回 (字数, 来源说明, 是否已合成入库) 或 None（该章尚无稿）。"""
    n = chapter[2:]
    sample = ROOT / "manuscripts" / f"{chapter}-sample.md"
    if sample.exists():
        return body_hanzi(sample), f"{sample.name}（合成稿）", True
    slices = sorted((ROOT / "manuscripts").glob(f"{chapter}-*.md"))
    if slices:
        total = sum(body_hanzi(p) for p in slices)
        return total, "＋".join(p.name.replace(".md", "") for p in slices) + "（切片合计，尚未合成）", False
    return None


def acceptance_exists(chapter):
    """该章有没有认可记录（`tracks/ch<N>-v1.0-acceptance.md`）→ 「已认可」而非仅「已交付」。"""
    return (ROOT / "tracks" / f"{chapter}-v1.0-acceptance.md").exists()


def parse_band():
    """从 plan-v2 §8 解析体量带子（万 → 字）。找不到 → 返回 None。"""
    text = PLAN.read_text(encoding="utf-8")
    m = re.search(r"(\d+)\s*[–\-~]\s*(\d+)\s*万字", text)
    if not m:
        return None
    return int(m.group(1)) * 10000, int(m.group(2)) * 10000


def main():
    strict = "--strict" in sys.argv
    band = parse_band()
    floor = lr.FLOORS["ch6"]["total"]

    print("=== 全书体量投影（脚本实测，不口算）===")
    measured = {}
    for i in range(1, TOTAL_CHAPTERS + 1):
        chapter = f"ch{i}"
        got = measure_chapter(chapter)
        if got is None:
            continue
        value, src, composed = got
        measured[chapter] = value
        if composed:
            tag = "（已认可）" if acceptance_exists(chapter) else "（已交付·无认可记录）"
        else:
            tag = "（未合成 → 不算交付，按地板算）"
        print(f"  · {chapter}  {value:>7,}  {src}{tag}")

    # 🔴 「已交付」＝ 已入库**合成稿**（有切片但未合成的不算交付 → 仍按地板算）
    done = {k: v for k, v in measured.items() if (ROOT / "manuscripts" / f"{k}-sample.md").exists()}
    accepted = [k for k in done if acceptance_exists(k)]
    subtotal = sum(done.values())
    rest = TOTAL_CHAPTERS - len(done)
    floor_total = subtotal + rest * floor

    chs = sorted(done, key=lambda k: int(k[2:]))
    span = f"{chs[0]}–{chs[-1]}" if chs else "—"
    print(f"\n  已交付章合计（{span} · {len(done)} 章；其中已认可 {len(accepted)} 章）  {subtotal:,}")
    print(f"  未来 {rest} 章 × 地板 {floor:,}       {rest * floor:,}")
    print(f"  ▸ 地板投影（最低口径）             {floor_total:,}")

    rhythm_vals = [measured[c] for c in RHYTHM_CHAPTERS if c in measured]
    rhythm_mean = statistics.mean(rhythm_vals) if rhythm_vals else floor
    rhythm_total = subtotal + rest * rhythm_mean
    print(f"  ▸ 节奏投影（均值 {rhythm_mean:,.0f}／章，取自 {' '.join(RHYTHM_CHAPTERS)}）  {rhythm_total:,}")

    if band:
        lo, hi = band
        print(f"\n  plan-v2 §8 带子：{lo:,}–{hi:,}")
        for label, total in (("地板投影", floor_total), ("节奏投影", rhythm_total)):
            if total > hi:
                print(f"  [WARN] {label} {total:,} → **超上沿 {total - hi:,} 字**")
            elif total < lo:
                print(f"  [WARN] {label} {total:,} → 低于下沿 {lo - total:,} 字")
            else:
                print(f"  [OK  ] {label} {total:,} → 落在带内")
        print("  📌 带子口径**已于 2026-12-05 由 owner 拍板（选项②：§8 带子改成 13–17 万 · 见 outline/plan-v2.md §8）**；")
        print("     本脚本只报事实，不改 plan-v2。")
        if strict and floor_total > hi:
            print("\n[FAIL] 地板投影超 plan-v2 §8 上沿（--strict）")
            return 1
    else:
        print("  ⚠️ 未能在 plan-v2 §8 解析出体量带子 → 不判带内/超限")

    print("\n[OK  ] 投影计算完成（退出码 0）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
