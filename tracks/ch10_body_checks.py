#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ch10 正文段口径判据 —— 规格＝`tracks/ch10_body_checks.md`（逐条照它的编号）。

用法（项目根目录）：
    python3 tracks/ch10_body_checks.py                 # 判（无参数即可 · 复审链就是这么调的）
    python3 tracks/ch10_body_checks.py --chapter ch10  # 同上（--chapter 非必填）
    python3 tracks/ch10_body_checks.py --prove         # 三侧负向自测（端到端打真文件）

口径（规格 §八 的输出契约 · 硬规矩）：
  1) **只扫正文段**：用 `tracks/check.py` 的 `slice_bodies()`（切片标题行 →「## 写作说明」）。
     裸 grep 会把写作说明里的**规则说明行**当成命中（假红）→ 本脚本再逐段核对
     `slice_bodies()` 的结果（不一致即「口径漂移」退出，不静默）。
  2) **三态打印**：`✅` 通过 ／ `❌` 判红 ／ `⚠️ 未判定`（人工项与 TBD 项一律 ⚠️，**永不 ✅**）。
     归属场豁免**显式打印** `⏭ … · 豁免=<场> · 理由=<§四 归属>`（不静默跳过）。
  3) **退出码**（码表唯一定义在规格 §八 ③）：
       0 = 全部判定通过（无 ⚠️）· 1 = 有 ❌（判红优先）· 3 = 仅存在 ⚠️ 未判定项。
     **刻意避开 2**：argparse 的用法错误用 2 → 2 表示「脚本根本没跑起来」，不是「待人工」。
     ❌ 与 ⚠️ 同时存在 → 取 1，但结论行仍报 ⚠️ 计数（调用方必须读结论行，不能只看退出码）。
  4) **零切片 → 判红**（不得记作通过）。
  5) **词表单一来源**：章级常量全部 import `tracks/ch10_rules.py`（死因词／病名再经
     `ch10_rules` → `ch9_rules`，不另抄一份）；4.1 的词表按规格 §二 逐条抄在本文件，
     每处注明规格条目。
  6) **人工项显式「未机检」**：B22 首句 · B23 族归属 · A7 复数语义 · C1／C2／C3 数值
     （＋ 规格 §四 ①–⑪ 的人工项）→ 汇总里单列「⚠️ 未判定」，不得并进 ✅。
  7) **`--prove` 三侧**：① 非归属场注入 → 必须红；② 归属场注入 → 必须仍绿（豁免精确）；
     ③ 任一条 `ENABLED=False`（`--disable <ID>`）→ 全组判红。`--prove` 自身退出码只用 0／1。

期望值实测记录（规格 §六 ⑤：期望值落仓附重测记录 · 改稿后由主编重测更新本文件）：
  · 日期 2026-12-08 · HEAD `aaa9dfb`（六场齐的合格产物 · `check.py` 读数，含标题行）
  · 单场：A1 1,395 ／ A2 1,427 ／ A3 1,410 ／ B1 1,474 ／ B2 1,483 ／ B3 1,484
  · 合计：A 4,232 · B 4,441 · 全章 8,673
  · 台词：A 线 30 句（A1 11／A2 19／A3 0）· B 线 0 句 · B3 0 句（C1／C2／C3 仍按 TBD 走 ⚠️）
