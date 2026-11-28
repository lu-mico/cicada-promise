#!/usr/bin/env python3
"""事实源单向核对（2026-11-12，Mico ⑨ 钉；ch9 三条于 2026-11-29 追加）。

十条不变式（任一破 = ERROR）：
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

    def mark9(ok):
        if not live9:
            return "N/A（ch9 尚未立轨：无 ch9-daily.md／ch9-notes.md／ch9-*.md 切片）"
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
    if not ok_same_9daily:
        print("     → ch9 轨道抄本与 ch8 原件已分叉（或 ch9-daily.md 尚未建立）。")
    if not ok_same_9notes:
        print("     → ch9 章级 notes 抄本与 ch9 轨道已分叉（或 ch9-notes.md 尚未建立）。")
    if not ok_same_9secb:
        print("     → ch9 「§三之二 可引用新事实」两处抄本已分叉（或该节缺失）。")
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
              and ok_same_9daily and ok_same_9notes and ok_same_9secb)
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main())
