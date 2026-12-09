#!/usr/bin/env python3
"""事实源单向核对（2026-11-12，Mico ⑨ 钉；ch9 三条于 2026-11-29 追加；ch10 四条于 2026-12-05 追加；ch11 四条于 2026-12-09 追加）。

十八条不变式（任一破 = ERROR）：
1. **未被改写**：`tracks/ch5-daily.md` §三 自 ch6 立轨那版（commit 4b48a26）起**一字未改**
   —— 事实源单向：ch6 只读它，不得回写。
2. **逐字一致（轨道）**：`tracks/ch6-daily.md` §三 正文 ＝ `tracks/ch5-daily.md` §三 正文
   —— ch6 抄的是 ch5 的事实集，不是另立版本。
3. **逐字一致（章级 notes）**：`tracks/ch6-notes.md` §三 正文 ＝ `tracks/ch5-daily.md` §三 正文
   —— Mico ⑨ 验收单点名的那一处；两份抄本都在机器校验下，任何漂移立刻暴露。
4. **ch7 链（2026-11-20 立轨补上）**：`tracks/ch7-daily.md` §三 正文 ＝ `tracks/ch6-notes.md` §三 正文
   —— ch7 抄的是 ch6 的事实集，不是另立版本。
5. **ch7 章级 notes**：`tracks/ch7-notes.md` §三 正文 ＝ `tracks/ch7-daily.md` §三 正文
   —— 与 ch6 同一手势：轨道抄本与章级抄本都在机器校验下。
6. **ch8 链（2026-11-24 立轨补上）**：`tracks/ch8-daily.md` §三 正文 ＝ `tracks/ch7-notes.md` §三 正文
   —— ch8 抄的是 ch7 的事实集，不是另立版本。
7. **ch8 章级 notes**：`tracks/ch8-notes.md` §三 正文 ＝ `tracks/ch8-daily.md` §三 正文
   —— 与前几章同一手势。
8. **ch9 链（2026-11-29 立轨补上）**：`tracks/ch9-daily.md` §三 正文 ＝ `tracks/ch8-notes.md` §三 正文
   —— ch9 抄的是 ch8 的事实集，不是另立版本。
9. **ch9 章级 notes**：`tracks/ch9-notes.md` §三 正文 ＝ `tracks/ch9-daily.md` §三 正文
10. **ch9 新事实段（ch9 起新增）**：`tracks/ch9-notes.md` §三之二 正文 ＝ `tracks/ch9-daily.md` §三之二 正文
    —— §三之二 是「ch5 起累积的**可引用新事实**」段（ch8 没有这一节）；两份抄本同样在机器校验下。
    实际形态是 `### §三之二 · …`（挂在 `## 四之二、§三之二：…` 下，两份文件同级）。
11. **ch10 链（2026-12-05 立轨补上）**：`tracks/ch10-daily.md` §三 正文 ＝ `tracks/ch9-notes.md` §三 正文
    —— ch10 抄的是 ch9 的事实集，不是另立版本。
12. **ch10 章级 notes**：`tracks/ch10-notes.md` §三 正文 ＝ `tracks/ch10-daily.md` §三 正文
    —— 与 ch9 同一手势。
13. **ch10 新事实段（逐字）**：`tracks/ch10-notes.md` §三之二 正文 ＝ `tracks/ch10-daily.md` §三之二 正文。
14. **ch10 新事实段的「追加」关系（**新判据类型：前缀，不是相等**）**：
    `tracks/ch10-notes.md` §三之二 **以** `tracks/ch9-notes.md` §三之二 **为前缀**
    —— §三之二 的纪律是「**只增不改**」：ch10 段 = ch9 段原文 ＋ 追加的 F 组。
    ⚠️ ⑭ 不能照抄 ⑬ 的相等实现：ch10 追加了 F 组（41–46 条），要求「完全相同」会把
    **合规的追加**判成假红；归一（逐行 strip ＋ 统一换行）后做 `startswith` 才是对的口径。

15. **ch11 链（2026-12-09 立轨补上）**：`tracks/ch11-daily.md` §三 正文 ＝ `tracks/ch10-notes.md` §三 正文
   —— ch11 抄的是 ch10 的事实集，不另立版本。
16. **ch11 章级 notes**：`tracks/ch11-notes.md` §三 正文 ＝ `tracks/ch11-daily.md` §三 正文
   —— 与前几章同一手势。
17. **ch11 新事实段（逐字）**：`tracks/ch11-notes.md` §三之二 正文 ＝ `tracks/ch11-daily.md` §三之二 正文。
18. **ch11 新事实段的「追加」关系（前缀型 · 承 ⑭ 的归一实现）**：
   `tracks/ch11-notes.md` §三之二 **以** `tracks/ch10-notes.md` §三之二 **为前缀**
   —— §三之二 的纪律是「**只增不改**」：ch11 段 = ch10 段原文 ＋ 追加的 G 组。
   ⚠️ ⑱ 不能照抄 ⑰ 的相等实现：ch11 追加了 G 组（47–54），要求「完全相同」会把合规的追加判成假红。

**⑪–⑭ 的适用性（2026-12-05 说明）**：
与 ⑧⑨⑩ 同款 —— ch10 尚未立轨时（两份轨道文件与 ch10 切片都不存在）印 **N/A**；
**一旦 ch10 任一份轨道文件或任一切片出现 → 立刻转为实判**（ch10 已立轨 → 直接实判）。
理由：ch6–ch9 的复审链也跑本脚本；ch10 未开写时判红会罚合格的前章，而 ch10 开写后再放过就是假绿。

**⑮–⑱ 的适用性（2026-12-09 说明，防假绿也防误报）**：
与 ⑪–⑭ 同款 —— ch11 尚未立轨时（两份轨道文件都不存在，且 `manuscripts/ch11-*.md` 也没有），印 **N/A**（明确写出来，不是静默跳过）；
**一旦 ch11 立轨**（任一份文件或任一切片出现）→ 立刻转为实判：缺文件即 False＝红。
理由：ch6–ch10 的复审链也跑本脚本；ch11 未开写时判红会罚合格的前章，而 ch11 开写后再放过就是假绿。

**⑧⑨⑩ 的适用性（2026-11-29 说明，防假绿也防误报）**：
ch9 的两份轨道文件还在主编手上时（`tracks/ch9-daily.md`、`tracks/ch9-notes.md` 都不存在，
且 `manuscripts/ch9-*.md` 也没有），⑧⑨⑩ 印 **N/A**（明确写出来，不是静默跳过）。
**一旦 ch9 立轨（任一份文件或任一切片出现）→ ⑧⑨⑩ 立刻转为实判**：缺文件即 False＝红。
理由：ch7／ch8 的复审链也跑本脚本 —— 若在 ch9 尚未开写时就判红，会把**合格的前章**判红
（判据不得罚合格稿）；而 ch9 开写后再放过就是假绿。取「开写即生效」这条线。

用法：python3 tracks/verify_factsource.py
退出码：0 = 十条都成立（或 ⑧⑨⑩ 为 N/A）；1 = 有破。
"""

