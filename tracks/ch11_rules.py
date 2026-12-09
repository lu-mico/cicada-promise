#!/usr/bin/env python3
"""ch11 章级判据（2026-12-09 立轨 · 主编裁决 D1–D12 ＋ plan 硬约束）。

**为什么单独一个文件**：ch11 是「延时机关」落地的一章（周睿把座钟背板那根黄铜细杆
写进报告 → 密室＝延时机关 → 只有一类人做得出），它的**额度与 ch10 各自独立**
（D3⑥：章与章的额度不跨章继承）→ 写进共享脚本的通用分支会误伤别的章 →
独立成文件，**按章注册**（`check.py` / `chapter_checks.py` 各加一行）。

**判据清单（全部来自 `tracks/ch11-daily.md` §八之二 D1–D12 ＋ §五 防漏规则）**：
  ① D3  「林默」三字全章 0（A／B 均 0 · 沿用 ch10 口径 · O9 待 owner 拍板）。
  ② D5  「三十年前」与「三十」全章 0；其它年数推算写法 0（燃料留给 ch15／ch19）。
         ⚠️ `tracks/span_rules.py` **不为 ch11 加白名单**（D5 明令「三十年前」全章 0）。
  ③ D7  「X，不成立」型句法全章 0（ch9 已用）；**本章 A3 是肯定层**。
  ④ D12 「复仇」A 线 ≤1 · B 线 0；「报仇／偿命／讨回来」全章 0。
  ⑤ D10 「机械」「化学」各 ≤1（**只查 B 线** · 只作「听来的词」）；
         **手艺词**（锉·车刀·齿轮·擒纵）各 ≤1 · **全章合计 ≤3**（只查 B 线）。
  ⑥ D2  **机关／延时／密室：A 线解禁**（本章题眼）；**B 线 0**（亡者不懂机械与化学）。
         **「定时」全章 0**（D2：留给 ch13／ch14）。
  ⑦ D1  **报告检出物不写名字** → 判据不做（源未给 → 主编不编）；但**死因定性词与病名全章 0**。
  ⑧ D4  **权属动词**（接手／买下／盘下）**全章 0**（源未给）；**铺名「默记钟表」B 线 0**。
  ⑨ D9  墓地类全章 0（ch12 的第一次）。
  ⑩ D1  胸针／蝉蜕全章 0（ch15 署名）。
  ⑪ D11 B 线认知 0 · 干预 0；**评价语**（他学成了／他成了师傅／他手艺好）全章 0。
  ⑫ D10 B 线年份 0 · 岁数变化 0 · 含数词的复数 0 · **序数 0**（「第三个冬天」）。
  ⑬ D8  白布 0 · 誓言原句 0 · 指代式提及（「他说过的那一句」**句式族**）**B 线 ≤1**。
  ⑭ plan `:57` B 线现代物 0 —— **复用 `tracks/check.py` 的 `B_FORBIDDEN`**（惰性 import）。
  ⑮ plan `:82` 胸针／蝉蜕 0；plan `:76` 死因定性词＋病名 0。

**纪律**：
- 「≤N」用 `>` 判（整章聚合时跨切片累加）；「＝0」用 `in`／`count > 0` 判。
- 作用域不得大于被量的事实：**学科词／手艺词／年份／岁数／认知／干预／现代物／指代式只查 B 线**；
  「复仇」只在 A 线有额度，B 线 0；**评价语**（D11）全章 0（它是「落在人身上」的判断，
  A 线不写他是谁 → A 线也不该写「他学成了」）。
- 整章口径（复仇／学科词／手艺词／指代式）必须在 `chapter_hits()` 跨场累加 ——
  作者跨六天写六场、每场各写一次时，单场门禁全绿、整章却超限（ch8／ch9／ch10 同款教训）。
- `ENABLED` 开关供 `gate_selftest.py --prove`／`chapter_checks.py --prove` 使用：
  置 False＝「不查」的坏判据 → 整套用例必须变红。

**保守声明**：死因病名只是常见网，**不是完备判据**；语义层仍由主编逐场核。
"""

import re

import bline_rules as br  # noqa: E402  —— 誓言语汇单一来源
import ch9_rules as ch9r  # noqa: E402  —— 死因词／病名／禁名单一来源

ENABLED = True

# 章级整章判据的一行说明（`tracks/chapter_checks.py` 的表头用；不参与判定）
CHAPTER_CHECK_SUMMARY = "D12／D10／D13 跨切片累加 · D3／D5／D2／D9 整章扫"

# ── D3：全章不得出现的人名 ────────────────────────────────────────────────
FORBIDDEN_NAMES = ch9r.FORBIDDEN_NAMES       # ("林默",) —— 单一来源

# ── D5：「三十年前」／「三十」全章 0 ───────────────────────────────────────
SPAN_PHRASE = "三十年前"
THIRTY_WORD = "三十"
SPAN_MAX = 0
# 其它年数推算写法（与 ch10 同族）：二十九年／多少年／三十[多几余来]…（「三十」已被裸词锁死）。
# ⚠️ **不含具体年份数字**（1996／1997 是 A 线纸面的档案日期，D5 只锁跨度）。
OTHER_SPAN_RE = re.compile(
    r"二十九年|多少年|三十[多几余来][一二三四五六七八九十]{0,2}[年载]"
)

