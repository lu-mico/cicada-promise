#!/usr/bin/env python3
"""门禁自测（2026-11-12 补洞后）——**每条判据都必须先证明它「能失败」**。

**两份纪律（Mico 2026-11-12 09:44 / 10:47 / 14:39 钉）**：
1. **判据要先用「最容易被漏掉的写法」去攻击**：正常写法通过了不算修好。
   R44 主题句检查写的是字面串 `"时间是一种很危险的东西" in body`，而 ch1 原句被对话打断
   （`"时间，"他说，"是一种很危险的东西。"`）→ 该串在任何正文里都不存在
   → 「ch3–ch7 禁第三句」**自 ch1 起从未生效**。
2. **每条测试都要先证明它「能失败」**：一个永远不会失败的校验等于没有校验。
   本文件提供 `--prove`：把判据**换成旧版坏的**，整套用例必须变红——
   变不红就说明这些用例是摆设（而不是「通过了」）。

同族第二颗雷（R45）：粗判据两头出错——「三十多岁」这种年龄被当成三十年破线（误伤 ch1 已认可的
原句），而「二十九年」「多少年」这种真跨度**根本没查**（漏网）。
同族第三颗雷（R46）：窗口太窄（`.{0,8}`）＋主语锚定单一（只有「时间」）→ 长节拍中断与换主语写法
从两个门禁的缝里滑过去。

用法：
    python3 tracks/gate_selftest.py           # 跑全套用例（须全过，退出码 0）
    python3 tracks/gate_selftest.py --prove   # 证明「用例能失败」：换旧判据，整套必须变红
退出码：0 = 通过；1 = 有用例失败（或 --prove 未变红）。
"""

import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import theme_rules as tr  # noqa: E402
import span_rules as sr  # noqa: E402
import bline_rules as br  # noqa: E402
import line_rules as lr  # noqa: E402
import ch8_rules as ch8r  # noqa: E402  —— ch8 章级红线（2026-11-24 立轨）
import ch9_rules as ch9r  # noqa: E402  —— ch9 章级红线（2026-11-29 立轨）
import ch10_rules as ch10r  # noqa: E402  —— ch10 章级红线（2026-12-05 立轨）
import ch11_rules as ch11r  # noqa: E402  —— ch11 章级红线（2026-12-09 立轨）

# ── 主题句用例（negative case：喂必然违规的句子，断言「必须命中」）───────────
# 前 6 条＝已交付写法回归；后 12 条＝**攻击用**（最容易漏的写法）。
THEME_CASES = [
    ("ch1 原句（对话打断）", '　"时间，"他说，"是一种很危险的东西。"', True, 1),
    ("连续写法", '　他说时间是一种很危险的东西。', True, 3),
    ("ch2 降级句", '　时间不是被记住的, 是被用掉的。', True, 3),
    ("引号内同句（ch2 式）", '　"——\'时间是一种很危险的东西\'。"', True, 2),
    ("干净句（不得误报）", '　她把纸边对齐，抹了两遍，扣好搭扣。', False, 3),
    # ── R46 漏网点 A：对话插入长一点就全漏（带情绪节拍的中断）──
    ("漏网点 A（长节拍中断）", '　"时间，"他停了一下，把书合上，"是一种很危险的东西。"', True, 3),
    # ── R46 漏网点 B：换主语（字面式原本锚死在「时间」）──
    ("漏网点 B（换主语·记忆）", '　"记忆，"他说，"是一种很危险的东西。"', True, 3),
    ("漏网点 B（换主语·遗忘）", '　"遗忘，"他说，"是一种很危险的东西。"', True, 3),
    ("漏网点 B（换主语·孤独）", '　"孤独，"他说，"是一种很危险的东西。"', True, 3),
    ("漏网点 B（换主语·命运）", '　"命运，"他说，"是一种很危险的东西。"', True, 3),
    ("少一个「很」", '　他说时间是一种危险的东西。', True, 3),
    ("极长中断（三十字）", '　"时间，"他把窗推开又关上，屋里只剩钟走的声音，"是一种很危险的东西。"', True, 3),
    # ── 换词复活旧句（Mico 10:47 钉）：ch2 被删那句「时间不是被记住的，是被用掉的」，
    #    改成「是拿来用的」＝原句复活，只换三个字 → 必须 ERROR 层命中。──
    ("换词复活·拿来用", '　时间是拿来用的。', True, 3),
    ("换词复活·拿来用（对话打断）", '　"时间，"他说，"是拿来用的。"', True, 3),
    ("换词复活·被用掉", '　时间被用掉了。', True, 3),
    ("换词复活·原句（ch2 被删那一句）", '　时间不是被记住的，是被用掉的。', True, 3),
]

# ── 结构候选用例（评审兜底层）──────────────────────────────────────────────
STRUCT_CASES = [
    ("结构候选（抽象名词作主语）", '　他说，记忆是一种债。'),
    ("结构候选（长节拍中断）", '　"时间，"他停了一下，把书合上，"是一种很危险的东西。"'),
    ("结构候选（换主语）", '　"记忆，"他说，"是一种很危险的东西。"'),
    ("结构候选（时间+是，非危险尾串）", '　时间是拿来用的。'),
]

# ── 年数跨度用例（rule 4）──────────────────────────────────────────────────
SPAN_CASES = [
    ("三十年（跨度）", '　三十年过去了。', True),
    ("三十年前（跨度）", '　这封信是三十年前写的。', True),
    ("三十多年（跨度）", '　他记着三十多年前的事。', True),
    ("三十七年前（跨度）", '　三十七年前那场案子。', True),
    ("二十九年（跨度）", '　差着二十九年。', True),
    ("多少年（跨度）", '　他不肯说多少年了。', True),
    ("三十来年（跨度）", '　三十来年前他还是个学徒。', True),
    ("快三十年（跨度）", '　快三十年没人提起过。', True),
    ("三十年光景（跨度）", '　那是三十年前光景。', True),
    ("三十多岁（年龄，应放行）", '　镜子里映出一个三十多岁的男人。', False),
    ("三十岁（年龄，应放行）", '　她那年三十岁。', False),
    ("三十来岁（年龄，应放行）", '　一个三十来岁的人。', False),
    ("三十出头（年龄，应放行）", '　三十出头的年纪。', False),
    ("三十七分（时刻，应放行）", '　钟面停在三十七分。', False),
    ("他今年三十岁了（年龄，应放行）", '　他今年三十岁了。', False),
    ("干净句（不得误报）", '　她把纸边对齐，抹了两遍。', False),
]


