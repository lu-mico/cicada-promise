#!/usr/bin/env python3
"""章状态读取器（2026-12-10 立）——**交割现况的唯一事实源**。

为什么需要它（2026-12-10 实测的坑，不是假想）：
  ① **销账后「退回」二字仍留在同一栏里** —— §八之五 的「复核结论」栏在销账时是**追加**写的，
     于是同一格里同时存在「**退回 1 项（字级 · 只改这一处）**」与
     「✅ **销账**（…）：新 sha `2323607` → … → **A1 通过**（… 销账完毕 · 退回项 1／1 **已清**）」。
     → 21:30 槽若按「该栏出现『退回』二字＝该场还有未销账的退回」判，
       **A1 会被当成待修** → 本轮只修 A1 → **B1 整夜不写**（R33／R53 同族：判据与事实错位 →
       空跑比不跑更坏）。
  ② **进度行是快照**（R53）—— cron prompt 里的「0/6 · 下一场 A1」写完就过期，
     而看它的人会当成此刻的仓库状态 → 现况必须能**当场重算**，不能靠读快照。
  → 本脚本把「现况」从 prose 里搬到**仓库侧**（R48／R51：判据必须落在仓库侧脚本里，
     不能只活在 prompt 或某人的验收脚本里）。

用法：
    python3 tracks/chapter_state.py --chapter ch11            # 打印现况（机读）
    python3 tracks/chapter_state.py --chapter ch11 --selftest  # 自测（判据能失败）
    python3 tracks/chapter_state.py --chapter ch11 --prove     # 换坏判据 → 自测必须变红

输出（机读 · 一行一条）：
    CHAPTER=ch11
    SCENE=A1 status=closed   file=yes commit=yes review=销账
    SCENE=B1 status=未写      file=no  commit=no  review=-
    NEXT=B1
    PENDING_FIX=none

**退出码恒 0**（本脚本是读取器，不是闸门）：判定只由输出文本承载。
"""

import argparse
import pathlib
import re
import subprocess
import sys

REPO = pathlib.Path(__file__).resolve().parent.parent

# ── 销账／通过标记（§八之五「复核结论」栏里复审方写的收尾语）────────────────
CLOSED_MARKERS = ("销账", "通过", "已清")
# 「退回」是**待修**信号；「退回项 N／N 已清」是**销账说明**里的复合词，不算待修。
REJECT = "退回"
REJECT_COMPOUND = "退回项"


def cell_state(cell):
    """判一个「复核结论」格子的状态 → 'closed' / 'pending' / 'none'。

    口径（**为什么要看位置而不是只 grep 关键词**）：
      复审方是**追加**写的 → 同一格里「退回」出现在**销账标记之前**，而销账标记在其后。
      → 判据＝**最后一次「退回」的位置 vs 最后一次销账标记的位置**：
         后者在前者之后 ⇒ 已销账；否则 ⇒ 仍有未销账的退回。
      ⚠️ 「退回项 1／1 已清」里的「退回」是复合词 → **不计**（否则永远判成待修）。
    """
    if not isinstance(cell, str):
        raise TypeError(f"cell_state 收字符串；收到 {type(cell).__name__}")
    close_idx = [cell.rfind(m) for m in CLOSED_MARKERS if m in cell]
    last_close = max(close_idx) if close_idx else -1
    rej_idx = [
        i for i in range(len(cell))
        if cell.startswith(REJECT, i) and not cell.startswith(REJECT_COMPOUND, i)
    ]
    last_reject = max(rej_idx) if rej_idx else -1
    if last_reject < 0:
        return "closed" if close_idx else "none"
    if last_close > last_reject:
        return "closed"
    return "pending"


def _marker_context(cell, marker, width=44):
    """取该 marker **作为「收尾语开头」**的那次出现（后接「（」或「：」/「:」）→ 截 width 字。

    ⚠️ **为什么要限定后接符号**：同一个词可能出现在句子中间（如「销账完毕」）
       → 取**最后一次**出现会落在「销账完毕 · 退回项 1／1 已清」这种**半句**上
       → 取**第一次**又可能落在更早那一轮的收尾语上
       → **只有「后面跟着冒号／括号」的那次**才是「这一笔的收尾语开头」。
    """
    def _is_word_char(ch):
        """后接的是「词的一部分」→ 该次出现不是「收尾语开头」（如「销账**完毕**」）。"""
        if not ch:
            return True
        return ("\u4e00" <= ch <= "\u9fff") or ch.isalpha() and ch.isascii()
    best = -1
    for m in re.finditer(re.escape(marker), cell):
        rest = cell[m.end():m.end() + 1]
        if not _is_word_char(rest):
            best = m.start()
    if best == -1:
        return None
    return cell[best:best + width].replace("\n", " ").replace("<br>", " ").strip()


