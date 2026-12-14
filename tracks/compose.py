#!/usr/bin/env python3
"""合成章级样章：由六场切片组装 manuscripts/ch<N>-sample.md。

用法（项目根目录）：
    python3 tracks/compose.py            # 默认 ch3（输出与已交付的 a11955d 逐字节一致）
    python3 tracks/compose.py ch4        # 合成第四章
    python3 tracks/compose.py --chapter ch4

⚠️ 章已立轨但切片尚未交付时（例：ch10 立轨后、六场未写）：
   本脚本**不报「未知章节」**，而是在 `extract()` 找不到第一场切片时
   以 `SystemExit: 找不到切片文件：manuscripts/ch10-A1.md（该场尚未交付，无法合成）`
   退出（退出码 1）。这是**可解释的预期行为**，不是脚本坏了 —— 六场齐后重跑即合成。
   只有 `--chapter` 传了 `CHAPTERS` 里没有的章号，才是参数错（退出码 2）。

口径与 tracks/check.py 完全一致（非目测，可复现）：
  正文段 = 从切片/分线标题行起，到「## 写作说明」/「## 下一切片」之前。

组装时**只取切片正文**，丢弃每场切片自带的：
  ① 顶部元信息抬头（编制/轨道/大纲依据）
  ② 「## 写作说明」表 —— 其中含「手机 / 网络 / 现代品牌」等防漏复核词，
     留在正文段内会被 check.py 判为「B 线出现禁用现代物件」ERROR
  ③ 「## 下一切片」

章级写作说明正文来自 tracks/ch<N>-notes.md，合成为文件末的「## 写作说明（评审参考）」。

排布模式（per chapter）：
  by_line     —— A 线整块在前、B 线整块在后（ch3 原排法；**ch3 的评审 S1「双线未交错」不要带入 ch4**）
  interleaved —— A/B 逐场交错（ch4 用；依据 plan-v2 §5「20 章 × 双线，每章 A/B 交错」）。
                  2026-11-05 体例裁定：**每场一个 H2（场景标题带视角）**，不再输出
                  「## A 线 · …（续）」的分线 H2，也不再输出 H3 —— 交错排布下
                  「（续）」会出现四个（读者会读到四张「续」），H2+H3 双层则把成稿
                  切成两层目录。场景代号（A1／B2…）保留在 H2 里：ch3 已交付稿即
                  「### A1 · …」这一体例，且 tracks/check.py 的正文段口径
                  （SECTION 前缀 `## A1 ·` / `## A 线 ·`）依赖该前缀——不能在
                  ch4 v1.0 里顺手改测量脚本。彻底去代号另作书级口径变更。
"""

import re
import sys
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent

SECTION = re.compile(r"^##\s+[AB]\s*(?:线|\d)")
END_MARK = re.compile(r"^##\s*(写作说明|下一切片)")
INNER_H = re.compile(r"^##\s+([一二三四五六七八九十]+)\s*$")
YEAR_TAG = re.compile(r"（([^）]*?)[，,]?\s*(?:19|20)\d{2}）")
TRAIL_POV = re.compile(r"（[^）]*）\s*$")

HEAD_CH3 = """# 《夏蝉的诺言》第三章·样章（A/B 双线）

> 编制：Yomi（主编）｜日期：2026-10-29
> 对应大纲：[outline/plan-v2.md §5 ch3](../outline/plan-v2.md)
> 合成来源：A 线 = [ch3-A1](ch3-A1.md) + [ch3-A2](ch3-A2.md) + [ch3-A3](ch3-A3.md)；
> B 线 = [ch3-B1](ch3-B1.md) + [ch3-B2](ch3-B2.md) + [ch3-B3](ch3-B3.md)
> 切片字数（check.py 实测）：A1 1,445 · A2 1,575 · A3 1,323 ｜ B1 1,444 · B2 1,598 · B3 1,431
> 章级完成判据：[tracks/ch3-done.md](../tracks/ch3-done.md)
> 版本：v0.1（章级首合，2026-10-29）
"""