# ── ch8 章级用例（2026-11-24 立轨）────────────────────────────────────────
# 结构：(名称, 正文, 是否 B 线, 章号, 是否应当报错)
# 「三十年前」的放行由两处判据合起来做：span_rules 的章级白名单（放行一次）
# ＋ ch8_rules 的计数（只允许 1 次／B 线 0 次）→ 这里按「有没有报错」断言。
CH8_CASES = [
    ("ch8·A线·「三十年前」一次·放行", '　那封信是三十年前写的。', False, 8, False),
    ("ch8·A线·「三十年前的」一次·放行", '　那是三十年前的案子。', False, 8, False),
    ("ch8·A线·「三十年前的」两次·拦", '　那是三十年前的案子。也是三十年前的。', False, 8, True),
    ("ch8·B线·「三十年前」·拦", '　她记得三十年前的事。', True, 8, True),
    ("ch7·A线·「三十年前」·拦（放行只在 ch8／ch9）", '　那封信是三十年前写的。', False, 7, True),
    ("ch8·A线·林默·拦（D1）", '　林默站在门口。', False, 8, True),
    ("ch8·B线·林默·拦（D4）", '　林默没有来。', True, 8, True),
    ("ch8·B线·「自杀」·拦（D6）", '　报上写着少女自杀。', True, 8, True),
    ("ch8·B线·「病故」·拦（D6）", '　那一栏写着病故。', True, 8, True),
    ("ch8·B线·「意外」·只报 WARN（D6）", '　她走得意外地快。', True, 8, False),
    ("ch8·A线·胸针·拦（D7）", '　桌上放着一枚胸针。', False, 8, True),
    ("ch8·干净句·放行", '　她把纸边对齐，抹了两遍。', False, 8, False),
]

# ── ch9 章级用例（2026-11-29 立轨 · 主编交办书 D1／D2／D3／D7／D10）───────────────
# 结构：(名称, 正文, 是否 B 线, 章号, 是否应当报错)
# 「三十年前」的放行由两处判据合起来做：span_rules 的章级白名单（单切片放行一次）
# ＋ ch9_rules 的计数（A 线整章 1 次／B 线 0 次）→ 这里按「有没有报错」断言。
CH9_CASES = [
    ("ch9·A线·「三十年前」一次·放行", '　那封信是三十年前写的。', False, 9, False),
    ("ch9·A线·「三十年前」两次·拦", '　那是三十年前的案子。也是三十年前的。', False, 9, True),
    ("ch9·B线·「三十年前」·拦", '　她记得三十年前的事。', True, 9, True),
    ("ch9·A线·「快三十年」·拦（其它推算写法全章 0）", '　快三十年没人提起过。', False, 9, True),
    ("ch9·A线·「二十九年」·拦", '　差着二十九年。', False, 9, True),
    ("ch9·A线·林默·拦（D1）", '　林默站在门口。', False, 9, True),
    ("ch9·B线·林默·拦（D1：B 线也不点名）", '　林默没有来。', True, 9, True),
    ("ch9·B线·「自杀」·拦（D3）", '　报上写着少女自杀。', True, 9, True),
    ("ch9·A线·「自杀」3 次·拦（单场上限 2）", '　自杀。又是自杀。还是自杀。', False, 9, True),
    ("ch9·A线·「病故」·拦（D3 不得写死因）", '　那一栏写着病故。', False, 9, True),
    ("ch9·A线·「意外」·拦（D3）", '　都说是个意外。', False, 9, True),
    ("ch9·B线·「白布」2 次·拦（D7 全章≤1）", '　白布。还是那块白布。', True, 9, True),
    ("ch9·B线·「复仇」2 次·拦（D10 全章≤1）", '　他要复仇。复仇这两个字。', True, 9, True),
    ("ch9·B线·「报仇」·拦（D10 0 次）", '　他说要报仇。', True, 9, True),
    ("ch9·干净句·放行", '　她把纸边对齐，抹了两遍。', False, 9, False),
]

# ch9 **整章聚合**用例（跨切片累加）：逐场全绿拦不住「A1 一次＋A3 一次」
# 结构：(名称, [(标签, 正文, 是否 B 线), ...], 是否应当报错)
CH9_CHAPTER_CASES = [
    ("ch9整章·A1＋A3 各 1 次「三十年前」→ 拦",
     [("A1", "　那封信是三十年前写的。", False),
      ("A3", "　又是三十年前的事。", False)], True),
    ("ch9整章·A 线「自杀」2＋2＝4 次 → 放行（整章 ≤4 · 单场 ≤2）",
     [("A2", "　报上写着自杀。　自杀两个字。", False),
      ("A3", "　「自杀」要划掉。　自杀不成立。", False)], False),
    ("ch9整章·A 线「自杀」2＋2＋2＝6 次 → 拦（整章 ≤4）",
     [("A1", "　报上写着自杀。　自杀两个字。", False),
      ("A2", "　自杀。　又是自杀。", False),
      ("A3", "　自杀。　又是自杀。", False)], True),
    ("ch9整章·「复仇」1＋1＝2 次 → 拦",
     [("B1", "　他立誓要复仇。", True),
      ("B3", "　复仇两个字。", True)], True),
    ("ch9整章·「白布」1＋1＝2 次 → 拦",
     [("B1", "　走廊里一块白布。", True),
      ("B3", "　那块白布还在。", True)], True),
    ("ch9整章·林默分散在两场 → 拦",
     [("A2", "　林默站在门口。", False),
      ("B2", "　林默没有来。", True)], True),
]

