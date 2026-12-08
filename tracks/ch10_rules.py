#!/usr/bin/env python3
"""ch10 章级判据（2026-12-05 立轨 · 主编裁决 D1–D12 ＋ plan 硬约束）。

**为什么单独一个文件**：ch10 是「排除式判断」落地的一章（周睿从纸面排除「情」，
不指认任何人），它的额度与 ch9 **各自独立**（D3 ⑥：章与章的额度不跨章继承）。
写进共享脚本的通用分支会误伤别的章 → 独立成文件，**按章注册**（`check.py` /
`chapter_checks.py` 各加一行）。

**判据清单（全部来自 `tracks/ch10-daily.md` §八之二 D1–D12 ＋ §五 防漏规则）**：
  ① D1  「林默」全章 0（A／B 均 0；只写「他」＋身体＋手）。
  ② D2  「三十年前」全章 0；「三十」全章 0；其它年数推算写法 0。
         ⚠️ `tracks/span_rules.py` **不为 ch10 加白名单**（D2 明令）——
         本文件把「三十」也锁 0（span_rules 会放行「三十多岁」这类年龄，
         ch10 连年龄写法都不用）。
  ③ D3  「复仇」A 线整章 ≤1 · B 线 0；「报仇／偿命／讨回来」全章 0；
         「X，不成立」型句法全章 0（ch9 已用，ch10 A3 必须换句法）。
  ④ D5  「机械」「化学」各 ≤1，**只查 B 线**（只作「听来的词」）。
  ⑤ D6  「机关／延时／定时／密室」全章 0（ch11 的地盘）。
  ⑥ D7  「十七年／十七」全章 0（ch19 金句的伏笔，正文先用就废了）。
  ⑦ plan `:82`  胸针／蝉蜕全章 0（ch15 才署名）。
  ⑧ D12 墓地类（坟／墓／碑／殡仪／骨灰／火化／公墓／鲜花／祭拜／忌日）全章 0。
  ⑨ plan `:76`  死因定性词（病故／意外／他杀／被害／凶手／谋杀）＋具体病名全章 0。
         ⚠️ 词表**从 `tracks/ch9_rules.py` import**（单一来源，不另抄一份）。
  ⑩ plan `:57`  B 线年份（阿拉伯四位年／汉字年份）0；B 线岁数变化（多大／多少岁／
         老了……）0；B 线认知词（她懂了／她明白／她听懂了／她认出了／她知道了）0；
         B 线干预动作（她伸手／她推／她喊／她拦住）0（D11）。
  ⑪ bline_rules `:23`  誓言语汇（永远／永不／一辈子／到死）全章 0
         ＋ D10 誓言原句「我会为你复仇」全章 0；指代式提及（「他说过的那一句」**句式族**）**B 线 ≤1**。
  ⑫ D10 「白布」全章 0（ch9 已用尽）。
  ⑬ plan `:57`  B 线现代物（手机／网络／品牌）0 —— **复用 `tracks/check.py` 的
         `B_FORBIDDEN`**（惰性 import，避免与 check.py 的注册表形成循环）。

**纪律**：
- 「≤N」用 `>` 判（整章聚合时跨切片累加）；「＝0」用 `in`／`count > 0` 判。
- 作用域不得大于被量的事实：学科词、年份、岁数、认知、干预、现代物**只查 B 线**；
  「复仇」只在 A 线有额度，B 线 0。
- 整章口径（复仇／机械／化学／指代）必须在 `chapter_hits()` 跨场累加 ——
  作者跨六天写六场、每场各写一次时，单场门禁全绿、整章却超限（ch8／ch9 同款教训）。
- `ENABLED` 开关供 `gate_selftest.py --prove`／`chapter_checks.py --prove` 使用：
  置 False＝「不查」的坏判据 → 整套用例必须变红。

**保守声明**：死因病名只是常见网，**不是完备判据**；语义层仍由主编逐场核。
"""

import re

import bline_rules as br  # noqa: E402  —— 誓言语汇单一来源
import ch9_rules as ch9r  # noqa: E402  —— 死因词／病名／禁名单一来源

ENABLED = True

# 章级整章判据的一行说明（`tracks/chapter_checks.py` 的表头用；不参与判定）
CHAPTER_CHECK_SUMMARY = "D2／D3／D5／D10 跨切片累加 · D1／D6／D7／D12 整章扫"

