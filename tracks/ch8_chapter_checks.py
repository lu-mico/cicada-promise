#!/usr/bin/env python3
"""ch8 **整章级**判据 —— 兼容入口（2026-11-29 起是**薄壳**）。

判据本体已抽成 `tracks/chapter_checks.py --chapter ch8`（ch9 起要复用同一套聚合逻辑，
复制一份＝两处判据迟早漂移）；**规则**在 `tracks/ch8_rules.py`（本文件不再持有任何期望值）。

本文件只把章号固定为 ch8 → **CLI 与读数与抽公共脚本前逐字相同**：
  python3 tracks/ch8_chapter_checks.py             # 扫 manuscripts/ch8-*.md
  python3 tracks/ch8_chapter_checks.py --selftest  # 自测（含**跨切片**负向用例）
  python3 tracks/ch8_chapter_checks.py --prove     # 证明用例能失败（换成不查的坏判据）
  python3 tracks/ch8_chapter_checks.py --nightly   # 夜间槽：**只在破线时说话**（干净 → NO_REPLY）
退出码：0 = 通过；1 = 有破（或 --prove 未变红）。
"""

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import chapter_checks  # noqa: E402

if __name__ == "__main__":
    sys.exit(chapter_checks.main(["--chapter", "ch8"] + sys.argv[1:]))