# ── ch10 章级用例（2026-12-05 立轨 · 主编裁决 D1–D12）──────────────────────
# 结构：(名称, 正文, 是否 B 线, 章号, 是否应当报错)
# 「三十年前」在 ch10 **没有** span_rules 白名单（D2）→ span 与 ch10_rules 都会拦；
# 这里按「有没有报错」断言，同时覆盖 ch10 自己的「三十」锁 0。
CH10_CASES = [
    ("ch10·A线·「三十年前」·拦（D2 全章 0）", '　那封信是三十年前写的。', False, 10, True),
    ("ch10·A线·「三十多岁」·拦（「三十」也锁 0）", '　一个三十多岁的男人。', False, 10, True),
    ("ch10·B线·「三十」·拦（D2）", '　她记得三十年前的事。', True, 10, True),
    ("ch10·A线·「复仇」1 次·放行（A ≤1）", '　他在纸上写下复仇两个字。', False, 10, False),
    ("ch10·A线·「复仇」2 次·拦", '　像是复仇。复仇两个字。', False, 10, True),
    ("ch10·B线·「复仇」1 次·拦（B 线 0）", '　他说过复仇。', True, 10, True),
    ("ch10·A线·「报仇」·拦（同义 0）", '　他要报仇。', False, 10, True),
    ("ch10·A线·「情杀，不成立」·拦（A3 换句法）", '　情杀，不成立。', False, 10, True),
    ("ch10·A线·「不是情杀」·放行（允许方向①）", '　不是情杀。', False, 10, False),
    ("ch10·B线·「机械」1 次·放行（B ≤1）", '　她听见有人说起机械。', True, 10, False),
    ("ch10·B线·「机械」2 次·拦（B ≤1）", '　机械。还是机械。', True, 10, True),
    ("ch10·A线·「机械」1 次·放行（只查 B 线）", '　机械。', False, 10, False),
    ("ch10·B线·「机关」·拦（D6 ch11 地盘）", '　像个机关。', True, 10, True),
    ("ch10·B线·「十七年」·拦（D7）", '　十七年。', True, 10, True),
    ("ch10·A线·「胸针」·拦（ch15 才署名）", '　桌上放着一枚胸针。', False, 10, True),
    ("ch10·B线·「鲜花」·拦（D12 ch12 线索）", '　墓前有鲜花。', True, 10, True),
    ("ch10·A线·「病故」·拦（plan:76 不得写死因）", '　那一栏写着病故。', False, 10, True),
    ("ch10·B线·「1996」·拦（plan:57 年份 0）", '　1996 年的冬天。', True, 10, True),
    ("ch10·B线·「一九九六年」·拦（汉字年份 0）", '　一九九六年的冬天。', True, 10, True),
    ("ch10·A线·「1996 年」·放行（年份只锁 B 线）", '　1996 年那一卷县报。', False, 10, False),
    ("ch10·B线·「多少岁」·拦（岁数变化 0）", '　她不知道他多少岁了。', True, 10, True),
    ("ch10·B线·「她懂了」·拦（D11 认知 0）", '　她懂了。', True, 10, True),
    ("ch10·B线·「她伸手」·拦（D11 干预 0）", '　她伸手去够。', True, 10, True),
    ("ch10·A线·「永远」·拦（誓言语汇全章 0）", '　永远。', False, 10, True),
    ("ch10·B线·「白布」·拦（D10 全章 0）", '　走廊里一块白布。', True, 10, True),
    ("ch10·B线·誓言原句·拦（D10 0 次）", '　「我会为你复仇。」', True, 10, True),
    ("ch10·B线·「他说过的那一句」1 次·放行（≤1）", '　他说过的那一句还在。', True, 10, False),
    ("ch10·B线·指代式**变体**「他说过的那句话」·拦（按句式族：字面 1 ＋ 变体 1 ＝ 2 > 1）", '　他说过的那一句。　他说过的那句话。', True, 10, True),
    ("ch10·B线·「他说了一句」·放行（不是「那一句」族 → 不罚合格稿）", '　他说了一句。', True, 10, False),
    ("ch10·B线·「手机」·拦（现代物 0）", '　桌上有一部手机。', True, 10, True),
    ("ch10·干净句·放行", '　灯亮着，窗上有一层灰。', True, 10, False),
]

# ch10 **整章聚合**用例（跨切片累加）
# 结构：(名称, [(标签, 正文, 是否 B 线), ...], 是否应当报错)
CH10_CHAPTER_CASES = [
    ("ch10整章·A1＋A3 各 1 次「复仇」→ 拦（A ≤1）",
     [("A1", "　像是复仇。", False),
      ("A3", "　复仇两个字。", False)], True),
    ("ch10整章·A 线「复仇」仅 1 次 → 放行",
     [("A1", "　像是复仇。", False),
      ("A3", "　不是情杀。", False)], False),
    ("ch10整章·B 线「复仇」分散两场 → 拦（B 0）",
     [("B1", "　他说过复仇。", True),
      ("B3", "　复仇。", True)], True),
    ("ch10整章·B 线「机械」1＋1＝2 次 → 拦（B ≤1）",
     [("B1", "　机械。", True),
      ("B2", "　机械。", True)], True),
    ("ch10整章·B 线「化学」单场 2 次 → 拦（B ≤1）",
     [("B2", "　化学。又是化学。", True)], True),
    ("ch10整章·林默分散在两场 → 拦（全章 0）",
     [("A2", "　林默站在门口。", False),
      ("B2", "　林默没有来。", True)], True),
    ("ch10整章·指代句 1＋1＝2 次 → 拦（B ≤1）",
     [("B1", "　他说过的那一句。", True),
      ("B3", "　他说过的那一句。", True)], True),
    ("ch10整章·「三十」1＋1 次 → 拦（全章 0）",
     [("A1", "　三十。", False),
      ("A3", "　三十。", False)], True),
    ("ch10整章·干净章 → 放行",
     [("A1", "　她把纸边对齐，抹了两遍。", False),
      ("B1", "　灯亮着，窗上有一层灰。", True)], False),
]

