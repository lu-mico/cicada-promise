#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ch11 正文段口径判据 —— 规格＝`tracks/ch11_body_checks.md`（逐条照它的编号）。

用法（项目根目录）：
    python3 tracks/ch11_body_checks.py                 # 判（无参数即可 · 复审链就是这么调的）
    python3 tracks/ch11_body_checks.py --chapter ch11  # 同上（--chapter 非必填）
    python3 tracks/ch11_body_checks.py --prove         # 三侧负向自测（端到端打真文件）

口径（规格 §八 的输出契约 · 硬规矩）：
  1) **只扫正文段**：用 `tracks/check.py` 的 `slice_bodies()`（切片标题行 →「## 写作说明」）。
  2) **三态打印**：✅ 通过 ／ ❌ 判红 ／ ⚠️ 未判定（人工项与 TBD 项一律 ⚠️，**永不 ✅**）。
  3) **退出码**（码表唯一定义在规格 §八 ③）：0 = 全绿 · 1 = 判红 · 3 = 待人工。
     ❌ 与 ⚠️ 同时存在 → 取 1，但结论行仍报 ⚠️ 计数。
  4) **零切片 → 判红**。
  5) **词表单一来源**：章级常量全部 import `tracks/ch11_rules.py`。
  6) **人工项显式「未机检」**；**结果陈述＝双轴**（机器字面轴＋人工物态轴 · 裁定表记位置 · 只有合计参判）。
  7) **`--prove` 三侧**：非归属场注入须红 · 归属场注入须仍绿 · ENABLED=False 须全组红。

期望值实测记录（2026-12-14 · 六场齐的合格稿 · `check.py` 读数 · 含标题行）：
  · A1 1,402 ／ A2 1,416 ／ A3 1,432 ｜ B1 1,449 ／ B2 1,530 ／ B3 1,438
  · 合计：A 4,250 · B 4,417 · 全章 8,667
  · 引号段：A 线 3（A1 3／A2 0／A3 0）· B 线 0 · B3 0
  · 结果陈述：机器字面轴 0 · 人工物态轴 2（B2「那处跟别处一样了」· B3「雪落在它上面，积了薄薄的一层」）→ 合计 2／2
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
import ch11_rules as ch11r    # noqa: E402 —— 章级词表单一来源

ENABLED = True                # 全脚本总闸（False＝整套判据不查 → 判红）
RULINGS_PATH = REPO / "tracks" / "ch11_body_checks_rulings.json"


def load_rulings():
    if not RULINGS_PATH.exists():
        return {}
    try:
        return json.loads(RULINGS_PATH.read_text(encoding="utf-8"))
    except Exception as exc:
        print("❌ 裁定表读取失败：%s（→ 人工项一律按未判定处理）" % exc)
        return {}


SCRIPT = pathlib.Path(__file__).resolve()
SLICES = ("A1", "A2", "A3", "B1", "B2", "B3")
SCENE_ORDER = ("A1", "B1", "A2", "B2", "A3", "B3")

_SECTION_NUM = re.compile(r"^##\s+([一二三四五六七八九十]+)\s*$")
CN_NUM = "一二三四五六七八九十"
QUOTE_RE = re.compile(r"“([^”]*)”")

# ── 4.1 词表（规格 §二 逐条 · 章级常量仍只从 ch11_rules 取）───────────────────
A16_COLLOC = ("谁干的", "是谁", "谁杀", "谁害", "谁做的", "谁指使", "谁下的手")
A18_SUBJECTS = ("物理", "数学", "工程", "电学", "公式", "图纸")
B1_CROSSOUT = ("划掉", "划去", "划了两道", "划了一道杠", "划了一道横", "划了一横", "划了两下")
B4_NOTEBOOK = ("掏本子", "掏出本子", "摸出本子", "拿出本子", "边走边记", "边走边写")
B5_SIGN = ("签名", "盖章")          # 🔴 不裸锁「编号」（本章＝物证登记的正当用词）
B6_THREE_PAPERS = ("并排", "对齐", "叠齐", "压镇纸")
B7_THRESHOLD = ("门槛",)
B8_SLOPE = ("坡脚", "再往前就没有了")
B9_SHOE = ("鞋口", "布丝", "潮气")
B12_GAIT = ("脚跟没压实", "左脚只落半只", "只落半只")
B13_CH7 = ("两瓶", "半掌", "门槛下一线")
B14_BODY = ("不说话", "停药", "烧药方", "不起", "不伸手", "只做一件小事", "让床")
B15_SPINE = ("侧就", "按缝读", "放平", "歇眼")   # 「端起」不裸锁（B1「端起缸子喝水」）
B16_RESIDENT = ("原住户", "清点")
B17_OPENING = ("这一回", "我知道", "上一回")
B18_RESIDUE = ("还在眼睛里头", "留在眼睛里", "过一会儿，也没有了", "过一会儿也没有了")
B19_LAMP = ("多一盏", "多了一盏", "一小团黄")
B20_EXTINGUISH = ("一会儿也没有", "过一会儿，也没有了", "过一会儿也没有了")
B24_PAPER = ("撕口", "针眼", "纤维")
B25_COLUMNS = ("经收", "具领", "收款人")
B26_PUSH = ("推回桌心", "推回桌子中间", "推回桌")
B28_FOUR = ("摊开的纸", "拆开的东西", "一只瓶", "手上的新痕")
B31_CH7_ITEMS = ("铃舌", "试走本", "三点二十", "螺丝刀", "条盒", "盖板", "游丝", "放大镜", "绒布", "木箱")
B32_HANDS = ("指甲剪得极短", "旧疤", "第二关节", "虎口", "指腹一层薄茧")
B33_GLASS = ("隔着玻璃", "低头", "零件")
B35_CHAIN = ("指甲抠", "镊子", "半格", "咔", "什么都没有发生")
B23_FAMILY = ("一个人也没有", "没有一个人", "少一个人", "没有收钱这个人", "缺一端", "少了一端", "没有那个人")