import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
CH5 = ROOT / "tracks" / "ch5-daily.md"
CH6 = ROOT / "tracks" / "ch6-daily.md"
CH7 = ROOT / "tracks" / "ch7-daily.md"
CH7_NOTES = ROOT / "tracks" / "ch7-notes.md"
CH8 = ROOT / "tracks" / "ch8-daily.md"
CH8_NOTES = ROOT / "tracks" / "ch8-notes.md"
CH9 = ROOT / "tracks" / "ch9-daily.md"
CH9_NOTES = ROOT / "tracks" / "ch9-notes.md"
CH10 = ROOT / "tracks" / "ch10-daily.md"
CH10_NOTES = ROOT / "tracks" / "ch10-notes.md"
CH11 = ROOT / "tracks" / "ch11-daily.md"
CH11_NOTES = ROOT / "tracks" / "ch11-notes.md"
BASELINE_COMMIT = "4b48a26"  # ch6 立轨那版（ch5-daily.md 当时的形态）


def sec3(text):
    """取 §三 **正文**（跳过标题行：标题行含各章自己的来源说明，不属事实集本体）。

    只比事实集本体，才能要求「ch6 抄本 ＝ ch5 原件 逐字相同」。

    ⚠️ 2026-11-29：终止条件加上「三之二、」——ch9 起 §三 **后面紧跟** §三之二
    （可引用新事实），不截就会把 §三之二 **吞进 §三** → ⑧「ch9-daily §三 ＝ ch8-notes §三」
    永远 False（假红）。**对 ch3–ch8 无影响**：它们的文件里没有「三之二」这个标题
    （ch8 只有「二之二」「四之二」）→ ①–⑦ 的读数逐字不变（已回归实测）。
    """
    m = re.search(r"^##+\s*三、唯一事实源.*?\n(.*?)(?=^##+\s*三之二、|^##+\s*四、|\Z)",
                  text, re.S | re.M)
    return m.group(1).strip() if m else None


