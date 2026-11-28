#!/usr/bin/env bash
# 夜间验收（22:05 槽用 · 2026-11-24 立 · 2026-11-29 按章参数化）—— **两件事**
#   ① 当日切片交付检查（沿用 verify_daily_slice.sh 的按章口径，`CHAPTER=<章>`）
#   ② **整章级**判据（跨切片累加）→ 只在**已有切片**时跑
#      （零切片不假警报：夜里若一章都还没交，① 会报，不必这里再报一次）
#
# ⚠️ **为什么要单独一层**：D2「三十年前」这类口径是**整章 1 次**，而**单切片门禁是「每场 1 次」**
#    → 只跑①（逐场）会漏掉「A1 一次 + A3 一次」的整章超限 → **必须有一处整章可见的聚合**。
#    （2026-11-24 实测：单场门禁对跨场超限全绿。）
#
# 用法：
#   bash tracks/verify_chapter_nightly.sh --chapter ch9
#   bash tracks/verify_chapter_nightly.sh                # 默认 ch8（＝原 verify_ch8_nightly.sh 的行为）
#
# 📌 **按章参数化（2026-11-29）**：原来整份写死 ch8（glob `ch8-*.md`、脚本名 `ch8_chapter_checks.py`）
#    → 切到 ch9 就**验的不是本章**（ch7 G5 的同一教训）。现由 `--chapter` 推导三处：
#    切片 glob／整章判据入口／文案里的章号。`tracks/verify_ch8_nightly.sh` 只是薄壳（固定 ch8）。
#
# 输出语义（与 verify_daily_slice.sh 一致）：一切正常 → **只印 NO_REPLY**（＝静默，不刷屏）；
# 有破线 → 印破线内容（进频道，由人看）。**退出码恒 0**（不拿退出码吓人，避免假警报）。
#
# 📌 **REPO 默认值＝本脚本所在仓的根**（2026-11-24 修）：本脚本早先写死
#    `REPO="${REPO:-<真仓绝对路径>}"` → 在 /tmp 的 clone 里直接跑它，**实际判的是真仓**
#    （真仓零切片 → 一切「绿」→ 差点误报「整章判据没接上」）。
#    → **副本测副本、真仓跑真仓**（默认已对）；**显式 `REPO=` 只在「要测别处」时才给**。
#    ⚠️ **测试必须带 DRY_RUN=1**：`verify_daily_slice.sh` 判定「宿主漏跑」时会**真的**
#    `openclaw cron run be2b1e10` **补跑**（那会把作者叫醒）→ 端到端测试一律 `DRY_RUN=1`。
#    （生产路径本来就该补跑 —— 这是对的；只是测的人要知道。）
#
# 📌 **登记未做**：退出码恒 0 ⇒ cron `lastRunStatus` 永远是 ok → **万一 announce 投递失败，
#    破线就只剩日志**（频道里没有）。本轮判定：**保持退出码恒 0**（house 规矩：不拿退出码吓人）
#    → 投递失败这一情形登记为「未做」，等真有需要再改（改法：破线时 exit 1 ＋ 给 22:05 槽加 failureAlert）。
set -u

CHAPTER="ch8"
while [ $# -gt 0 ]; do
  case "$1" in
    --chapter) CHAPTER="${2:-}"; shift 2 ;;
    --chapter=*) CHAPTER="${1#--chapter=}"; shift ;;
    *) echo "🔴 参数错：不认识的参数 $1（用法：--chapter ch9）"; exit 0 ;;
  esac
done
case "$CHAPTER" in
  ch[0-9]|ch[0-9][0-9]) ;;
  *) echo "🔴 夜间验收参数错：CHAPTER=$CHAPTER（形如 ch8／ch9）"; exit 0 ;;
esac

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="${REPO:-$(cd "$SCRIPT_DIR/.." && pwd)}"
cd "$REPO" 2>/dev/null || { echo "🔴 ${CHAPTER} 夜间验收失败：进不了项目仓 $REPO"; exit 0; }
[ -e "$REPO/.git" ] || { echo "🔴 ${CHAPTER} 夜间验收失败：REPO 不是 git 仓 $REPO → 拒绝在未知目录上判账"; exit 0; }

# ⚠️ REPO 要**显式透传**给内层脚本：它自己也有默认路径，不传就会去判真仓（上面那个坑）。
SLICE_OUT="$(REPO="$REPO" CHAPTER="$CHAPTER" bash tracks/verify_daily_slice.sh 2>&1)"

# 整章判据入口：本章薄壳优先；没有壳但有 `<章>_rules.py` → 走通用脚本（ch9 起就是这条）。
CHAP_OUT=""
if ls manuscripts/${CHAPTER}-*.md >/dev/null 2>&1; then
  if [ -f "tracks/${CHAPTER}_chapter_checks.py" ]; then
    CHAP_OUT="$(python3 "tracks/${CHAPTER}_chapter_checks.py" --nightly 2>&1)"
  elif [ -f "tracks/${CHAPTER}_rules.py" ]; then
    CHAP_OUT="$(python3 tracks/chapter_checks.py --chapter "$CHAPTER" --nightly 2>&1)"
  else
    # **缺即判红**（不能静默跳过：整章口径无人守 ＝ 假绿）
    CHAP_OUT="[ERROR] ${CHAPTER} 缺整章级判据（既无 tracks/${CHAPTER}_chapter_checks.py，也无 tracks/${CHAPTER}_rules.py）"
  fi
fi

if [ -n "$CHAP_OUT" ] && [ "$CHAP_OUT" != "NO_REPLY" ]; then
  echo "🔴 ${CHAPTER} 整章级判据破线（22:05 夜间验收）"
  echo "$CHAP_OUT"
  if [ -n "$SLICE_OUT" ] && [ "$SLICE_OUT" != "NO_REPLY" ]; then
    echo "—— 当日切片检查同时有话："
    echo "$SLICE_OUT"
  fi
  exit 0
fi

if [ -n "$SLICE_OUT" ] && [ "$SLICE_OUT" != "NO_REPLY" ]; then
  echo "$SLICE_OUT"
  exit 0
fi

echo NO_REPLY