def review_preview(cell, state):
    """给出与 `state` **同源**的短预览（不与 status 自相矛盾）。

    🔴 2026-12-10 修：旧写法取 `cell[:40]`（**单元格开头**）→ 复审方是**追加**写的
       → 开头永远是当初那句「退回 1 项」→ **已销账的场也显示成「退回」** → 扫一眼会误读。
    → 现在按**判定出的状态**取对应的**收尾语开头**：
         closed  → 优先「销账」→ 其次「通过」→ 最后「已清」
         pending → 「退回」
         none    → '-'
    → **预览与 status 同源**（不可能自相矛盾）。
    """
    if not isinstance(cell, str):
        raise TypeError(f"review_preview 收字符串；收到 {type(cell).__name__}")
    if state == "none":
        return "-"
    if state == "closed":
        for m in ("销账", "通过", "已清"):
            frag = _marker_context(cell, m)
            if frag:
                return frag
        return "-"
    frag = _marker_context(cell, REJECT)
    return frag if frag else "-"


def parse_review_rows(text):
    """从轨道文件里解析 §八之五 的逐场表 → [(场次, 复核结论栏), ...]（按出现顺序）。

    行形状：`| A1 | 写前边界（主编） | 复核结论（复审方写） | 日期 |`
    → `split('|')` 得 6 段：`['', ' A1 ', 左栏, 右栏, 日期, '']`。
    ⚠️ **右栏固定是 index 3**（不是 2）—— index 2 是**写前边界**（主编栏）。
    """
    lines = text.split("\n")
    start = None
    for i, l in enumerate(lines):
        if l.startswith("### 八之五"):
            start = i
            break
    if start is None:
        return []
    rows = []
    for l in lines[start:]:
        if l.startswith("### ") and not l.startswith("### 八之五"):
            break
        if not l.startswith("|"):
            continue
        cells = l.split("|")
        if len(cells) < 5:
            continue
        scene = cells[1].strip().strip("*")
        if not re.fullmatch(r"[AB][0-9]", scene):
            continue
        rows.append((scene, cells[3]))
    return rows


def _git(*args):
    try:
        return subprocess.run(
            ["git", "-C", str(REPO), *args],
            capture_output=True, text=True, timeout=30,
        ).stdout
    except Exception:
        return ""


def scene_has_commit(chapter, scene):
    """该场**自己的** commit 在不在 `git log` 里（口径：标题含「<章> <场> 切片」）。"""
    log = _git("log", "--pretty=%s")
    return any(f"{chapter} {scene} 切片" in l for l in log.split("\n"))


def eligible_from_scenes(scenes):
    """下一场「**可以动**」的场 —— 把「等过审」做成机器闸门（2026-12-12）。

    为什么要有它（主编 2026-12-12 交办：「B3 等 A3 过审后再动」）：
        旧口径只有两种：`NEXT=`（表序第一个**没有稿件文件**的场）与 `PENDING_FIX=`
        （有**未销账的退回**要修）→ **「上一场已交稿、但还没复审通过」这个状态两边都不管**
        → 21:30 槽会在 A3 刚交稿、复审还没来的那一夜直接开写 B3 → **越序交付**。
        → 交割顺序的等待条件必须**落在仓库侧脚本里**（R48／R51：红线不住在 prompt 里）。

    判据（按优先级）：
        ① 有**未销账的退回** → 先修那一场（与旧口径一致 · PENDING_FIX 优先）
        ② 否则取表序第一个「**未写**」的场 cand
        ③ cand 之前的每一场都必须 **已提交 且 已复审通过（closed）**
           —— 没提交 → WAIT_COMMIT；提交了但没过审 → WAIT_REVIEW
           → 任一不满足 → **本槽不写新场**（eligible=none）

    返回 (eligible, wait_review, wait_commit)；三者都可为 None。
    """
    # ① 未销账的退回 → 先修那一场
    for s in scenes:
        if s["state"] == "pending":
            return s["scene"], None, None
    # ② 表序第一个「未写」的场
    cand = None
    for s in scenes:
        if not s["file"]:
            cand = s["scene"]
            break
    if cand is None:
        return None, None, None
    # ③ cand 之前的每一场：已提交 且 已过审
    for s in scenes:
        if s["scene"] == cand:
            break
        if not s["commit"]:
            return None, None, s["scene"]
        if s["state"] != "closed":
            return None, s["scene"], None
    return cand, None, None