def sec3b(text):
    """取 §三之二 **正文**（ch9 起新增：「ch5 起累积的可引用新事实」段）。

    ⚠️ **按实际标题形态切，不写死 `## 三之二、`**（2026-11-29 主编落库后核对）：
    该段在两份文件里的实际形态是
        `## 四之二、§三之二：ch5 起累积的可引用事实（只增不改）`
          └─ `### §三之二 · ch5 起累积的可引用事实（…本段两份抄本逐字相等）` ← **正文在这个子标题下**
    → 取「§三之二」标题本身，向后截到**同级或更高级**的下一个标题（`#` 数量 ≤ 自身）。
    两份文件都命中同一层级（`###`）→ 逐字比的是同一段事实本体（实测 4,531 字相等）。
    """
    m = re.search(r"^(#{2,6})\s*§?三之二\s*[·、：]", text, re.M)
    if not m:
        return None
    level = len(m.group(1))
    start = text.find("\n", m.end())
    if start < 0:
        return None
    start += 1
    stop = re.compile(rf"^#{{1,{level}}}\s", re.M).search(text, start)
    return text[start:(stop.start() if stop else len(text))].strip()


def git_show(path, commit):
    r = subprocess.run(["git", "show", f"{commit}:{path}"], cwd=ROOT,
                       capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else None


def ch9_live():
    """ch9 是否已立轨（任一轨道文件或任一切片出现）。"""
    if CH9.exists() or CH9_NOTES.exists():
        return True
    return any((ROOT / "manuscripts").glob("ch9-*.md"))


def ch10_live():
    """ch10 是否已立轨（任一轨道文件或任一切片出现）。"""
    if CH10.exists() or CH10_NOTES.exists():
        return True
    return any((ROOT / "manuscripts").glob("ch10-*.md"))


def ch11_live():
    """ch11 是否已立轨（任一轨道文件或任一切片出现）。"""
    if CH11.exists() or CH11_NOTES.exists():
        return True
    return any((ROOT / "manuscripts").glob("ch11-*.md"))


def norm_block(text):
    """归一：统一换行 ＋ 逐行 strip（⑭ 前缀比较用；不改变字序）。"""
    if text is None:
        return None
    text = text.replace("\r\n", "\n").replace("\r", "\n").strip()
    return "\n".join(line.strip() for line in text.split("\n"))


def main():
    cur5 = sec3(CH5.read_text(encoding="utf-8"))
    cur6 = sec3(CH6.read_text(encoding="utf-8"))
    notes = sec3((ROOT / "tracks" / "ch6-notes.md").read_text(encoding="utf-8"))
    base5 = git_show("tracks/ch5-daily.md", BASELINE_COMMIT)
    base5 = sec3(base5) if base5 else None

    cur7 = sec3(CH7.read_text(encoding="utf-8"))
    notes7 = sec3(CH7_NOTES.read_text(encoding="utf-8")) if CH7_NOTES.exists() else None

    ok_same_daily = bool(cur5 and cur6 and cur5.strip() == cur6.strip())
    ok_same_notes = bool(cur5 and notes and cur5.strip() == notes.strip())
    ok_untouched = bool(cur5 and base5 and cur5.strip() == base5.strip())
    # ch7 链（2026-11-20 立轨补上）：ch7 抄的是 ch6 的事实集，不是另立版本。
    ok_same_7daily = bool(cur6 and cur7 and cur6.strip() == cur7.strip())
    ok_same_7notes = bool(cur7 and notes7 and cur7.strip() == notes7.strip())

    cur8 = sec3(CH8.read_text(encoding="utf-8")) if CH8.exists() else None
    notes8 = sec3(CH8_NOTES.read_text(encoding="utf-8")) if CH8_NOTES.exists() else None
    # ch8 链（2026-11-24 立轨补上）：ch8 抄的是 ch7 的事实集，不是另立版本。
    ok_same_8daily = bool(cur7 and cur8 and cur7.strip() == cur8.strip())
    ok_same_8notes = bool(cur8 and notes8 and cur8.strip() == notes8.strip())

    # ch9 链（2026-11-29 立轨补上）：ch9 抄的是 ch8 的事实集，不是另立版本。
    live9 = ch9_live()
    cur9 = sec3(CH9.read_text(encoding="utf-8")) if CH9.exists() else None
    notes9 = sec3(CH9_NOTES.read_text(encoding="utf-8")) if CH9_NOTES.exists() else None
    b9 = sec3b(CH9.read_text(encoding="utf-8")) if CH9.exists() else None
    n9b = sec3b(CH9_NOTES.read_text(encoding="utf-8")) if CH9_NOTES.exists() else None
    if live9:
        ok_same_9daily = bool(notes8 and cur9 and notes8.strip() == cur9.strip())
        ok_same_9notes = bool(cur9 and notes9 and cur9.strip() == notes9.strip())
        ok_same_9secb = bool(b9 and n9b and b9.strip() == n9b.strip())
    else:
        ok_same_9daily = ok_same_9notes = ok_same_9secb = True  # N/A（见文件头说明）

    # ch10 链（2026-12-05 立轨补上）：ch10 抄的是 ch9 的事实集；§三之二 只增不改 → 前缀关系。
    live10 = ch10_live()
    cur10 = sec3(CH10.read_text(encoding="utf-8")) if CH10.exists() else None
    notes10 = sec3(CH10_NOTES.read_text(encoding="utf-8")) if CH10_NOTES.exists() else None
    b10 = sec3b(CH10.read_text(encoding="utf-8")) if CH10.exists() else None
    n10b = sec3b(CH10_NOTES.read_text(encoding="utf-8")) if CH10_NOTES.exists() else None
    nb10, nb9 = norm_block(n10b), norm_block(b9)
    if live10:
        ok_same_10daily = bool(notes9 and cur10 and notes9.strip() == cur10.strip())
        ok_same_10notes = bool(cur10 and notes10 and cur10.strip() == notes10.strip())
        ok_same_10secb = bool(b10 and n10b and b10.strip() == n10b.strip())
        ok_prefix_10secb = bool(nb10 and nb9 and nb10.startswith(nb9))
    else:
        ok_same_10daily = ok_same_10notes = ok_same_10secb = ok_prefix_10secb = True  # N/A

    # ch11 链（2026-12-09 立轨补上）：ch11 抄的是 ch10 的事实集；§三之二 只增不改 → 前缀关系。
    live11 = ch11_live()
    cur11 = sec3(CH11.read_text(encoding="utf-8")) if CH11.exists() else None
    notes11 = sec3(CH11_NOTES.read_text(encoding="utf-8")) if CH11_NOTES.exists() else None
    b11 = sec3b(CH11.read_text(encoding="utf-8")) if CH11.exists() else None
    n11b = sec3b(CH11_NOTES.read_text(encoding="utf-8")) if CH11_NOTES.exists() else None
    nb11, nb10 = norm_block(n11b), norm_block(n10b)
    if live11:
        ok_same_11daily = bool(notes10 and cur11 and notes10.strip() == cur11.strip())
        ok_same_11notes = bool(cur11 and notes11 and cur11.strip() == notes11.strip())
        ok_same_11secb = bool(b11 and n11b and b11.strip() == n11b.strip())
        ok_prefix_11secb = bool(nb11 and nb10 and nb11.startswith(nb10))
    else:
        ok_same_11daily = ok_same_11notes = ok_same_11secb = ok_prefix_11secb = True  # N/A

    def mark9(ok):
        if not live9:
            return "N/A（ch9 尚未立轨：无 ch9-daily.md／ch9-notes.md／ch9-*.md 切片）"
        return str(ok)

    def mark10(ok):
        if not live10:
            return "N/A（ch10 尚未立轨：无 ch10-daily.md／ch10-notes.md／ch10-*.md 切片）"
        return str(ok)

    def mark11(ok):
        if not live11:
            return "N/A（ch11 尚未立轨：无 ch11-daily.md／ch11-notes.md／ch11-*.md 切片）"
        return str(ok)

    print("=== 事实源单向核对 ===")
    print(f"  ① ch5-daily §三 自 {BASELINE_COMMIT} 起未被改写：{ok_untouched}")
    print(f"  ② ch6-daily §三 ＝ ch5-daily §三（逐字）：{ok_same_daily}")
    print(f"  ③ ch6-notes §三 ＝ ch5-daily §三（逐字）：{ok_same_notes}")
    print(f"  ④ ch7-daily §三 ＝ ch6-notes §三（逐字）：{ok_same_7daily}")
    print(f"  ⑤ ch7-notes §三 ＝ ch7-daily §三（逐字）：{ok_same_7notes}")
    print(f"  ⑥ ch8-daily §三 ＝ ch7-notes §三（逐字）：{ok_same_8daily}")
    print(f"  ⑦ ch8-notes §三 ＝ ch8-daily §三（逐字）：{ok_same_8notes}")
    print(f"  ⑧ ch9-daily §三 ＝ ch8-notes §三（逐字）：{mark9(ok_same_9daily)}")
    print(f"  ⑨ ch9-notes §三 ＝ ch9-daily §三（逐字）：{mark9(ok_same_9notes)}")
    print(f"  ⑩ ch9-notes §三之二 ＝ ch9-daily §三之二（逐字）：{mark9(ok_same_9secb)}")
    print(f"  ⑪ ch10-daily §三 ＝ ch9-notes §三（逐字）：{mark10(ok_same_10daily)}")
    print(f"  ⑫ ch10-notes §三 ＝ ch10-daily §三（逐字）：{mark10(ok_same_10notes)}")
    print(f"  ⑬ ch10-notes §三之二 ＝ ch10-daily §三之二（逐字）：{mark10(ok_same_10secb)}")
    print(f"  ⑭ ch10-notes §三之二 以 ch9-notes §三之二为前缀（归一）：{mark10(ok_prefix_10secb)}")
    print(f"  ⑮ ch11-daily §三 ＝ ch10-notes §三（逐字）：{mark11(ok_same_11daily)}")
    print(f"  ⑯ ch11-notes §三 ＝ ch11-daily §三（逐字）：{mark11(ok_same_11notes)}")
    print(f"  ⑰ ch11-notes §三之二 ＝ ch11-daily §三之二（逐字）：{mark11(ok_same_11secb)}")
    print(f"  ⑱ ch11-notes §三之二 以 ch10-notes §三之二为前缀（归一）：{mark11(ok_prefix_11secb)}")
    if not ok_same_9daily:
        print("     → ch9 轨道抄本与 ch8 原件已分叉（或 ch9-daily.md 尚未建立）。")
    if not ok_same_9notes:
        print("     → ch9 章级 notes 抄本与 ch9 轨道已分叉（或 ch9-notes.md 尚未建立）。")
    if not ok_same_9secb:
        print("     → ch9 「§三之二 可引用新事实」两处抄本已分叉（或该节缺失）。")
    if not ok_same_10daily:
        print("     → ch10 轨道抄本与 ch9-notes 原件已分叉（或 ch10-daily.md 尚未建立）。")
    if not ok_same_10notes:
        print("     → ch10 章级 notes 抄本与 ch10 轨道已分叉（或 ch10-notes.md 尚未建立）。")
    if not ok_same_10secb:
        print("     → ch10 「§三之二」两处抄本已分叉（或该节缺失）。")
    if not ok_prefix_10secb:
        print("     → ch10 「§三之二」不再以 ch9 同名段为前缀（只增不改被破：旧事实被改写或删除）。")
    if not ok_same_11daily:
        print("     → ch11 轨道抄本与 ch10-notes 原件已分叉（或 ch11-daily.md 尚未建立）。")
    if not ok_same_11notes:
        print("     → ch11 章级 notes 抄本与 ch11 轨道已分叉（或 ch11-notes.md 尚未建立）。")
    if not ok_same_11secb:
        print("     → ch11 「§三之二」两处抄本已分叉（或该节缺失）。")
    if not ok_prefix_11secb:
        print("     → ch11 「§三之二」不再以 ch10 同名段为前缀（只增不改被破：旧事实被改写或删除）。")
    if not ok_same_8daily:
        print("     → ch8 轨道抄本与 ch7 原件已分叉。")
    if not ok_same_8notes:
        print("     → ch8 章级 notes 抄本与 ch8 轨道已分叉（或 ch8-notes.md 尚未建立）。")
    if not ok_same_7daily:
        print("     → ch7 轨道抄本与 ch6 原件已分叉。")
    if not ok_same_7notes:
        print("     → ch7 章级 notes 抄本与 ch7 轨道已分叉（或 ch7-notes.md 尚未建立）。")
    if not ok_same_daily:
        print("     → 轨道抄本与原件已分叉。")
    if not ok_same_notes:
        print("     → 章级 notes 抄本与原件已分叉。")
    if not ok_untouched:
        print(f"     → ch5-daily.md §三 与 {BASELINE_COMMIT} 不一致：ch6 期间有人回写了事实源。")
    ok_all = (ok_same_daily and ok_same_notes and ok_untouched
              and ok_same_7daily and ok_same_7notes
              and ok_same_8daily and ok_same_8notes
              and ok_same_9daily and ok_same_9notes and ok_same_9secb
              and ok_same_10daily and ok_same_10notes and ok_same_10secb
              and ok_prefix_10secb
              and ok_same_11daily and ok_same_11notes and ok_same_11secb
              and ok_prefix_11secb)
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main())