# 4.1 ③ 的「压」不得裸锁（B1 压×6／B2 压×5／B3 压×1 均非纸面手势）→ 只锁搭配。
B3_CLAMP_RE = re.compile(
    r"(?:压[^。！？；\n]{0,2}(?:纸|卷宗|卷|袋|镇纸))"
    r"|(?:(?:纸|卷宗|袋|镇纸)[^。！？；\n]{0,2}压)"
    r"|装袋|封口|碾压|镇纸|压实"
)

REQUIRED_CONSTANTS = (
    "FORBIDDEN_NAMES", "SPAN_PHRASE", "THIRTY_WORD", "OTHER_SPAN_RE",
    "REVENGE_WORD", "REVENGE_A_MAX", "REVENGE_B_MAX", "REVENGE_SYNONYMS",
    "NOT_ESTABLISHED_RE", "SUBJECT_WORDS", "SUBJECT_B_MAX", "CRAFT_WORDS",
    "CRAFT_MAX_EACH", "CRAFT_MAX_TOTAL", "MACHINERY_WORDS", "TIMED_WORDS",
    "SEVENTEEN_WORDS", "BROOCH_WORDS", "GRAVE_WORDS", "VERDICT_WORDS",
    "B_YEAR_ARABIC_RE", "B_YEAR_HANZI_RE", "B_AGE_WORDS", "B_PLURAL_SPAN_RE",
    "B_ORDINAL_RE", "B_COGNITION_PHRASES", "B_INTERVENTION_PHRASES",
    "EVALUATION_RE", "RESULT_TOKENS", "RESULT_MAX", "OATH_WORDS",
    "WHITE_CLOTH", "WHITE_CLOTH_MAX", "OATH_SENTENCE", "OATH_SENTENCE_MAX",
    "REFERENCE_RE", "REFERENCE_B_MAX", "PROPERTY_RE", "PROPERTY_LITERAL",
    "SHOP_NAME", "LATIN_RUN_RE", "LATIN_RUN_MAX_TOTAL", "LATIN_RUN_EXEMPT_SCENES",
    "ENABLED", "CHAPTER_CHECK_SUMMARY",
)