# ── D7／D12：句法与「复仇」额度 ＋ 同义 ───────────────────────────────────
REVENGE_WORD = "复仇"
REVENGE_A_MAX = 1           # A 线整章 ≤1（D12 · 可不用）
REVENGE_B_MAX = 0           # B 线 0（D12）
REVENGE_SYNONYMS = ("报仇", "偿命", "讨回来")
# 「X，不成立」型句法：ch9 已用 → ch11 全章 0（D7 · 本章 A3 是肯定层）。
# 兼容全角／半角逗号；窗口 1–24 字，不含句末标点与换行。
NOT_ESTABLISHED_RE = re.compile(r"[^。！？；\n]{1,24}[，,]\s*不成立")

# ── D10：学科词（B 线，各 ≤1）＋ 手艺词（B 线，各 ≤1 · 全章合计 ≤3）─────────
SUBJECT_WORDS = ("机械", "化学")
SUBJECT_B_MAX = 1
# 手艺词新立（D10）：避开 ch7-A1 的铺内物表（铃舌／试走本／三点二十／木柄螺丝刀／
# 条盒／游丝／盖板／放大镜／绒布），也不取 ch3-A1 的机关零件词（细杆／背板／半格／咔）。
CRAFT_WORDS = ("锉", "车刀", "齿轮", "擒纵")
CRAFT_MAX_EACH = 1
CRAFT_MAX_TOTAL = 3

# ── D2：机关类（A 线解禁 · B 线 0 · 「定时」全章 0）──────────────────────
MACHINERY_WORDS = ("机关", "延时", "密室")      # A 线可用
TIMED_WORDS = ("定时",)                        # 全章 0（D2 · 留给 ch13／ch14）
# B 线 0 的是**全部四词**（含「定时」）→ 分开收：A 线集合 + 定时（全体 0）。

# ── D1／plan `:82`：胸针／蝉蜕全章 0 ────────────────────────────────────
BROOCH_WORDS = ("胸针", "蝉蜕")

# ── §5.1「章名」行：十七年／十七 全章 0（ch19 金句的燃料 · 承 ch10 D7 的同款理由）──
# ⚠️ ch11 的章名是《延时机关》· 不是《蝉的十七年》→ 但 **「十七年」这一处是 ch19 的金句**
#   （plan `:54`／`:94`）→ 正文先用，ch19 的金句就失去力量 → 本章同样锁 0。
SEVENTEEN_WORDS = ("十七年", "十七")

# ── D9：墓地类全章 0（ch12 的第一次）────────────────────────────────────
GRAVE_WORDS = (
    "坟", "墓", "碑", "殡仪", "骨灰", "火化", "公墓", "鲜花", "祭拜", "忌日",
)

# ── D1／plan `:76`：死因定性词 ＋ 具体病名全章 0 ───────────────────────
VERDICT_WORDS = ch9r.FORBIDDEN_VERDICTS + ch9r.DISEASE_NAMES

# ── D4：权属动词（**B 线** · 源未给）＋ 铺名（B 线 0）──────────────────
# ⚠️ **按搭配判**（D4 · 与「压／推／谁」同族的教训）：裸锁「买下」会罚掉
# 「他买下过一只表」这类无关句 → 只判**归属铺子的动作**。
# ⚠️ **作用域＝B 线**（§5.1「权属动词（B 线）」行）：A 线读 2026 的工商登记
#   （ch3-A2:15-19 法人栏＝林默）→ **A 线写「他的铺子」是已交付事实** → 不拦 A 线。
PROPERTY_RE = re.compile(r"(接手|盘下|买下|顶下|兑下|收下)[了过]?(这|那|一)?间?铺|铺子")
# §5.1 明确列出的字面：「他家的铺子」（**不是**「他的铺子」—— A 线的「他的铺子」合法）。
PROPERTY_LITERAL = ("他家的铺子",)
SHOP_NAME = "默记钟表"

# ── D5／D10／D11：B 线词汇纪律 ─────────────────────────────────────────
# B 线年份：阿拉伯四位年（19xx／20xx）＋ 汉字年份（一九九六／二〇二六）。
B_YEAR_ARABIC_RE = re.compile(r"(?<!\d)(?:19|20)\d{2}(?!\d)")
B_YEAR_HANZI_RE = re.compile(r"(?:一八|一九|二〇|二零)[〇零一二三四五六七八九]{2}\s*年?")
# B 线岁数变化（明确年龄／变老／多少岁）。
B_AGE_WORDS = (
    "多大", "多少岁", "几岁", "岁数", "年龄", "老了", "变老", "老去", "上了年纪",
)
# D5：**含数词的复数** ＋ **序数**（「第三个冬天」这类也含数词 → 一并 0）。
# ⚠️ **按搭配判**（承「压／推／谁／以为」同族的教训）：
#   · 「十来个」这类量词不属于跨度 → 不拦；
#   · 「十几年／十多年／好多年」等 **span_rules 已定为软跨度（只报 WARN）** 的写法 → **本章不升格为硬错**
#     （升格＝尺子严于轨道 → 会罚合格稿）；只拦**明确指年的复数**（那几年／这几年／好几年）。
#   · 「多少年」已由 OTHER_SPAN_RE 硬拦 → 此处不重复。
B_PLURAL_SPAN_RE = re.compile(r"(?:这|那)(?:几|些)年")
# 序数：**只拦带时间单位的**（「第三个冬天」「第三年」）；「第三个人」「第三次来」不是时间跨度 → 不拦。
B_ORDINAL_RE = re.compile(r"第[一二三四五六七八九十百千两几]+(?:个)?(?:冬天|年)")
# D11：B 线认知（**主体限定** —— 只收「她 ＋ 认知动词」；泛指主体不判）。
B_COGNITION_PHRASES = (
    "她懂了", "她明白", "她听懂了", "她听明白", "她认出了", "她知道了",
    "她终于明白", "她以为", "她觉得", "她猜", "她看出",
)
# D11：B 线干预（**主体限定** —— 只收「她 ＋ 干预动作」）。
B_INTERVENTION_PHRASES = (
    "她伸手", "她推", "她喊", "她拦住", "她拦", "她走近", "她进门", "她跨进",
)
# D11：评价语（**落在人身上**的判断 → 全章 0；「他做成了那件东西」合法）。
# ⚠️ **按搭配判**：只判「他／她 ＋ 能力评价」，不裸锁「学会／手艺好」。
EVALUATION_RE = re.compile(
    r"(?:他|她)(?:学(?:会|成|习)|成了?师傅|成了?行家|手艺(?:好|高|精|准)"
    r"|是(?:个)?(?:老师傅|行家|好手)|本事(?:大|好))"
)

