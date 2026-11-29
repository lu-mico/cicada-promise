#!/usr/bin/env python3
"""ch9 章级判据（2026-11-29 立轨 · 主编交办书 D1／D2／D3／D7／D10）。

**为什么单独一个文件**：ch9 是**反转①落地的章**（读者刚知道「她三十年前就死了」），
它的红线只属于 ch9；写进共享脚本的通用分支会误伤别的章
（11/20 纪律：判据的作用域不得大于它要判的事实）→ 独立成文件，**按章调用**。

五条红线（每条都能被负向用例打红）：
  ① **D1：林默 0 次（全章）** —— A 线不出场，B 线也**不点名**
     （保护第三层欺骗：ch9 一出现「林默」二字，第三层就提前泄底）。
  ② **D2：「三十年前」A 线整章 ≤ 1 次，B 线 0 次；切片标题不得含该词**
     ＋ 其它年数推算写法（「三十年整／快三十年／二十九年／多少年」）全章 0 次。
     ⚠️ **颗粒度**：「至多 1 次」是**整章**口径 —— 作者跨六天写六场、每场各写一次，
     单场门禁全绿、整章却超限 → **跨场累加在 `chapter_hits()`**（ch8 同款教训）。
     单场放行的那一次由 `tracks/span_rules.py` 的章级白名单负责（否则合规稿被判红）。
  ③ **D3：只落一个纸面结论「自杀」不成立，不得写死因**
     —— 「自杀」只允许 A 线（且只作「报上那一句」的被否定对象），**整章 A 线 ≤ 4 次 · 单场 ≤ 2 次**
     （2026-11-29 21:5x 主编放宽：ch9 自己的结构就要用到这个字三次以上 —— A2 的**更正**要否定它一次、
     A3 的**结论**要引用它一次、A3 被划掉的那一行**目录行**上它还要再出现一次 → **上限 2 会罚合格稿**）；
     **B 线 0 次**；「病故／意外／他杀／被害／凶手／谋杀」与常见具体病名**全章 0 次**。
  ④ **D7：「白布」全章 ≤ 1 次**。
  ⑤ **D10：「复仇」全章 ≤ 1 次**（plan-v2 §5 ch9 那句原文）；「报仇／偿命」全章 0 次。

**保守声明（很重要）**：D3 的「不得写死因」在机器上**无法穷举**——
`DISEASE_NAMES` 只是一张常见病名网，**不是完备判据**；真正兜底的是
「ch9 只落『自杀不成立』一个结论」这一条人工裁决。网宁可多拦，不放过明显写法。

**ENABLED 开关**：`gate_selftest.py --prove` 会把它置 False（换成「不查」的坏判据）
→ 整套用例必须变红 → 证明这些用例真在检验判据，而不是摆设。
"""

import re

ENABLED = True

# 章级整章判据的一行说明（`tracks/chapter_checks.py` 的表头用；不参与判定）
CHAPTER_CHECK_SUMMARY = "D2／D3／D7／D10 跨切片累加 · D1 整章扫"

# ── D1：全章不得出现的人名（A 线不出场、B 线不点名）──────────────────────
FORBIDDEN_NAMES = ("林默",)

# ── D2：「三十年前」A 线整章 ≤ 1／B 线 0；标题不得含 ──────────────────────
ALLOWED_PHRASE = "三十年前"
ALLOWED_A_MAX = 1
ALLOWED_B_MAX = 0
# 其它年数推算写法：**全章 0 次**（不放行任何一处）。
#   `三十年(?!前)` 抓「三十年／三十年整／快三十年／三十多年」，但**不**把「三十年前」算进来
#   （后者由上面的白名单单独计数）；「二十九年」「多少年」「30 年」同 span_rules 口径。
OTHER_SPAN_RE = re.compile(
    r"三十年(?!前)|二十九年|多少年|三十[多几余来][一二三四五六七八九十]{0,2}[年载]|30\s*年"
)

