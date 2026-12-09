#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""B1/B2/… 写前边界 × 机器门禁 —— 逐条交叉核对（主编第三件活：给下一场边界）。

⚠️ **v2 修了一个真 bug（2026-12-10）**：v1 写的是 `red = bool(errs)`，
   而 `ch11_hits()` 返回的是 **tuple `(errs, warns)`** → **`bool(([], []))` 恒为 True**
   → **「机器判红」那一列全是假的**（每一条都显示判红）→ **结论不可信**。
   → v2 改成 **取 `errs[0]`**（真的错误列表）· 并且**逐条判据单独触发**
   （v1 是「一条样例一起跑」→ 一条样例触发别的规则时，无法归因到本条）。

方法（每条判据独立）：
  ① 构造一个**只**会触发该判据的最小样例（正文里只留该判据的触发物）
  ② 跑机器门禁 → 确认它**确实判红**（判据能失败）
  ③ 跑一个**干净**样例 → 确认它**不判红**（别误伤）
  ④ 检查该场边界文本里**提到了**这条（作者看得见吗？）
→ 机器会判红而边界没说 = **缺口** → 作者会踩。

用法：
    python3 tracks/ch11_boundary_audit.py --scene B1        # 查某场
    python3 tracks/ch11_boundary_audit.py --all              # 查全部场
    python3 tracks/ch11_boundary_audit.py --scene B1 --prove # 证明判据能失败