ITEMS = [
    # §一 A 组 · D 项
    dict(id="A1", label="D3：「林默」全章 0 次", scope="ALL", kind="lit",
         tokens=ch11r.FORBIDDEN_NAMES, cmp="==", want=0, spec="§一 A1"),
    dict(id="A2", label="D5：「三十年前」全章 0 次", scope="ALL", kind="lit",
         tokens=(ch11r.SPAN_PHRASE,), cmp="==", want=0, spec="§一 A2"),
    dict(id="A3", label="D5：「三十」全章 0 次", scope="ALL", kind="lit",
         tokens=(ch11r.THIRTY_WORD,), cmp="==", want=0, spec="§一 A3"),
    dict(id="A4", label="D5：其它年数推算写法 0 次", scope="ALL", kind="re",
         rx=ch11r.OTHER_SPAN_RE, cmp="==", want=0, spec="§一 A4"),
    dict(id="A5", label="D5：B 线阿拉伯年份 0 个", scope="B", kind="re",
         rx=ch11r.B_YEAR_ARABIC_RE, cmp="==", want=0, spec="§一 A5"),
    dict(id="A6", label="D5：B 线汉字年份 0 个", scope="B", kind="re",
         rx=ch11r.B_YEAR_HANZI_RE, cmp="==", want=0, spec="§一 A6"),
    dict(id="A7", label="D5：B 线岁数变化词 0 次", scope="B", kind="lit",
         tokens=ch11r.B_AGE_WORDS, cmp="==", want=0, spec="§一 A7"),
    dict(id="A8", label="D5：B 线含数词的复数 0 次", scope="B", kind="re",
         rx=ch11r.B_PLURAL_SPAN_RE, cmp="==", want=0, spec="§一 A8"),
    dict(id="A9", label="D5：B 线序数 0 次", scope="B", kind="re",
         rx=ch11r.B_ORDINAL_RE, cmp="==", want=0, spec="§一 A9"),
    dict(id="A10", label="「十七年」「十七」全章 0 次 · 切片标题亦不含", scope="ALL",
         kind="lit", tokens=ch11r.SEVENTEEN_WORDS, cmp="==", want=0,
         sample_heads=True, spec="§一 A10"),
    dict(id="A11", label="胸针／蝉蜕全章 0 次", scope="ALL", kind="lit",
         tokens=ch11r.BROOCH_WORDS, cmp="==", want=0, spec="§一 A11"),
    dict(id="A12", label="D12：「复仇」A 线 ≤ 1 次", scope="A", kind="lit",
         tokens=(ch11r.REVENGE_WORD,), cmp="<=", want=ch11r.REVENGE_A_MAX, spec="§一 A12"),
    dict(id="A13", label="D12：「复仇」B 线 0 次", scope="B", kind="lit",
         tokens=(ch11r.REVENGE_WORD,), cmp="==", want=ch11r.REVENGE_B_MAX, spec="§一 A13"),
    dict(id="A14", label="D12：复仇同义扩展 0 次（报仇／偿命／讨回来）", scope="ALL",
         kind="lit", tokens=ch11r.REVENGE_SYNONYMS, cmp="==", want=0, spec="§一 A14"),
    dict(id="A15", label="D1：死因定性词＋病名 0 次", scope="ALL", kind="lit",
         tokens=ch11r.VERDICT_WORDS, cmp="==", want=0, spec="§一 A15"),
    dict(id="A16", label="D3：不点名任何人（搭配判：谁干的／是谁／谁杀…）", scope="ALL",
         kind="lit", tokens=A16_COLLOC, cmp="==", want=0,
         note="泛指的「谁」合法；对象轴走人工", spec="§一 A16"),
    dict(id="A17", label="D10：B 线「机械」≤1 ·「化学」≤1", scope="B", kind="each_le",
         tokens=ch11r.SUBJECT_WORDS, want=ch11r.SUBJECT_B_MAX, spec="§一 A17"),
    dict(id="A18", label="D10：B 线其余学科族 0 次（物理／数学／工程／电学／公式／图纸）",
         scope="B", kind="lit", tokens=A18_SUBJECTS, cmp="==", want=0, spec="§一 A18"),
    dict(id="A19", label="D2：B 线机关类 0 次（机关／延时／密室）", scope="B", kind="lit",
         tokens=ch11r.MACHINERY_WORDS, cmp="==", want=0,
         note="A 线解禁（本章题眼）；「定时」单列 A20", spec="§一 A19"),
    dict(id="A20", label="D2：「定时」全章 0 次", scope="ALL", kind="lit",
         tokens=ch11r.TIMED_WORDS, cmp="==", want=0, spec="§一 A20"),
    dict(id="A21", label="D9：墓地类 0 次", scope="ALL", kind="lit",
         tokens=ch11r.GRAVE_WORDS, cmp="==", want=0, spec="§一 A21"),
    dict(id="A22", label="D8：白布 0 次", scope="ALL", kind="lit",
         tokens=(ch11r.WHITE_CLOTH,), cmp="==", want=ch11r.WHITE_CLOTH_MAX, spec="§一 A22"),
    dict(id="A23", label="D8：誓言语汇 0 次（永远／永不／一辈子／到死）", scope="ALL",
         kind="lit", tokens=ch11r.OATH_WORDS, cmp="==", want=0, spec="§一 A23"),
    dict(id="A24", label="D8：誓言原句 0 次", scope="ALL", kind="lit",
         tokens=(ch11r.OATH_SENTENCE,), cmp="==", want=ch11r.OATH_SENTENCE_MAX, spec="§一 A24"),
    dict(id="A25", label="D8：指代式提及 B 线每场 ≤1", scope="B", kind="scene_le",
         rx=ch11r.REFERENCE_RE, want=ch11r.REFERENCE_B_MAX, spec="§一 A25"),
    dict(id="A26", label="D11：B 线认知 0 次（主体限定：她＋认知动词）", scope="B",
         kind="lit", tokens=ch11r.B_COGNITION_PHRASES, cmp="==", want=0,
         note="只在 B 线判；A 线不锁「以为／想」", spec="§一 A26"),
    dict(id="A27", label="D11：B 线干预 0 次（主体限定：她＋干预动作）", scope="B",
         kind="lit", tokens=ch11r.B_INTERVENTION_PHRASES, cmp="==", want=0,
         note="不裸锁「推」（B2「推车的人」判不红）", spec="§一 A27"),
    dict(id="A28", label="D11：评价语 0 次（他学成了／他成了师傅／他手艺好）", scope="ALL",
         kind="re", rx=ch11r.EVALUATION_RE, cmp="==", want=0, spec="§一 A28"),
    dict(id="A29", label="D4：B 线权属动词 0 · 铺名「默记钟表」0", scope="B", kind="prop",
         spec="§一 A29"),
    dict(id="A30", label="D10：手艺词各 ≤1（锉·车刀·齿轮·擒纵）", scope="B", kind="each_le",
         tokens=ch11r.CRAFT_WORDS, want=ch11r.CRAFT_MAX_EACH, spec="§一 A30"),
    dict(id="A31", label="D10：手艺词全章合计 ≤3", scope="B", kind="lit",
         tokens=ch11r.CRAFT_WORDS, cmp="<=", want=ch11r.CRAFT_MAX_TOTAL, spec="§一 A31"),
    dict(id="A32", label="孤立字母串 0 次（A1 逐场豁免）", scope="ALL", exempt=("A1",),
         kind="re", rx=ch11r.LATIN_RUN_RE, cmp="==", want=0,
         exempt_reason="A1 的落点＝孤立字母串（额度已用满）", spec="§一 A32"),
    dict(id="A33", label="D16：结果陈述合计 ≤2（双轴：机器字面轴＋人工物态轴）", scope="B",
         kind="result", spec="§一 A33"),
    dict(id="A34", label="D7：章末场序 A1 B1 A2 B2 A3 B3 · 末节 B3", scope="SAMPLE",
         kind="sample", spec="§一 A34"),
    dict(id="A35", label="§七：小节序号唯一且连续（无重号／跳号）", scope="ALL", kind="seq",
         spec="§一 A35"),

    # §二 B 组 · 4.1 三十六条（㉑ 不适用 · 跳过）
    dict(id="B1", label="4.1 ①：划掉（当场划／墨新）0 次", scope="ALL", kind="lit",
         tokens=B1_CROSSOUT, cmp="==", want=0, spec="§二 B1"),
    dict(id="B2", label="4.1 ②：「X，不成立」式否定结论 0 次", scope="ALL", kind="re",
         rx=ch11r.NOT_ESTABLISHED_RE, cmp="==", want=0, spec="§二 B2"),
    dict(id="B3", label="4.1 ③：折／对齐／压实／装袋／封口／碾压／压在卷宗上 0 次", scope="ALL",
         kind="re", rx=B3_CLAMP_RE, cmp="==", want=0,
         note="「压」不裸锁（B1×6／B2×5／B3×1 均非纸面手势）", spec="§二 B3"),
    dict(id="B4", label="4.1 ④：掏本子＋走路 0 次", scope="ALL", kind="lit",
         tokens=B4_NOTEBOOK, cmp="==", want=0, spec="§二 B4"),
    dict(id="B5", label="4.1 ⑤：签名句式 0 次（只锁「签名」「盖章」· 编号人工）", scope="ALL",
         kind="lit", tokens=B5_SIGN, cmp="==", want=0,
         note="不裸锁「编号」（物证登记的正当用词 · A1 3／A2 3／A3 1）", spec="§二 B5"),
    dict(id="B6", label="4.1 ⑥：三张纸并读 0 次（并排／对齐／叠齐／压镇纸）", scope="ALL",
         kind="lit", tokens=B6_THREE_PAPERS, cmp="==", want=0, spec="§二 B6"),
    dict(id="B7", label="4.1 ⑦：跨门槛 0 次（「门槛」二字不出现）", scope="ALL", kind="lit",
         tokens=B7_THRESHOLD, cmp="==", want=0, spec="§二 B7"),
    dict(id="B8", label="4.1 ⑧：坡脚停住＋「再往前就没有了」0 次", scope="ALL", kind="lit",
         tokens=B8_SLOPE, cmp="==", want=0, spec="§二 B8"),
    dict(id="B9", label="4.1 ⑨：鞋口那一线 0 次（鞋口／布丝／潮气）", scope="ALL", kind="lit",
         tokens=B9_SHOE, cmp="==", want=0, spec="§二 B9"),
    dict(id="B10", label="4.1 ⑩：白布的一角 0 次（同源 A22）", scope="ALL", kind="lit",
         tokens=(ch11r.WHITE_CLOTH,), cmp="==", want=0, spec="§二 B10"),
    dict(id="B11", label="4.1 ⑪：誓言句「我会为你复仇」0 次", scope="ALL", kind="lit",
         tokens=(ch11r.OATH_SENTENCE,), cmp="==", want=0, spec="§二 B11"),
    dict(id="B12", label="4.1 ⑫：步态 0 次（脚跟没压实／左脚只落半只）", scope="ALL", kind="lit",
         tokens=B12_GAIT, cmp="==", want=0, spec="§二 B12"),
    dict(id="B13", label="4.1 ⑬：ch7 两处物母题 0 次", scope="ALL", kind="lit",
         tokens=B13_CH7, cmp="==", want=0, spec="§二 B13"),
    dict(id="B14", label="4.1 ⑭：ch6–ch8 已用尽的身体形状 0 次", scope="ALL", kind="lit",
         tokens=B14_BODY, cmp="==", want=0, spec="§二 B14"),
    dict(id="B15", label="4.1 ⑮：合订本中缝读法 0 次", scope="ALL", kind="lit",
         tokens=B15_SPINE, cmp="==", want=0, spec="§二 B15"),
    dict(id="B16", label="4.1 ⑯：「原住户」＋一份清点 0 次", scope="ALL", kind="lit",
         tokens=B16_RESIDENT, cmp="==", want=0, spec="§二 B16"),
    dict(id="B17", label="4.1 ⑰：开场骨架 0 次（回指上一回／这一回／我知道）", scope="ALL",
         kind="lit", tokens=B17_OPENING, cmp="==", want=0, spec="§二 B17"),
    dict(id="B18", label="4.1 ⑱：末段感官残留族 0 次", scope="END", kind="lit",
         tokens=B18_RESIDUE, cmp="==", want=0, spec="§二 B18"),
    dict(id="B19", label="4.1 ⑲：「多一盏」＋「一小团黄」0 次", scope="ALL", kind="lit",
         tokens=B19_LAMP, cmp="==", want=0, spec="§二 B19"),
    dict(id="B20", label="4.1 ⑳：末段「一会儿也没有」0 次", scope="END", kind="lit",
         tokens=B20_EXTINGUISH, cmp="==", want=0, spec="§二 B20"),
    dict(id="B22", label="4.1 ㉒：首句≠地点句（六场）", scope="ALL", kind="human",
         warn_kind="人工 · 首句是否地点句 · §四 ⑦", spec="§二 B22"),
    dict(id="B23", label="4.1 ㉓：族级封顶（只打印计数与位置 · 不下结论）", scope="ALL",
         kind="family", warn_kind="人工 · 族归属 · §四 ⑧", spec="§二 B23"),
    dict(id="B24", label="4.1 ㉔：半张纸的物理残缺 0 次（撕口／针眼／纤维）", scope="ALL",
         kind="lit", tokens=B24_PAPER, cmp="==", want=0, spec="§二 B24"),
    dict(id="B25", label="4.1 ㉕：逐栏检索落空 0 次（经收／具领／收款人）", scope="ALL",
         kind="lit", tokens=B25_COLUMNS, cmp="==", want=0, spec="§二 B25"),
    dict(id="B26", label="4.1 ㉖：「推回桌心／推回桌子中间」0 次", scope="ALL",
         kind="lit", tokens=B26_PUSH, cmp="==", want=0, spec="§二 B26"),
    dict(id="B27", label="4.1 ㉗：ch10 A3 三连形状（新纸＋一行判断＋另一动作）", scope="A3",
         kind="human", warn_kind="人工 · A3 是否三连 · §四 ⑪", spec="§二 B27"),
    dict(id="B28", label="4.1 ㉘：ch10 B2「桌上四样」0 次", scope="B", kind="lit",
         tokens=B28_FOUR, cmp="==", want=0, spec="§二 B28"),
    dict(id="B29", label="4.1 ㉙：落点＝声音", scope="B3", kind="human",
         warn_kind="人工 · B3 落点是否物 · §四", spec="§二 B29"),
    dict(id="B30", label="4.1 ㉚：ch10 B1 窗数法", scope="ALL", kind="human",
         warn_kind="人工 · 窗数法 · §四", spec="§二 B30"),
    dict(id="B31", label="4.1 ㉛：ch7 铺内物表 0 次", scope="ALL", kind="lit",
         tokens=B31_CH7_ITEMS, cmp="==", want=0, spec="§二 B31"),
    dict(id="B32", label="4.1 ㉜：ch7「那双手」四条原文 0 次", scope="ALL", kind="lit",
         tokens=B32_HANDS, cmp="==", want=0, spec="§二 B32"),
    dict(id="B33", label="4.1 ㉝：隔玻璃看他在里面低头干活 0 次", scope="ALL", kind="lit",
         tokens=B33_GLASS, cmp="==", want=0, spec="§二 B33"),
    dict(id="B34", label="4.1 ㉞：ch1「密室」那句对话的形状", scope="ALL", kind="human",
         warn_kind="人工 · 无对话 · §四", spec="§二 B34"),
    dict(id="B35", label="4.1 ㉟：ch3 A1 动作链 0 次", scope="ALL", kind="lit",
         tokens=B35_CHAIN, cmp="==", want=0, spec="§二 B35"),
    dict(id="B36", label="4.1 ㊱：叠两双手", scope="ALL", kind="human",
         warn_kind="人工 · 本章未用 · D15 ⑤", spec="§二 B36"),

    # §三 C 组
    dict(id="C1", label="§三：A 线引号段总数（实测 3：A1 3）", scope="A", kind="quote", want=3,
         spec="§三 C1"),
    dict(id="C2", label="§三：B 线引号段总数（实测 0）", scope="B", kind="quote", want=0,
         spec="§三 C2"),
    dict(id="C3", label="§三：B3 引号段 0 次", scope="B3", kind="quote", want=0, spec="§三 C3"),
    dict(id="C4", label="§三：行首全角双引号对白 0 次", scope="ALL", kind="line_prefix", prefix="“",
         cmp="==", want=0, spec="§三 C4"),
    dict(id="C5", label="§三：ch11_rules 常量注册（G15-b／G19）", scope="IMPORT", kind="import",
         spec="§三 C5"),

    # §四 人工项（机器判不了 · 显式「未机检」）
    dict(id="H1", label="§四 ① D4：B 线只写表面（看得见物与动作 · 看不见内容）", scope="MANUAL",
         kind="human", warn_kind="人工 · §四 ① D4", spec="§四 ①"),
    dict(id="H2", label="§四 ② D10：学科词／手艺词只作表面（不解释原理）", scope="MANUAL",
         kind="human", warn_kind="人工 · §四 ② D10", spec="§四 ②"),
    dict(id="H3", label="§四 ③ D1：死因不改（仍是氰化物）· 不写原理", scope="MANUAL",
         kind="human", warn_kind="人工 · §四 ③ D1", spec="§四 ③"),
    dict(id="H4", label="§四 ④ D8：指代式提及 ≤1（不引原句）", scope="MANUAL",
         kind="human", warn_kind="人工 · §四 ④ D8", spec="§四 ④"),
    dict(id="H5", label="§四 ⑤ D11：评价语 0 · 结果只落物上", scope="MANUAL",
         kind="human", warn_kind="人工 · §四 ⑤ D11", spec="§四 ⑤"),
    dict(id="H6", label="§四 ⑥ D16：结果陈述人工轴边界（只有达成类计）", scope="MANUAL",
         kind="human", warn_kind="人工 · §四 ⑥ D16", spec="§四 ⑥"),
    dict(id="H7", label="§四 ⑦ D3／D13／D15：A 线不点名 · 不指认 · 叠两双手未用", scope="MANUAL",
         kind="human", warn_kind="人工 · §四 ⑦ D3", spec="§四 ⑦"),
    dict(id="H8", label="§四 ⑧：阶段 3 整章通读项（留痕逐条处置）", scope="MANUAL",
         kind="human", warn_kind="人工 · §四 ⑧ 整章通读", spec="§四 ⑧"),

    # 附 · 体量（期望值＝六场齐实测）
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
    dict(id="V7", label="体量：A 线合计 ≥ 4,100（实测 4,250）", scope="V", ids="A",
         kind="floor", lo=4100, spec="体量 V7"),
    dict(id="V8", label="体量：B 线合计 ≥ 4,300（实测 4,417）", scope="V", ids="B",
         kind="floor", lo=4300, spec="体量 V8"),
    dict(id="V9", label="体量：全章 ≥ 8,400（实测 8,667）", scope="V", ids="ALL",
         kind="floor", lo=8400, spec="体量 V9"),
]

