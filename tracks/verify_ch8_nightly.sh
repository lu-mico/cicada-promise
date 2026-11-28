#!/usr/bin/env bash
# 兼容入口 —— ch8 夜间验收已并入 `tracks/verify_chapter_nightly.sh`（**按章参数化**，2026-11-29）。
#
# 为什么并：原来整份写死 ch8（glob `ch8-*.md`、入口 `ch8_chapter_checks.py`）
# → 换章就要复制一份，且复制品迟早与原件漂移（判据两处＝两处会吵架）。
# 现在一份脚本按 `--chapter` 走；本文件只把章号固定为 ch8 → **读数与并入前逐字相同**。
# 建议直接用统一入口：`bash tracks/verify_chapter_nightly.sh --chapter ch9`
set -u
exec bash "$(dirname "$0")/verify_chapter_nightly.sh" --chapter ch8 "$@"