HEAD_CH4 = """# 《夏蝉的诺言》第四章·样章（A/B 双线）

> 编制：Yomi（主编）｜日期：2026-11-03
> 对应大纲：[outline/plan-v2.md §5 ch4](../outline/plan-v2.md)
> 合成来源：A 线 = [ch4-A1](ch4-A1.md) + [ch4-A2](ch4-A2.md) + [ch4-A3](ch4-A3.md)；
> B 线 = [ch4-B1](ch4-B1.md) + [ch4-B2](ch4-B2.md) + [ch4-B3](ch4-B3.md)
> 合成顺序：A1 → B1 → A2 → B2 → A3 → B3（plan-v2 §5「20 章 × 双线，每章 A/B 交错」；
> ch3 评审 S1「双线未交错」的教训不带入本章）
> 本章双线：A 线 · 记录中断（周睿视角，2026）｜ B 线 · 灯台之约（晓晓视角，1996）
> 切片字数（check.py 实测）：A1 1,377 · A2 1,370 · A3 1,472 ｜ B1 1,382 · B2 1,311 · B3 1,400
> 章级完成判据：[tracks/ch3-done.md](../tracks/ch3-done.md)（字数口径唯一定义在 §四）
> 版本：v0.1（章级首合，2026-11-03）
"""

HEAD_CH5 = """# 《夏蝉的诺言》第五章·样章（A/B 双线）

> 编制：Yomi（主编）｜日期：2026-11-05 立轨
> 对应大纲：[outline/plan-v2.md §5 ch5](../outline/plan-v2.md)
> 合成来源：A 线 = [ch5-A1](ch5-A1.md) + [ch5-A2](ch5-A2.md) + [ch5-A3](ch5-A3.md)；
> B 线 = [ch5-B1](ch5-B1.md) + [ch5-B2](ch5-B2.md) + [ch5-B3](ch5-B3.md)
> 合成顺序：A1 → B1 → A2 → B2 → A3 → B3（plan-v2 §5「每章 A/B 交错」，严格逐场交替；体例同 ch4；
> **全章最后一段落在 B3，A 线收束在 A3** —— tracks/ch5-notes.md §三 判据 3）
> 本章双线：A 线 · 失踪档案（周睿视角，2026）｜ B 线 · 家破人亡（晓晓视角，1996）
> 切片字数（check.py 实测，阶段 3 评审裁定改稿 + 一致性订正后）：A1 1,549 · A2 1,678 · A3 1,701 ｜ B1 1,551 · B2 1,690 · B3 1,379
> 唯一事实源：[tracks/ch5-daily.md §三](ch5-daily.md)（从 ch4-notes.md §六 抄入，**只读**）
> 版本：v1.0（2026-11-12；阶段 1 合成 → 阶段 2 去 AI 味 blocking 9→0 → 阶段 3 评审裁定改稿：S1-1 选项 A ＋纸性补充、S1-1b、S2-2 口径①、S3-1、S3-2 → 一致性订正（正文与元信息同源）→ 待 Mico 认可记录）
"""

HEAD_CH6 = """# 《夏蝉的诺言》第六章·样章（A/B 双线）

> 编制：Yomi（主编）｜日期：2026-11-12 立轨
> 对应大纲：[outline/plan-v2.md §5 ch6](../outline/plan-v2.md)
> 合成来源：A 线 = [ch6-A1](ch6-A1.md) + [ch6-A2](ch6-A2.md) + [ch6-A3](ch6-A3.md)；
> B 线 = [ch6-B1](ch6-B1.md) + [ch6-B2](ch6-B2.md) + [ch6-B3](ch6-B3.md)
> 合成顺序：A1 → B1 → A2 → B2 → A3 → B3（plan-v2 §5「每章 A/B 交错」，严格逐场交替；体例同 ch4／ch5；
> **全章最后一段落在 B3，A 线收束在 A3** —— tracks/ch6-notes.md §四 判据 3）
> 本章双线：A 线 · 伤人记录（周睿视角，2026）｜ B 线 · 立誓（晓晓视角，1996）
> 切片字数（check.py 实测，阶段 3 改稿后回填）：A1 1,497 · A2 1,659 · A3 1,643 ｜ B1 1,492 · B2 1,592 · B3 1,474
> 唯一事实源：[tracks/ch6-daily.md §三](ch6-daily.md)（2026-11-12 从 ch5-daily.md §三 抄入，**只读**）
> 版本：v1.0（2026-11-20；阶段 1 合成 → 阶段 2 去 AI 味 → 阶段 3 四视角评审 → 评审合并对照表逐条改稿 → v1.0）
"""

