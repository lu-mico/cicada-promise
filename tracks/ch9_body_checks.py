#!/usr/bin/env python3
"""ch9 v1.0 正文段口径门禁 —— 依据 `tracks/ch9-daily.md` §二之二／§四之二／§四之三／§五／§八之二（D1–D12 ＋ D3 附则 ＋ §八之三之二～之七）。

口径（改稿方与复审方跑**同一条命令**）：`python3 tracks/ch9_body_checks.py`

1) **只扫正文段**：用 `check.slice_bodies()` 的口径切出正文段（切片标题行 →「## 写作说明」）。
   为什么：每场末尾的「## 写作说明」表里写着「林默 0 次」「自杀 ≤2」「三十年前 1 次」这类**规则说明行**
   —— 裸 `grep` 会把**规则说明本身**当成违规命中（假阳性）。**裸 grep 在干净稿上就是红的**。

2) **期望值＝在六场齐的合格产物上实测**（2026-12-05 · HEAD `82e586f` · A 4,189／B 4,362／全章 8,551）。
   **期望值是「口径锁」，不是永久常量**：作者的改稿落地后，**由主编当场重测并更新本文件、附重测记录**（落仓），再让复审方跑链。
   → **复审方看到红，先对表上的日期与 HEAD，不要先假定作者写错**。

3) **作用域不得大于被量的事实**（承 ch8 的同款纪律）：
   * 「**至多** N 次」的裁定 → 用 `≤`（不是 `==`）：如 D7「白布」全章 ≤1、D3 附则「自杀」整章 ≤4 · 单场 ≤2。
   * 「**恰好** N 次」的裁定 → 用 `==`：如 D2「三十年前」整章恰好 1 次、D10「复仇」恰好 1 次。
   * 「**只在某一场**」的裁定 → 拆成两条（该场 `== N` ＋ 其余场 `== 0`），**不要**只查总数。

4) **词表单一来源**：死因词／病名／禁名等**直接 import `tracks/ch9_rules.py`**（不另抄一份 → 免得两处漂移）。

5) **机器判不了语义的条款不写进本脚本**（留人工裁决，并在此列明）：母亲零动作零出声（D11）·「她只听见不理解」不写认知（D6）· 更正只否定那一个用词、不点记者的名（D4）· 白布那 1 次与誓言同框（D7／D6）· 死因留白（D3）。

用法：
    python3 tracks/ch9_body_checks.py            # 跑门禁（退出码非 0 = FAIL）
    python3 tracks/ch9_body_checks.py --prove    # 证明**每条**判据都能失败（负向自测，端到端打真文件）
退出码：0 = 通过；1 = 有项失败。**零切片 → 判红**（不得记作通过）。
"""

import pathlib
import re
import shutil
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tracks"))
import check as ck            # noqa: E402 —— 正文段切法唯一定义
import ch9_rules as ch9r      # noqa: E402 —— 词表单一来源（DISEASE_NAMES 等）

SLICES = ["A1", "B1", "A2", "B2", "A3", "B3"]   # 表序（interleaved）

# 口径锁：2026-12-05 主编在六场齐的合格产物上实测（HEAD 82e586f）。改稿后由主编重测更新。
QUOTE_TOTALS = {"A": 45, "B": 2}   # A1 24 · A2 20 · A3 1 ／ B1 1 · B2 0 · B3 1
QUOTE_RE = re.compile(r"“([^”]*)”")
YEAR_RE = re.compile(r"(?<!\d)(?:18|19|20)\d{2}(?!\d)")
YEAR_CN_RE = re.compile(r"[一二三四五六七八九〇零]{4}年")
LETTER_L_RE = re.compile(r"(?<![A-Za-z])L(?![A-Za-z])")
CN_NUM = "一二三四五六七八九十"
_SECTION_HEAD_RE = re.compile(r"^##\s+([%s]+)\s*$" % CN_NUM, flags=re.M)