# ── D3：纸面结论只到「自杀不成立」，不得写死因 ───────────────────────────
VERDICT_WORD = "自杀"
# 次数口径（2026-11-29 21:5x 主编放宽 · tracks/ch9-daily.md §八之二 D3 附则）：
#   **单场 ≤ 2 · 整章 A 线 ≤ 4**（原为整章 ≤ 2）。
#   为什么放宽：ch9 自己的结构就要用到这个字三次以上 —— A2 的**更正**要否定它一次、
#   A3 的**结论**要引用它一次、A3 被划掉的那一行**目录行**上它还要再出现一次
#   → 上限 2 会**罚合格稿**（A1 已交，作者在写作说明里就写明「本场零次，留给 A2 的更正与 A3 的划掉」）。
#   ⚠️ **放宽不等于随便用**：它只允许作**「报上那一句」的被否定对象**出现，
#   不得作为对她的陈述 —— 这一层是**人工裁决**（机器判不了语义），见 tracks/ch9-daily.md §八之二 D3。
VERDICT_SCENE_MAX = 2      # 单场上限
VERDICT_A_MAX = 4          # 整章 A 线上限
# 全章 0 次的定性词（不分线）
FORBIDDEN_VERDICTS = ("病故", "意外", "他杀", "被害", "凶手", "谋杀")
# 具体病名：**保守网，不完备**（见文件头「保守声明」）。宁可多拦，不放过明显写法。
DISEASE_NAMES = (
    "癌", "肿瘤", "白血病", "肺病", "肺结核", "肺炎", "肝病", "心脏病",
    "心梗", "心肌梗塞", "中风", "脑溢血", "糖尿病", "猝死", "病死", "病逝",
)

# ── D7：白布全章 ≤ 1 次 ─────────────────────────────────────────────────
FABRIC_WORD = "白布"
FABRIC_MAX = 1

# ── D10：复仇全章 ≤ 1 次；报仇／偿命 0 次 ────────────────────────────────
REVENGE_WORD = "复仇"
REVENGE_MAX = 1
REVENGE_FORBIDDEN = ("报仇", "偿命")


def _require_body(body):
    """逐场判据只收**正文段字符串**（传场景列表会 list.count(tuple) 恒 0 → 假绿）。"""
    if not isinstance(body, str):
        raise TypeError(
            "ch9 逐场判据只收**正文段字符串**；整章聚合请用 chapter_hits(scenes)。"
            f"（收到 {type(body).__name__}）"
        )


def ch9_hits(body, is_b=True, title=None):
    """查 ch9 章级红线（**单场**口径），返回 (errors, warns)（空＝通过）。

    title：切片标题（「A1 · …」）。D2 规定**标题不得含「三十年前」** → 传了才查。
    """
    _require_body(body)
    if not ENABLED:
        return [], []
    errs, warns = [], []

    # ① D1
    for w in FORBIDDEN_NAMES:
        n = body.count(w)
        if n:
            errs.append(f"D1：出现「{w}」×{n}（ch9 两线林默 0 次出场／不点名）")

    # ② D2 标题
    if title and ALLOWED_PHRASE in str(title):
        errs.append(f"D2：切片标题含「{ALLOWED_PHRASE}」（标题不得含该词）")

    # ② D2 计数
    n = body.count(ALLOWED_PHRASE)
    if is_b:
        if n:
            errs.append(f"D2：B 线出现「{ALLOWED_PHRASE}」×{n}（B 线 0 次）")
    elif n > ALLOWED_A_MAX:
        errs.append(f"D2：A 线出现「{ALLOWED_PHRASE}」×{n}（整章只允许 {ALLOWED_A_MAX} 次）")

    # ② D2 其它推算写法（全章 0）
    for m in OTHER_SPAN_RE.finditer(body):
        frag = body[max(0, m.start() - 6):m.end() + 8].replace("\n", " ")
        errs.append(f"D2：出现年数推算写法「{m.group(0)}」（ch9 只放行「{ALLOWED_PHRASE}」一次）→ …{frag}…")

    # ③ D3
    v = body.count(VERDICT_WORD)
    if is_b:
        if v:
            errs.append(f"D3：B 线出现「{VERDICT_WORD}」×{v}（B 线 0 次）")
    elif v > VERDICT_SCENE_MAX:
        errs.append(
            f"D3：A 线单场出现「{VERDICT_WORD}」×{v}"
            f"（单场至多 {VERDICT_SCENE_MAX} 次；整章至多 {VERDICT_A_MAX} 次）"
        )
    for w in FORBIDDEN_VERDICTS:
        if w in body:
            errs.append(f"D3：出现死因定性「{w}」（ch9 不得写死因，只落「不成立」一个结论）")
    for w in DISEASE_NAMES:
        if w in body:
            errs.append(f"D3：出现具体病名「{w}」（ch9 不得写死因）")

    # ④ D7
    f = body.count(FABRIC_WORD)
    if f > FABRIC_MAX:
        errs.append(f"D7：出现「{FABRIC_WORD}」×{f}（整章至多 {FABRIC_MAX} 次）")

    # ⑤ D10
    r = body.count(REVENGE_WORD)
    if r > REVENGE_MAX:
        errs.append(f"D10：出现「{REVENGE_WORD}」×{r}（整章至多 {REVENGE_MAX} 次）")
    for w in REVENGE_FORBIDDEN:
        if w in body:
            errs.append(f"D10：出现「{w}」（ch9 0 次）")

    return errs, warns