# ── D1：全章不得出现的人名 ────────────────────────────────────────────────
FORBIDDEN_NAMES = ch9r.FORBIDDEN_NAMES       # ("林默",) —— 单一来源

# ── D2：「三十年前」／「三十」全章 0（span_rules 不为 ch10 加白名单）────────
SPAN_PHRASE = "三十年前"
THIRTY_WORD = "三十"
SPAN_MAX = 0
# 其它年数推算写法（与 span_rules 同族，但 ch10 全章 0）：三十年整／快三十年／
# 二十九年／多少年……（「三十」已被上面的裸词锁死，这里只补非「三十」写法）。
# ⚠️ **不含具体年份数字**（1996／1997 是 A 线纸面的档案日期，D8 要求可写）；
# B 线的年份由下面的 `B_YEAR_*` 单独锁 0。
OTHER_SPAN_RE = re.compile(
    r"二十九年|多少年|三十[多几余来][一二三四五六七八九十]{0,2}[年载]"
)

# ── D3：复仇额度 ＋ 同义 ＋ 换句法 ────────────────────────────────────────
REVENGE_WORD = "复仇"
REVENGE_A_MAX = 1          # A 线整章 ≤1
REVENGE_B_MAX = 0          # B 线 0
REVENGE_SYNONYMS = ("报仇", "偿命", "讨回来")
# 「X，不成立」型句法（ch9 A3 已用 → ch10 A3 必须换句法）。
# 兼容全角／半角逗号；窗口 1–24 字，不含句末标点与换行。
NOT_ESTABLISHED_RE = re.compile(r"[^。！？；\n]{1,24}[，,]\s*不成立")

# ── D5：学科词（只查 B 线，各 ≤1；只作「听来的词」）────────────────────────
SUBJECT_WORDS = ("机械", "化学")
SUBJECT_B_MAX = 1

# ── D6：机关类（全章 0；ch11 的地盘）──────────────────────────────────────
MACHINERY_WORDS = ("机关", "延时", "定时", "密室")

# ── D7：章名不进正文（全章 0；「蝉」可作物候，但不得与「十七」连用）────────
SEVENTEEN_WORDS = ("十七年", "十七")

# ── plan `:82`：胸针／蝉蜕全章 0（ch15 才署名）────────────────────────────
BROOCH_WORDS = ("胸针", "蝉蜕")

# ── D12：墓地类全章 0（ch12 的线索，不得预告）──────────────────────────────
GRAVE_WORDS = (
    "坟", "墓", "碑", "殡仪", "骨灰", "火化", "公墓", "鲜花", "祭拜", "忌日",
)

# ── plan `:76`：死因定性词 ＋ 具体病名（全章 0；词表单一来源）──────────────
VERDICT_WORDS = ch9r.FORBIDDEN_VERDICTS + ch9r.DISEASE_NAMES

# ── plan `:57` ＋ D11：B 线词汇纪律 ──────────────────────────────────────
# B 线年份：阿拉伯四位年（19xx／20xx）＋ 汉字年份（一九九六／二〇二六）。
B_YEAR_ARABIC_RE = re.compile(r"(?<!\d)(?:19|20)\d{2}(?!\d)")
B_YEAR_HANZI_RE = re.compile(r"(?:一八|一九|二〇|二零)[〇零一二三四五六七八九]{2}\s*年?")
# B 线岁数变化（明确年龄／变老／多少岁）——含「那几年」这类含数词复数不在此表，
# 由人工与 `B_YEAR_HANZI_RE`／下文词表兜底（机器只做网）。
B_AGE_WORDS = (
    "多大", "多少岁", "几岁", "岁数", "年龄", "老了", "变老", "老去", "上了年纪",
)
# B 线认知词（D11：她只看见、不理解）。
B_COGNITION_PHRASES = (
    # ⚠️ **主体限定**（主编 2026-12-08 21:5x 补）：只收「她 ＋ 认知动词」的形状 →
    #   泛指主体（「人」「人们」）**不是**认知违规（B3「人还以为它在」＝声音在耳朵里的延续 · 复审方判不红）
    #   → **不得裸锁「以为／想／觉得／猜」**（那会罚合格稿 · 同 4.1 ③ 的「压」）
    "她懂了", "她明白", "她听懂了", "她听明白", "她认出了", "她知道了", "她终于明白",
    "她以为", "她觉得", "她猜",
)
# B 线干预动作（D11：她无法干预任何事）。
B_INTERVENTION_PHRASES = (
    # ⚠️ **主体限定**（主编 2026-12-08 21:5x 补）：只收「她 ＋ 干预动作」的形状 →
    #   「推袖子」这类**她自己的动作**不是干预（B3「袖子推到手肘上头」＝穿袖子 · 复审方判不红）
    "她伸手", "她推", "她喊", "她拦住", "她拦", "她走近", "她进门",
)