# (编号, 语义, 作用域, 类型, 词表, 期望值)
# 作用域：'ALL' ／ 'A' ／ 'B' ／ 具体切片号（'A2'、'B3'…）／ 'B1B2'（两场并集）
ITEMS = [
    (1, "D2：「三十年前」整章恰好 1 次（A 线回指 · 锚在 1996 那个十一月）", "ALL", "literal_eq", ["三十年前"], 1),
    (2, "D2：B 线「三十年前」0 次", "B", "literal_eq", ["三十年前"], 0),
    (3, "「三十」全章 1 次（就是那一处）", "ALL", "literal_eq", ["三十"], 1),
    (4, "D9／D12：其它年数推算写法 0 次", "ALL", "literal_eq",
     ["三十年整", "三十来年", "快三十年", "二十九年", "多少年", "二十来年", "好多年"], 0),
    (5, "B 线阿拉伯年份 0 个", "B", "year_eq", None, 0),
    (6, "B 线汉字年份 0 个（B 线禁一切年份）", "B", "year_cn_eq", None, 0),
    (7, "D1：「林默」全章 0 次（含 B 线 —— 名字不出现，第三层靠它守住）", "ALL", "literal_eq",
     list(ch9r.FORBIDDEN_NAMES), 0),
    (8, "D7：胸针／蝉蜕全章 0 次（署名在 ch15）", "ALL", "literal_eq", ["胸针", "蝉蜕"], 0),
    (9, "D10：「复仇」全章恰好 1 次（plan 原文那一句）", "ALL", "literal_eq", [ch9r.REVENGE_WORD], 1),
    (10, "D10：「复仇」只在 B3（B1／B2 各 0）", "B1B2", "literal_eq", [ch9r.REVENGE_WORD], 0),
    (11, "D10：复仇同义扩展 0 次（报仇／偿命）", "ALL", "literal_eq", list(ch9r.REVENGE_FORBIDDEN), 0),
    (12, "D3 附则：「自杀」整章 A 线 ≤ 4 次", "A", "literal_le", [ch9r.VERDICT_WORD], ch9r.VERDICT_A_MAX),
    (13, "D3 附则：「自杀」单场 ≤ 2 次", "ALL", "scene_le", [ch9r.VERDICT_WORD], ch9r.VERDICT_SCENE_MAX),
    (14, "D3：B 线「自杀」0 次", "B", "literal_eq", [ch9r.VERDICT_WORD], 0),
    (15, "D3：死因定性词全章 0 次（病故／意外／他杀／被害／凶手／谋杀）", "ALL", "literal_eq",
     list(ch9r.FORBIDDEN_VERDICTS), 0),
    (16, "D3：具体病名全章 0 次（保守网 · 不是完备判据）", "ALL", "literal_eq",
     list(ch9r.DISEASE_NAMES), 0),
    (17, "D3：不得断言「当年从未有人报案」（底册有缺页与抽页的先例 → 不并卷）", "ALL", "literal_eq",
     ["没有人报案", "没人报过案", "从未有人报", "没有人报过", "没有一件"], 0),
    (18, "D3：不得复述 ch8 的结论（已死／潜逃）", "ALL", "literal_eq", ["已死", "潜逃"], 0),
    (19, "D8／D5：坟／墓／碑／殡仪／骨灰／火化／公墓／鲜花全章 0 次（ch12 的线 · 坟前永不写）", "ALL",
     "literal_eq", ["坟", "墓", "碑", "殡仪", "骨灰", "火化", "公墓", "鲜花"], 0),
    (20, "B 线誓言语汇 0 次（永远／永不／一辈子／到死）", "ALL", "literal_eq",
     ["永远", "永不", "一辈子", "到死"], 0),
    (21, "B 线誓言符号 0 次（独立大写 L —— 不是裸 grep「L」）", "ALL", "letter_l_eq", None, 0),
    (22, "称谓口径 0 次（夏父）", "ALL", "literal_eq", ["夏父"], 0),
    (23, "台词口径锁：A 线引号台词总数", "A", "quote_eq", None, QUOTE_TOTALS["A"]),
    (24, "台词口径锁：B 线引号台词总数", "B", "quote_eq", None, QUOTE_TOTALS["B"]),
    (25, "D6：B3 引号台词恰好 1 次（就是他那一句）", "B3", "quote_eq", None, 1),
    (26, "引号体例：对白行首「 0 次（体例只看对白行首，不看全文出现次数）", "ALL", "dialogue_bracket_eq", None, 0),
    (27, "章末落点：合成稿场序 A1 B1 A2 B2 A3 B3，末节是 B3", "SAMPLE", "sample_order", None, None),
    (28, "小节序号：每场正文段内「## 一/## 二…」**唯一且连续**（无重号、无跳号）", "ALL", "section_seq", None, None),
    (29, "D7：「白布」全章 ≤ 1 次", "ALL", "literal_le", [ch9r.FABRIC_WORD], ch9r.FABRIC_MAX),
    (30, "D7：「白布」只在 B3（B1／B2 各 0 —— 那一 1 次与誓言同框）", "B1B2", "literal_eq",
     [ch9r.FABRIC_WORD], 0),
]