# ── ch11 章级红线用例（2026-12-09 立轨 · 主编裁决 D1–D12）──────────────────
# 结构：(名称, 正文, 是否 B 线, 章号, 是否应当报错)
# 「三十年前」在 ch11 **没有** span_rules 白名单（D5：全章 0）→ span 与 ch11_rules 都会拦；
# 这里按「有没有报错」断言，同时覆盖 ch11 自己的「三十」锁 0。
CH11_CASES = [
    ("ch11·A线·「三十年前」·拦（D5 全章 0）", '　那是三十年前的事。', False, 11, True),
    ("ch11·A线·「三十多岁」·拦（「三十」也锁 0）", '　一个三十多岁的男人。', False, 11, True),
    ("ch11·B线·「三十」·拦（D5）", '　她记得三十年前的事。', True, 11, True),
    ("ch11·A线·「复仇」1 次·放行（A ≤1）", '　他在纸上写下复仇两个字。', False, 11, False),
    ("ch11·A线·「复仇」2 次·拦", '　像是复仇。复仇两个字。', False, 11, True),
    ("ch11·B线·「复仇」1 次·拦（B 线 0）", '　他说过复仇。', True, 11, True),
    ("ch11·A线·「情杀，不成立」·拦（D7）", '　情杀，不成立。', False, 11, True),
    ("ch11·A线·「不是情杀」·放行（肯定层）", '　不是情杀。', False, 11, False),
    ("ch11·A线·「林默」·拦（D3 全章 0）", '　林默站在门口。', False, 11, True),
    ("ch11·B线·「林默」·拦（D3 全章 0）", '　林默没有来。', True, 11, True),
    ("ch11·A线·「机关」·放行（D2 A 线解禁）", '　这是个机关。', False, 11, False),
    ("ch11·A线·「延时」·放行（D2 A 线解禁）", '　延时释放。', False, 11, False),
    ("ch11·A线·「密室」·放行（D2 A 线解禁）", '　密室。', False, 11, False),
    ("ch11·A线·「定时」·拦（D2 定时全章 0）", '　它是定时的。', False, 11, True),
    ("ch11·B线·「机关」·拦（D2 B 线 0）", '　像个机关。', True, 11, True),
    ("ch11·B线·「延时」·拦（D2 B 线 0）", '　延时。', True, 11, True),
    ("ch11·B线·「机械」1 次·放行（B ≤1）", '　她听见有人说起机械。', True, 11, False),
    ("ch11·B线·「机械」2 次·拦（B ≤1）", '　机械。还是机械。', True, 11, True),
    ("ch11·B线·手艺词「锉」·放行（每词 ≤1）", '　他拿起那把锉。', True, 11, False),
    ("ch11·B线·手艺词「齿轮」·放行", '　齿轮。', True, 11, False),
    ("ch11·B线·「他学成了」·拦（D11 评价语）", '　他学成了。', True, 11, True),
    ("ch11·B线·「他做成了那件东西」·放行（结果落在物上）", '　他做成了那件东西。', True, 11, False),
    ("ch11·B线·「她懂了」·拦（D11 认知 0）", '　她懂了。', True, 11, True),
    ("ch11·B线·「人还以为它在」·放行（泛指主体）", '　人还以为它在。', True, 11, False),
    ("ch11·B线·「他接手了那间铺子」·拦（D4 权属动词）", '　他接手了那间铺子。', True, 11, True),
    ("ch11·B线·「他买下过一只表」·放行（按搭配判）", '　他买下过一只旧表。', True, 11, False),
    ("ch11·B线·「默记钟表」·拦（D4 铺名归 A 线）", '　默记钟表开着门。', True, 11, True),
    ("ch11·A线·「默记钟表」·放行（工商登记那一栏）", '　法人栏上是默记钟表。', False, 11, False),
    ("ch11·B线·「第三个冬天」·拦（D5 禁序数）", '　第三个冬天过去。', True, 11, True),
    ("ch11·B线·「那几年」·拦（D5 含数词的复数 0）", '　那几年她不在。', True, 11, True),
    ("ch11·A线·「1996 年」·放行（A 线可写档案年份）", '　1996 年那一卷卷宗。', False, 11, False),
    ("ch11·B线·「1996 年」·拦（B 线年份 0）", '　1996 年的冬天。', True, 11, True),
    ("ch11·A线·「鲜花」·拦（D9 ch12 的第一次）", '　墓前有鲜花。', False, 11, True),
    ("ch11·A线·「胸针」·拦（ch15 才署名）", '　桌上放着一枚胸针。', False, 11, True),
    ("ch11·A线·「病故」·拦（死因定性 0）", '　那一栏写着病故。', False, 11, True),
    ("ch11·A线·「永远」·拦（誓言语汇全章 0）", '　永远。', False, 11, True),
    ("ch11·B线·「手机」·拦（现代物 0）", '　桌上有一部手机。', True, 11, True),
]