HEAD_CH7 = """# 《夏蝉的诺言》第七章·样章（A/B 双线）

> 编制：Yomi（主编）｜日期：2026-11-20 立轨
> 对应大纲：[outline/plan-v2.md §5 ch7](../outline/plan-v2.md)
> 合成来源：A 线 = [ch7-A1](ch7-A1.md) + [ch7-A2](ch7-A2.md) + [ch7-A3](ch7-A3.md)；
> B 线 = [ch7-B1](ch7-B1.md) + [ch7-B2](ch7-B2.md) + [ch7-B3](ch7-B3.md)
> 合成顺序：A1 → B1 → A2 → B2 → A3 → B3（plan-v2 §5「每章 A/B 交错」，严格逐场交替；体例同 ch4／ch5／ch6；
> **全章最后一段落在 B3，A 线收束在 A3** —— tracks/ch7-daily.md「八之二」D9）
> 本章双线：A 线 · 钟表匠（周睿视角，2026）｜ B 线 · 抑郁加重（晓晓视角，1996）
> 切片字数（check.py 实测）：六场齐后回填
> 唯一事实源：[tracks/ch7-daily.md §三](ch7-daily.md)（2026-11-20 从 ch6-notes.md §三 抄入，**只读**）
> 版本：v0.1（章级首合，六场齐后生成）
"""

HEAD_CH8 = """# 《夏蝉的诺言》第八章·样章（A/B 双线）

> 编制：Yomi（主编）｜日期：2026-11-24 立轨
> 对应大纲：[outline/plan-v2.md §5 ch8](../outline/plan-v2.md)
> 合成来源：A 线 = [ch8-A1](ch8-A1.md) + [ch8-A2](ch8-A2.md) + [ch8-A3](ch8-A3.md)；
> B 线 = [ch8-B1](ch8-B1.md) + [ch8-B2](ch8-B2.md) + [ch8-B3](ch8-B3.md)
> 合成顺序：A1 → B1 → A2 → B2 → A3 → B3（plan-v2 §5「每章 A/B 交错」，严格逐场交替；体例同 ch4–ch7；
> **全章最后一段落在 B3，A 线收束在 A3** —— tracks/ch8-daily.md「八之二」D9）
> 本章双线：A 线 · 旧报纸（周睿视角，2026）｜ B 线 · 晓晓之死 · 亡者叙述（晓晓视角，1996）
> 切片字数（check.py 实测）：六场齐后回填
> 唯一事实源：[tracks/ch8-daily.md §三](ch8-daily.md)（2026-11-24 从 ch7-notes.md §三 抄入，**只读**）
> 版本：v0.1（章级首合，六场齐后生成）
"""

HEAD_CH9 = """# 《夏蝉的诺言》第九章·样章（A/B 双线）

> 编制：Yomi（主编）｜日期：2026-11-29 立轨
> 对应大纲：[outline/plan-v2.md §5 ch9](../outline/plan-v2.md)
> 合成来源：A 线 = [ch9-A1](ch9-A1.md) + [ch9-A2](ch9-A2.md) + [ch9-A3](ch9-A3.md)；
> B 线 = [ch9-B1](ch9-B1.md) + [ch9-B2](ch9-B2.md) + [ch9-B3](ch9-B3.md)
> 合成顺序：A1 → B1 → A2 → B2 → A3 → B3（plan-v2 §5「每章 A/B 交错」，严格逐场交替；体例同 ch4–ch8；
> **全章最后一段落在 B3，A 线收束在 A3**）
> 本章双线：A 线 · 反转（周睿视角，2026）｜ B 线 · 立誓（晓晓视角，1996）
> 切片字数（check.py 实测）：六场齐后回填
> 唯一事实源：[tracks/ch9-daily.md §三](ch9-daily.md)（2026-11-29 从 ch8-notes.md §三 抄入，**只读**）
> 版本：v0.1（章级首合，六场齐后生成）
"""