# ── 正文段切法（与 ch8 同款，带口径漂移防护）──────────────────────────────────
def segments(path):
    text = pathlib.Path(path).read_text(encoding="utf-8")
    lines = text.split("\n")
    picked = ck.slice_bodies(text)
    out, i = [], 0
    while i < len(lines):
        if not ck.SECTION.match(lines[i]):
            i += 1
            continue
        j, buf = i + 1, []
        while j < len(lines) and not (ck.END_MARK.match(lines[j]) or ck.SECTION.match(lines[j])):
            buf.append(lines[j])
            j += 1
        out.append((lines[i][3:].strip(), buf, i + 2))
        i = j
    if len(out) != len(picked):
        raise SystemExit(f"[口径漂移] {path}: 正文段数与 check.slice_bodies 不一致")
    for (title, buf, _), (t2, _b2, bnh2) in zip(out, picked):
        if title != t2 or "\n".join(buf) != bnh2:
            raise SystemExit(f"[口径漂移] {path}: 正文段文本与 check.slice_bodies 不一致")
    return out


def collect(files):
    return {pathlib.Path(f).name: segments(f) for f in files}


def in_scope(name, scope):
    if scope == "ALL":
        return True
    if scope == "SAMPLE":
        return False
    m = re.search(r"ch9-([AB]\d)\.md$", name)
    if not m:
        return False
    sid = m.group(1)
    if scope == "A":
        return sid.startswith("A")
    if scope == "B":
        return sid.startswith("B")
    if scope == "B1B2":
        return sid in ("B1", "B2")
    return sid == scope


def scan_literal(data, scope, tokens):
    hits = []
    for name, segs in data.items():
        if not in_scope(name, scope):
            continue
        for title, buf, abs_start in segs:
            for offset, line in enumerate(buf):
                for tok in tokens:
                    n = line.count(tok)
                    if n:
                        hits.append((name, abs_start + offset, title, tok, n, line.strip()[:60]))
    return hits


def scan_years(data, scope):
    hits = []
    for name, segs in data.items():
        if not in_scope(name, scope):
            continue
        for title, buf, abs_start in segs:
            for offset, line in enumerate(buf):
                for m in YEAR_RE.finditer(line):
                    hits.append((name, abs_start + offset, title, m.group(0), 1, line.strip()[:60]))
    return hits


def scan_years_cn(data, scope):
    hits = []
    for name, segs in data.items():
        if not in_scope(name, scope):
            continue
        for title, buf, abs_start in segs:
            for offset, line in enumerate(buf):
                for m in YEAR_CN_RE.finditer(line):
                    hits.append((name, abs_start + offset, title, m.group(0), 1, line.strip()[:60]))
    return hits


def scan_letter_l(data, scope):
    hits = []
    for name, segs in data.items():
        if not in_scope(name, scope):
            continue
        for title, buf, abs_start in segs:
            for offset, line in enumerate(buf):
                n = len(LETTER_L_RE.findall(line))
                if n:
                    hits.append((name, abs_start + offset, title, "L", n, line.strip()[:60]))
    return hits


def scan_quote_total(data, scope):
    per, lines = {}, []
    for name, segs in data.items():
        if not in_scope(name, scope):
            continue
        n = 0
        for title, buf, abs_start in segs:
            for offset, line in enumerate(buf):
                qs = QUOTE_RE.findall(line)
                n += len(qs)
                for q in qs:
                    lines.append((name, abs_start + offset, q))
        per[name] = n
    return sum(per.values()), per, lines


def scan_dialogue_bracket(data, scope):
    """对白行首的「」（体例只看行首，不看全文出现次数 —— notes 里的词面引文不算）。"""
    hits = []
    for name, segs in data.items():
        if not in_scope(name, scope):
            continue
        for title, buf, abs_start in segs:
            for offset, line in enumerate(buf):
                if line.startswith("「"):
                    hits.append((name, abs_start + offset, title, "「", 1, line.strip()[:60]))
    return hits