# ── §5.2「结果陈述」≤2（B 线 · **跨切片累加** · 落点必须是**一件东西的状态**）──
# D11：她**能**看出「东西好了」，**看不出**「他懂不懂」→ 允许结果、禁评价。
# 口径：只收**物**的状态（成了／好了／被拿走了）→ **落在人身上的**由下面的 EVALUATION_RE 拦。
RESULT_TOKENS = ("成了", "好了", "被拿走了")
RESULT_MAX = 2

# ── bline_rules `:23`：誓言语汇 ─────────────────────────────────────────
OATH_WORDS = br.REDLINE_WORDS                # ("永远", "永不", "一辈子", "到死")

# ── D8：白布 0 · 誓言原句 0 · 指代式提及（B 线 ≤1）──────────────────────
WHITE_CLOTH = "白布"
WHITE_CLOTH_MAX = 0
OATH_SENTENCE = "我会为你复仇"
OATH_SENTENCE_MAX = 0
# ⚠️ **指代式按「句式族」数，不按一个字面串**（写成「他说过的那句话」也计 —— 只认字面会漏＝假绿）。
#    正则覆盖一族变体（说／讲／提 ＋ 过 ＋ 的 ＋ 那 ＋ 一 ＋ 句）。
#    ⚠️ **不扩到「说了一句」「那件事」**：那不是「那句（誓言）」的指代 → 扩了会罚合格稿。
REFERENCE_RE = re.compile(r"(?:说|讲|提)(?:过)?(?:的)?那(?:一)?句")
REFERENCE_B_MAX = 1

# ── 复审方留痕 (c)（2026-12-10 A1 复核）→「孤立字母串」＝配方/原理的形状 ─────
# A1 正文 L61「C，H，O，N，我都念得出」＝四个**单字母**逐个列出 → 复审判不红（不是配方），
# 但判「全篇离『不写配方／原理』最近的一处」→ **后续场次不得再用这个形状**。
# ⚠️ **它必须落在仓库侧脚本里**（R48／R51：规则只活在复核记录里 → 到阶段 3／v1.0 就没人守）。
# 口径：
#   · 「孤立字母串」＝**单个大写拉丁字母**逐个以「、／，／空格」分隔（≥2 个）——
#     **不含**「CHON」这种连写（那是单词，不是字母表），也不含「AI」这种缩写。
#   · **额度 1 次，已被 A1 用掉** → 余下五场 0 次（与 ch10 白布 ≤1／手艺词合计 ≤3 同款「封顶」体例）。
#   · **A1 逐场豁免**（它是已认可交付的落点本身；§八之五 A1 行已销账）——
#     豁免写成**显式名单**，不是「扫全文再特判」→ 判据作用域一眼看得见。
LATIN_RUN_RE = re.compile(r"(?<![A-Za-z0-9])[A-Z](?:[，,、\s]+[A-Z])+(?![A-Za-z0-9])")
LATIN_RUN_MAX_TOTAL = 1                    # 全章合计上限（A1 已用满）
LATIN_RUN_EXEMPT_SCENES = ("A1",)          # 逐场豁免（A1＝已认可的落点）


def _count_latin_runs(body):
    """数「孤立字母串」的条数（**串**，不是字母个数）。"""
    return len(LATIN_RUN_RE.findall(body))


def _scene_id(title):
    """从切片标题／标签取场号 → `A1`／`B3`；取不到返回空串。

    ⚠️ **两种来源都要认**：
      · `check.py` 传的是标题行文本 ——「A1 · 补的一页（周睿视角，2026）」
      · `chapter_checks.py` 传的是标签 ——「ch11-A1.md·A1 · 补的一页（…）」
      → 只认行首会把整章聚合口径里的 A1 **误判成未豁免**（→ 已认可的 A1 被自己的门禁判红）。
    """
    if not title:
        return ""
    m = re.search(r"([AB]\d+)(?![0-9])", str(title))
    return m.group(1) if m else ""


def _count_reference(body):
    """B 线「指代式提及」次数（句式族口径 · 见 REFERENCE_RE 的注释）。"""
    return len(REFERENCE_RE.findall(body))