CH11_CHAPTER_CASES = [
    ("ch11整章·A1＋A3 各 1 次「复仇」→ 拦（A ≤1）",
     [("A1", "　像是复仇。", False),
      ("A3", "　复仇两个字。", False)], True),
    ("ch11整章·A 线「复仇」仅 1 次 → 放行",
     [("A1", "　像是复仇。", False),
      ("A3", "　只有一类人做得出。", False)], False),
    ("ch11整章·B 线「复仇」分散两场 → 拦（B 0）",
     [("B1", "　他说过复仇。", True),
      ("B3", "　复仇。", True)], True),
    ("ch11整章·B 线「机械」1＋1＝2 次 → 拦（B ≤1）",
     [("B1", "　机械。", True),
      ("B2", "　机械。", True)], True),
    ("ch11整章·B 线手艺词合计 4 次 → 拦（合计 ≤3）",
     [("B1", "　锉。", True),
      ("B2", "　锉。齿轮。", True),
      ("B3", "　擒纵。", True)], True),
    ("ch11整章·B 线手艺词合计 3 次 → 放行（合计 ≤3）",
     [("B1", "　锉。", True),
      ("B2", "　齿轮。", True),
      ("B3", "　擒纵。", True)], False),
    ("ch11整章·林默分散在两场 → 拦（全章 0）",
     [("A2", "　林默站在门口。", False),
      ("B2", "　林默没有来。", True)], True),
    ("ch11整章·指代句 1＋1＝2 次 → 拦（B ≤1）",
     [("B1", "　他说过的那一句。", True),
      ("B3", "　他说过的那一句。", True)], True),
    ("ch11整章·「三十」1＋1 次 → 拦（全章 0）",
     [("A1", "　三十。", False),
      ("A3", "　三十。", False)], True),
    ("ch11整章·干净章 → 放行",
     [("A1", "　他把那一页翻过去。", False),
      ("B1", "　门开着，街上有光。", True)], False),
    # 留痕 (c)：整章合计口径（A1 用掉 1 次 → 余下五场 0 次）
    ("ch11整章·只有 A1 1 次 → 必须绿（额度已用在 A1）",
     [("A1", "　C，H，O，N。", False)], False),
    ("ch11整章·A1 1 次＋A2 1 次 → 必须红（合计 ≤1）",
     [("A1", "　C，H，O，N。", False),
      ("A2", "　C，H，O，N。", False)], True),
]

# ch11 同款（2026-12-09）：传错类型必须抛错，不得静默返回「无错」（假绿家族）。
CH11_TYPE_CASES = [
    ("逐场判据收场景列表 → 必须抛错", "ch11_hits", [("A1", "　正文。", False)]),
    ("逐场判据收 None → 必须抛错", "ch11_hits", None),
    ("整章判据收字符串 → 必须抛错", "chapter_hits", "　正文。"),
    ("整章判据收三元组缺字段 → 必须抛错", "chapter_hits", [("A1", "　正文。")]),
]

# 传错类型的用例（2026-11-24 加固）：逐场判据收**字符串**、整章判据收**场景列表**；
# 传错必须**抛错**，不能静默返回「无错」（假绿家族：list.count(tuple) 恒为 0）。
CH8_TYPE_CASES = [
    ("逐场判据收场景列表 → 必须抛错", "ch8_hits", [("A1", "　正文。", False)]),
    ("逐场判据收 None → 必须抛错", "ch8_hits", None),
    ("整章判据收字符串 → 必须抛错", "chapter_hits", "　正文。"),
    ("整章判据收三元组缺字段 → 必须抛错", "chapter_hits", [("A1", "　正文。")]),
]

# ch9 同款（2026-11-29）：传错类型必须抛错，不得静默返回「无错」（假绿家族）。
CH9_TYPE_CASES = [
    ("逐场判据收场景列表 → 必须抛错", "ch9_hits", [("A1", "　正文。", False)]),
    ("逐场判据收 None → 必须抛错", "ch9_hits", None),
    ("整章判据收字符串 → 必须抛错", "chapter_hits", "　正文。"),
    ("整章判据收三元组缺字段 → 必须抛错", "chapter_hits", [("A1", "　正文。")]),
]


# ch10 同款（2026-12-05）：传错类型必须抛错，不得静默返回「无错」（假绿家族）。
CH10_TYPE_CASES = [
    ("逐场判据收场景列表 → 必须抛错", "ch10_hits", [("A1", "　正文。", False)]),
    ("逐场判据收 None → 必须抛错", "ch10_hits", None),
    ("整章判据收字符串 → 必须抛错", "chapter_hits", "　正文。"),
    ("整章判据收三元组缺字段 → 必须抛错", "chapter_hits", [("A1", "　正文。")]),
]

# ── B 线红线用例（ch4 起：署名语汇 / 首字母 L / 禁用称谓）────────────────────
# 结构：(名称, 正文, 是否应当命中, 章号, 是否 B 线)
B_REDLINE_CASES = [
    ("红线·永远", '　他永远记得那天。', True, 6, True),
    ("红线·永不", '　他说她永不回来。', True, 6, True),
    ("红线·一辈子", '　他说要陪她一辈子。', True, 6, True),
    ("红线·到死", '　他说这个账记到死。', True, 6, True),
    ("红线·署名首字母 L", '　盒底刻着一个字母 L。', True, 6, True),
    ("红线·夏父", '　夏父把碗放下。', True, 6, True),
    ("放行·L 在单词里", '　盒底写着 LED 四个字。', False, 6, True),
    ("放行·干净句", '　她把信照原来的折痕折回去。', False, 6, True),
    ("放行·A 线不查红线", '　「永远」两个字刻在铜背上。', False, 6, False),
    ("放行·ch3 不追溯", '　他永远记得那天。', False, 3, True),
]