def collect(chapter):
    """现况 → dict。**不依赖 prompt 里的快照行**（R53）。"""
    track = REPO / "tracks" / f"{chapter}-daily.md"
    if not track.exists():
        raise FileNotFoundError(f"轨道文件不存在：{track}")
    rows = parse_review_rows(track.read_text(encoding="utf-8"))
    scenes = []
    for scene, review_cell in rows:
        f = REPO / "manuscripts" / f"{chapter}-{scene}.md"
        st = cell_state(review_cell)
        scenes.append({
            "scene": scene,
            "state": st,
            "file": f.exists(),
            "commit": scene_has_commit(chapter, scene),
            "review": review_preview(review_cell, st),
        })
    # 下一场 ＝ 切片表顺序里**第一个还没有稿件文件**的场（与 cron prompt 的选片规则同口径）
    nxt = None
    for s in scenes:
        if not s["file"]:
            nxt = s["scene"]
            break
    pending = [s["scene"] for s in scenes if s["state"] == "pending"]
    eligible, wait_review, wait_commit = eligible_from_scenes(scenes)
    return {"chapter": chapter, "scenes": scenes, "next": nxt, "pending": pending,
            "eligible": eligible, "wait_review": wait_review, "wait_commit": wait_commit}


# ── 自测（判据必须能失败：R48／R51）────────────────────────────────────────
SELFTEST_CASES = [
    # (名称, 复核结论栏, 期望状态)
    ("空栏 → none（还没写结论）",
     "", "none"),
    ("只有『退回 1 项』→ pending（待修）",
     "**退回 1 项（字级 · 只改这一处）**：L19「只说了一个字」→ 两个字", "pending"),
    ("『退回』在『销账』之前 → closed（销账在前？否：销账在后 → 已销账）",
     "**退回 1 项** → **✅ 销账**：新 sha 2323607 → A1 通过", "closed"),
    ("『退回项 1／1 已清』是复合词 → closed（不得当成待修）",
     "**✅ 销账**：A1 通过（销账完毕 · 退回项 1／1 已清）", "closed"),
    ("销账在前、新的退回在后 → pending（复审重开）",
     "**✅ 销账**：A1 通过 → 后补：**退回 1 项（新）**：再改一处", "pending"),
    ("只有『通过』→ closed",
     "✅ **通过**（对象 `2323607` · HEAD＝origin/main · 工作树 clean）", "closed"),
    ("『X，不成立』不得被误当成待修信号 → none（无退回信号）",
     "结论「X，不成立」这一族 0 次", "none"),
]

# 预览自测：**预览与 status 同源**（closed 的场不得显示成「退回」）
# ── 「等过审」闸门用例（纯函数 · 吃构造出来的 scene 列表）────────────────────
# 口径见 eligible_from_scenes 的 docstring。⚠️ 每条都必须**能失败**（--prove 会换坏判据）。
ELIGIBLE_CASES = [
    ("前序全部已提交且已过审 → 下一场可动",
     [{"scene": "A1", "state": "closed", "file": True, "commit": True},
      {"scene": "B1", "state": "closed", "file": True, "commit": True},
      {"scene": "A2", "state": "none", "file": False, "commit": False}],
     ("A2", None, None)),
    ("上一场已提交但**还没过审** → 本槽不写新场（等过审）",
     [{"scene": "A1", "state": "closed", "file": True, "commit": True},
      {"scene": "B1", "state": "none", "file": True, "commit": True},
      {"scene": "A2", "state": "none", "file": False, "commit": False}],
     (None, "B1", None)),
    ("上一场**还没提交** → 等提交（不是等过审）",
     [{"scene": "A1", "state": "closed", "file": True, "commit": True},
      {"scene": "B1", "state": "none", "file": True, "commit": False},
      {"scene": "A2", "state": "none", "file": False, "commit": False}],
     (None, None, "B1")),
    ("有未销账的退回 → 先修那一场（优先级高于写新场）",
     [{"scene": "A1", "state": "pending", "file": True, "commit": True},
      {"scene": "B1", "state": "none", "file": False, "commit": False}],
     ("A1", None, None)),
    ("六场齐（无未写场）→ 无可动场（章级阶段）",
     [{"scene": "A1", "state": "closed", "file": True, "commit": True},
      {"scene": "B1", "state": "closed", "file": True, "commit": True}],
     (None, None, None)),
]

PREVIEW_CASES = [
    ("closed → 预览取销账标记（不是单元格开头那句「退回」）",
     "**退回 1 项（字级）**：L19 错字<br>**✅ 销账（2026-12-10）**：新 sha `2323607` → A1 通过",
     "closed", ("销账", "通过", "已清")),
    ("pending → 预览取退回标记",
     "**退回 1 项（字级）**：L19 错字", "pending", ("退回",)),
    ("none → 预览是 -", "", "none", ()),
]