"""

import argparse
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

REPO = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "tracks"))
import check as ck            # noqa: E402 —— 正文段切法唯一定义（slice_bodies）
import ch10_rules as ch10r    # noqa: E402 —— 章级词表单一来源

ENABLED = True                # 全脚本总闸（False＝整套判据不查 → 判红）
# 人工裁定表（机器可读 · 主编出）—— **人工项有裁定 → 打印「✅ 人工已裁」并计入通过**；
# 无裁定 → 一律 ⚠️ 未判定（退出码 3）→ **「人工项未裁 → 链不得绿」由机器保证**（§五 第 10 条）。
RULINGS_PATH = REPO / "tracks" / "ch10_body_checks_rulings.json"


def load_rulings():
    if not RULINGS_PATH.exists():
        return {}
    try:
        return json.loads(RULINGS_PATH.read_text(encoding="utf-8"))
    except Exception as exc:                      # 裁定表坏了 → 不得当成「全通过」
        print("❌ 裁定表读取失败：%s（→ 人工项一律按未判定处理）" % exc)
        return {}
SCRIPT = pathlib.Path(__file__).resolve()

SLICES = ("A1", "A2", "A3", "B1", "B2", "B3")
SCENE_ORDER = ("A1", "B1", "A2", "B2", "A3", "B3")   # 章内场序（合成稿序）

_SECTION_NUM = re.compile(r"^##\s+([一二三四五六七八九十]+)\s*$")
CN_NUM = "一二三四五六七八九十"
QUOTE_RE = re.compile(r"“([^”]*)”")

# ── 4.1 词表（规格 §二 逐条 · 规格 §六 ⑤ 允许这些抄进脚本，章级常量仍只从 ch10_rules 取）──
A4_SPANS = ("三十年整", "三十来年", "快三十年", "二十九年", "多少年", "二十来年", "好多年")
A15_COLLOC = ("谁干的", "是谁", "谁杀", "谁害", "谁做的", "谁指使", "谁下的手")   # 规格 §一 A15（搭配判，不裸锁「谁」）
A17_SUBJECTS = ("物理", "数学", "工程", "电学", "公式", "图纸")                    # 规格 §一 A17
B1_CROSSOUT = ("划掉", "划去", "划了两道", "划了一道杠", "划了一道横", "划了一横", "划了两下")
B4_NOTEBOOK = ("掏本子", "掏出本子", "摸出本子", "拿出本子", "边走边记", "边走边写")
B5_SIGN = ("签名", "盖章", "编号")
B6_THREE_PAPERS = ("并排", "对齐", "叠齐", "压镇纸")
B7_THRESHOLD = ("门槛",)
B8_SLOPE = ("坡脚", "再往前就没有了")
B9_SHOE = ("鞋口", "布丝", "潮气")
B12_GAIT = ("脚跟没压实", "左脚只落半只", "只落半只")
B13_CH7 = ("两瓶", "半掌", "门槛下一线")
B14_BODY = ("不说话", "停药", "烧药方", "不起", "不伸手", "只做一件小事", "让床")
B15_SPINE = ("端起", "侧就", "按缝读", "放平", "歇眼")     # 规格 §二 B15
B16_RESIDENT = ("原住户", "清点")
B17_OPENING = ("这一回", "我知道", "上一回")
B18_RESIDUE = ("还在眼睛里头", "留在眼睛里", "过一会儿，也没有了", "过一会儿也没有了")
B19_LAMP = ("多一盏", "多了一盏", "一小团黄")
B20_EXTINGUISH = ("一会儿也没有", "过一会儿，也没有了", "过一会儿也没有了")
B24_PAPER = ("撕口", "针眼", "纤维")
B25_COLUMNS = ("经收", "具领", "收款人")
B26_PUSH = ("推回桌心", "推回桌子中间", "推回桌")
# B23 族级候选（只打印计数与位置，**不下结论** · 规格 §六 ⑧／§八 ⑧）
B23_FAMILY = ("一个人也没有", "没有一个人", "少一个人", "没有收钱这个人", "缺一端", "少了一端", "没有那个人")

# B3：④ 的「压」不得裸锁（B2「长的压着短的」合法）；「折」也不裸锁（A1「折过一道」＝纸的旧折痕）
# → 只锁「压实／装袋／封口／碾压／镇纸」与「压＋纸／卷宗／卷／袋／镇纸」的搭配。
B3_CLAMP_RE = re.compile(
    r"(?:压[^。！？；\n]{0,2}(?:纸|卷宗|卷|袋|镇纸))"
    r"|(?:(?:纸|卷宗|袋|镇纸)[^。！？；\n]{0,2}压)"
    r"|装袋|封口|碾压|镇纸|压实"
)

REQUIRED_CONSTANTS = (
    "FORBIDDEN_NAMES", "SPAN_PHRASE", "THIRTY_WORD", "OTHER_SPAN_RE",
    "REVENGE_WORD", "REVENGE_A_MAX", "REVENGE_B_MAX", "REVENGE_SYNONYMS",
    "NOT_ESTABLISHED_RE", "SUBJECT_WORDS", "SUBJECT_B_MAX", "MACHINERY_WORDS",
    "SEVENTEEN_WORDS", "BROOCH_WORDS", "GRAVE_WORDS", "VERDICT_WORDS",
    "B_YEAR_ARABIC_RE", "B_YEAR_HANZI_RE", "B_AGE_WORDS", "B_COGNITION_PHRASES",
    "B_INTERVENTION_PHRASES", "OATH_WORDS", "WHITE_CLOTH", "WHITE_CLOTH_MAX",
    "OATH_SENTENCE", "OATH_SENTENCE_MAX", "REFERENCE_RE", "REFERENCE_B_MAX",
    "ENABLED", "CHAPTER_CHECK_SUMMARY",
)

# ── 判据表（顺序＝规格编号 · kind 决定怎么量）────────────────────────────────
# kind: lit（字面 · cmp ==/<=）· re（正则）· each_le · quote · dialogue · sample
#       seq · import · human · family · range · floor
ITEMS = [
    # §一 A 组 · D 项（25 条）
    dict(id="A1", label="D1：「林默」全章 0 次", scope="ALL", kind="lit",
         tokens=ch10r.FORBIDDEN_NAMES, cmp="==", want=0, spec="§一 A1"),
    dict(id="A2", label="D2：「三十年前」全章 0 次", scope="ALL", kind="lit",
         tokens=(ch10r.SPAN_PHRASE,), cmp="==", want=0, spec="§一 A2"),
    dict(id="A3", label="D2：「三十」全章 0 次", scope="ALL", kind="lit",
         tokens=(ch10r.THIRTY_WORD,), cmp="==", want=0, spec="§一 A3"),
    dict(id="A4", label="D2：其它年数推算写法 0 次", scope="ALL", kind="lit",
         tokens=A4_SPANS, cmp="==", want=0, spec="§一 A4"),
    dict(id="A5", label="D2：B 线阿拉伯年份 0 个", scope="B", kind="re",
         rx=ch10r.B_YEAR_ARABIC_RE, cmp="==", want=0, spec="§一 A5"),
    dict(id="A6", label="D2：B 线汉字年份 0 个", scope="B", kind="re",
         rx=ch10r.B_YEAR_HANZI_RE, cmp="==", want=0, spec="§一 A6"),
    dict(id="A7", label="D2／D4：岁数变化 0 · 含数词的复数 0", scope="ALL", kind="human",
         warn_kind="人工 · 量词复数语义 · §四 ⑨", spec="§一 A7"),
    dict(id="A8", label="D7：「十七年」「十七」全章 0 次 · 切片标题亦不含", scope="ALL",
         kind="lit", tokens=ch10r.SEVENTEEN_WORDS, cmp="==", want=0, sample_heads=True,
         spec="§一 A8"),
    dict(id="A9", label="D7：胸针／蝉蜕全章 0 次", scope="ALL", kind="lit",
         tokens=ch10r.BROOCH_WORDS, cmp="==", want=0, spec="§一 A9"),
    dict(id="A10", label="D3：「复仇」A 线 ≤ 1 次", scope="A", kind="lit",
         tokens=(ch10r.REVENGE_WORD,), cmp="<=", want=ch10r.REVENGE_A_MAX, spec="§一 A10"),
    dict(id="A11", label="D3：「复仇」B 线 0 次", scope="B", kind="lit",
         tokens=(ch10r.REVENGE_WORD,), cmp="==", want=ch10r.REVENGE_B_MAX, spec="§一 A11"),
    dict(id="A12", label="D3：复仇同义扩展 0 次（报仇／偿命／讨回来）", scope="ALL", kind="lit",
         tokens=ch10r.REVENGE_SYNONYMS, cmp="==", want=0, spec="§一 A12"),
    dict(id="A13", label="D3：死因定性词 0 次（病故／意外／他杀／被害／凶手／谋杀）", scope="ALL",
         kind="lit", tokens=ch10r.ch9r.FORBIDDEN_VERDICTS, cmp="==", want=0, spec="§一 A13"),
    dict(id="A14", label="D3：具体病名 0 次（保守网 · 非完备）", scope="ALL",
         kind="lit", tokens=ch10r.ch9r.DISEASE_NAMES, cmp="==", want=0, spec="§一 A14"),
    dict(id="A15", label="D3：不点名任何人（搭配判：谁干的／是谁／谁杀…）", scope="ALL",
         kind="lit", tokens=A15_COLLOC, cmp="==", want=0,
         note="泛指的「谁」合法；对象轴（是否构成指认）走人工", spec="§一 A15"),
    dict(id="A16", label="D5：B 线「机械」≤1 ·「化学」≤1", scope="B", kind="each_le",
         tokens=ch10r.SUBJECT_WORDS, want=ch10r.SUBJECT_B_MAX, spec="§一 A16"),
    dict(id="A17", label="D5：B 线其余学科族 0 次（物理／数学／工程／电学／公式／图纸）", scope="B",
         kind="lit", tokens=A17_SUBJECTS, cmp="==", want=0, spec="§一 A17"),
    dict(id="A18", label="D6：机关／延时／定时／密室 0 次", scope="ALL", kind="lit",
         tokens=ch10r.MACHINERY_WORDS, cmp="==", want=0, spec="§一 A18"),
    dict(id="A19", label="D12：坟／墓／碑／殡仪／骨灰／火化／公墓／鲜花／忌日／祭拜 0 次",
         scope="ALL", kind="lit", tokens=ch10r.GRAVE_WORDS, cmp="==", want=0, spec="§一 A19"),
    dict(id="A20", label="D10：白布 0 次", scope="ALL", kind="lit",
         tokens=(ch10r.WHITE_CLOTH,), cmp="==", want=ch10r.WHITE_CLOTH_MAX, spec="§一 A20"),
    dict(id="A21", label="D10：誓言语汇 0 次（永远／永不／一辈子／到死）", scope="ALL",
         kind="lit", tokens=ch10r.OATH_WORDS, cmp="==", want=0, spec="§一 A21"),
    dict(id="A22", label="D11：B 线认知 0 次（主体限定：她＋认知动词）", scope="B", kind="lit",
         tokens=ch10r.B_COGNITION_PHRASES, cmp="==", want=0,
         note="机器只做主体轴；对象轴（是否指向人事）走人工（§八 ⑪）", spec="§一 A22"),
    dict(id="A23", label="D11：B 线干预 0 次（主体限定：她＋干预动作）", scope="B", kind="lit",
         tokens=ch10r.B_INTERVENTION_PHRASES, cmp="==", want=0,
         note="「袖子推到手肘」＝穿袖子，非干预；不裸锁「推」", spec="§一 A23"),
    dict(id="A24", label="D12：章末场序 A1 B1 A2 B2 A3 B3 · 末节 B3", scope="SAMPLE",
         kind="sample", spec="§一 A24"),
    dict(id="A25", label="§五：小节序号唯一且连续（无重号／跳号）", scope="ALL", kind="seq",
         spec="§一 A25"),

    # §二 B 组 · 4.1 二十六条
    dict(id="B1", label="4.1 ①：划掉（当场划／墨新）0 次", scope="ALL", kind="lit",
         tokens=B1_CROSSOUT, cmp="==", want=0, spec="§二 B1（词表待定 → 取划掉／划去／划了两道…）"),
    dict(id="B2", label="4.1 ②：「X，不成立」式否定结论 0 次", scope="ALL", kind="re",
         rx=ch10r.NOT_ESTABLISHED_RE, cmp="==", want=0, spec="§二 B2"),
    dict(id="B3", label="4.1 ③：折／对齐／压实／装袋／封口／碾压／压在卷宗上 0 次", scope="ALL",
         kind="re", rx=B3_CLAMP_RE, cmp="==", want=0,
         note="「压」「折」不裸锁（B2「长的压着短的」／A1「折过一道」合法）", spec="§二 B3"),
    dict(id="B4", label="4.1 ④：掏本子＋走路 0 次", scope="ALL", kind="lit",
         tokens=B4_NOTEBOOK, cmp="==", want=0, spec="§二 B4"),
    dict(id="B5", label="4.1 ⑤：签名句式 0 次（签名／盖章／编号）", scope="ALL", kind="lit",
         tokens=B5_SIGN, cmp="==", want=0, spec="§二 B5"),
    dict(id="B6", label="4.1 ⑥：三张纸并读 0 次（并排／对齐／叠齐／压镇纸）", scope="ALL",
         kind="lit", tokens=B6_THREE_PAPERS, cmp="==", want=0, spec="§二 B6"),
    dict(id="B7", label="4.1 ⑦：跨门槛 0 次（「门槛」二字不出现）", scope="ALL", kind="lit",
         tokens=B7_THRESHOLD, cmp="==", want=0, spec="§二 B7"),
    dict(id="B8", label="4.1 ⑧：坡脚停住＋「再往前就没有了」0 次", scope="ALL", kind="lit",
         tokens=B8_SLOPE, cmp="==", want=0, spec="§二 B8"),
    dict(id="B9", label="4.1 ⑨：鞋口那一线 0 次（鞋口／布丝／潮气）", scope="ALL", kind="lit",
         tokens=B9_SHOE, cmp="==", want=0, spec="§二 B9"),
    dict(id="B10", label="4.1 ⑩：白布的一角 0 次（同源 A20 · 同一断言）", scope="ALL", kind="lit",
         tokens=(ch10r.WHITE_CLOTH,), cmp="==", want=0, spec="§二 B10"),
    dict(id="B11", label="4.1 ⑪：誓言句「我会为你复仇」0 次", scope="ALL", kind="lit",
         tokens=(ch10r.OATH_SENTENCE,), cmp="==", want=0, spec="§二 B11"),
    dict(id="B12", label="4.1 ⑫：步态 0 次（脚跟没压实／左脚只落半只）", scope="ALL", kind="lit",
         tokens=B12_GAIT, cmp="==", want=0, spec="§二 B12"),
    dict(id="B13", label="4.1 ⑬：ch7 两处物母题 0 次（两瓶／半掌／门槛下一线亮）", scope="ALL",
         kind="lit", tokens=B13_CH7, cmp="==", want=0, spec="§二 B13"),
    dict(id="B14", label="4.1 ⑭：ch6–ch8 已用尽的身体形状 0 次", scope="ALL", kind="lit",
         tokens=B14_BODY, cmp="==", want=0, spec="§二 B14"),
    dict(id="B15", label="4.1 ⑮：合订本中缝读法 0 次（端起／侧就／按缝读／放平／歇眼）",
         scope="ALL", exempt=("A1",), kind="lit", tokens=B15_SPINE, cmp="==", want=0,
         exempt_reason="§四 4.1 ⑮ ch10 归属＝A1 进入方式", spec="§二 B15"),
    dict(id="B16", label="4.1 ⑯：「原住户」三个字＋一份清点 0 次", scope="ALL", exempt=("A1",),
         kind="lit", tokens=B16_RESIDENT, cmp="==", want=0,
         exempt_reason="§四 4.1 ⑯ ch10 归属＝A1 落点（匿名化＋清点）", spec="§二 B16"),
    dict(id="B17", label="4.1 ⑰：开场骨架 0 次（回指上一回／这一回／规矩句＋我知道）",
         scope="ALL", exempt=("A1",), kind="lit", tokens=B17_OPENING, cmp="==", want=0,
         exempt_reason="§四 4.1 ⑰ ch10 归属＝A1（封顶：第二次）", spec="§二 B17"),
    dict(id="B18", label="4.1 ⑱：末段感官残留族 0 次", scope="END", exempt=("A1",), kind="lit",
         tokens=B18_RESIDUE, cmp="==", want=0,
         exempt_reason="§四 4.1 ⑱ ch10 归属＝A1（残留族）", spec="§二 B18"),
    dict(id="B19", label="4.1 ⑲：「多一盏」＋「一小团黄」0 次", scope="ALL", exempt=("B1",),
         kind="lit", tokens=B19_LAMP, cmp="==", want=0,
         exempt_reason="§四 4.1 ⑲ ch10 归属＝B1 落点", spec="§二 B19"),
    dict(id="B20", label="4.1 ⑳：末段「一会儿也没有」0 次", scope="END", exempt=("A1",),
         kind="lit", tokens=B20_EXTINGUISH, cmp="==", want=0,
         exempt_reason="§四 4.1 ⑱ ch10 归属＝A1 末段（残留族）", spec="§二 B20"),
    dict(id="B21", label="4.1 ㉑：B1 全篇不出现「他」", scope="B1", kind="lit",
         tokens=("他",), cmp="==", want=0, spec="§二 B21"),
    dict(id="B22", label="4.1 ㉒：首句≠地点句（除 B1 外）", scope="ALL", exempt=("B1",),
         kind="human", warn_kind="人工 · 首句是否地点句 · §四 ⑦",
         exempt_reason="§四 4.1 ㉒ ch10 归属＝B1（首句＝地点句）", spec="§二 B22"),
    dict(id="B23", label="4.1 ㉓：族级封顶（只打印计数与位置 · 不下结论）", scope="ALL",
         kind="family", warn_kind="人工 · 族归属 · §四 ⑧", spec="§二 B23"),
    dict(id="B24", label="4.1 ㉔：半张纸的物理残缺 0 次（撕口／针眼／纤维）", scope="ALL",
         exempt=("A2",), kind="lit", tokens=B24_PAPER, cmp="==", want=0,
         exempt_reason="§四 4.1 ㉔ ch10 归属＝A2 纸形", spec="§二 B24"),
    dict(id="B25", label="4.1 ㉕：逐栏检索落空 0 次（经收／具领／收款人）", scope="ALL",
         exempt=("A2",), kind="lit", tokens=B25_COLUMNS, cmp="==", want=0,
         exempt_reason="§四 4.1 ㉕ ch10 归属＝A2 检索落空", spec="§二 B25"),
    dict(id="B26", label="4.1 ㉖：「推回桌心／推回桌子中间」0 次", scope="A3B3",
         exempt=("A1", "A2"), kind="lit", tokens=B26_PUSH, cmp="==", want=0,
         exempt_reason="§四 4.1 ㉖ A1／A2 已各用一次 · 判不红", spec="§二 B26"),

    # §三 C 组 · 体例与数量（C1／C2／C3 数值 TBD → ⚠️）
    dict(id="C1", label="§三：A 线引号台词总数（实测 30 · ch9 的 45 不可照抄）", scope="A", kind="quote", want=30,
         warn_kind="TBD · 数值待实测 · ch9 的 45 不得照抄", spec="§三 C1"),
    dict(id="C2", label="§三：B 线引号台词总数（实测 0）", scope="B", kind="quote", want=0,
         warn_kind="TBD · 数值待实测 · ch9 的 2 不得照抄", spec="§三 C2"),
    dict(id="C3", label="§三：B3 引号台词 0 次（落点＝一个声音 · 无对白）", scope="B3",
         kind="quote", want=0, warn_kind="TBD · 预判 0 · 待实测确认 · §三 C3", spec="§三 C3"),
    dict(id="C4", label="§三：对白行首「 0 次", scope="ALL", kind="dialogue", cmp="==", want=0,
         spec="§三 C4"),
    dict(id="C5", label="§三：ch10_rules 常量注册（G9-b／G13）", scope="IMPORT", kind="import",
         spec="§三 C5"),

    # §四 人工项（机器判不了 · 规格明令「不写进脚本的判定」→ 这里**只登记并显式打印
    #        「未机检」**，绝不当成通过；⑦⑧⑨ 已由 B22／B23／A7 承载，⑪ 是 A22／A23 的判准）
    dict(id="H1", label="§四 ① D4：B 线只写表面（看得见物与动作 · 看不见内容）", scope="MANUAL",
         kind="human", warn_kind="人工 · §四 ① D4", spec="§四 ①"),
    dict(id="H2", label="§四 ② D5：学科词只作「听来的词」（不解释原理／术语／装置名／配方）",
         scope="MANUAL", kind="human", warn_kind="人工 · §四 ② D5", spec="§四 ②"),
    dict(id="H3", label="§四 ③ D8：A 线三份纸面与三场功能（并读与否由「同时在桌」判断）",
         scope="MANUAL", kind="human", warn_kind="人工 · §四 ③ D8", spec="§四 ③"),
    dict(id="H4", label="§四 ④ D9：母亲零动作零出声 · 夏父不得出场", scope="MANUAL",
         kind="human", warn_kind="人工 · §四 ④ D9", spec="§四 ④"),
    dict(id="H5", label="§四 ⑤ D10：指代式提及 ≤1 次（不引原句）", scope="MANUAL",
         kind="human", warn_kind="人工 · §四 ⑤ D10", spec="§四 ⑤"),
    dict(id="H6", label="§四 ⑥ D15：A3 那一行（四选一句式 · 新纸不签不盖不编号 · 落点＝写完后的动作）",
         scope="MANUAL", kind="human", warn_kind="人工 · §四 ⑥ D15", spec="§四 ⑥"),
    dict(id="H7", label="§四 ⑩：阶段 3 整章通读项（箴言体密度／重复句／空间归属等）", scope="MANUAL",
         kind="human", warn_kind="人工 · §四 ⑩ 整章通读 · 第一处可压项", spec="§四 ⑩"),

    # 附 · 体量（任务书 requirement 7／规格 §六 ⑤ · 期望值在六场齐的合格稿上实测，不抄 ch9）
    dict(id="V1", label="体量：A1 正文汉字 1,367–1,600", scope="V", sid="A1",
         kind="range", lo=1367, hi=1600, spec="体量 V1"),
    dict(id="V2", label="体量：A2 正文汉字 1,367–1,600", scope="V", sid="A2",
         kind="range", lo=1367, hi=1600, spec="体量 V2"),
    dict(id="V3", label="体量：A3 正文汉字 1,367–1,600", scope="V", sid="A3",
         kind="range", lo=1367, hi=1600, spec="体量 V3"),
    dict(id="V4", label="体量：B1 正文汉字 1,434–1,600", scope="V", sid="B1",
         kind="range", lo=1434, hi=1600, spec="体量 V4"),
    dict(id="V5", label="体量：B2 正文汉字 1,434–1,600", scope="V", sid="B2",
         kind="range", lo=1434, hi=1600, spec="体量 V5"),
    dict(id="V6", label="体量：B3 正文汉字 1,434–1,600", scope="V", sid="B3",
         kind="range", lo=1434, hi=1600, spec="体量 V6"),
    dict(id="V7", label="体量：A 线合计 ≥ 4,100（实测 4,232）", scope="V", ids="A",
         kind="floor", lo=4100, spec="体量 V7"),
    dict(id="V8", label="体量：B 线合计 ≥ 4,300（实测 4,441）", scope="V", ids="B",
         kind="floor", lo=4300, spec="体量 V8"),
    dict(id="V9", label="体量：全章 ≥ 8,400（实测 8,673）", scope="V", ids="ALL",
         kind="floor", lo=8400, spec="体量 V9"),
]

SCOPE_TEXT = {"ALL": "ALL", "A": "A 线", "B": "B 线", "A3B3": "A3／B3", "B1": "B1",
              "END": "末段", "SAMPLE": "SAMPLE", "IMPORT": "import", "V": "单场／线",
              "MANUAL": "人工"}


# ── 切片（用 check.slice_bodies 的唯一定义 ＋ 逐段核对，防口径漂移）────────────
def parse_blocks(path):
    text = path.read_text(encoding="utf-8")
    picked = ck.slice_bodies(text)
    lines = text.split("\n")
    blocks, i = [], 0
    while i < len(lines):
        if not ck.SECTION.match(lines[i]):
            i += 1
            continue
        j, buf = i + 1, []
        while j < len(lines) and not (ck.END_MARK.match(lines[j]) or ck.SECTION.match(lines[j])):
            buf.append(lines[j])
            j += 1
        blocks.append({
            "title": lines[i][3:].strip(),
            "head": (i + 1, lines[i]),
            "lines": [(i + 2 + k, s) for k, s in enumerate(buf)],
            "raw": buf,
            "body": "\n".join([lines[i]] + buf),
        })
        i = j
    if len(blocks) != len(picked):
        raise SystemExit(f"[口径漂移] {path}: 正文段数与 check.slice_bodies() 不一致")
    for b, (title, body, body_no_head) in zip(blocks, picked):
        if b["title"] != title or b["body"] != body or "\n".join(b["raw"]) != body_no_head:
            raise SystemExit(f"[口径漂移] {path}: 正文段文本与 check.slice_bodies() 不一致")
    return blocks


def load(base):
    scenes, bad = {}, []
    for sid in SLICES:
        path = base / "manuscripts" / f"ch10-{sid}.md"
        if not path.exists():
            bad.append((sid, "缺文件"))
            continue
        blocks = parse_blocks(path)
        if not blocks:
            bad.append((sid, "零切片"))
            continue
        scenes[sid] = {"sid": sid, "path": path, "blocks": blocks, "title": blocks[0]["title"]}
    return scenes, bad


def body_lines(scene):
    out = []
    for b in scene["blocks"]:
        out.append(b["head"])
        out.extend(b["lines"])
    return out


def tail_lines(scene):
    """末段：最后一节的正文；无小节标题时取最后一段。"""
    b = scene["blocks"][-1]
    idx = [k for k, (_, s) in enumerate(b["lines"]) if _SECTION_NUM.match(s)]
    if idx:
        return b["lines"][idx[-1] + 1:]
    groups, cur = [], []
    for item in b["lines"]:
        if item[1].strip() == "":
            if cur:
                groups.append(cur)
                cur = []
        else:
            cur.append(item)
    if cur:
        groups.append(cur)
    return groups[-1] if groups else []


def in_scope(sid, scope):
    if scope in ("ALL", "END"):
        return True
    if scope == "A":
        return sid.startswith("A")
    if scope == "B":
        return sid.startswith("B")
    if scope == "A3B3":
        return sid in ("A3", "B3")
    return sid == scope


def scope_ids(item):
    if item["scope"] in ("SAMPLE", "IMPORT", "V", "MANUAL"):
        return []
    exempt = item.get("exempt", ())
    return [s for s in SCENE_ORDER if in_scope(s, item["scope"]) and s not in exempt]


def scope_text(item):
    text = SCOPE_TEXT.get(item["scope"], item["scope"])
    exempt = item.get("exempt", ())
    if exempt:
        text += "（除 %s 外）" % "／".join(exempt)
    return text


# ── 量法 ──────────────────────────────────────────────────────────────────
def lit_hits(scenes, ids, tokens, use_tail=False):
    hits = []
    for sid in ids:
        lines = tail_lines(scenes[sid]) if use_tail else body_lines(scenes[sid])
        for absno, line in lines:
            for tok in tokens:
                n = line.count(tok)
                if n:
                    hits.append((sid, absno, tok, line.strip()[:60], n))
    return hits


def re_hits(scenes, ids, rx, use_tail=False):
    hits = []
    for sid in ids:
        lines = tail_lines(scenes[sid]) if use_tail else body_lines(scenes[sid])
        for absno, line in lines:
            for m in rx.finditer(line):
                hits.append((sid, absno, m.group(0), line.strip()[:60], 1))
    return hits


def hanzi_count(scenes, ids):
    return sum(len(ck.HANZI.findall(b["body"])) for sid in ids for b in scenes[sid]["blocks"])


def quote_count(scenes, ids):
    total, detail = 0, []
    for sid in ids:
        for absno, line in body_lines(scenes[sid]):
            qs = QUOTE_RE.findall(line)
            total += len(qs)
            for q in qs:
                detail.append((sid, absno, q))
    return total, detail


def cn_to_int(s):
    if not s:
        return None
    if s == "十":
        return 10
    if s.startswith("十"):
        return 10 + CN_NUM.index(s[1]) + 1
    if "十" in s:
        head, tail = s.split("十", 1)
        return (CN_NUM.index(head) + 1) * 10 + (CN_NUM.index(tail) + 1 if tail else 0)
    return CN_NUM.index(s) + 1


def section_seq_problems(scenes):
    bad = []
    for sid in SCENE_ORDER:
        seq = []
        for absno, line in body_lines(scenes[sid]):
            m = _SECTION_NUM.match(line)
            if m:
                seq.append((m.group(1), absno))
        if not seq:
            continue
        nums = [cn_to_int(s) for s, _ in seq]
        want = list(range(1, len(nums) + 1))
        if nums == want:
            continue
        msgs, seen = [], {}
        for (s, ln), n in zip(seq, nums):
            seen.setdefault(n, []).append(ln)
        for n, lns in seen.items():
            if len(lns) > 1:
                msgs.append("「%s」重号（行 %s）" % (CN_NUM[n - 1], "／".join(map(str, lns))))
        missing = [CN_NUM[i - 1] for i in want if i not in nums]
        if missing:
            msgs.append("缺号：%s" % "／".join(missing))
        jumps = ["%s→%s" % (CN_NUM[nums[i] - 1], CN_NUM[nums[i + 1] - 1])
                 for i in range(len(nums) - 1) if nums[i + 1] != nums[i] + 1]
        if jumps:
            msgs.append("跳号：%s" % "／".join(jumps))
        bad.append("%s:%d %s" % (sid, seq[0][1], "；".join(msgs)))
    return bad


def sample_order_problems(sample_path):
    if not sample_path.exists():
        return ["合成稿不存在：%s" % sample_path.name], "缺"
    heads = re.findall(r"^##\s+([AB]\d)\s*·", sample_path.read_text(encoding="utf-8"), flags=re.M)
    want = ["A1", "B1", "A2", "B2", "A3", "B3"]
    bad = []
    if heads != want:
        bad.append("合成稿场序＝%s（期望 %s）" % (" ".join(heads), " ".join(want)))
    if heads and heads[-1] != "B3":
        bad.append("合成稿末节＝%s（期望 B3）" % heads[-1])
    return bad, " ".join(heads)


def import_check():
    missing = [n for n in REQUIRED_CONSTANTS if not hasattr(ch10r, n)]
    registered = ck.CHAPTER_RULES.get("ch10") is ch10r
    enabled = getattr(ch10r, "ENABLED", None) is True
    got = "常量 %d/%d · 注册=%s · ENABLED=%s" % (
        len(REQUIRED_CONSTANTS) - len(missing), len(REQUIRED_CONSTANTS),
        "ok" if registered else "bad", enabled)
    bad = []
    if missing:
        bad.append("缺常量：%s" % "／".join(missing))
    if not registered:
        bad.append("check.CHAPTER_RULES['ch10'] 未指向 ch10_rules")
    if not enabled:
        bad.append("ch10_rules.ENABLED 不是 True")
    return (not bad), got, bad


# ── 判定 ──────────────────────────────────────────────────────────────────
def evaluate_item(item, scenes, sample_path, disabled):
    rec = {"id": item["id"], "label": item["label"], "exempt": item.get("exempt", ()),
           "exempt_reason": item.get("exempt_reason", ""), "scope_text": scope_text(item),
           "state": "ok", "got": "", "want": "", "where": [], "info": "",
           "note": item.get("note", "")}
    if (not ENABLED) or item["id"] in disabled or not item.get("enabled", True):
        rec["state"] = "red"
        rec["got"] = "—"
        rec["want"] = "已启用"
        rec["where"] = ["ENABLED=False（该条未启用 → 未查 ≠ 通过 → 判红）"]
        return rec

    kind = item["kind"]
    ids = scope_ids(item)

    if kind == "human":
        rec["state"] = "warn"
        rec["warn_kind"] = item["warn_kind"]
        return rec

    if kind == "family":
        per = []
        for sid in SCENE_ORDER:
            hits = lit_hits(scenes, [sid], B23_FAMILY, use_tail=True)
            per.append((sid, sum(h[4] for h in hits), hits))
        rec["state"] = "warn"
        rec["warn_kind"] = item["warn_kind"]
        rec["info"] = "候选计数（末节 · 只报数不下结论）：" + "／".join(
            "%s=%d" % (sid, n) for sid, n, _ in per) + "；位置：" + (
            "／".join("%s L%d「%s」" % (h[0], h[1], h[2]) for _, _, hs in per for h in hs) or "无")
        return rec

    if kind == "quote":
        total, detail = quote_count(scenes, ids)
        rec["got"] = "%d 句" % total
        if item["want"] is None:
            rec["state"] = "warn"
            rec["warn_kind"] = item["warn_kind"]
            per = {}
            for sid, _, _ in detail:
                per[sid] = per.get(sid, 0) + 1
            rec["info"] = "实测：%s（%s）" % (
                rec["got"], "／".join("%s %d" % (s, per.get(s, 0)) for s in ids))
            return rec
        rec["want"] = str(item["want"])
        if total != item["want"]:
            rec["state"] = "red"
            rec["where"] = ["%s:%d「%s」" % d for d in detail[:8]]
        return rec

    if kind == "dialogue":
        hits = []
        for sid in ids:
            for absno, line in body_lines(scenes[sid]):
                if line.startswith("「"):
                    hits.append((sid, absno, "「", line.strip()[:60], 1))
        got = len(hits)
        rec["got"] = str(got)
        rec["want"] = str(item["want"])
        if got != item["want"]:
            rec["state"] = "red"
            rec["where"] = ["%s:%d 行首「 → %s" % (h[0], h[1], h[3]) for h in hits]
        return rec

    if kind == "sample":
        bad, got = sample_order_problems(sample_path)
        rec["got"] = got
        rec["want"] = "A1 B1 A2 B2 A3 B3"
        if bad:
            rec["state"] = "red"
            rec["where"] = bad
        return rec

    if kind == "seq":
        bad = section_seq_problems(scenes)
        rec["got"] = "%d 场异常" % len(bad)
        rec["want"] = "0 场异常"
        if bad:
            rec["state"] = "red"
            rec["where"] = bad
        return rec

    if kind == "import":
        ok, got, bad = import_check()
        rec["got"] = got
        rec["want"] = "常量齐 · 注册 ok · ENABLED=True"
        if not ok:
            rec["state"] = "red"
            rec["where"] = bad
        return rec

    if kind == "each_le":
        counts = [(tok, sum(h[4] for h in lit_hits(scenes, ids, (tok,)))) for tok in item["tokens"]]
        rec["got"] = "／".join("%s=%d" % (t, n) for t, n in counts)
        rec["want"] = "／".join("%s≤%d" % (t, item["want"]) for t in item["tokens"])
        over = [(t, n) for t, n in counts if n > item["want"]]
        if over:
            rec["state"] = "red"
            rec["where"] = ["%s ×%d > %d" % (t, n, item["want"]) for t, n in over]
        return rec

    if kind in ("lit", "re"):
        if kind == "lit":
            hits = lit_hits(scenes, ids, item["tokens"], use_tail=item["scope"] == "END")
        else:
            hits = re_hits(scenes, ids, item["rx"], use_tail=item["scope"] == "END")
        got = sum(h[4] for h in hits)
        rec["got"] = str(got)
        rec["want"] = ("≤ %d" % item["want"]) if item["cmp"] == "<=" else str(item["want"])
        ok = (got <= item["want"]) if item["cmp"] == "<=" else (got == item["want"])
        if item.get("sample_heads") and sample_path.exists():
            heads = [l for l in sample_path.read_text(encoding="utf-8").split("\n")
                     if re.match(r"^##\s+[AB]\d\s*·", l)]
            for line in heads:
                for tok in item["tokens"]:
                    if tok in line:
                        got += 1
                        hits.append(("sample", 0, tok, line.strip()[:60], 1))
                        rec["got"] = str(got)
                        if item["cmp"] == "==":
                            ok = ok and (got == item["want"])
        if not ok:
            rec["state"] = "red"
            rec["where"] = ["%s:%d [%s]「%s」×%d → %s" % (h[0], h[1], h[2], h[2], h[4], h[3])
                            for h in hits]
        return rec

    if kind == "range":
        n = hanzi_count(scenes, [item["sid"]])
        rec["got"] = "%d 字" % n
        rec["want"] = "%d–%d 字" % (item["lo"], item["hi"])
        if not (item["lo"] <= n <= item["hi"]):
            rec["state"] = "red"
            rec["where"] = ["%s 实测 %d 字，超出区间 %d–%d" % (item["sid"], n, item["lo"], item["hi"])]
        return rec

    if kind == "floor":
        if item["ids"] == "A":
            ids2 = [s for s in SCENE_ORDER if s.startswith("A")]
        elif item["ids"] == "B":
            ids2 = [s for s in SCENE_ORDER if s.startswith("B")]
        else:
            ids2 = list(SCENE_ORDER)
        n = hanzi_count(scenes, ids2)
        rec["got"] = "%d 字" % n
        rec["want"] = "≥ %d 字" % item["lo"]
        if n < item["lo"]:
            rec["state"] = "red"
            rec["where"] = ["实测 %d 字 < 地板 %d（缺 %d）" % (n, item["lo"], item["lo"] - n)]
        return rec

    raise SystemExit("未知判据 kind：%s" % kind)


def evaluate(scenes, sample_path, disabled=()):
    recs = _evaluate_inner(scenes, sample_path, disabled)
    rulings = load_rulings()
    for rec in recs:
        if rec["state"] == "warn" and rec["id"] in rulings:
            r = rulings[rec["id"]]
            rec["state"] = "ok"
            rec["got"] = "人工裁定"
            rec["want"] = r.get("verdict", "已裁")
            rec["info"] = "人工裁定理由：%s" % r.get("reason", "")
    return recs


def _evaluate_inner(scenes, sample_path, disabled=()):
    return [evaluate_item(item, scenes, sample_path, disabled) for item in ITEMS]


# ── 打印（§八 输出契约）──────────────────────────────────────────────────
def print_rec(rec):
    for sid in rec["exempt"]:
        print("⏭ %s %s · 豁免=%s · 理由=%s" % (rec["id"], rec["label"], sid, rec["exempt_reason"]))
    if rec["state"] == "ok":
        print("✅ %s %s · 实测=%s · 期望=%s · 作用域=%s"
              % (rec["id"], rec["label"], rec["got"], rec["want"], rec["scope_text"]))
    elif rec["state"] == "red":
        pos = "；".join(rec["where"][:2]) if rec["where"] else "—"
        print("❌ %s %s · 实测=%s · 期望=%s · %s"
              % (rec["id"], rec["label"], rec["got"], rec["want"], pos))
        for w in rec["where"][:8]:
            print("     · %s" % w)
    else:
        print("⚠️ %s %s · **未判定**（%s · 期望值待六场齐后实测）"
              % (rec["id"], rec["label"], rec["warn_kind"]))
    if rec.get("info"):
        print("     %s" % rec["info"])
    if rec.get("note") and rec["state"] == "ok":
        print("     （口径：%s）" % rec["note"])


def summarize(recs):
    ok = sum(1 for r in recs if r["state"] == "ok")
    red = sum(1 for r in recs if r["state"] == "red")
    warn = sum(1 for r in recs if r["state"] == "warn")
    return ok, red, warn


def main_judge(base):
    print("── ch10 正文段口径判据（§一 A1–A25 · §二 B1–B26 · §三 C1–C5 · §四 人工 H1–H7 · 附 体量 V1–V9）──")
    print("   口径锁：2026-12-08 · HEAD aaa9dfb · A 4,232／B 4,441／全章 8,673（check.py 读数 · 含标题行）")
    scenes, bad = load(base)
    if bad:
        print("❌ G0 正文段切片（六场齐 · 零切片判红）· 实测=%d 段 · 期望=6 段" % (len(SLICES) - len(bad)))
        for sid, why in bad:
            print("     · ch10-%s.md %s" % (sid, why))
        print("     → 零切片／缺切片 ≠ 通过（规格 §六 ② · §八 ③）")
        print("判定通过：0 条 ✅ ／ 1 条 ❌ ／ 0 条 ⚠️ 未判定")
        return 1

    sample = base / "manuscripts" / "ch10-sample.md"
    recs = evaluate(scenes, sample)
    for rec in recs:
        print_rec(rec)

    ok, red, warn = summarize(recs)
    spec_recs = [r for r in recs if not r["id"].startswith(("V", "H"))]
    h_recs = [r for r in recs if r["id"].startswith("H")]
    v_recs = [r for r in recs if r["id"].startswith("V")]
    s_ok, s_red, s_warn = summarize(spec_recs)
    h_ok, h_red, h_warn = summarize(h_recs)
    v_ok, v_red, v_warn = summarize(v_recs)
    print("─" * 66)
    print("§一–§三 %d 条：%d ✅ ／ %d ❌ ／ %d ⚠️ 未判定" % (len(spec_recs), s_ok, s_red, s_warn))
    print("§四 人工项 %d 条：%d ✅ ／ %d ❌ ／ %d ⚠️ 未判定（机器不判 · 只登记不当通过）"
          % (len(h_recs), h_ok, h_red, h_warn))
    print("     §四 ⑦⑧⑨ 已由 B22／B23／A7 承载 · ⑪ 是 A22／A23 的人工判准（均已在上表）")
    print("附 体量 V %d 条：%d ✅ ／ %d ❌ ／ %d ⚠️" % (len(v_recs), v_ok, v_red, v_warn))
    print("判定通过：%d 条 ✅ ／ %d 条 ❌ ／ %d 条 ⚠️ 未判定" % (ok, red, warn))
    if red:
        return 1
    if warn:
        return 3
    return 0


# ── --prove：三侧负向自测（端到端打真文件 · 只用退出码 0／1）─────────────────
# ① 非归属场注入 → 必须红（每条判据都能失败）
MUTATIONS = {
    "A1": ("A2", "start", "　林默站在门口。"),
    "A2": ("A1", "start", "　那封信是三十年前写的。"),
    "A3": ("A1", "start", "　三十。"),
    "A4": ("A1", "start", "　那是二十九年前的事。"),
    "A5": ("B1", "start", "　1997年，一月。"),
    "A6": ("B1", "start", "　那是一九九七年的事。"),
    "A8": ("A1", "start", "　十七年。"),
    "A9": ("A1", "start", "　桌上放着一枚胸针。"),
    "A10": ("A1", "start", "　复仇。复仇。"),
    "A11": ("B1", "start", "　他说过复仇。"),
    "A12": ("A1", "start", "　他要报仇。"),
    "A13": ("A1", "start", "　案由上写着病故。"),
    "A14": ("A1", "start", "　她得的是肺癌。"),
    "A15": ("B2", "start", "　是谁。"),
    "A16": ("B1", "start", "　机械。机械。"),
    "A17": ("B1", "start", "　图纸。"),
    "A18": ("A1", "start", "　像一个机关。"),
    "A19": ("A1", "start", "　坟。"),
    "A20": ("A1", "start", "　白布。"),
    "A21": ("A1", "start", "　永远。"),
    "A22": ("B2", "start", "　她以为。"),
    "A23": ("B2", "start", "　她伸手。"),
    "A24": ("sample", "replace", ("## B3 ·", "## B4 ·")),
    "A25": ("A1", "section", "## 一"),
    "B1": ("A1", "start", "　他把这一行划掉。"),
    "B2": ("A3", "start", "　这一条，不成立。"),
    "B3": ("A2", "start", "　他把这张压在卷宗上。"),
    "B4": ("A1", "start", "　他掏出本子。"),
    "B5": ("A1", "start", "　签名。"),
    "B6": ("A1", "start", "　两张并排。"),
    "B7": ("B1", "start", "　门槛。"),
    "B8": ("A1", "start", "　他在坡脚停住。"),
    "B9": ("B1", "start", "　鞋口那一线。"),
    "B10": ("A1", "start", "　白布的一角。"),
    "B11": ("B3", "start", "　我会为你复仇。"),
    "B12": ("A1", "start", "　脚跟没压实。"),
    "B13": ("A1", "start", "　两瓶并着。"),
    "B14": ("A1", "start", "　他停药了。"),
    "B15": ("A2", "start", "　他把册子端起来。"),
    "B16": ("A2", "start", "　原住户。"),
    "B17": ("A2", "start", "　这一回。"),
    "B18": ("A2", "end", "　过一会儿，也没有了。"),
    "B19": ("B2", "start", "　多了一盏。"),
    "B20": ("B3", "end", "　一会儿也没有。"),
    "B21": ("B1", "start", "　他坐着。"),
    "B24": ("A1", "start", "　撕口。"),
    "B25": ("A1", "start", "　看经收。"),
    "B26": ("A3", "start", "　推回桌心。"),
    "C4": ("A1", "start", "「他说。」"),
    "V1": ("A1", "fill", "文" * 1200),
    "V2": ("A2", "fill", "文" * 1200),
    "V3": ("A3", "fill", "文" * 1200),
    "V4": ("B1", "fill", "文" * 1200),
    "V5": ("B2", "fill", "文" * 1200),
    "V6": ("B3", "fill", "文" * 1200),
    "V7": ("A1", "truncate", None),
    "V8": ("B1", "truncate", None),
    "V9": ("A1", "truncate", None),
}

# ② 归属场注入 → 必须仍绿（证明豁免精确 · 不吞别场）
EXEMPT_INJECT = {
    "B15": ("A1", "start", "　他把册子端起来。"),
    "B16": ("A1", "start", "　原住户。"),
    "B17": ("A1", "start", "　这一回。"),
    "B18": ("A1", "end", "　过一会儿，也没有了。"),
    "B19": ("B1", "start", "　多了一盏。"),
    "B20": ("A1", "end", "　一会儿也没有。"),
    "B22": ("B1", "start", "　（地点句 · 人工项不机检）"),
    "B24": ("A2", "start", "　撕口。"),
    "B25": ("A2", "start", "　看经收。"),
    "B26": ("A1", "start", "　推回桌心。"),
}


def fresh_copy(tmp, src):
    d = tmp / "manuscripts"
    if d.exists():
        shutil.rmtree(d)
    shutil.copytree(src, d)
    return d


def inject(path, text, where):
    lines = path.read_text(encoding="utf-8").split("\n")
    si = next(k for k, s in enumerate(lines) if ck.SECTION.match(s))
    if where == "start":
        lines.insert(si + 1, text)
    elif where == "section":
        lines.insert(si + 1, text)
    else:  # end
        j = si + 1
        while j < len(lines) and not (ck.END_MARK.match(lines[j]) or ck.SECTION.match(lines[j])):
            j += 1
        k = j
        while k - 1 > si and lines[k - 1].strip() == "":
            k -= 1
        lines.insert(k, text)
    path.write_text("\n".join(lines), encoding="utf-8")


def truncate(path, sid):
    path.write_text("# 空\n\n## %s · 短\n\n短。\n" % sid, encoding="utf-8")


def apply_mutation(mdir, item_id, mut):
    sid, where, text = mut
    if sid == "sample":
        p = mdir / "ch10-sample.md"
        old, new = text
        p.write_text(p.read_text(encoding="utf-8").replace(old, new, 1), encoding="utf-8")
        return
    p = mdir / ("ch10-%s.md" % sid)
    if where == "fill":
        inject(p, text, "end")
    elif where == "truncate":
        truncate(p, sid)
    else:
        inject(p, text, where)


def run_script(root, extra=()):
    cmd = [sys.executable, str(SCRIPT), "--root", str(root), "--chapter", "ch10"] + list(extra)
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    return proc.returncode, proc.stdout + proc.stderr


def run_prove():
    src = REPO / "manuscripts"
    ok_all = True
    total = 0

    print("── ch10 正文段口径判据 · --prove 三侧负向自测（端到端打真文件 · 退出码 0／1）──")

    with tempfile.TemporaryDirectory() as td:
        td = pathlib.Path(td)

        # 0) 零切片 → 必须红
        mdir = fresh_copy(td, src)
        for sid in SLICES:
            (mdir / ("ch10-%s.md" % sid)).write_text("# 空\n", encoding="utf-8")
        rc, out = run_script(td)
        total += 1
        ok = (rc == 1 and "❌ G0 " in out)
        ok_all &= ok
        print("%s PROVE-0 零切片 → 判红 · rc=%d" % ("✅" if ok else "❌", rc))

        # ① 非归属场注入 → 该条必须红
        for item in ITEMS:
            iid = item["id"]
            if item["kind"] == "human" or iid not in MUTATIONS:
                continue
            mdir = fresh_copy(td, src)
            apply_mutation(mdir, iid, MUTATIONS[iid])
            rc, out = run_script(td)
            total += 1
            red = ("❌ %s " % iid) in out
            ok = (rc == 1 and red)
            ok_all &= ok
            sid = MUTATIONS[iid][0]
            print("%s PROVE-1 %s · 非归属场注入（%s）→ 判红 · rc=%d%s"
                  % ("✅" if ok else "❌", iid, sid, rc, "" if red else " · 该条未红"))

        # ② 归属场注入 → 该条必须仍绿（不判红）
        for iid, mut in EXEMPT_INJECT.items():
            mdir = fresh_copy(td, src)
            apply_mutation(mdir, iid, mut)
            rc, out = run_script(td)
            total += 1
            red = ("❌ %s " % iid) in out
            ok = (rc != 1) and (not red)
            ok_all &= ok
            print("%s PROVE-2 %s · 归属场注入（%s）→ 仍绿 · rc=%d"
                  % ("✅" if ok else "❌", iid, mut[0], rc))

        # ③ 任一条 ENABLED=False → 全组判红
        mdir = fresh_copy(td, src)
        for item in ITEMS:
            iid = item["id"]
            rc, out = run_script(td, extra=("--disable", iid))
            total += 1
            red = ("❌ %s " % iid) in out
            ok = (rc == 1 and red)
            ok_all &= ok
            print("%s PROVE-3 %s · ENABLED=False → 判红 · rc=%d"
                  % ("✅" if ok else "❌", iid, rc))

    print("─" * 66)
    print("%s 自测%s（%d 项）" % ("✅" if ok_all else "❌",
                                 "通过" if ok_all else "失败", total))
    return 0 if ok_all else 1


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="ch10 正文段口径判据（规格：tracks/ch10_body_checks.md）")
    parser.add_argument("--chapter", default="ch10", help="只判 ch10（非必填）")
    parser.add_argument("--prove", action="store_true", help="三侧负向自测（端到端打真文件）")
    parser.add_argument("--root", default=None, help="项目根（自测用；默认＝本文件所在仓库）")
    parser.add_argument("--disable", default="", help="用逗号列出的判据 id → 等价 ENABLED=False（自测用）")
    args = parser.parse_args(argv)

    if args.chapter != "ch10":
        print("[用法] 本脚本只判 ch10（收到 --chapter %s）；用法错误退出码 2" % args.chapter,
              file=sys.stderr)
        return 2                      # 用法错误＝2（区别于「待人工」的 3 · 见规格 §八 ③）
    base = pathlib.Path(args.root).resolve() if args.root else REPO

    if args.prove:
        return run_prove()

    disabled = tuple(x.strip() for x in args.disable.split(",") if x.strip())
    return main_judge(base) if not disabled else main_judge_disabled(base, disabled)


def main_judge_disabled(base, disabled):
    """带 --disable 的判定（自测侧 ③ 用；走同一套三态打印）。"""
    print("── ch10 正文段口径判据 · --disable %s ──" % "／".join(disabled))
    scenes, bad = load(base)
    if bad:
        print("❌ G0 正文段切片（六场齐 · 零切片判红）· 实测=%d 段 · 期望=6 段" % (len(SLICES) - len(bad)))
        print("判定通过：0 条 ✅ ／ 1 条 ❌ ／ 0 条 ⚠️ 未判定")
        return 1
    sample = base / "manuscripts" / "ch10-sample.md"
    recs = evaluate(scenes, sample, disabled=disabled)
    for rec in recs:
        if rec["id"] in disabled:
            print_rec(rec)
    ok, red, warn = summarize(recs)
    print("─" * 66)
    print("判定通过：%d 条 ✅ ／ %d 条 ❌ ／ %d 条 ⚠️ 未判定" % (ok, red, warn))
    return 1 if red else (3 if warn else 0)


if __name__ == "__main__":
    sys.exit(main())