def _body_no_head(body):
    """去掉**首行小节标题行**（`## B1 · …`）后的正文 —— **与 `tracks/check.py` 的 YEAR 扫描同口径**。

    为什么年份要跳过标题行（2026-12-09 主编实测 · 预演事故）：
    `slice_bodies()` 返回的 body **含标题行**，而标题行是**场次标签**（A 线「（周睿视角，2026）」
    ／B 线「（晓晓视角，时间模糊）」）—— 它是**元信息**，不是正文。
    `check.py` 自己的 YEAR 扫描用的是 `body_no_head`（**跳过标题行**）→ 两处口径必须一致，
    否则 ch11 的 B 线年份规则会**在每一个合规的 B 切片上误红**（标题里带年份）。
    ⚠️ **只对「年份」这一族用本口径**：林默／三十／跨度等**「全章不得出现」**的族**仍扫全 body
    （含标题行）** —— 轨道的「切片标题亦不得含」是明写的（§九之二 第一条立轨教训）。
    """
    if body.startswith("## "):
        nl = body.find("\n")
        return body if nl == -1 else body[nl + 1:]
    return body


def _require_body(body):
    """逐场判据只收**正文段字符串**（传场景列表会 list.count(tuple) 恒 0 → 假绿）。"""
    if not isinstance(body, str):
        raise TypeError(
            "ch11 逐场判据只收**正文段字符串**；整章聚合请用 chapter_hits(scenes)。"
            f"（收到 {type(body).__name__}）"
        )


def _modern_items():
    """复用 `tracks/check.py` 的 B 线现代物黑名单（单一来源）。

    惰性 import：check.py 在模块顶部 import 本文件并注册 CHAPTER_RULES；
    若这里也顶层 import check，会形成循环。函数调用发生在两个模块都加载完之后，
    因此安全。
    """
    import check as ck  # noqa: WPS433 —— 惰性 import 只为拿 B_FORBIDDEN
    return tuple(ck.B_FORBIDDEN)


def _scan_all_zero(errs, body, words, label, is_b=None, scope_b=False):
    """全章 0 类词表：逐词计数并报错；scope_b=True 时只查 B 线。"""
    if scope_b and not is_b:
        return
    line = "B 线" if scope_b else "全章"
    for w in words:
        n = body.count(w)
        if n:
            errs.append(f"{label}：{line}出现「{w}」×{n}（{label} 要求 0 次）")