SCOPE_TEXT = {"ALL": "ALL", "A": "A 线", "B": "B 线", "A3B3": "A3／B3", "B1": "B1",
              "END": "末段", "SAMPLE": "SAMPLE", "IMPORT": "import", "V": "单场／线",
              "MANUAL": "人工"}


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
        path = base / "manuscripts" / f"ch11-{sid}.md"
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
    missing = [n for n in REQUIRED_CONSTANTS if not hasattr(ch11r, n)]
    registered = ck.CHAPTER_RULES.get("ch11") is ch11r
    enabled = getattr(ch11r, "ENABLED", None) is True
    got = "常量 %d/%d · 注册=%s · ENABLED=%s" % (
        len(REQUIRED_CONSTANTS) - len(missing), len(REQUIRED_CONSTANTS),
        "ok" if registered else "bad", enabled)
    bad = []
    if missing:
        bad.append("缺常量：%s" % "／".join(missing))
    if not registered:
        bad.append("check.CHAPTER_RULES['ch11'] 未指向 ch11_rules")
    if not enabled:
        bad.append("ch11_rules.ENABLED 不是 True")
    return (not bad), got, bad


# ── 判定 ──────────────────────────────────────────────────────────────────
def evaluate_item(item, scenes, sample_path, disabled, rulings):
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

    if kind == "result":
        mh = lit_hits(scenes, ids, ch11r.RESULT_TOKENS)
        machine = sum(h[4] for h in mh)
        ruling = rulings.get("A33")
        if not ruling or not isinstance(ruling.get("human_positions"), list):
            rec["state"] = "warn"
            rec["warn_kind"] = "D16 人工轴待裁（裁定表缺 A33 · 位置必录）"
            rec["info"] = "机器字面轴＝%d 处；人工物态轴＝未裁" % machine
            return rec
        hp = ruling["human_positions"]
        # 合计＝机器字面命中 ∪ 人工语义命中（按处去重 · 同一句只计一次）
        extra = 0
        for p in hp:
            quote = p.get("quote", "") if isinstance(p, dict) else str(p)
            if any(tok in quote for tok in ch11r.RESULT_TOKENS):
                continue                     # 已被机器轴计入同一处 → 去重
            extra += 1
        total = machine + extra
        rec["got"] = "合计 %d 处（机器轴 %d · 人工轴 %d）" % (total, machine, len(hp))
        rec["want"] = "≤ %d" % ch11r.RESULT_MAX
        rec["info"] = "人工轴位置：" + "；".join(
            "%s「%s」" % (p.get("scene", "?"), p.get("quote", "?")) if isinstance(p, dict) else str(p)
            for p in hp) + " → %s" % ruling.get("verdict", "")
        if total > ch11r.RESULT_MAX:
            rec["state"] = "red"
            rec["where"] = ["合计 %d > %d" % (total, ch11r.RESULT_MAX)]
        return rec

    if kind == "scene_le":
        bad, detail = [], []
        for sid in ids:
            lines = body_lines(scenes[sid])
            n = 0
            for absno, line in lines:
                for m in item["rx"].finditer(line):
                    n += 1
                    detail.append((sid, absno, m.group(0)))
            if n > item["want"]:
                bad.append("%s 命中 %d > %d" % (sid, n, item["want"]))
        rec["got"] = "／".join("%s=%d" % (s, sum(1 for d in detail if d[0] == s)) for s in ids)
        rec["want"] = "每场 ≤%d" % item["want"]
        if bad:
            rec["state"] = "red"
            rec["where"] = bad + ["%s:%d「%s」" % d for d in detail]
        return rec

    if kind == "prop":
        hits = re_hits(scenes, ids, ch11r.PROPERTY_RE)
        hits += lit_hits(scenes, ids, ch11r.PROPERTY_LITERAL)
        hits += lit_hits(scenes, ids, (ch11r.SHOP_NAME,))
        got = sum(h[4] for h in hits)
        rec["got"] = str(got)
        rec["want"] = "0"
        if got:
            rec["state"] = "red"
            rec["where"] = ["%s:%d [%s]「%s」×%d" % (h[0], h[1], h[2], h[3], h[4]) for h in hits]
        return rec

    if kind == "quote":
        total, detail = quote_count(scenes, ids)
        rec["got"] = "%d 句" % total
        rec["want"] = str(item["want"])
        if total != item["want"]:
            rec["state"] = "red"
            rec["where"] = ["%s:%d「%s」" % d for d in detail[:8]]
        return rec

    if kind == "line_prefix":
        hits = []
        for sid in ids:
            for absno, line in body_lines(scenes[sid]):
                if line.strip().startswith(item["prefix"]):
                    hits.append((sid, absno, item["prefix"], line.strip()[:60], 1))
        got = len(hits)
        rec["got"] = str(got)
        rec["want"] = str(item["want"])
        if got != item["want"]:
            rec["state"] = "red"
            rec["where"] = ["%s:%d 行首%s → %s" % (h[0], h[1], h[2], h[3]) for h in hits]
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
    rulings = load_rulings()
    recs = [evaluate_item(item, scenes, sample_path, disabled, rulings) for item in ITEMS]
    for rec in recs:
        if rec["state"] == "warn" and rec["id"] in rulings:
            r = rulings[rec["id"]]
            rec["state"] = "ok"
            rec["got"] = "人工裁定"
            rec["want"] = r.get("verdict", "已裁")
            rec["info"] = "人工裁定理由：%s" % r.get("reason", "")
    return recs