HEAD_CH10 = """# 《夏蝉的诺言》第十章·样章（A/B 双线）

> 编制：Yomi（主编）｜日期：2026-12-05 立轨
> 对应大纲：[outline/plan-v2.md §5 ch10](../outline/plan-v2.md)
> 合成来源：A 线 = [ch10-A1](ch10-A1.md) + [ch10-A2](ch10-A2.md) + [ch10-A3](ch10-A3.md)；
> B 线 = [ch10-B1](ch10-B1.md) + [ch10-B2](ch10-B2.md) + [ch10-B3](ch10-B3.md)
> 合成顺序：A1 → B1 → A2 → B2 → A3 → B3（plan-v2 §5「每章 A/B 交错」，严格逐场交替；体例同 ch4–ch9；
> **全章最后一段落在 B3（一个声音），A 线收束在 A3** —— tracks/ch10-daily.md「八之二」D12）
> 本章双线：A 线 · 排除（周睿视角，2026）｜ B 线 · 灯下（晓晓视角 · 亡者 · 时间模糊）
> 切片字数（check.py 实测 · 六场齐后实测）：A1 1,395 · A2 1,427 · A3 1,410 ｜ B1 1,474 · B2 1,483 · B3 1,484
> 唯一事实源：[tracks/ch10-daily.md §三](ch10-daily.md)（2026-12-05 从 ch9-notes.md §三 抄入，**只读**）
> 版本：v0.1（章级首合，六场齐后生成）
"""

HEAD_CH11 = """# 《夏蝉的诺言》第十一章·样章（A/B 双线）

> 编制：Yomi（主编）｜日期：2026-12-09 立轨
> 对应大纲：[outline/plan-v2.md §5 ch11](../outline/plan-v2.md)
> 合成来源：A 线 = [ch11-A1](ch11-A1.md) + [ch11-A2](ch11-A2.md) + [ch11-A3](ch11-A3.md)；
> B 线 = [ch11-B1](ch11-B1.md) + [ch11-B2](ch11-B2.md) + [ch11-B3](ch11-B3.md)
> 合成顺序：A1 → B1 → A2 → B2 → A3 → B3（plan-v2 §5「20 章 × 双线交错」，体例同 ch4–ch10；
> **全章最后一段落在 B3（回来了），A 线收束在 A3（那一类人）** —— tracks/ch11-daily.md「八之二」D7）
> 本章双线：A 线 · 报告（周睿视角，2026）｜ B 线 · 手艺（晓晓视角 · 亡者 · 时间模糊）
> 切片字数（check.py 实测 · 六场齐后实测）：A1 1,402 · A2 1,416 · A3 1,432 ｜ B1 1,449 · B2 1,530 · B3 1,438
> 唯一事实源：[tracks/ch11-daily.md §三](ch11-daily.md)（2026-12-09 从 ch10-notes.md §三 逐字抄入，**只读**）
> 版本：v0.1（章级首合，六场齐后生成）
"""

