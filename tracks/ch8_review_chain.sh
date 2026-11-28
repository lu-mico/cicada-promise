#!/bin/zsh
# 兼容入口 —— 复审链本体在 `tracks/review_chain.sh`（**按章参数化**，2026-11-24 · G11a）。
#
# 为什么要有它：与 `tracks/ch7_review_chain.sh` 同一手势 —— ch8 的复审/回归命令
# 一律写「tracks/<章>_review_chain.sh」，脚本名本身就是章号，**拿错名字＝验错章**的风险最低。
# 本文件只把 CHAPTER 固定为 ch8 → 读数与 `CHAPTER=ch8 zsh tracks/review_chain.sh` 逐字相同。
#
# 用法：
#   bash tracks/ch8_review_chain.sh <定稿 sha>      # 跑全链
#   bash tracks/ch8_review_chain.sh --prove         # 只跑负向自测
# 建议直接用统一入口：`CHAPTER=ch9 zsh tracks/review_chain.sh <sha>`
set -u
export CHAPTER=ch8
exec zsh "$(dirname "$0")/review_chain.sh" "$@"