# ── bline_rules `:23`：誓言语汇（本判据作用域＝全章，不是 bline 的 B 线）────
OATH_WORDS = br.REDLINE_WORDS                # ("永远", "永不", "一辈子", "到死")

# ── D10：白布 0 · 誓言原句 0 · 指代式提及 ≤1（B 线）────────────────────────
WHITE_CLOTH = "白布"
WHITE_CLOTH_MAX = 0
OATH_SENTENCE = "我会为你复仇"
OATH_SENTENCE_MAX = 0
# ⚠️ **指代式按「句式族」数，不按一个字面串**（2026-12-05 主编裁 · 工具侧提出后当场改）：
#    只认「他说过的那一句」→ 写成「他说过的那句话」「他讲过的那一句」就绕过去
#    → **额度会漏 ＝ 假绿**。→ 正则覆盖一族变体（说／讲／提 ＋ 过 ＋ 的 ＋ 那 ＋ 一 ＋ 句）。
#    ⚠️ **不扩到「说了一句」「那件事」**：那不是「那句（誓言）」的指代 → 扩了会罚合格稿。
REFERENCE_RE = re.compile(r"(?:说|讲|提)(?:过)?(?:的)?那(?:一)?句")
REFERENCE_B_MAX = 1


def _count_reference(body):
    """B 线「指代式提及」次数（句式族口径 · 见 REFERENCE_RE 的注释）。"""
    return len(REFERENCE_RE.findall(body))