CHAPTERS = {
    "ch3": {
        "out": "ch3-sample.md",
        "notes": "ch3-notes.md",
        "order": ["A1", "A2", "A3", "B1", "B2", "B3"],
        "mode": "by_line",
        "slice_title": "full",   # H3 保留切片原题（含视角）
        "lines": {
            "A": {"title": "## A 线 · 不在场证明", "pov": "周睿视角，2026"},
            "B": {"title": "## B 线 · 重伤", "pov": "晓晓视角，1996"},
        },
        "head": HEAD_CH3,
    },
    "ch4": {
        "out": "ch4-sample.md",
        "notes": "ch4-notes.md",
        # 交错：每场 A/B 交替（plan-v2 §5「每章 A/B 交错」）
        "order": ["A1", "B1", "A2", "B2", "A3", "B3"],
        "mode": "interleaved",
        "slice_title": "short",  # H3 = "### A1 · 档案室"（视角由分线标题承担）
        "lines": {
            "A": {"title": "## A 线 · 记录中断", "pov": "周睿视角，2026"},
            "B": {"title": "## B 线 · 灯台之约", "pov": "晓晓视角，1996"},
        },
        "head": HEAD_CH4,
    },
    "ch5": {
        "out": "ch5-sample.md",
        "notes": "ch5-notes.md",
        # 交错：每场 A/B 严格交替（plan-v2 §5「每章 A/B 交错」）；体例同 ch4。
        # 2026-11-12 阶段 1 更正：原序 B1→A1→B2→A2→B3→A3 使全章末段落 A3，
        # 违反 tracks/ch5-notes.md §三「全章最后一段落在 B3，A 线收束在 A3」→ 改为 A1 起步、B3 收尾。
        "order": ["A1", "B1", "A2", "B2", "A3", "B3"],
        "mode": "interleaved",
        "slice_title": "short",  # H2 = "### B1 · 街上的话"（去生产代号，见 2026-11-05 体例裁定）
        "lines": {
            "A": {"title": "## A 线 · 失踪档案", "pov": "周睿视角，2026"},
            "B": {"title": "## B 线 · 家破人亡", "pov": "晓晓视角，1996"},
        },
        "head": HEAD_CH5,
    },
    "ch6": {
        "out": "ch6-sample.md",
        "notes": "ch6-notes.md",
        # 交错：A/B 严格交替（plan-v2 §5「每章 A/B 交错」）；体例同 ch4／ch5。
        # 2026-11-12 立轨：与 ch4／ch5 同一手势 —— 全章末段落 B3，A 线收束在 A3。
        "order": ["A1", "B1", "A2", "B2", "A3", "B3"],
        "mode": "interleaved",
        "slice_title": "short",  # H2 = "### A1 · 三个字"（去生产代号，沿用 2026-11-05 体例裁定）
        "lines": {
            "A": {"title": "## A 线 · 伤人记录", "pov": "周睿视角，2026"},
            "B": {"title": "## B 线 · 立誓", "pov": "晓晓视角，1996"},
        },
        "head": HEAD_CH6,
    },
    "ch7": {
        "out": "ch7-sample.md",
        "notes": "ch7-notes.md",
        # 交错：A/B 严格交替（plan-v2 §5「每章 A/B 交错」）；体例同 ch4／ch5／ch6。
        # 2026-11-20 立轨（tracks/ch7-daily.md「八之二」D9）：与前三章同一手势 ——
        # 全章末段落 B3，A 线收束在 A3。
        "order": ["A1", "B1", "A2", "B2", "A3", "B3"],
        "mode": "interleaved",
        "slice_title": "short",  # H2 = "### A1 · 门与铃"（去生产代号，沿用 2026-11-05 体例裁定）
        "lines": {
            "A": {"title": "## A 线 · 钟表匠", "pov": "周睿视角，2026"},
            "B": {"title": "## B 线 · 抑郁加重", "pov": "晓晓视角，1996"},
        },
        "head": HEAD_CH7,
    },
    "ch8": {
        "out": "ch8-sample.md",
        "notes": "ch8-notes.md",
        # 交错：A/B 严格交替（plan-v2 §5「每章 A/B 交错」）；体例同 ch4–ch7。
        # 2026-11-24 立轨（tracks/ch8-daily.md「八之二」D11）：与前四章同一手势 ——
        # 全章末段落 B3（本章 B3 ＝ **全书第一次亡者叙述**），A 线收束在 A3。
        "order": ["A1", "B1", "A2", "B2", "A3", "B3"],
        "mode": "interleaved",
        "slice_title": "short",  # H2 = "### A1 · 档案盒"（去生产代号，沿用 2026-11-05 体例裁定）
        "lines": {
            "A": {"title": "## A 线 · 旧报纸", "pov": "周睿视角，2026"},
            "B": {"title": "## B 线 · 坠落", "pov": "晓晓视角，1996"},
        },
        "head": HEAD_CH8,
    },
    "ch9": {
        "out": "ch9-sample.md",
        "notes": "ch9-notes.md",
        # 交错：A/B 严格交替（plan-v2 §5「每章 A/B 交错」）；体例同 ch4–ch8。
        # 2026-11-29 立轨：与前几章同一手势 —— 全章末段落 B3，A 线收束在 A3。
        "order": ["A1", "B1", "A2", "B2", "A3", "B3"],
        "mode": "interleaved",
        "slice_title": "short",  # H2 = "### A1 · …"（去生产代号，沿用 2026-11-05 体例裁定）
        # interleaved 下**不输出分线标题**（这两行只为结构性一致）；名字主编已定（2026-11-29 · Mico）：
        #   A 线＝**记录**（ch9 的反转落在记录层面：「没有这一件」＋一则更正，D3／D4）；
        #   B 线＝**立誓**（葬仪与誓言同一场，D5／D6）。
        #   ⚠️ D2 禁「三十年前」进**切片标题** → 章名那个词也不预先采用。
        "lines": {
            "A": {"title": "## A 线 · 记录", "pov": "周睿视角，2026"},
            "B": {"title": "## B 线 · 立誓", "pov": "晓晓视角，1996"},
        },
        "head": HEAD_CH9,
    },
    "ch10": {
        # ⚠️ **B 线 POV 不是「1996」**（ch9 遗留）：ch10 的 B 线＝**亡者跨年见证 · 时间模糊**
        #   （D4 · 装置升级：空间→时间 · 时间只走「后来／那个冬天」＋物候）→ 切片表 §二 的 B 行写「晓晓（亡者）／时间模糊」
        "out": "ch10-sample.md",
        "notes": "ch10-notes.md",
        # 交错：A/B 严格交替（plan-v2 §5「每章 A/B 交错」）；体例同 ch4–ch9。
        # 2026-12-05 立轨（tracks/ch10-daily.md「八之二」D12）：全章末段落 B3（一个声音），
        # A 线收束在 A3；D7 明令「十七年」不进正文 → 分线名不用章名。
        "order": ["A1", "B1", "A2", "B2", "A3", "B3"],
        "mode": "interleaved",
        "slice_title": "short",  # H2 = "### A1 · …"（去生产代号，沿用 2026-11-05 体例裁定）
        # interleaved 下**不输出分线标题**（这两行只为结构性一致）；名字主编已定（2026-12-05 · Mico）：
        #   A 线＝**排除**（ch10 的收束落在「排除式判断」：不是情杀／情的那一头空着，D3）；
        #   B 线＝**灯下**（亡者跨年见证，只看见「他在灯下做一件事」的表面，D4／D5）。
        "lines": {
            "A": {"title": "## A 线 · 排除", "pov": "周睿视角，2026"},
            "B": {"title": "## B 线 · 灯下", "pov": "晓晓视角 · 亡者 · 时间模糊"},
        },
        "head": HEAD_CH10,
    },
    "ch11": {
        # 分线名＝「报告」（A 线）／「手艺」（B 线）—— **不得沿用** ch10 的「排除／灯下」·
        # ch9 的「记录／立誓」· ch8 的「旧报纸／坠落」；且**不含**「机关／延时」四词
        # （那是正文用语 · 分线名会被 compose 印进头部）。
        "out": "ch11-sample.md",
        "notes": "ch11-notes.md",
        # 交错：A/B 严格交替（plan-v2 §5「20 章 × 双线交错」）；体例同 ch4–ch10。
        # 2026-12-09 立轨（tracks/ch11-daily.md「八之二」D7）：全章末段落 B3（回来了），
        # A 线收束在 A3（那一类人）；D7 明令场序不变 → 分线名不用章名。
        "order": ["A1", "B1", "A2", "B2", "A3", "B3"],
        "mode": "interleaved",
        "slice_title": "short",  # H2 = "### A1 · …"（去生产代号，沿用 2026-11-05 体例裁定）
        # interleaved 下**不输出分线标题**（这两行只为结构性一致）；名字主编已定（2026-12-09 · Mico）：
        #   A 线＝**报告**（周睿把物证写进报告 → 密室＝延时机关 → 只有一类人做得出；D1／D3）
        #   B 线＝**手艺**（亡者跨年见证手艺长出来；D6／D10／D11）
        "lines": {
            "A": {"title": "## A 线 · 报告", "pov": "周睿视角，2026"},
            "B": {"title": "## B 线 · 手艺", "pov": "晓晓视角 · 亡者 · 时间模糊"},
        },
        "head": HEAD_CH11,
    },
}