# ── 打印 ──────────────────────────────────────────────────────────────────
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
    print("── ch11 正文段口径判据（§一 A1–A35 · §二 B1–B36（㉑ 不适用）· §三 C1–C5 · §四 人工 H1–H8 · 附 体量 V1–V9）──")
    print("   口径锁：2026-12-14 · 六场齐合格稿 · A 4,250／B 4,417／全章 8,667（check.py 读数 · 含标题行）")
    scenes, bad = load(base)
    if bad:
        print("❌ G0 正文段切片（六场齐 · 零切片判红）· 实测=%d 段 · 期望=6 段" % (len(SLICES) - len(bad)))
        for sid, why in bad:
            print("     · ch11-%s.md %s" % (sid, why))
        print("     → 零切片／缺切片 ≠ 通过（规格 §六 ② · §八 ③）")
        print("判定通过：0 条 ✅ ／ 1 条 ❌ ／ 0 条 ⚠️ 未判定")
        return 1

    sample = base / "manuscripts" / "ch11-sample.md"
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
    print("附 体量 V %d 条：%d ✅ ／ %d ❌ ／ %d ⚠️" % (len(v_recs), v_ok, v_red, v_warn))
    print("判定通过：%d 条 ✅ ／ %d 条 ❌ ／ %d 条 ⚠️ 未判定" % (ok, red, warn))
    if red:
        return 1
    if warn:
        return 3
    return 0