def cn_to_int(s):
    if not s:
        return None
    if s == "十":
        return 10
    if s.startswith("十"):
        return 10 + CN_NUM.index(s[1]) + 1
    if "十" in s:
        head, tail = s.split("十", 1)
        base = CN_NUM.index(head) + 1
        return base * 10 + (CN_NUM.index(tail) + 1 if tail else 0)
    return CN_NUM.index(s) + 1


def scan_section_seq(data):
    hits = []
    for name, segs in data.items():
        for title, buf, abs_start in segs:
            seq = []
            for offset, line in enumerate(buf):
                m = _SECTION_HEAD_RE.match(line)
                if m:
                    seq.append((m.group(1), abs_start + offset))
            if not seq:
                continue
            nums = [cn_to_int(s) for s, _ in seq]
            want = list(range(1, len(nums) + 1))
            if nums != want:
                bad, seen = [], {}
                for (s, ln), n in zip(seq, nums):
                    seen.setdefault(n, []).append(ln)
                for n, lns in seen.items():
                    if len(lns) > 1:
                        bad.append("序号「%s」重号（行 %s）" % (CN_NUM[n - 1], "／".join(map(str, lns))))
                missing = [CN_NUM[i - 1] for i in want if i not in nums]
                if missing:
                    bad.append("缺号：%s" % "／".join(missing))
                jumps = [(CN_NUM[nums[i] - 1], CN_NUM[nums[i + 1] - 1])
                         for i in range(len(nums) - 1) if nums[i + 1] != nums[i] + 1]
                if jumps:
                    bad.append("跳号：%s" % "／".join("%s→%s" % j for j in jumps))
                hits.append((name, seq[0][1], title, "小节序号", len(bad), "；".join(bad)))
    return hits


def sample_order_status(sample_path):
    p = pathlib.Path(sample_path)
    if not p.exists():
        return False, ["合成稿不存在：%s" % sample_path]
    text = p.read_text(encoding="utf-8")
    heads = re.findall(r"^##\s+([AB]\d)\s*·", text, flags=re.M)
    want = ["A1", "B1", "A2", "B2", "A3", "B3"]
    where = []
    if heads != want:
        where.append("合成稿场序＝%s（期望 %s）" % (" ".join(heads), " ".join(want)))
    if heads and heads[-1] != "B3":
        where.append("合成稿末节＝%s（期望 B3）" % heads[-1])
    return (not where), where


def evaluate(files, sample_path=None, only=None):
    data = collect(files)
    results = []
    for num, sem, scope, kind, tokens, want in ITEMS:
        if only is not None and num != only:
            continue
        info, where, got, ok = "", [], None, True
        if kind == "literal_eq":
            hits = scan_literal(data, scope, tokens)
            got = sum(h[4] for h in hits)
            ok = (got == want)
            where = ["%s:%d [%s] 「%s」→ %s" % (n, ln, t, tok, snip) for n, ln, t, tok, _, snip in hits]
        elif kind == "literal_le":
            hits = scan_literal(data, scope, tokens)
            got = sum(h[4] for h in hits)
            ok = (got <= want)
            where = ["%s:%d [%s] 「%s」→ %s" % (n, ln, t, tok, snip) for n, ln, t, tok, _, snip in hits]
        elif kind == "scene_le":
            bad = []
            for name, segs in data.items():
                if not in_scope(name, scope):
                    continue
                for title, buf, abs_start in segs:
                    n = sum(line.count(tokens[0]) for line in buf)
                    if n > want:
                        bad.append("%s:%d 「%s」×%d > %d" % (name, abs_start, tokens[0], n, want))
            got = len(bad)
            ok = (not bad)
            where = bad
        elif kind == "year_eq":
            hits = scan_years(data, scope)
            got = sum(h[4] for h in hits)
            ok = (got == want)
            where = ["%s:%d [%s] %s → %s" % (n, ln, t, tok, snip) for n, ln, t, tok, _, snip in hits]
        elif kind == "year_cn_eq":
            hits = scan_years_cn(data, scope)
            got = sum(h[4] for h in hits)
            ok = (got == want)
            where = ["%s:%d [%s] %s → %s" % (n, ln, t, tok, snip) for n, ln, t, tok, _, snip in hits]
        elif kind == "letter_l_eq":
            hits = scan_letter_l(data, scope)
            got = sum(h[4] for h in hits)
            ok = (got == want)
            where = ["%s:%d [%s] 「%s」→ %s" % (n, ln, t, tok, snip) for n, ln, t, tok, _, snip in hits]
        elif kind == "quote_eq":
            got, per, lines = scan_quote_total(data, scope)
            ok = (got == want)
            where = ["%s %d 句" % (name, n) for name, n in sorted(per.items())]
            info = "台词清单（前 8 条）：" + "／".join(
                "%s:%d「%s」" % (name, ln, q) for name, ln, q in lines[:8]) + ("…" if len(lines) > 8 else "")
        elif kind == "dialogue_bracket_eq":
            hits = scan_dialogue_bracket(data, scope)
            got = sum(h[4] for h in hits)
            ok = (got == want)
            where = ["%s:%d [行首「] %s" % (n, ln, snip) for n, ln, _, _, _, snip in hits]
        elif kind == "sample_order":
            ok, where = sample_order_status(sample_path)
            got = "ok" if ok else "bad"
        elif kind == "section_seq":
            hits = [h for h in scan_section_seq(data) if h[4] > 0]
            got = len(hits)
            ok = (not hits)
            where = ["%s:%d [%s] %s" % (h[0], h[1], h[2], h[5]) for h in hits]
        else:
            raise SystemExit("未知 kind：%s" % kind)
        results.append(dict(num=num, sem=sem, scope=scope, ok=ok, got=got, want=want,
                             where=where, info=info))
    return results