def _require_body(body):
    """逐场判据只收**正文段字符串**（传场景列表会 list.count(tuple) 恒 0 → 假绿）。"""
    if not isinstance(body, str):
        raise TypeError(
            "ch10 逐场判据只收**正文段字符串**；整章聚合请用 chapter_hits(scenes)。"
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


def ch10_hits(body, is_b=True, title=None):
    """查 ch10 章级红线（**单场**口径），返回 (errors, warns)（空＝通过）。

    title：切片标题；传了才额外查标题里的 D2／D7 词（正文段本身已含标题行，
           check.py 的调用会重复覆盖，但重复报错不影响判定）。
    """
    _require_body(body)
    if not ENABLED:
        return [], []
    errs, warns = [], []

    # ① D1 林默（全章 0）
    _scan_all_zero(errs, body, FORBIDDEN_NAMES, "D1")

    # ② D2 三十年前／三十（全章 0）＋ 其它推算写法
    for w in (SPAN_PHRASE, THIRTY_WORD):
        n = body.count(w)
        if n:
            errs.append(f"D2：出现「{w}」×{n}（ch10 全章 0 次）")
    if title and (SPAN_PHRASE in str(title) or THIRTY_WORD in str(title)):
        errs.append(f"D2：切片标题含「三十」（ch10 标题亦不得含）")
    for m in OTHER_SPAN_RE.finditer(body):
        frag = body[max(0, m.start() - 6):m.end() + 8].replace("\n", " ")
        errs.append(f"D2：出现年数推算写法「{m.group(0)}」（ch10 全章 0 次）→ …{frag}…")

    # ③ D3 复仇（A ≤1／B 0）· 同义 0 · 「X，不成立」0
    r = body.count(REVENGE_WORD)
    if is_b:
        if r > REVENGE_B_MAX:
            errs.append(f"D3：B 线出现「{REVENGE_WORD}」×{r}（B 线 0 次）")
    elif r > REVENGE_A_MAX:
        errs.append(f"D3：A 线出现「{REVENGE_WORD}」×{r}（整章至多 {REVENGE_A_MAX} 次）")
    _scan_all_zero(errs, body, REVENGE_SYNONYMS, "D3")
    for m in NOT_ESTABLISHED_RE.finditer(body):
        frag = m.group(0).replace("\n", " ")
        errs.append(f"D3：出现「X，不成立」型句法「{frag}」（ch10 A3 必须换句法）")

    # ④ D5 机械／化学（只查 B 线，各 ≤1）
    if is_b:
        for w in SUBJECT_WORDS:
            n = body.count(w)
            if n > SUBJECT_B_MAX:
                errs.append(f"D5：B 线出现「{w}」×{n}（B 线至多 {SUBJECT_B_MAX} 次）")

    # ⑤ D6 机关类（全章 0）
    _scan_all_zero(errs, body, MACHINERY_WORDS, "D6")

    # ⑥ D7 十七年／十七（全章 0）
    _scan_all_zero(errs, body, SEVENTEEN_WORDS, "D7")
    if title and any(w in str(title) for w in SEVENTEEN_WORDS):
        errs.append("D7：切片标题含「十七」（ch10 标题亦不得含）")

    # ⑦ plan `:82` 胸针／蝉蜕（全章 0）
    _scan_all_zero(errs, body, BROOCH_WORDS, "plan:82")

    # ⑧ D12 墓地类（全章 0）
    _scan_all_zero(errs, body, GRAVE_WORDS, "D12")

    # ⑨ plan `:76` 死因定性词 ＋ 病名（全章 0）
    _scan_all_zero(errs, body, VERDICT_WORDS, "plan:76")

    # ⑩ B 线年份／岁数／认知／干预
    if is_b:
        for m in B_YEAR_ARABIC_RE.finditer(body):
            errs.append(f"plan:57：B 线出现阿拉伯年份「{m.group(0)}」（B 线 0 次）")
        for m in B_YEAR_HANZI_RE.finditer(body):
            errs.append(f"plan:57：B 线出现汉字年份「{m.group(0)}」（B 线 0 次）")
        _scan_all_zero(errs, body, B_AGE_WORDS, "plan:57", is_b=is_b, scope_b=True)
        _scan_all_zero(errs, body, B_COGNITION_PHRASES, "D11", is_b=is_b, scope_b=True)
        _scan_all_zero(errs, body, B_INTERVENTION_PHRASES, "D11", is_b=is_b, scope_b=True)
        _scan_all_zero(errs, body, _modern_items(), "plan:57", is_b=is_b, scope_b=True)

    # ⑪ 誓言语汇（全章 0）· 誓言原句（全章 0）· 指代式（B ≤1）
    _scan_all_zero(errs, body, OATH_WORDS, "bline:23")
    n = body.count(OATH_SENTENCE)
    if n > OATH_SENTENCE_MAX:
        errs.append(f"D10：出现誓言原句「{OATH_SENTENCE}」×{n}（全章 0 次）")
    if is_b:
        n = _count_reference(body)
        if n > REFERENCE_B_MAX:
            errs.append(
                f"D10：B 线出现指代式提及（「他说过的那一句」族）×{n}"
                f"（整章至多 {REFERENCE_B_MAX} 次）"
            )

    # ⑫ D10 白布（全章 0）
    n = body.count(WHITE_CLOTH)
    if n > WHITE_CLOTH_MAX:
        errs.append(f"D10：出现「{WHITE_CLOTH}」×{n}（全章 {WHITE_CLOTH_MAX} 次）")

    return errs, warns


def scene_hits(body, title=None, is_b=True):
    """统一入口（`tracks/check.py` 的章级注册表用）：逐场口径，等价于 `ch10_hits`。"""
    return ch10_hits(body, is_b=is_b, title=title)


def chapter_hits(scenes):
    """**整章**聚合（跨切片累加）——返回 (errors, warns)。

    scenes：[(标签, 正文段, 是否 B 线), ...]（只放**正文段**，写作说明行不得计入）。

    整章口径：D3「复仇」A ≤1 · B 0；D5 机械／化学 B 各 ≤1；D10 指代句 B ≤1；
    其余 0 次判据逐场即判。跨场累加是必需的：A1 一次＋A3 一次，单场全绿、整章超限。
    """
    if scenes is None or isinstance(scenes, str):
        raise TypeError(
            "chapter_hits(scenes) 收 [(标签, 正文段字符串, 是否 B 线), ...]；"
            f"你传的是 {type(scenes).__name__}（字符串/None 请改传场景列表）"
        )
    if not ENABLED:
        return [], []
    for item in scenes:
        if not (isinstance(item, (tuple, list)) and len(item) == 3 and isinstance(item[1], str)):
            raise TypeError(
                "chapter_hits(scenes) 收 [(标签, 正文段字符串, 是否 B 线), ...]；"
                f"收到不合式的项：{item!r}"
            )

    errs, warns = [], []
    a_revenge = b_machine = b_chem = b_reference = 0
    a_where, m_where, c_where, ref_where = [], [], [], []

    for label, body, is_b in scenes:
        # 逐场判据（全章 0 类 ＋ B 线禁项）
        e, w = ch10_hits(body, is_b=is_b)
        errs.extend(f"{label}：{m}" for m in e)
        warns.extend(f"{label}：{m}" for m in w)

        # 整章累加项（不在逐场里报 A 线超限／B 线跨场超限）
        r = body.count(REVENGE_WORD)
        if not is_b and r:
            a_revenge += r
            a_where.append(f"{label}×{r}")
        if is_b:
            n = body.count("机械")
            if n:
                b_machine += n
                m_where.append(f"{label}×{n}")
            n = body.count("化学")
            if n:
                b_chem += n
                c_where.append(f"{label}×{n}")
            n = _count_reference(body)
            if n:
                b_reference += n
                ref_where.append(f"{label}×{n}")

    # 逐场的 ch10_hits 已按「单场」判过；这里补整章累计口径。
    # ⚠️ 为避免重复报错，逐场时 A 线复仇单场上限＝整章上限（1），B 线机械／化学
    #    单场上限＝整章上限（1）；跨场合计超过时由下面这一段报。
    if a_revenge > REVENGE_A_MAX:
        errs.append(
            f"D3：整章 A 线「{REVENGE_WORD}」×{a_revenge}"
            f"（至多 {REVENGE_A_MAX} 次）→ 出现在 {'、'.join(a_where)}"
        )
    if b_machine > SUBJECT_B_MAX:
        errs.append(
            f"D5：整章 B 线「机械」×{b_machine}"
            f"（至多 {SUBJECT_B_MAX} 次）→ 出现在 {'、'.join(m_where)}"
        )
    if b_chem > SUBJECT_B_MAX:
        errs.append(
            f"D5：整章 B 线「化学」×{b_chem}"
            f"（至多 {SUBJECT_B_MAX} 次）→ 出现在 {'、'.join(c_where)}"
        )
    if b_reference > REFERENCE_B_MAX:
        errs.append(
            f"D10：整章 B 线指代式提及（「他说过的那一句」族）×{b_reference}"
            f"（至多 {REFERENCE_B_MAX} 次）→ 出现在 {'、'.join(ref_where)}"
        )
    return errs, warns


# ── 整章判据的自测用例（`tracks/chapter_checks.py --selftest` 用）──────────
# 结构：(名称, [(标签, 正文, 是否 B 线), ...], 应当报错)
SELFTEST_CASES = [
    # D1
    ("跨切片·「林默」A／B 各 1 次 → 必须红（全章 0）",
     [("ch10-A2.md·A2", "　林默站在门口。", False),
      ("ch10-B2.md·B2", "　林默没有来。", True)], True),
    # D2
    ("A 线「三十年前」1 次 → 必须红（全章 0）",
     [("ch10-A1.md·A1", "　那是三十年前的事。", False)], True),
    ("A 线「三十多岁」→ 必须红（「三十」也锁 0）",
     [("ch10-A1.md·A1", "　一个三十多岁的男人。", False)], True),
    ("跨切片·「三十」1＋1 次 → 必须红",
     [("ch10-A1.md·A1", "　三十。", False),
      ("ch10-A3.md·A3", "　三十。", False)], True),
    # D3
    ("A 线「复仇」1 次 → 必须绿（A ≤1）",
     [("ch10-A3.md·A3", "　他在纸上写下复仇两个字。", False)], False),
    ("A 线「复仇」1＋1 次 → 必须红（整章 ≤1）",
     [("ch10-A1.md·A1", "　像是复仇。", False),
      ("ch10-A3.md·A3", "　复仇两个字。", False)], True),
    ("B 线「复仇」1 次 → 必须红（B 线 0）",
     [("ch10-B3.md·B3", "　他说过复仇。", True)], True),
    ("出现「报仇」→ 必须红（同义 0）",
     [("ch10-A2.md·A2", "　他要报仇。", False)], True),
    ("出现「情杀，不成立」型句法 → 必须红（A3 换句法）",
     [("ch10-A3.md·A3", "　情杀，不成立。", False)], True),
    ("出现「不是情杀」→ 必须绿（允许方向①）",
     [("ch10-A3.md·A3", "　不是情杀。", False)], False),
    # D5
    ("B 线「机械」1 次 → 必须绿（B ≤1）",
     [("ch10-B1.md·B1", "　她听见有人说起机械两个字。", True)], False),
    ("B 线「机械」1＋1 次 → 必须红（整章 ≤1）",
     [("ch10-B1.md·B1", "　机械。", True),
      ("ch10-B2.md·B2", "　机械。", True)], True),
    ("B 线「化学」1 次 → 必须绿",
     [("ch10-B2.md·B2", "　有人提过化学。", True)], False),
    ("A 线「机械」1 次 → 必须绿（只查 B 线）",
     [("ch10-A1.md·A1", "　机械。", False)], False),
    # D6
    ("出现「机关」→ 必须红（ch11 的地盘）",
     [("ch10-B2.md·B2", "　像个机关。", True)], True),
    # D7
    ("出现「十七年」→ 必须红（章名不进正文）",
     [("ch10-B1.md·B1", "　十七年。", True)], True),
    # plan:82
    ("出现「胸针」→ 必须红（ch15 才署名）",
     [("ch10-A1.md·A1", "　桌上放着一枚胸针。", False)], True),
    # D12
    ("出现「鲜花」→ 必须红（ch12 的线索）",
     [("ch10-B2.md·B2", "　墓前有鲜花。", True)], True),
    # plan:76
    ("出现「病故」→ 必须红（不得写死因）",
     [("ch10-A2.md·A2", "　那一栏写着病故。", False)], True),
    ("出现具体病名「肺癌」→ 必须红",
     [("ch10-A2.md·A2", "　诊断书上写着肺癌。", False)], True),
    # plan:57 B 线
    ("B 线「1996」→ 必须红（年份 0）",
     [("ch10-B1.md·B1", "　1996 年的冬天。", True)], True),
    ("B 线「一九九六年」→ 必须红（汉字年份 0）",
     [("ch10-B1.md·B1", "　一九九六年的冬天。", True)], True),
    ("A 线「1996 年」→ 必须绿（年份只锁 B 线）",
     [("ch10-A1.md·A1", "　1996 年那一卷县报。", False)], False),
    ("B 线「多少岁」→ 必须红（岁数变化 0）",
     [("ch10-B1.md·B1", "　她不知道他多少岁了。", True)], True),
    ("B 线「她懂了」→ 必须红（D11 认知 0）",
     [("ch10-B2.md·B2", "　她懂了。", True)], True),
    ("B 线「她伸手」→ 必须红（D11 干预 0）",
     [("ch10-B2.md·B2", "　她伸手去够。", True)], True),
    # bline:23
    ("出现「永远」→ 必须红（誓言语汇全章 0）",
     [("ch10-A1.md·A1", "　永远。", False)], True),
    # D10
    ("出现「白布」→ 必须红（全章 0）",
     [("ch10-B1.md·B1", "　走廊里一块白布。", True)], True),
    ("出现誓言原句「我会为你复仇」→ 必须红",
     [("ch10-B3.md·B3", "　「我会为你复仇。」", True)], True),
    ("B 线「他说过的那一句」1 次 → 必须绿（≤1）",
     [("ch10-B1.md·B1", "　他说过的那一句还在。", True)], False),
    ("B 线「他说过的那一句」1＋1 次 → 必须红（整章 ≤1）",
     [("ch10-B1.md·B1", "　他说过的那一句。", True),
      ("ch10-B3.md·B3", "　他说过的那一句。", True)], True),
    # plan:57 现代物
    ("B 线「手机」→ 必须红（现代物 0）",
     [("ch10-B1.md·B1", "　桌上有一部手机。", True)], True),
    # 干净
    ("干净章 → 必须绿",
     [("ch10-A1.md·A1", "　她把纸边对齐，抹了两遍。", False),
      ("ch10-B1.md·B1", "　灯亮着，窗上有一层灰。", True)], False),
]


# ── 旧（坏的）判据，供 gate_selftest.py --prove 用 ─────────────────────────
BROKEN_ENABLED = False