# ── 线级合计用例（2026-11-14 新增；仓库侧硬闸）──────────────────────────────
# 结构：(名称, [(场景标签, 正文汉字数)], 章号, 期望是否报错)
# 这些场景是**构造出来的算术**，不是目测：例如 ch6 齐章 A ＝ 1,595＋1,598＋900
# ＝ 4,093 ＜ 4,100 → 必须报错；若判据坏了（不判线级），这条用例会变绿 → 整套失守。
LINE_TOTAL_CASES = [
    ("齐章·A 线不足 4,100", [("A1", 1595), ("A2", 1598), ("A3", 900),
                             ("B1", 1488), ("B2", 1434), ("B3", 1434)], "ch6", True),
    ("齐章·B 线不足 4,300", [("A1", 1595), ("A2", 1598), ("A3", 1300),
                             ("B1", 1488), ("B2", 1400), ("B3", 1400)], "ch6", True),
    ("齐章·双线全过", [("A1", 1595), ("A2", 1598), ("A3", 1300),
                       ("B1", 1488), ("B2", 1434), ("B3", 1434)], "ch6", False),
    ("未齐章·缺口由剩余场次承担", [("A1", 1595), ("A2", 1598), ("B1", 1488)], "ch6", False),
    ("齐章·全章合计不足（自定义下限）",
     [("A1", 1595), ("A2", 1598), ("A3", 1300),
      ("B1", 1488), ("B2", 1434), ("B3", 1434)], "ch6", True),
    ("ch3 旧章口径 4,000/4,000/8,000", [("A1", 1300), ("A2", 1300), ("A3", 1400),
                                        ("B1", 1300), ("B2", 1300), ("B3", 1400)], "ch3", False),
    # ch9（2026-11-29 立）：无此口径的 FLOORS，analyze() 会走「只报数不判闸」→ A 线 0 字也印 [OK]。
    ("ch9 齐章·A 线不足 4,100", [("A1", 1367), ("A2", 1367), ("A3", 1300),
                                  ("B1", 1434), ("B2", 1434), ("B3", 1434)], "ch9", True),
    ("ch9 齐章·双线全过", [("A1", 1400), ("A2", 1400), ("A3", 1400),
                           ("B1", 1440), ("B2", 1440), ("B3", 1440)], "ch9", False),
    # ch10（2026-12-05 立）：无 FLOORS 时 analyze() 会走「只报数不判闸」→ A 线 0 字也印 [OK]。
    ("ch10 齐章·A 线不足 4,100", [("A1", 1367), ("B1", 1434), ("A2", 1367),
                                   ("B2", 1434), ("A3", 1300), ("B3", 1434)], "ch10", True),
    ("ch10 齐章·双线全过", [("A1", 1400), ("B1", 1440), ("A2", 1400),
                            ("B2", 1440), ("A3", 1400), ("B3", 1440)], "ch10", False),
]

# ── 交稿顺序用例（2026-11-20 补，G2 同族）────────────────────────────────────
# 选片规则＝「切片表顺序里第一个尚不存在的场」→ 已交场次必须是名册的**前缀集合**。
# 「只有 B 线」是**量错对象**（A 线 0 字），不得退化成 PENDING 放行。
# 结构：(名称, [(场景标签, 正文汉字数)], 章号, 期望是否报错)
ORDER_CASES = [
    ("跳场·只有 B 线（A 线 0 字）", [("B1", 1500), ("B2", 1500), ("B3", 1500)], "ch7", True),
    ("按序·只交 A1（A 线 0 字以外）", [("A1", 1500)], "ch7", False),
    ("按序·A1 B1 A2", [("A1", 1500), ("B1", 1500), ("A2", 1500)], "ch7", False),
    ("齐章·六场齐", [("A1", 1500), ("A2", 1500), ("A3", 1500),
                     ("B1", 1500), ("B2", 1500), ("B3", 1500)], "ch7", False),
    ("ch10 跳场·只有 B 线（A 线 0 字）", [("B1", 1500), ("B2", 1500), ("B3", 1500)], "ch10", True),
]