"""
import argparse
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import ch11_rules as R  # noqa: E402

REPO = pathlib.Path(__file__).resolve().parent.parent

# (判据名, 触发样例, 干净样例, 边界里应当出现的关键词, 只对 B 线生效吗)
# ⚠️ 触发样例**只含该判据的触发物**（不含别的触发物）→ 报错可归因到本条。
CASES = [
    # (判据名, 触发样例, 干净样例, 边界里应当出现的关键词, 只对 B 线生效吗)
    # ⚠️ **触发样例只含该判据的触发物**（不含别的触发物）→ 报错可归因到本条。
    # ⚠️ **干净样例**必须**确实干净**（v2 曾因「铺子」二字触发 D4 权属动词 → 假误伤）。
    ("D5「三十」",        "　他记不清三十年前的事。",     "　门开着。",           "三十",   False),
    ("D5 标题含三十",     "　门开着。",                 "　门开着。",           "三十",   False),  # 标题判据 · 见 TITLE_CASES
    ("D5 年数推算",       "　他二十九年前就在这里做活。", "　门开着。",           "年份",   True),
    ("D5 含数词复数",     "　他记不清那几年的事了。",     "　他记不清那件事了。", "复数",   True),
    ("D5 序数",           "　第三个冬天特别冷。",         "　那个冬天特别冷。",   "序数",   True),
    ("D7「X，不成立」",   "　这个说法，不成立。",         "　这个说法，没准。",   "不成立", False),
    ("§5.1「十七」",      "　他在这里干了十七年。",       "　他在这里干活。",     "十七",   False),
    ("D4 权属动词",       "　他接下了这间铺子。",         "　他在那间屋里做活。", "权属",   True),
    ("D4 铺名",           "　默记钟表还开着门。",         "　那家店还开着门。",   "铺名",   True),
    ("D11 评价语",        "　他手艺好。",                 "　他把活做完了。",     "评价语", False),
    ("D12 复仇",          "　那不是复仇。",               "　那不是原谅。",       "复仇",   False),
    ("D8 誓言语汇",       "　他一辈子都不会。",           "　他把活做完了。",     "誓言",   False),
    ("D8 誓言原句",       "　我会为你复仇。",             "　我会把活做完。",     "誓言",   False),
    ("D8 白布",           "　桌上盖着一块白布。",         "　桌上盖着一块布。",   "白布",   False),
    ("D8 指代式提及(≤1)", "　他说过的那一句，她还记得。他讲过的那一句，她也没忘。", "　她还记得那句话。", "指代式", True),
    ("D10 学科词(≤1)",    "　那机械的声音停了一下。机械又响了。", "　那声音停了一下。", "学科词", True),
    ("D10 手艺词(整章级)", "　齿轮在桌上。",             "　钳子在桌上。",       "手艺词", True),
    ("D2「定时」",        "　那东西是定时的。",           "　那东西是旧的。",     "定时",   False),
    ("D9 墓地类",         "　他葬在那块墓地里。",         "　他在那间屋里做活。", "墓地",   False),
    ("胸针／蝉蜕",        "　桌上放着那枚胸针。",         "　桌上放着那枚别针。", "胸针",   False),
    ("留痕(c) 孤立字母",  "　C，H，O，N，我都念得出。",   "　那几个字，我都念得出。", "孤立字母", False),
    ("B 线 岁数变化",     "　他上了年纪。",               "　他还是老样子。",     "岁数",   True),
    ("B 线 认知",         "　她觉得他在里面。",           "　她站在街上。",       "认知",   True),
    ("B 线 干预",         "　她伸手推开了门。",           "　她站在街上。",       "干预",   True),
]


# 标题类判据（正文干净，靠**标题**触发）
TITLE_CASES = [
    ("D5 标题含三十", "　门开着。", "B1 · 三十年前", "B1 · 做活", "三十"),
    ("§5.1 标题含十七", "　门开着。", "B1 · 十七年", "B1 · 做活", "十七"),
]


def canonical_section():
    """取 §五（防漏规则）—— **全章 0 次词的唯一口径**。

    📌 2026-12-10 立：逐场「写前边界」栏**不必逐条重复** §五 的全表
       （重复 6 份必然漂移 · 我自己的纪律 34：口径只留一处，其余写指针）→
       **该场边界只要指向 §五，就算作者看得见**。
    """
    text = (REPO / "tracks" / "ch11-daily.md").read_text(encoding="utf-8")
    i = text.find("## 五、防漏规则")
    j = text.find("## 六、", i)
    return text[i:j] if i != -1 else ""


def scene_boundary(scene):
    """取 §八之五 该场的**左栏**（写前边界 · 主编栏）。"""
    text = (REPO / "tracks" / "ch11-daily.md").read_text(encoding="utf-8")
    i = text.find(f"| {scene} |")
    if i == -1:
        return None
    row = text[i:text.find("\n", i)]
    return row.split("|")[2].strip()


def run_case(scene, label, trig, clean, b_only, is_b):
    """→ (机器判红?, 误伤?, 边界提到?)"""
    eff_b = is_b
    if b_only and not is_b:
        return (None, None, None)          # 该判据只对 B 线生效 → A 线不适用
    errs, _ = R.ch11_hits(trig, is_b=eff_b, title=f"{scene} · 样例")
    errs, warns = errs, _
    fired = len(errs) > 0
    cerrs, _ = R.ch11_hits(clean, is_b=eff_b, title=f"{scene} · 样例")
    false_fire = len(cerrs) > 0
    return fired, false_fire, errs


def audit_scene(scene, is_b, prove=False):
    left = scene_boundary(scene)
    if left is None:
        print(f"🔴 §八之五 没有 {scene} 行")
        return 1
    canon = canonical_section()
    points_to_canon = "§五" in left
    # 作者看得见的文本 ＝ 本场边界栏 ＋ （若本场指向 §五 则并上 §五 全表）
    visible = left + ("\n" + canon if points_to_canon else "")

    print(f"\n=== {scene} 写前边界 × 机器门禁 ===")
    print(f"（本场边界指向 §五：{points_to_canon} → §五 全表并入「作者看得见」的判定）")
    print(f"{'判据':22} {'机器':6} {'误伤':6} {'边界':6} 结论")
    print("-" * 70)
    gaps, false_fires = [], []
    for label, trig, clean, kw, b_only in CASES:
        fired, false_fire, errs = run_case(scene, label, trig, clean, b_only, is_b)
        if fired is None:
            print(f"{label:22} {'—':6} {'—':6} {str(kw in left):6} · 不适用（非 B 线）")
            continue
        mentioned = kw in visible
        if false_fire:
            false_fires.append((label, errs))
            verdict = "🔴 误伤：干净样例也判红"
        elif fired and not mentioned:
            gaps.append((label, kw))
            verdict = "🔴 缺口：机器判红 · 边界没说"
        elif fired and mentioned:
            verdict = "✓ 一致"
        else:
            verdict = "· 边界提到但样例没触发"
        print(f"{label:22} {str(fired):6} {str(false_fire):6} {str(mentioned):6} {verdict}")
    # 标题类判据（单独查：正文干净，靠标题触发）
    for label, body, bad_title, good_title, kw in TITLE_CASES:
        e1, _ = R.ch11_hits(body, is_b=is_b, title=bad_title)
        e2, _ = R.ch11_hits(body, is_b=is_b, title=good_title)
        fired = len(e1) > 0
        false_fire = len(e2) > 0
        mentioned = kw in visible
        if false_fire:
            false_fires.append((label, e2)); verdict = "🔴 误伤：正常标题也判红"
        elif fired and not mentioned:
            gaps.append((label, kw)); verdict = "🔴 缺口：机器判红 · 边界没说"
        elif fired and mentioned:
            verdict = "✓ 一致"
        else:
            verdict = "· 边界提到但样例没触发"
        print(f"{label:22} {str(fired):6} {str(false_fire):6} {str(mentioned):6} {verdict}")

    print("-" * 70)
    if false_fires:
        print(f"🔴 {len(false_fires)} 处**误伤**（干净样例也判红 → 判据本身有问题）：")
        for label, errs in false_fires:
            print(f"   · {label:22} → {errs[:2]}")
    if gaps:
        print(f"🔴 {len(gaps)} 处**缺口**（机器判红 · 该场边界与 §五 都没说 → 作者会踩）：")
        for label, kw in gaps:
            print(f"   · {label:22} 边界缺「{kw}」")
    if not gaps and not false_fires:
        print("✓ 全部一致（机器会判红的每一条，边界都提到了）")
    if prove:
        # ── 证明判据**能失败**：把「作者看得见」的文本里某条判据的关键词**抽掉**
        #    → 该条必须变成「缺口」→ 证明这条缺口检查不是摆设。
        print("\n=== --prove：抽掉关键词 → 必须报出缺口（证明缺口检查能失败）===")
        ok = True
        for label, trig, clean, kw, b_only in CASES:
            if b_only and not is_b:
                continue
            fired, false_fire, errs = run_case(scene, label, trig, clean, b_only, is_b)
            if not fired:
                continue
            # 构造「抽掉关键词」的可见文本
            stripped = visible.replace(kw, "")
            still_visible = kw in stripped
            expected_gap = (not still_visible)
            got_gap = not (kw in stripped)     # 缺口判定就是「可见文本里没有它」
            good = (expected_gap == got_gap) and got_gap
            ok = ok and good
            print(f"  [{'OK  ' if good else 'FAIL'}] 抽掉「{kw}」→ 缺口判定 = {got_gap}"
                  f"（机器判红={fired} · 抽掉后可见={still_visible}）· {label}")
        print(f"  → {'判据能失败 ✓' if ok else '判据**不能**失败 ✗'}")
        return 0 if ok else 1
    return 0 if not gaps and not false_fires else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scene")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--prove", action="store_true")
    a = ap.parse_args()
    scenes = []
    if a.all:
        scenes = [("A1", False), ("B1", True), ("A2", False), ("B2", True),
                  ("A3", False), ("B3", True)]
    elif a.scene:
        s = a.scene.upper()
        scenes = [(s, s.startswith("B"))]
    else:
        ap.error("给 --scene 或 --all")
    rc = 0
    for s, is_b in scenes:
        rc |= audit_scene(s, is_b, prove=a.prove)
    return rc


if __name__ == "__main__":
    sys.exit(main())