def ch11_hits(body, is_b=True, title=None):
    """查 ch11 章级红线（**单场**口径），返回 (errors, warns)（空＝通过）。

    title：切片标题；传了才额外查标题里的 D5／D2 词（正文段本身已含标题行，
           check.py 的调用会重复覆盖，但重复报错不影响判定）。
    """
    _require_body(body)
    if not ENABLED:
        return [], []
    errs, warns = [], []

    # ① D3 林默（全章 0）
    _scan_all_zero(errs, body, FORBIDDEN_NAMES, "D3")

    # ② D5 三十年前／三十（全章 0）＋ 其它推算写法
    for w in (SPAN_PHRASE, THIRTY_WORD):
        n = body.count(w)
        if n:
            errs.append(f"D5：出现「{w}」×{n}（ch11 全章 0 次）")
    if title and (SPAN_PHRASE in str(title) or THIRTY_WORD in str(title)):
        errs.append("D5：切片标题含「三十」（ch11 标题亦不得含）")
    for m in OTHER_SPAN_RE.finditer(body):
        frag = body[max(0, m.start() - 6):m.end() + 8].replace("\n", " ")
        errs.append(f"D5：出现年数推算写法「{m.group(0)}」（ch11 全章 0 次）→ …{frag}…")

    # ③ D7 「X，不成立」型句法（全章 0）
    for m in NOT_ESTABLISHED_RE.finditer(body):
        frag = m.group(0).replace("\n", " ")
        errs.append(f"D7：出现「X，不成立」型句法「{frag}」（ch9 已用 · ch11 全章 0 次）")

    # ④ D12 复仇（A ≤1／B 0）· 同义 0
    r = body.count(REVENGE_WORD)
    if is_b:
        if r > REVENGE_B_MAX:
            errs.append(f"D12：B 线出现「{REVENGE_WORD}」×{r}（B 线 0 次）")
    elif r > REVENGE_A_MAX:
        errs.append(f"D12：A 线出现「{REVENGE_WORD}」×{r}（整章至多 {REVENGE_A_MAX} 次）")
    _scan_all_zero(errs, body, REVENGE_SYNONYMS, "D12")

    # ⑤ D10 学科词（只查 B 线）＋ 手艺词（只查 B 线）
    if is_b:
        for w in SUBJECT_WORDS:
            n = body.count(w)
            if n > SUBJECT_B_MAX:
                errs.append(f"D10：B 线出现「{w}」×{n}（至多 {SUBJECT_B_MAX} 次）")

    # ⑥ D2 机关类：A 线解禁（不拦）· B 线 0 · 「定时」全章 0
    _scan_all_zero(errs, body, TIMED_WORDS, "D2")
    _scan_all_zero(errs, body, MACHINERY_WORDS, "D2", is_b=is_b, scope_b=True)

    # ⑦ D1／plan `:82`：胸针／蝉蜕全章 0 ＋ §5.1「章名」十七年／十七 全章 0
    _scan_all_zero(errs, body, BROOCH_WORDS, "plan:82")
    _scan_all_zero(errs, body, SEVENTEEN_WORDS, "§5.1")
    if title and any(w in str(title) for w in SEVENTEEN_WORDS):
        errs.append("§5.1：切片标题含「十七」（ch11 标题亦不得含）")

    # ⑧ D9 墓地类全章 0
    _scan_all_zero(errs, body, GRAVE_WORDS, "D9")

    # ⑨ D1／plan `:76`：死因定性词 ＋ 病名全章 0
    _scan_all_zero(errs, body, VERDICT_WORDS, "plan:76")

    # ⑩ D4：权属动词**B 线** 0 · 铺名 B 线 0
    #    ⚠️ 作用域＝B 线（§5.1「权属动词（B 线）」）→ **A 线不拦**（A 线读工商登记 · 合法）。
    if is_b:
        for m in PROPERTY_RE.finditer(body):
            frag = m.group(0).replace("\n", " ")
            errs.append(f"D4：B 线出现权属动词「{frag}」（铺子的权属源未给 · B 线 0 次）")
        _scan_all_zero(errs, body, PROPERTY_LITERAL, "D4")
    _scan_all_zero(errs, body, (SHOP_NAME,), "D4", is_b=is_b, scope_b=True)

    # ⑪ D11 认知／干预（B 线 · 主体限定）＋ 评价语（全章 · 按搭配判）
    _scan_all_zero(errs, body, B_COGNITION_PHRASES, "D11", is_b=is_b, scope_b=True)
    _scan_all_zero(errs, body, B_INTERVENTION_PHRASES, "D11", is_b=is_b, scope_b=True)
    for m in EVALUATION_RE.finditer(body):
        frag = m.group(0).replace("\n", " ")
        errs.append(f"D11：出现评价语「{frag}」（结果只能落在**物**上 · 不得落在人身上）")

    # ⑫ D5／D10：B 线年份／岁数／复数／序数
    if is_b:
        # ⚠️ **年份这一族跳过标题行**（见 `_body_no_head` 的注释）—— 标题是场次标签，不是正文。
        _b_nh = _body_no_head(body)
        for m in B_YEAR_ARABIC_RE.finditer(_b_nh):
            errs.append(f"plan:57：B 线出现阿拉伯年份「{m.group(0)}」（B 线 0 次）")
        for m in B_YEAR_HANZI_RE.finditer(_b_nh):
            errs.append(f"plan:57：B 线出现汉字年份「{m.group(0)}」（B 线 0 次）")
        _scan_all_zero(errs, body, B_AGE_WORDS, "plan:57", is_b=is_b, scope_b=True)
        for m in B_PLURAL_SPAN_RE.finditer(body):
            frag = m.group(0).replace("\n", " ")
            errs.append(f"D5：B 线出现含数词的复数「{frag}」（B 线 0 次）")
        for m in B_ORDINAL_RE.finditer(body):
            frag = m.group(0).replace("\n", " ")
            errs.append(f"D5：B 线出现序数「{frag}」（D5 禁序数 · B 线 0 次）")

    # ⑬ bline_rules `:23`：誓言语汇（全章 0）· 誓言原句 0 · 指代式（B ≤1）
    _scan_all_zero(errs, body, OATH_WORDS, "bline:23")
    n = body.count(OATH_SENTENCE)
    if n > OATH_SENTENCE_MAX:
        errs.append(f"D8：出现誓言原句「{OATH_SENTENCE}」×{n}（全章 0 次）")
    if is_b:
        n = _count_reference(body)
        if n > REFERENCE_B_MAX:
            errs.append(
                f"D8：B 线出现指代式提及（「他说过的那一句」族）×{n}"
                f"（整章至多 {REFERENCE_B_MAX} 次）"
            )

    # ⑭ plan `:57`：B 线现代物 0
    _scan_all_zero(errs, body, _modern_items(), "plan:57", is_b=is_b, scope_b=True)

    # ⑮ D8：白布全章 0
    n = body.count(WHITE_CLOTH)
    if n > WHITE_CLOTH_MAX:
        errs.append(f"D8：出现「{WHITE_CLOTH}」×{n}（全章 {WHITE_CLOTH_MAX} 次）")

    # ⑯ 复审方留痕 (c)：「孤立字母串」（A1 已用满额度 · 余下五场 0 次）
    #    ⚠️ **逐场豁免 A1**（已认可交付的落点本身）—— 豁免名单是显式的，不靠事后特判。
    sid = _scene_id(title)
    if sid not in LATIN_RUN_EXEMPT_SCENES:
        runs = _count_latin_runs(body)
        if runs:
            frag = LATIN_RUN_RE.findall(body)[0]
            errs.append(
                f"留痕(c)：{sid or '本场'} 出现「孤立字母串」×{runs}（如「{frag}」）"
                f"（A1 已用满额度 · 余下五场 0 次 —— 单个字母逐个列出＝配方/原理的形状）"
            )

    return errs, warns


def scene_hits(body, title=None, is_b=True):
    """统一入口（`tracks/check.py` 的章级注册表用）：逐场口径，等价于 `ch11_hits`。"""
    return ch11_hits(body, is_b=is_b, title=title)