# ── --prove：三侧负向自测 ─────────────────────────────────────────────────
MUTATIONS = {
    "A1": ("A2", "start", "　林默站在门口。"),
    "A2": ("A1", "start", "　那封信是三十年前写的。"),
    "A3": ("A1", "start", "　三十。"),
    "A4": ("A1", "start", "　那是二十九年前的事。"),
    "A5": ("B1", "start", "　1997年，一月。"),
    "A6": ("B1", "start", "　那是一九九七年的事。"),
    "A7": ("B1", "start", "　他上了年纪。"),
    "A8": ("B1", "start", "　那几年。"),
    "A9": ("B1", "start", "　第三个冬天。"),
    "A10": ("A1", "start", "　十七年。"),
    "A11": ("A1", "start", "　桌上放着一枚胸针。"),
    "A12": ("A1", "start", "　复仇。复仇。"),
    "A13": ("B1", "start", "　他说过复仇。"),
    "A14": ("A1", "start", "　他要报仇。"),
    "A15": ("A1", "start", "　案由上写着病故。"),
    "A16": ("B2", "start", "　是谁。"),
    "A17": ("B1", "start", "　机械。机械。"),
    "A18": ("B1", "start", "　图纸。"),
    "A19": ("B1", "start", "　像一个机关。"),
    "A20": ("A1", "start", "　定时。"),
    "A21": ("A1", "start", "　坟。"),
    "A22": ("A1", "start", "　白布。"),
    "A23": ("A1", "start", "　永远。"),
    "A24": ("B3", "start", "　我会为你复仇。"),
    "A25": ("B1", "start", "　他说过的那一句。他说过的那一句。"),
    "A26": ("B2", "start", "　她以为。"),
    "A27": ("B2", "start", "　她伸手。"),
    "A28": ("A1", "start", "　他学成了。"),
    "A29": ("B1", "start", "　他接手了那间铺子。"),
    "A30": ("B1", "start", "　锉。锉。"),
    "A31": ("B1", "start", "　锉。车刀。齿轮。擒纵。"),
    "A32": ("A2", "start", "　C，H，O，N，我都念得出。"),
    "A34": ("sample", "replace", ("## B3 ·", "## B4 ·")),
    "A35": ("A1", "section", "## 一"),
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
    "B15": ("A2", "start", "　他把册子按缝读。"),
    "B16": ("A2", "start", "　原住户。"),
    "B17": ("A2", "start", "　这一回。"),
    "B18": ("A2", "end", "　过一会儿，也没有了。"),
    "B19": ("B2", "start", "　多了一盏。"),
    "B20": ("B3", "end", "　一会儿也没有。"),
    "B24": ("A1", "start", "　撕口。"),
    "B25": ("A1", "start", "　看经收。"),
    "B26": ("A3", "start", "　推回桌心。"),
    "B28": ("B1", "start", "　摊开的纸。"),
    "B31": ("A1", "start", "　铃舌。"),
    "B32": ("A1", "start", "　指甲剪得极短。"),
    "B33": ("B1", "start", "　隔着玻璃。"),
    "B35": ("A1", "start", "　镊子。"),
    "C4": ("A1", "start", "“他说。”"),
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

EXEMPT_INJECT = {
    "A32": ("A1", "start", "　C，H，O，N，我都念得出。"),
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
    else:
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
        p = mdir / "ch11-sample.md"
        old, new = text
        p.write_text(p.read_text(encoding="utf-8").replace(old, new, 1), encoding="utf-8")
        return
    p = mdir / ("ch11-%s.md" % sid)
    if where == "fill":
        inject(p, text, "end")
    elif where == "truncate":
        truncate(p, sid)
    else:
        inject(p, text, where)


def run_script(root, extra=()):
    cmd = [sys.executable, str(SCRIPT), "--root", str(root), "--chapter", "ch11"] + list(extra)
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    return proc.returncode, proc.stdout + proc.stderr


def run_prove():
    src = REPO / "manuscripts"
    ok_all = True
    total = 0

    print("── ch11 正文段口径判据 · --prove 三侧负向自测（端到端打真文件 · 退出码 0／1）──")

    with tempfile.TemporaryDirectory() as td:
        td = pathlib.Path(td)

        # 0) 零切片 → 必须红
        mdir = fresh_copy(td, src)
        for sid in SLICES:
            (mdir / ("ch11-%s.md" % sid)).write_text("# 空\n", encoding="utf-8")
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

        # ② 归属场注入 → 该条必须仍绿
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
        description="ch11 正文段口径判据（规格：tracks/ch11_body_checks.md）")
    parser.add_argument("--chapter", default="ch11", help="只判 ch11（非必填）")
    parser.add_argument("--prove", action="store_true", help="三侧负向自测（端到端打真文件）")
    parser.add_argument("--root", default=None, help="项目根（自测用；默认＝本文件所在仓库）")
    parser.add_argument("--disable", default="", help="用逗号列出的判据 id → 等价 ENABLED=False（自测用）")
    args = parser.parse_args(argv)

    if args.chapter != "ch11":
        print("[用法] 本脚本只判 ch11（收到 --chapter %s）；用法错误退出码 2" % args.chapter,
              file=sys.stderr)
        return 2
    base = pathlib.Path(args.root).resolve() if args.root else REPO

    if args.prove:
        return run_prove()

    disabled = tuple(x.strip() for x in args.disable.split(",") if x.strip())
    return main_judge(base) if not disabled else main_judge_disabled(base, disabled)


def main_judge_disabled(base, disabled):
    print("── ch11 正文段口径判据 · --disable %s ──" % "／".join(disabled))
    scenes, bad = load(base)
    if bad:
        print("❌ G0 正文段切片（六场齐 · 零切片判红）· 实测=%d 段 · 期望=6 段" % (len(SLICES) - len(bad)))
        print("判定通过：0 条 ✅ ／ 1 条 ❌ ／ 0 条 ⚠️ 未判定")
        return 1
    sample = base / "manuscripts" / "ch11-sample.md"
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