def run_suite(verbose=True):
    """跑全套用例，返回失败用例名列表。"""
    failed = []

    def check(name, cond, detail=""):
        if verbose:
            mark = "OK  " if cond else "FAIL"
            print(f"  [{mark}] {name}" + (f" —— {detail}" if detail and not cond else ""))
        if not cond:
            failed.append(name)

    if verbose:
        print("=== 主题句（ch3–ch7 禁第三句）===")
    for name, body, expect, chap in THEME_CASES:
        hits = tr.theme_hits(body)
        check(name + "（字面命中）", bool(hits) == expect, f"实际命中={hits}")
        banned = tr.banned_for(chap)
        check(name + f"（章 {chap} 门禁={'禁' if banned else '允许'}）",
              banned == (chap is None or chap >= 3))

    if verbose:
        print("=== 结构候选（评审兜底）===")
    for name, body in STRUCT_CASES:
        cands = tr.abstract_candidates(body)
        check(name, bool(cands), f"候选={cands}")

    if verbose:
        print("=== 作用域（正文段口径）===")
    doc = """# 样例

| 8 | 📝 主题句 | ch1「时间是一种很危险的东西」已立 |

## A1 · 测试

正文里没有那句话。

## 写作说明

| 主题句 | ch1「时间是一种很危险的东西」已立 |
"""
    bodies = tr.slice_bodies(doc)
    check("作用域（写作说明区不入正文）",
          len(bodies) == 1 and not tr.theme_hits(bodies[0][2]),
          f"bodies={[(b[0], b[2][:20]) for b in bodies]}")
    check("作用域（顶部规划表不入正文）",
          len(bodies) == 1 and "已立" not in bodies[0][2],
          f"body={bodies[0][2][:40] if bodies else None}")

    if verbose:
        print("=== 年数跨度（rule 4，禁「三十年」式推算）===")
    for name, body, expect in SPAN_CASES:
        hits = sr.span_mentions(body)
        check(name, bool(hits) == expect, f"实际命中={hits}")

    if verbose:
        print("=== ch8 章级红线（D1／D2／D4／D6／D7）===")
    for name, body, is_b, chap, expect_err in CH8_CASES:
        spans = sr.span_mentions(body, chapter=chap, is_b=is_b)
        e8, _w8 = ch8r.ch8_hits(body, is_b=is_b)
        got = bool(spans) or bool(e8)
        check(name, got == expect_err, f"spans={spans} ch8={e8}")

    if verbose:
        print("=== ch9 章级红线（D1／D2／D3／D7／D10）===")
    for name, body, is_b, chap, expect_err in CH9_CASES:
        spans = sr.span_mentions(body, chapter=chap, is_b=is_b)
        e9, _w9 = ch9r.ch9_hits(body, is_b=is_b)
        got = bool(spans) or bool(e9)
        check(name, got == expect_err, f"spans={spans} ch9={e9}")

    if verbose:
        print("=== ch9 整章聚合（跨切片累加：逐场全绿拦不住跨场超限）===")
    for name, scenes, expect_err in CH9_CHAPTER_CASES:
        e9c, _w9c = ch9r.chapter_hits(scenes)
        check(name, bool(e9c) == expect_err, f"errors={e9c}")

    if verbose:
        print("=== ch10 章级红线（D1／D2／D3／D5／D6／D7／D10／D11／D12）===")
    for name, body, is_b, chap, expect_err in CH10_CASES:
        spans = sr.span_mentions(body, chapter=chap, is_b=is_b)
        e10, _w10 = ch10r.ch10_hits(body, is_b=is_b)
        got = bool(spans) or bool(e10)
        check(name, got == expect_err, f"spans={spans} ch10={e10}")

    if verbose:
        print("=== ch10 整章聚合（跨切片累加：逐场全绿拦不住跨场超限）===")
    for name, scenes, expect_err in CH10_CHAPTER_CASES:
        e10c, _w10c = ch10r.chapter_hits(scenes)
        check(name, bool(e10c) == expect_err, f"errors={e10c}")

    if verbose:
        print("=== ch11 章级红线（D1／D2／D3／D4／D5／D7／D9／D10／D11／D12）===")
    for name, body, is_b, chap, expect_err in CH11_CASES:
        spans = sr.span_mentions(body, chapter=chap, is_b=is_b)
        e11, _w11 = ch11r.ch11_hits(body, is_b=is_b)
        got = bool(spans) or bool(e11)
        check(name, got == expect_err, f"spans={spans} ch11={e11}")

    if verbose:
        print("=== ch11 整章聚合（跨切片累加：逐场全绿拦不住跨场超限）===")
    for name, scenes, expect_err in CH11_CHAPTER_CASES:
        e11c, _w11c = ch11r.chapter_hits(scenes)
        check(name, bool(e11c) == expect_err, f"errors={e11c}")

    if verbose:
        print("=== ch11 判据的**参数类型**（传错必须抛错，不得静默放行）===")
    for name, fn, arg in CH11_TYPE_CASES:
        try:
            getattr(ch11r, fn)(arg)
            raised = False
        except TypeError:
            raised = True
        check(name, raised)

    if verbose:
        print("=== ch8 判据的**参数类型**（传错必须抛错，不得静默放行）===")
    for name, fn, arg in CH8_TYPE_CASES:
        try:
            getattr(ch8r, fn)(arg)
            raised = False
        except TypeError:
            raised = True
        check(name, raised)

    if verbose:
        print("=== ch9 判据的**参数类型**（传错必须抛错）===")
    for name, fn, arg in CH9_TYPE_CASES:
        try:
            getattr(ch9r, fn)(arg)
            raised = False
        except TypeError:
            raised = True
        check(name, raised)

    if verbose:
        print("=== ch10 判据的**参数类型**（传错必须抛错）===")
    for name, fn, arg in CH10_TYPE_CASES:
        try:
            getattr(ch10r, fn)(arg)
            raised = False
        except TypeError:
            raised = True
        check(name, raised)

    if verbose:
        print("=== B 线红线（ch4 起：署名语汇 / 首字母 L / 禁用称谓）===")
    for name, body, expect, chap, is_b in B_REDLINE_CASES:
        hits = br.redline_hits(body, chapter=chap, is_b=is_b)
        check(name, bool(hits) == expect, f"实际命中={hits}")

    if verbose:
        print("=== 线级合计（A ≥ / B ≥ / 全章 ≥；仓库侧硬闸）===")
    for name, scenes, chap, expect_err in LINE_TOTAL_CASES:
        floors = lr.FLOORS
        if name.startswith("齐章·全章合计不足"):
            # 自定义下限：把全章门槛抬到 9,000 → 同一批场景应报错（证明总闸真的会响）
            # **用字面量而不是 lr.FLOORS** —— --prove 时 lr.FLOORS 会被换成坏判据，
            # 这里若依赖它就会 KeyError 崩掉（崩掉不算「变红」，不算证据）。
            floors = {"ch6": {"a": 4100, "b": 4300, "total": 9000},
                      "ch3": {"a": 4000, "b": 4000, "total": 8000}}
        res = lr.analyze(scenes, chap, floors=floors)
        check(name, bool(res["errors"]) == expect_err,
              f"errors={res['errors']}")
        if expect_err:
            check(name + "（有具体报错文本）", any("线合计" in e or "全章合计" in e for e in res["errors"]),
                  f"errors={res['errors']}")
        else:
            check(name + "（缺口写进 info 而非 error）",
                  any("还差" in i or "已达底线" in i for i in res["info"]),
                  f"info={res['info']}")

    if verbose:
        print("=== 交稿顺序（选片规则：已交场次必须是名册前缀）===")
    for name, scenes, chap, expect_err in ORDER_CASES:
        res = lr.analyze(scenes, chap)
        check(name, bool(res["errors"]) == expect_err, f"errors={res['errors']}")

    return failed


# R44 时代的坏判据（字面串，从未成立）——用来证明用例能变红
BROKEN_THEME = [re.compile(r"时间是一种很危险的东西")]
# R46 时代的坏判据（窄窗口 + 单一主语）
BROKEN_NARROW = [re.compile(r"时间.{0,8}是一种很危险的东西")]