def run_selftest():
    print("=== chapter_state 判据自测 ===")
    ok = True
    for name, cell, expect in SELFTEST_CASES:
        got = cell_state(cell)
        good = got == expect
        ok = ok and good
        print(f"  [{'OK  ' if good else 'FAIL'}] {name} → {got}（期望 {expect}）")
    print("\n=== 解析层自测（§八之五 右栏必须是 index 3，不是 2）===")
    sample = ("### 八之五、逐场复核记录\n"
              "\n"
              "| 场 | 写前边界（主编） | 复核结论（复审方写） | 日期 |\n"
              "|----|------------------|---------------------|------|\n"
              "| A1 | 左栏写着「退回」两字 | 右栏写着「✅ 销账」两字 | 2026-12-10 |\n")
    rows = parse_review_rows(sample)
    good = len(rows) == 1 and rows[0] == ("A1", " 右栏写着「✅ 销账」两字 ")
    ok = ok and good
    print(f"  [{'OK  ' if good else 'FAIL'}] 右栏取 index 3 → {rows}")

    print("\n=== 「等过审」闸门自测（NEXT_ELIGIBLE／WAIT_REVIEW／WAIT_COMMIT）===")
    for name, scenes, expect in ELIGIBLE_CASES:
        got = eligible_from_scenes(scenes)
        good = got == expect
        ok = ok and good
        print(f"  [{'OK  ' if good else 'FAIL'}] {name} → eligible={got[0]} wait_review={got[1]} wait_commit={got[2]}（期望 {expect}）")

    print("\n=== 预览自测（预览必须与 status 同源）===")
    for name, cell, expect_state, must in PREVIEW_CASES:
        st = cell_state(cell)
        prev = review_preview(cell, st)
        if expect_state == "none":
            good = (st == expect_state) and (prev == "-")
        else:
            good = (st == expect_state) and any(m in prev for m in must)
        # 反向：closed 的场**预览不得以「退回」开头**（那正是被修掉的那个误导）
        if expect_state == "closed":
            good = good and not prev.startswith(REJECT)
        ok = ok and good
        print(f"  [{'OK  ' if good else 'FAIL'}] {name} → {prev[:52]!r}")
    return 0 if ok else 1


def prove_can_fail():
    """把判据换成坏的 → 自测必须变红（证明这些用例真在检验判据）。"""
    global CLOSED_MARKERS, eligible_from_scenes
    print("=== 证明 chapter_state 的判据「能失败」 ===")
    original = CLOSED_MARKERS
    original_eligible = eligible_from_scenes
    try:
        CLOSED_MARKERS = ("销账",)          # 坏的旧判据：只认「销账」，不认「通过／已清」
        failed = [n for n, c, e in SELFTEST_CASES if cell_state(c) != e]
        print(f"  坏判据（只认『销账』）下失败用例数：{len(failed)}")
        if not failed:
            print("  [FAIL] 换坏判据后用例仍全绿 → 这些用例是摆设！")
            return 1
        print(f"  [OK  ] 用例会变红（如：{failed[0]}）")

        # 坏判据②：闸门只看「有没有过审」· **不看有没有提交** → 「等提交」那条必须变红
        def bad_eligible(scenes):
            cand = None
            for s in scenes:
                if s["state"] == "pending":
                    return s["scene"], None, None
                if not s["file"]:
                    cand = s["scene"]
                    break
            if cand is None:
                return None, None, None
            for s in scenes:
                if s["scene"] == cand:
                    break
                if s["state"] != "closed":
                    return None, s["scene"], None
            return cand, None, None

        eligible_from_scenes = bad_eligible
        failed2 = [n for n, sc, e in ELIGIBLE_CASES if bad_eligible(sc) != e]
        print(f"  坏判据（闸门不看提交状态）下失败用例数：{len(failed2)}")
        if not failed2:
            print("  [FAIL] 换坏判据后闸门用例仍全绿 → 这些用例是摆设！")
            return 1
        print(f"  [OK  ] 闸门用例会变红（如：{failed2[0]}）")
        return 0
    finally:
        CLOSED_MARKERS = original
        eligible_from_scenes = original_eligible


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--chapter", default="ch11")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--prove", action="store_true")
    args = ap.parse_args()
    if args.selftest:
        return run_selftest()
    if args.prove:
        return prove_can_fail()
    try:
        st = collect(args.chapter)
    except FileNotFoundError as e:
        print(f"🔴 {e}")
        return 0
    print(f"CHAPTER={st['chapter']}")
    for s in st["scenes"]:
        print(f"SCENE={s['scene']} status={s['state']} "
              f"file={'yes' if s['file'] else 'no'} "
              f"commit={'yes' if s['commit'] else 'no'} review={s['review']}")
    print(f"NEXT={st['next'] or 'none'}")
    print(f"PENDING_FIX={','.join(st['pending']) if st['pending'] else 'none'}")
    # 🟢 「等过审」闸门（2026-12-12）：NEXT_ELIGIBLE 才是**本槽该动**的场
    print(f"NEXT_ELIGIBLE={st['eligible'] or 'none'}")
    print(f"WAIT_REVIEW={st['wait_review'] or 'none'}")
    print(f"WAIT_COMMIT={st['wait_commit'] or 'none'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