def extract(chapter, slice_id, strip_year=True):
    """取一场切片的正文段。返回 (H3 标题, 正文行列表)。

    strip_year=True 时剥掉标题里的年份（B 线绝对禁止年份进入正文段）；
    A 线在交错排布下保留年份（视角标签要写清 2026）。
    """
    path = ROOT / "manuscripts" / f"{chapter}-{slice_id}.md"
    if not path.exists():
        raise SystemExit(f"找不到切片文件：{path}（该场尚未交付，无法合成）")
    lines = path.read_text(encoding="utf-8").split("\n")
    for i, line in enumerate(lines):
        if not SECTION.match(line):
            continue
        title = line
        j = i + 1
        buf = []
        while j < len(lines):
            if END_MARK.match(lines[j]) or SECTION.match(lines[j]):
                break
            buf.append(lines[j])
            j += 1
        # 标题：h2 → h3，并剥掉视角里的年份数字（B 线绝对禁止年份出现在正文段）
        if strip_year:
            title = YEAR_TAG.sub(r"（\1）", title)
        title = "###" + title[2:]
        # 段内小标题：h2「## 一」→ h4「#### 一」
        buf = [INNER_H.sub(r"#### \1", ln) for ln in buf]
        # 去掉尾部空行
        while buf and not buf[-1].strip():
            buf.pop()
        return title, buf
    raise SystemExit(f"找不到正文段：{path}")