def prove_can_fail():
    """把判据换成旧的坏版本，整套用例**必须变红**——不变红就说明用例是摆设。"""
    print("=== 证明用例「能失败」（Mico 2026-11-12 10:47 钉）===")
    original_theme = tr.THEME_PATTERNS
    original_span = sr._SPAN_PATTERNS
    original_words = br.REDLINE_WORDS
    original_letter = br.LETTER_L
    original_kinship = br.FORBIDDEN_KINSHIP
    original_floors = lr.FLOORS
    original_bands = lr.PER_SCENE
    original_ch8 = ch8r.ENABLED
    original_ch9 = ch9r.ENABLED
    original_ch10 = ch10r.ENABLED
    original_ch11 = ch11r.ENABLED
    ok = True
    try:
        tr.THEME_PATTERNS = BROKEN_THEME
        failed = run_suite(verbose=False)
        print(f"  旧判据（R44 字面串）下失败用例数：{len(failed)}")
        if not failed:
            print("  [FAIL] 换成 R44 的坏判据后用例仍全绿 → 这些用例是摆设！")
            ok = False
        else:
            print(f"  [OK  ] 用例会变红（如：{failed[0]}）——证明它们真在检验判据")

        tr.THEME_PATTERNS = BROKEN_NARROW
        failed2 = run_suite(verbose=False)
        print(f"  旧判据（R46 窄窗口）下失败用例数：{len(failed2)}")
        if not failed2:
            print("  [FAIL] 换成 R46 的坏判据后用例仍全绿 → 漏网点用例缺失！")
            ok = False
        else:
            print(f"  [OK  ] 用例会变红（如：{failed2[0]}）——证明漏网点用例真在检验")

        sr._SPAN_PATTERNS = [re.compile(r"三十")]
        failed3 = run_suite(verbose=False)
        print(f"  旧判据（R45 粗 count）下失败用例数：{len(failed3)}")
        if not failed3:
            print("  [FAIL] 换成 R45 的坏判据后用例仍全绿 → 年龄放行用例缺失！")
            ok = False
        else:
            print(f"  [OK  ] 用例会变红（如：{failed3[0]}）——证明年龄放行用例真在检验")

        # R48（2026-11-13）：B 线红线判据从未进仓库侧 → 只查「永远」的旧版判据，
        # 漏掉 L／永不／一辈子／到死／夏父。换上它，整套必须变红。
        br.REDLINE_WORDS = br.BROKEN_WORDS
        br.LETTER_L = br.BROKEN_LETTER
        br.FORBIDDEN_KINSHIP = br.BROKEN_KINSHIP
        failed4 = run_suite(verbose=False)
        print(f"  旧判据（R48 只查「永远」）下失败用例数：{len(failed4)}")
        if not failed4:
            print("  [FAIL] 换成 R48 的坏判据后用例仍全绿 → 红线用例是摆设！")
            ok = False
        else:
            print(f"  [OK  ] 用例会变红（如：{failed4[0]}）——证明红线用例真在检验")

        # R51（2026-11-14）：线级合计判据此前**只活在 Mico 那侧的验收脚本里**，
        # 仓库侧一条都没判。换上「无线级口径」的坏判据 → 整套必须变红。
        lr.FLOORS = lr.BROKEN_FLOORS
        lr.PER_SCENE = lr.BROKEN_PER_SCENE
        failed5 = run_suite(verbose=False)
        print(f"  旧判据（R51 不判线级合计）下失败用例数：{len(failed5)}")
        if not failed5:
            print("  [FAIL] 换成 R51 的坏判据后用例仍全绿 → 线级用例是摆设！")
            ok = False
        else:
            print(f"  [OK  ] 用例会变红（如：{failed5[0]}）——证明线级用例真在检验")
        # ch8（2026-11-24 立轨）：章级红线换成「什么都不查」的坏判据 → 整套必须变红。
        ch8r.ENABLED = ch8r.BROKEN_ENABLED
        failed6 = run_suite(verbose=False)
        print(f"  旧判据（ch8 不查）下失败用例数：{len(failed6)}")
        if not failed6:
            print("  [FAIL] 换成「ch8 不查」的坏判据后用例仍全绿 → ch8 用例是摆设！")
            ok = False
        else:
            print(f"  [OK  ] 用例会变红（如：{failed6[0]}）——证明 ch8 用例真在检验")
        # ch9（2026-11-29 立轨）：章级红线换成「什么都不查」的坏判据 → 整套必须变红。
        ch9r.ENABLED = ch9r.BROKEN_ENABLED
        failed7 = run_suite(verbose=False)
        print(f"  旧判据（ch9 不查）下失败用例数：{len(failed7)}")
        if not failed7:
            print("  [FAIL] 换成「ch9 不查」的坏判据后用例仍全绿 → ch9 用例是摆设！")
            ok = False
        else:
            print(f"  [OK  ] 用例会变红（如：{failed7[0]}）——证明 ch9 用例真在检验")
        # ch10（2026-12-05 立轨）：章级红线换成「什么都不查」的坏判据 → 整套必须变红。
        ch10r.ENABLED = ch10r.BROKEN_ENABLED
        failed8 = run_suite(verbose=False)
        print(f"  旧判据（ch10 不查）下失败用例数：{len(failed8)}")
        if not failed8:
            print("  [FAIL] 换成「ch10 不查」的坏判据后用例仍全绿 → ch10 用例是摆设！")
            ok = False
        else:
            print(f"  [OK  ] 用例会变红（如：{failed8[0]}）——证明 ch10 用例真在检验")
        # ch11（2026-12-09 立轨）：章级红线换成「什么都不查」的坏判据 → 整套必须变红。
        ch11r.ENABLED = ch11r.BROKEN_ENABLED
        failed9 = run_suite(verbose=False)
        print(f"  旧判据（ch11 不查）下失败用例数：{len(failed9)}")
        if not failed9:
            print("  [FAIL] 换成「ch11 不查」的坏判据后用例仍全绿 → ch11 用例是摆设！")
            ok = False
        else:
            print(f"  [OK  ] 用例会变红（如：{failed9[0]}）——证明 ch11 用例真在检验")
    finally:
        ch11r.ENABLED = original_ch11
        ch10r.ENABLED = original_ch10
        ch9r.ENABLED = original_ch9
        ch8r.ENABLED = original_ch8
        tr.THEME_PATTERNS = original_theme
        sr._SPAN_PATTERNS = original_span
        br.REDLINE_WORDS = original_words
        br.LETTER_L = original_letter
        br.FORBIDDEN_KINSHIP = original_kinship
        lr.FLOORS = original_floors
        lr.PER_SCENE = original_bands
    return 0 if ok else 1


def main():
    args = sys.argv[1:]
    if args and args[0] == "--prove":
        return prove_can_fail()
    failed = run_suite(verbose=True)
    print(f"\n{'全部通过' if not failed else '失败用例：' + '、'.join(failed)}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