def chapter_files():
    d = ROOT / "manuscripts"
    return [d / ("ch9-%s.md" % s) for s in SLICES]


def main():
    args = sys.argv[1:]
    prove = "--prove" in args
    files = chapter_files()
    sample = ROOT / "manuscripts" / "ch9-sample.md"

    if prove:
        return run_prove(files, sample)

    missing = [f for f in files if not f.exists()]
    if missing:
        print("=== ch9 正文段口径门禁 ===")
        print("  [FAIL] 缺切片文件：%s" % "、".join(f.name for f in missing))
        print("  → **零切片 ≠ 通过**（不得记作通过）")
        return 1

    print("── ch9 正文段口径门禁（D1–D12 ＋ D3 附则 · 口径锁 2026-12-05 实测 · HEAD 82e586f）──")
    results = evaluate(files, sample)
    failed = 0
    for r in results:
        cap = r["num"] in (12, 13, 29)          # 「≤」类：打印要写成「实测 ≤ 上限」，别写成「期望」
        if r["ok"]:
            if cap:
                print("  [OK  ] #%d %s ＝%s ≤ 上限 %s" % (r["num"], r["sem"], r["got"], r["want"]))
            else:
                print("  [OK  ] #%d %s ＝%s，期望 %s" % (r["num"], r["sem"], r["got"], r["want"]))
        else:
            failed += 1
            if cap:
                print("  [FAIL] #%d %s ＝%s ＞ 上限 %s" % (r["num"], r["sem"], r["got"], r["want"]))
            else:
                print("  [FAIL] #%d %s ＝%s，期望 %s" % (r["num"], r["sem"], r["got"], r["want"]))
            for w in r["where"][:6]:
                print("        · %s" % w)
        if r["info"]:
            print("        %s" % r["info"])
    print("  → %s" % ("全 %d 条通过" % len(results) if not failed else "**%d 条失败**" % failed))
    return 1 if failed else 0