def scene_hits(body, title=None, is_b=True):
    """统一入口（`tracks/check.py` 的章级注册表用）：逐场口径，等价于 `ch9_hits`。"""
    return ch9_hits(body, is_b=is_b, title=title)


def chapter_hits(scenes):
    """**整章**聚合（跨切片累加）——返回 (errors, warns)。

    scenes：[(标签, 正文段, 是否 B 线), ...]（只放**正文段**，写作说明行不得计入）。

    为什么要有它：**单场门禁是「每场 1 次」**，而 D2／D3／D7／D10 是**整章**口径
    → A1 写一次、A3 再写一次，每场都绿、整章超限（ch8 的实测教训）。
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
    a_span = b_span = a_verdict = 0
    a_where, b_where, v_where = [], [], []
    fabric, revenge = 0, 0
    fabric_where, revenge_where = [], []

    for label, body, is_b in scenes:
        # D1（逐场即可判，全章 0 次）
        for w in FORBIDDEN_NAMES:
            n = body.count(w)
            if n:
                errs.append(f"D1：{label} 出现「{w}」×{n}（ch9 两线林默 0 次出场／不点名）")

        # D2 标题不得含
        if ALLOWED_PHRASE in str(label):
            errs.append(f"D2：切片标题「{label}」含「{ALLOWED_PHRASE}」（标题不得含该词）")

        # D2 计数（跨场累加后判）
        n = body.count(ALLOWED_PHRASE)
        if n:
            if is_b:
                b_span += n
                b_where.append(f"{label}×{n}")
            else:
                a_span += n
                a_where.append(f"{label}×{n}")

        # D2 其它推算写法（全章 0）
        for m in OTHER_SPAN_RE.finditer(body):
            frag = body[max(0, m.start() - 6):m.end() + 8].replace("\n", " ")
            errs.append(f"D2：{label} 出现年数推算写法「{m.group(0)}」（ch9 全章 0 次）→ …{frag}…")

        # D3
        v = body.count(VERDICT_WORD)
        if v:
            if is_b:
                errs.append(f"D3：{label}（B 线）出现「{VERDICT_WORD}」×{v}（B 线 0 次）")
            else:
                if v > VERDICT_SCENE_MAX:
                    errs.append(
                        f"D3：{label} 单场出现「{VERDICT_WORD}」×{v}"
                        f"（单场至多 {VERDICT_SCENE_MAX} 次）"
                    )
                a_verdict += v
                v_where.append(f"{label}×{v}")
        for w in FORBIDDEN_VERDICTS + DISEASE_NAMES:
            if w in body:
                errs.append(f"D3：{label} 出现死因写法「{w}」（ch9 不得写死因）")

        # D7
        f = body.count(FABRIC_WORD)
        if f:
            fabric += f
            fabric_where.append(f"{label}×{f}")

        # D10
        r = body.count(REVENGE_WORD)
        if r:
            revenge += r
            revenge_where.append(f"{label}×{r}")
        for w in REVENGE_FORBIDDEN:
            if w in body:
                errs.append(f"D10：{label} 出现「{w}」（ch9 0 次）")

    if a_span > ALLOWED_A_MAX:
        errs.append(
            f"D2：整章 A 线「{ALLOWED_PHRASE}」×{a_span}（只允许 {ALLOWED_A_MAX} 次）"
            f"→ 出现在 {'、'.join(a_where)}"
        )
    if b_span > ALLOWED_B_MAX:
        errs.append(
            f"D2：整章 B 线「{ALLOWED_PHRASE}」×{b_span}（B 线 0 次）"
            f"→ 出现在 {'、'.join(b_where)}"
        )
    if a_verdict > VERDICT_A_MAX:
        errs.append(
            f"D3：整章 A 线「{VERDICT_WORD}」×{a_verdict}"
            f"（整章至多 {VERDICT_A_MAX} 次 · 单场至多 {VERDICT_SCENE_MAX} 次）"
            f"→ 出现在 {'、'.join(v_where)}"
        )
    if fabric > FABRIC_MAX:
        errs.append(
            f"D7：整章「{FABRIC_WORD}」×{fabric}（至多 {FABRIC_MAX} 次）"
            f"→ 出现在 {'、'.join(fabric_where)}"
        )
    if revenge > REVENGE_MAX:
        errs.append(
            f"D10：整章「{REVENGE_WORD}」×{revenge}（至多 {REVENGE_MAX} 次）"
            f"→ 出现在 {'、'.join(revenge_where)}"
        )
    return errs, warns


# ── 整章判据的自测用例（`tracks/chapter_checks.py --selftest` 用）──────────
# 结构：(名称, [(标签, 正文, 是否 B 线), ...], 应当报错)
SELFTEST_CASES = [
    ("跨切片·两条 A 线各 1 次「三十年前」→ 必须红（整章 1 次）",
     [("ch9-A1.md·A1", "　那封信是三十年前写的。", False),
      ("ch9-A3.md·A3", "　又是三十年前的事。", False)], True),
    ("单切片·A 线 1 次「三十年前」→ 必须绿",
     [("ch9-A1.md·A1", "　那封信是三十年前写的。", False)], False),
    ("B 线 1 次「三十年前」→ 必须红",
     [("ch9-B1.md·B1", "　她记得三十年前的事。", True)], True),
    ("A 线「快三十年」（其它推算写法）→ 必须红",
     [("ch9-A2.md·A2", "　快三十年没人提起过。", False)], True),
    ("切片标题含「三十年前」→ 必须红",
     [("ch9-A1.md·A1 · 三十年前的旧案", "　她把纸边对齐。", False)], True),
    ("跨切片·「林默」各处一次 → 必须红（全章 0 次）",
     [("ch9-A2.md·A2", "　林默站在门口。", False),
      ("ch9-B2.md·B2", "　林默没有来。", True)], True),
    ("跨切片·A 线「自杀」2＋2＝4 次 → 必须绿（整章 ≤4 · 单场 ≤2）",
     [("ch9-A2.md·A2", "　报上写着自杀。　自杀两个字。", False),
      ("ch9-A3.md·A3", "　「自杀」两个字要划掉。　自杀不成立。", False)], False),
    ("单场 3 次「自杀」→ 必须红（单场 ≤2）",
     [("ch9-A3.md·A3", "　自杀。　又是自杀。　自杀两个字。", False)], True),
    ("跨切片·A 线「自杀」6 次 → 必须红（整章 ≤4）",
     [("ch9-A1.md·A1", "　报上写着自杀。　自杀两个字。", False),
      ("ch9-A2.md·A2", "　自杀。　又是自杀。", False),
      ("ch9-A3.md·A3", "　自杀。　又是自杀。", False)], True),
    ("B 线 1 次「自杀」→ 必须红",
     [("ch9-B1.md·B1", "　报上写着少女自杀。", True)], True),
    ("出现「病故」→ 必须红（不得写死因）",
     [("ch9-A1.md·A1", "　那一栏写着病故。", False)], True),
    ("出现具体病名「肺癌」→ 必须红",
     [("ch9-A2.md·A2", "　诊断书上写着肺癌。", False)], True),
    ("跨切片·「白布」1＋1＝2 次 → 必须红（全章 ≤1）",
     [("ch9-B1.md·B1", "　走廊里一块白布。", True),
      ("ch9-B3.md·B3", "　那块白布还在。", True)], True),
    ("跨切片·「复仇」1＋1＝2 次 → 必须红（全章 ≤1）",
     [("ch9-B1.md·B1", "　他立誓要复仇。", True),
      ("ch9-B3.md·B3", "　复仇两个字。", True)], True),
    ("出现「报仇」→ 必须红（全章 0 次）",
     [("ch9-B2.md·B2", "　他说要报仇。", True)], True),
    ("干净章 → 必须绿",
     [("ch9-A1.md·A1", "　她把纸边对齐，抹了两遍。", False),
      ("ch9-B1.md·B1", "　母亲把帘子拉上一半。", True)], False),
]


# ── 旧（坏的）判据，供 gate_selftest.py --prove 用 ─────────────────────────
BROKEN_ENABLED = False