def slice_head(chapter, slice_id, full_title):
    """H3 标题：full = 原题（ch3）；short = "### A1 · 档案室"（ch4）。"""
    if CHAPTERS[chapter]["slice_title"] == "full":
        return full_title
    body = full_title[3:].strip()            # 去掉 "###"
    m = re.match(r"^([AB]\d)\s*·\s*(.*)$", body)
    if not m:
        return full_title
    sid, rest = m.group(1), TRAIL_POV.sub("", m.group(2)).strip()
    return f"### {sid} · {rest}" if rest else f"### {sid}"


def line_header(chapter, label, cont):
    spec = CHAPTERS[chapter]["lines"][label]
    if cont:
        return f"{spec['title']}（续）"
    return f"{spec['title']}（{spec['pov']}）"


def compose(chapter):
    cfg = CHAPTERS[chapter]
    parts = [cfg["head"], "\n---\n"]
    if cfg["mode"] == "by_line":
        for label in ("A", "B"):
            parts.append("\n" + line_header(chapter, label, False) + "\n\n")
            for sid in cfg["order"]:
                if not sid.startswith(label):
                    continue
                full, buf = extract(chapter, sid)
                parts.append(slice_head(chapter, sid, full) + "\n\n")
                parts.append("\n".join(buf).strip() + "\n\n")
            parts.append("\n---\n")
    else:  # interleaved —— 每场一个 H2，无「（续）」、无 H3 双层
        for sid in cfg["order"]:
            label = sid[0]
            # A 线标题保留年份（B 线标题剥掉年份）
            full, buf = extract(chapter, sid, strip_year=(label == "B"))
            parts.append("\n## " + full[3:].strip() + "\n\n")
            parts.append("\n".join(buf).strip() + "\n\n")
        parts.append("\n---\n")
    notes = ROOT / "tracks" / cfg["notes"]
    if not notes.exists():
        raise SystemExit(f"章级写作说明不存在：{notes}")
    parts.append("\n" + notes.read_text(encoding="utf-8").strip() + "\n")
    text = "".join(parts)
    out = ROOT / "manuscripts" / cfg["out"]
    out.write_text(text, encoding="utf-8")
    print(f"已写出 {out}（{len(text)} 字符，章节 {chapter}，排布 {cfg['mode']}）")


def main():
    args = sys.argv[1:]
    if args and args[0] in ("-c", "--chapter"):
        args = args[1:]
    chapter = args[0] if args else "ch3"
    if chapter not in CHAPTERS:
        print(f"未知章节：{chapter}（可选：{', '.join(CHAPTERS)}）", file=sys.stderr)
        return 2
    compose(chapter)
    return 0


if __name__ == "__main__":
    sys.exit(main())