# ── 负向自测：端到端打**真文件**（不只打 mock）──────────────────────────────
# 每条判据一个「能把它弄红」的注入：(目标切片, 注入文本, 注入位置)
MUTATIONS = {
    1:  ("A1", "　那封信是三十年前写的。"),
    2:  ("B1", "　她记得三十年前的事。"),
    3:  ("A1", "　那封信是三十年前写的。"),
    4:  ("A1", "　那是二十九年前的事。"),
    5:  ("B1", "　1997年，一月。"),
    6:  ("B1", "　那是一九九七年的事。"),
    7:  ("A1", "　林默没有说话。"),
    8:  ("B1", "　蝉蜕还在盒子里。"),
    9:  ("B1", "　“我会为你复仇。”"),
    10: ("B1", "　“我会为你复仇。”"),
    11: ("A1", "　他说了报仇两个字。"),
    12: ("A2", "　报上写着自杀。　又是自杀。　自杀不成立。"),
    13: ("A2", "　报上写着自杀。　又是自杀。"),
    14: ("B1", "　她想起自杀两个字。"),
    15: ("A1", "　案由上写着病故。"),
    16: ("A1", "　她得的是肺炎。"),
    17: ("A1", "　没有人报案。"),
    18: ("A1", "　所谓潜逃，不成立。"),
    19: ("B1", "　公墓在县城外。"),
    20: ("B1", "　她永远记得那天。"),
    21: ("B1", "　他写了一个 L。"),
    22: ("A1", "　夏父的案由那一栏空着。"),
    23: ("A1", "　“新增的一句。”"),
    24: ("B2", "　“抬平。”"),
    25: ("B3", "　“他开了口。”"),
    29: ("A1", "　白布的一角盖着长东西。"),
    30: ("B1", "　白布的一角盖着长东西。"),
}
SAMPLE_MUTATION = ("B3", "A4")   # 末节改名 → 场序与末节两条同时红


def inject(path, text):
    """把一行注入到该场正文段内（切片标题行之后）→ 落在正文段里（不是 notes 区）。"""
    p = pathlib.Path(path)
    lines = p.read_text(encoding="utf-8").split("\n")
    idx = next(i for i, l in enumerate(lines) if l.startswith("## "))
    lines.insert(idx + 1, text)
    p.write_text("\n".join(lines), encoding="utf-8")


def inject_section_dup(path, text):
    lines = pathlib.Path(path).read_text(encoding="utf-8").split("\n")
    idx = next(i for i, l in enumerate(lines) if l.startswith("## "))
    lines.insert(idx + 1, text)
    pathlib.Path(path).write_text("\n".join(lines), encoding="utf-8")


def run_prove(files, sample):
    print("── ch9 正文段口径门禁 · 负向自测（端到端打真文件）──")
    ok_all = True
    with tempfile.TemporaryDirectory() as td:
        td = pathlib.Path(td)
        base = td / "base"
        base.mkdir()
        pristine = {}
        for f in files:
            shutil.copy(f, base / f.name)
            pristine[f.name] = (base / f.name).read_text(encoding="utf-8")
        shutil.copy(sample, base / sample.name) if sample.exists() else None

        def restore():
            for name, text in pristine.items():
                (base / name).write_text(text, encoding="utf-8")

        # 第 26 条：对白行首「
        restore()
        inject(base / "ch9-A1.md", "「他说。」")
        r = evaluate([base / f.name for f in files], base / sample.name, only=26)
        ok = (not r[0]["ok"])
        ok_all &= ok
        print("  [%s] #26 对白行首「 注入后可变红" % ("OK" if ok else "FAIL"))

        # 第 28 条：重号小节
        restore()
        inject_section_dup(base / "ch9-A1.md", "## 四")
        r = evaluate([base / f.name for f in files], base / sample.name, only=28)
        ok = (not r[0]["ok"])
        ok_all &= ok
        print("  [%s] #28 小节序号重号 注入后可变红" % ("OK" if ok else "FAIL"))

        # 第 27 条：合成稿末节改名
        restore()
        sp = base / sample.name
        if sp.exists():
            txt = sp.read_text(encoding="utf-8")
            sp.write_text(txt.replace("## B3 ·", "## %s ·" % SAMPLE_MUTATION[1], 1), encoding="utf-8")
            r = evaluate([base / f.name for f in files], sp, only=27)
            ok = (not r[0]["ok"])
            ok_all &= ok
            print("  [%s] #27 合成稿末节改名后可变红" % ("OK" if ok else "FAIL"))
            sp.write_text(txt, encoding="utf-8")

        # 其余条目：按注入表逐条
        for num, (sid, text) in sorted(MUTATIONS.items()):
            restore()
            inject(base / ("ch9-%s.md" % sid), text)
            r = evaluate([base / f.name for f in files], base / sample.name, only=num)
            ok = (not r[0]["ok"]) if r else False
            ok_all &= ok
            print("  [%s] #%d 注入后可变红（%s）" % ("OK" if ok else "FAIL", num, text.strip()[:22]))

    print("  → %s" % ("全部判据都能失败（负向自测通过）" if ok_all else "**有判据变不红 —— 门禁是摆设**"))
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main())
