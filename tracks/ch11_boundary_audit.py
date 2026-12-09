#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""B1 写前边界 vs 机器门禁 —— 逐条交叉核对（主编第三件活：给下一场边界）。

方法：对每条 B 线机器判据，构造一个**会触发它**的最小样例 →
  ① 确认机器门禁确实判红（判据能失败）
  ② 检查 B1 边界文本里有没有提到它（作者看得见吗？）
→ 两边不一致 = 边界不完整 = 作者会踩。
"""
import pathlib
import sys

sys.path.insert(0, "tracks")
import ch11_rules as R

BOUNDARY = pathlib.Path("tracks/ch11-daily.md").read_text(encoding="utf-8")
i = BOUNDARY.find("| B1 |")
B1_LEFT = BOUNDARY[i:BOUNDARY.find("\n", i)].split("|")[2].strip()

# (标签, 违规样例正文, 边界里应当出现的关键词之一)
CASES = [
    ("D5「三十」",              "　那是很久以前的事了。",                       "三十"),
    ("D5 年数推算",             "　他二十年前就在这间铺子里。",                 "年份"),
    ("D5 含数词的复数",         "　桌上放着两把钳子。",                         "复数"),
    ("D5 序数",                 "　第三把钳子在角落。",                         "序数"),
    ("D7「X，不成立」",         "　这句话不成立。",                             "不成立"),
    ("§5.1「十七」",            "　他在这里干了十七年。",                       "十七"),
    ("D4 权属动词",             "　他接下了这间铺子。",                         "权属"),
    ("D11 评价语",              "　他做得很好了。",                             "评价语"),
    ("D12 复仇(B 线)",          "　那不是复仇。",                               "复仇"),
    ("D8 誓言原句",             "　我会为你复仇。",                             "誓言"),
    ("D8 白布",                 "　桌上盖着一块白布。",                         "白布"),
    ("D8 指代式提及",           "　他说过的那一句，她还记得。",                 "指代式"),
    ("D10 学科词",              "　那机器的声音停了一下。",                     "学科词"),
    ("plan:57 汉字年份",        "　一九九六年的冬天。",                         "年份"),
    ("留痕(c) 孤立字母串",      "　C，H，O，N，我都念得出。",                   "孤立字母"),
    ("B 线 岁数变化",           "　他比从前老了很多。",                         "岁数"),
    ("B 线 认知",               "　她知道他在里面。",                           "认知"),
    ("B 线 干预",               "　她推开了门。",                               "干预"),
    ("D2「定时」",              "　那东西是定时的。",                           "定时"),
    ("D9 墓地类",               "　他葬在那块墓地。",                           "墓地"),
    ("胸针",                   "　桌上放着那枚胸针。",                         "胸针"),
    ("铺名",                   "　默记钟表还开着门。",                         "铺名"),
]

print("=== B1 写前边界 × 机器门禁 交叉核对 ===\n")
print(f"{'判据':24} {'机器判红':10} {'边界提到':10} 结论")
print("-" * 72)
gaps = []
for label, body, kw in CASES:
    errs = R.ch11_hits(body, is_b=True, title="B1 · 做活")
    red = bool(errs)
    mentioned = kw in B1_LEFT
    if red and not mentioned:
        verdict = "🔴 缺口：机器会判红 · 边界没说"
        gaps.append((label, kw, errs[0][:70]))
    elif red and mentioned:
        verdict = "✓ 两边一致"
    elif not red:
        verdict = "⚠️ 样例没触发（判据可能不生效）"
        gaps.append((label, kw, "样例未触发：" + (errs[0][:60] if errs else "无错")))
    else:
        verdict = "· 边界提到但样例没触发"
    print(f"{label:24} {str(red):10} {str(mentioned):10} {verdict}")

print("\n" + "=" * 72)
if gaps:
    print(f"🔴 {len(gaps)} 处不一致：")
    for label, kw, msg in gaps:
        print(f"   · {label:24} 边界缺「{kw}」  → {msg}")
else:
    print("✓ 全部一致")