def chapter_hits(scenes):
    """**整章**聚合（跨切片累加）——返回 (errors, warns)。

    scenes：[(标签, 正文段, 是否 B 线), ...]（只放**正文段**，写作说明行不得计入）。

    整章口径：D12「复仇」A ≤1 · B 0；D10 学科词各 ≤1 · 手艺词各 ≤1 且**全章合计 ≤3**；
    D8 指代式 B ≤1；其余 0 次判据逐场即判。跨场累加是必需的：A1 一次＋A3 一次，
    单场全绿、整章却超限。
    """
    if scenes is None or isinstance(scenes, str):
        raise TypeError(
            "chapter_hits(scenes) 收 [(标签, 正文段, 是否 B 线), ...]；"
            f"你传的是 {type(scenes).__name__}（字符串/None 请改传场景列表）"
        )
    if not ENABLED:
        return [], []
    for item in scenes:
        if not (isinstance(item, (tuple, list)) and len(item) == 3 and isinstance(item[1], str)):
            raise TypeError(
                "chapter_hits(scenes) 收 [(标签, 正文段, 是否 B 线), ...]；"
                f"收到不合式的项：{item!r}"
            )

    errs, warns = [], []
    a_revenge = b_revenge = 0
    b_subject = {"机械": 0, "化学": 0}
    b_craft = {w: 0 for w in CRAFT_WORDS}
    b_craft_total = 0
    b_reference = 0
    b_result = 0
    a_where, b_where = [], []
    subj_where, craft_where, ref_where, result_where = [], [], [], []
    latin_total = 0
    latin_where = []

    for label, body, is_b in scenes:
        # ⚠️ **把标签当 title 传下去** —— 逐场豁免名单靠场号认人（`ch11-A1.md·A1 · …`）
        #    → 不传则 A1 在整章口径里失去豁免 → 已认可的交付被自己的门禁判红。
        e, w = ch11_hits(body, is_b=is_b, title=label)
        errs.extend(f"{label}：{m}" for m in e)
        warns.extend(f"{label}：{m}" for m in w)

        # 整章累加：孤立字母串（全章 ≤1 · A1 已用满）
        n_lr = _count_latin_runs(body)
        if n_lr:
            latin_total += n_lr
            latin_where.append(f"{label}×{n_lr}")

        # 整章累加项（不在逐场里报 A 线超限／B 线跨场超限）
        r = body.count(REVENGE_WORD)
        if is_b:
            b_revenge += r
            if r:
                b_where.append(f"{label}×{r}")
        else:
            a_revenge += r
            if r:
                a_where.append(f"{label}×{r}")
        if is_b:
            for sw in SUBJECT_WORDS:
                n = body.count(sw)
                if n:
                    b_subject[sw] += n
                    subj_where.append(f"{sw}@{label}×{n}")
            for cw in CRAFT_WORDS:
                n = body.count(cw)
                if n:
                    b_craft[cw] += n
                    b_craft_total += n
                    craft_where.append(f"{cw}@{label}×{n}")
            n = _count_reference(body)
            if n:
                b_reference += n
                ref_where.append(f"{label}×{n}")
            for tok in RESULT_TOKENS:
                n = body.count(tok)
                if n:
                    b_result += n
                    result_where.append(f"{tok}@{label}×{n}")

    if a_revenge > REVENGE_A_MAX:
        errs.append(
            f"D12：整章 A 线「{REVENGE_WORD}」×{a_revenge}"
            f"（至多 {REVENGE_A_MAX} 次）→ 出现在 {'、'.join(a_where)}"
        )
    if b_revenge > REVENGE_B_MAX:
        errs.append(
            f"D12：整章 B 线「{REVENGE_WORD}」×{b_revenge}"
            f"（B 线 0 次）→ 出现在 {'、'.join(b_where)}"
        )
    for sw in SUBJECT_WORDS:
        if b_subject[sw] > SUBJECT_B_MAX:
            errs.append(
                f"D10：整章 B 线「{sw}」×{b_subject[sw]}"
                f"（至多 {SUBJECT_B_MAX} 次）→ 出现在 {'、'.join(subj_where)}"
            )
    for cw in CRAFT_WORDS:
        if b_craft[cw] > CRAFT_MAX_EACH:
            errs.append(
                f"D10：整章 B 线手艺词「{cw}」×{b_craft[cw]}"
                f"（每词至多 {CRAFT_MAX_EACH} 次）→ 出现在 {'、'.join(craft_where)}"
            )
    if b_craft_total > CRAFT_MAX_TOTAL:
        errs.append(
            f"D10：整章 B 线手艺词合计 ×{b_craft_total}"
            f"（至多 {CRAFT_MAX_TOTAL} 次）→ 出现在 {'、'.join(craft_where)}"
        )
    if b_reference > REFERENCE_B_MAX:
        errs.append(
            f"D8：整章 B 线指代式提及（「他说过的那一句」族）×{b_reference}"
            f"（至多 {REFERENCE_B_MAX} 次）→ 出现在 {'、'.join(ref_where)}"
        )
    if b_result > RESULT_MAX:
        errs.append(
            f"D11：整章 B 线结果陈述（物：{'／'.join(RESULT_TOKENS)}）×{b_result}"
            f"（至多 {RESULT_MAX} 次）→ 出现在 {'、'.join(result_where)}"
        )
    if latin_total > LATIN_RUN_MAX_TOTAL:
        errs.append(
            f"留痕(c)：整章「孤立字母串」×{latin_total}"
            f"（全章至多 {LATIN_RUN_MAX_TOTAL} 次 · A1 已用满）→ 出现在 {'、'.join(latin_where)}"
        )
    return errs, warns


# ── 整章判据的自测用例（`tracks/chapter_checks.py --selftest` 用）──────────────
# 结构：(名称, [(标签, 正文, 是否 B 线), ...], 应当报错)
SELFTEST_CASES = [
    # D3
    ("跨切片·「林默」A／B 各 1 次 → 必须红（全章 0）",
     [("ch11-A2.md·A2", "　林默站在门口。", False),
      ("ch11-B1.md·B1", "　林默没有来。", True)], True),
    # D5
    ("A 线「三十年前」1 次 → 必须红（全章 0）",
     [("ch11-A1.md·A1", "　那是三十年前的事。", False)], True),
    ("A 线「三十多岁」→ 必须红（「三十」也锁 0）",
     [("ch11-A1.md·A1", "　一个三十多岁的男人。", False)], True),
    ("B 线「第三个冬天」→ 必须红（D5 禁序数）",
     [("ch11-B1.md·B1", "　第三个冬天过去。", True)], True),
    ("B 线「那几年」→ 必须红（含数词的复数 0）",
     [("ch11-B1.md·B1", "　那几年她不在。", True)], True),
    ("A 线「1996 年」→ 必须绿（A 线可写档案年份）",
     [("ch11-A1.md·A1", "　1996 年那一卷卷宗。", False)], False),
    ("B 线「1996 年」→ 必须红（B 线年份 0）",
     [("ch11-B1.md·B1", "　1996 年的冬天。", True)], True),
    # D7
    ("出现「情杀，不成立」型句法 → 必须红（D7）",
     [("ch11-A3.md·A3", "　情杀，不成立。", False)], True),
    # D12
    ("A 线「复仇」1 次 → 必须绿（A ≤1）",
     [("ch11-A3.md·A3", "　他在纸上写下复仇两个字。", False)], False),
    ("A 线「复仇」1＋1 次 → 必须红（整章 ≤1）",
     [("ch11-A1.md·A1", "　像是复仇。", False),
      ("ch11-A3.md·A3", "　复仇两个字。", False)], True),
    ("B 线「复仇」1 次 → 必须红（B 线 0）",
     [("ch11-B3.md·B3", "　他说过复仇。", True)], True),
    ("出现「报仇」→ 必须红（同义 0）",
     [("ch11-A2.md·A2", "　他要报仇。", False)], True),
    # D10
    ("B 线「机械」1 次 → 必须绿（B ≤1）",
     [("ch11-B1.md·B1", "　她听见有人说起机械两个字。", True)], False),
    ("B 线「机械」1＋1 次 → 必须红（整章 ≤1）",
     [("ch11-B1.md·B1", "　机械。", True),
      ("ch11-B2.md·B2", "　机械。", True)], True),
    ("B 线手艺词「锉」1 次 → 必须绿（每词 ≤1）",
     [("ch11-B2.md·B2", "　他拿起那把锉。", True)], False),
    ("B 线手艺词 4 次（锉×2＋齿轮＋擒纵）→ 必须红（合计 ≤3）",
     [("ch11-B1.md·B1", "　锉。", True),
      ("ch11-B2.md·B2", "　锉。齿轮。", True),
      ("ch11-B3.md·B3", "　擒纵。", True)], True),
    ("A 线「机械」1 次 → 必须绿（只查 B 线）",
     [("ch11-A1.md·A1", "　机械。", False)], False),
    # D2
    ("A 线「机关」1 次 → 必须绿（A 线解禁 · 本章题眼）",
     [("ch11-A3.md·A3", "　这是个机关。", False)], False),
    ("A 线「延时」1 次 → 必须绿（A 线解禁）",
     [("ch11-A3.md·A3", "　延时释放。", False)], False),
    ("A 线「密室」1 次 → 必须绿（A 线解禁）",
     [("ch11-A1.md·A1", "　密室。", False)], False),
    ("B 线「机关」1 次 → 必须红（B 线 0）",
     [("ch11-B1.md·B1", "　像个机关。", True)], True),
    ("A 线「定时」1 次 → 必须红（D2 · 定时全章 0）",
     [("ch11-A3.md·A3", "　它是定时的。", False)], True),
    ("B 线「延时」1 次 → 必须红（B 线 0）",
     [("ch11-B2.md·B2", "　延时。", True)], True),
    # plan:82
    ("出现「胸针」→ 必须红（ch15 才署名）",
     [("ch11-A1.md·A1", "　桌上放着一枚胸针。", False)], True),
    # D9
    ("出现「鲜花」→ 必须红（ch12 的第一次）",
     [("ch11-B2.md·B2", "　墓前有鲜花。", True)], True),
    # plan:76
    ("出现「病故」→ 必须红（不得写死因定性）",
     [("ch11-A1.md·A1", "　那一栏写着病故。", False)], True),
    ("出现具体病名「肺癌」→ 必须红",
     [("ch11-A1.md·A1", "　诊断书上写着肺癌。", False)], True),
    # D4
    ("出现权属动词「他接手了那间铺子」→ 必须红（源未给）",
     [("ch11-B3.md·B3", "　他接手了那间铺子。", True)], True),
    ("出现「他买下过一只表」→ 必须绿（权属动词按搭配判）",
     [("ch11-B2.md·B2", "　他买下过一只旧表。", True)], False),
    ("B 线出现铺名「默记钟表」→ 必须红（2026 的纸面 · 归 A 线）",
     [("ch11-B1.md·B1", "　默记钟表开着门。", True)], True),
    ("A 线出现铺名「默记钟表」→ 必须绿（工商登记那一栏）",
     [("ch11-A3.md·A3", "　法人栏上是默记钟表。", False)], False),
    # D11
    ("B 线「她懂了」→ 必须红（D11 认知 0）",
     [("ch11-B2.md·B2", "　她懂了。", True)], True),
    ("B 线「人还以为它在」→ 必须绿（泛指主体 · 非她的认知）",
     [("ch11-B3.md·B3", "　久到听不见的时候，人还以为它在。", True)], False),
    ("B 线「她伸手」→ 必须红（D11 干预 0）",
     [("ch11-B2.md·B2", "　她伸手去够。", True)], True),
    ("B 线「他做成了那件东西」→ 必须绿（结果落在物上）",
     [("ch11-B2.md·B2", "　他做成了那件东西。", True)], False),
    ("B 线「他学成了」→ 必须红（评价语落在人身上）",
     [("ch11-B2.md·B2", "　他学成了。", True)], True),
    ("B 线「他手艺好」→ 必须红（评价语）",
     [("ch11-B3.md·B3", "　他手艺好。", True)], True),
    # plan:57 现代物
    ("B 线「手机」→ 必须红（现代物 0）",
     [("ch11-B1.md·B1", "　桌上有一部手机。", True)], True),
    # bline:23
    ("出现「永远」→ 必须红（誓言语汇全章 0）",
     [("ch11-A1.md·A1", "　永远。", False)], True),
    # D8
    ("出现「白布」→ 必须红（全章 0）",
     [("ch11-B1.md·B1", "　走廊里一块白布。", True)], True),
    ("出现誓言原句「我会为你复仇」→ 必须红",
     [("ch11-B3.md·B3", "　「我会为你复仇。」", True)], True),
    ("B 线「他说过的那一句」1 次 → 必须绿（≤1）",
     [("ch11-B3.md·B3", "　他说过的那一句还在。", True)], False),
    ("B 线「他说过的那一句」1＋1 次 → 必须红（整章 ≤1）",
     [("ch11-B1.md·B1", "　他说过的那一句。", True),
      ("ch11-B3.md·B3", "　他说过的那一句。", True)], True),
    # §5.1「章名」十七年／十七 全章 0
    ("A 线「十七年」1 次 → 必须红（ch19 金句的燃料）",
     [("ch11-A2.md·A2", "　那是十七年前的事。", False)], True),
    ("B 线「十七」1 次 → 必须红",
     [("ch11-B1.md·B1", "　十七个零件。", True)], True),
    # §5.2 结果陈述 ≤2（B 线 · 跨切片累加）
    ("B 线结果陈述 1 次 → 必须绿（≤2）",
     [("ch11-B2.md·B2", "　那件东西做好了。", True)], False),
    ("B 线结果陈述 2 次 → 必须绿（≤2）",
     [("ch11-B2.md·B2", "　那件东西做好了。", True),
      ("ch11-B3.md·B3", "　活做成了。", True)], False),
    ("B 线结果陈述 3 次 → 必须红（跨切片累加）",
     [("ch11-B1.md·B1", "　那件东西做好了。", True),
      ("ch11-B2.md·B2", "　活做成了。", True),
      ("ch11-B3.md·B3", "　它被拿走了。", True)], True),
    ("A 线结果陈述 3 次 → 必须绿（只查 B 线）",
     [("ch11-A1.md·A1", "　报告上的东西做好了。", False),
      ("ch11-A2.md·A2", "　活做成了。", False),
      ("ch11-A3.md·A3", "　它被拿走了。", False)], False),
    # §5.1「权属动词（B 线）」作用域
    ("A 线「他家的铺子」→ 必须绿（作用域＝B 线）",
     [("ch11-A3.md·A3", "　他家的铺子在工商登记上。", False)], False),
    ("B 线「他家的铺子」→ 必须红（B 线 0）",
     [("ch11-B1.md·B1", "　他家的铺子开着门。", True)], True),
    ("B 线「接手了那间铺子」→ 必须红（B 线 权属动词 0）",
     [("ch11-B3.md·B3", "　他接手了那间铺子。", True)], True),
    # 软跨度不升格
    ("B 线「好多年」→ 必须绿（span_rules 定为软跨度 · 本章不升格）",
     [("ch11-B1.md·B1", "　好多年了。", True)], False),
    ("B 线「那几年」→ 必须红（§5.1 明列）",
     [("ch11-B1.md·B1", "　那几年她不在。", True)], True),
    # 标题行 vs 正文（口径校准：年份只查正文，不查场次标签）
    ("B 线**标题**带 2026（场次标签）→ 必须绿（年份只查正文）",
     [("ch11-B1.md·B1", "## B1 · 做活（晓晓视角，时间模糊）\n\n　街上有光。", True)], False),
    ("B 线**正文**带 2026 → 必须红（年份查正文）",
     [("ch11-B1.md·B1", "## B1 · 做活（晓晓视角，时间模糊）\n\n　1996 年的冬天。", True)], True),
    ("B 线**标题**带「林默」→ 必须红（明名族连标题一起扫）",
     [("ch11-B1.md·B1", "## B1 · 做活（林默，时间模糊）\n\n　街上有光。", True)], True),
    # 干净
    ("干净章 → 必须绿",
     [("ch11-A1.md·A1", "　他把那一页翻过去。", False),
      ("ch11-B1.md·B1", "　门开着，街上有光。", True)], False),
]


# ── 旧（坏的）判据，供 gate_selftest.py --prove 用 ─────────────────────────
BROKEN_ENABLED = False
