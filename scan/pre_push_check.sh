#!/bin/sh
# 올리기 전 검사 (2026-12-19): 올라갈 worker.js에 문법 오류가 있으면 git push를 막는다.
#   12/19 새벽, 한 줄 코드 중간에 넣은 // 주석이 닫는 괄호를 삼켜 Cloudflare 배포가 13시간 넘게 전부 실패했고
#   아침 스캔이 앱에 안 나갔음. 틀린 서버 코드가 맥을 떠나지 못하게 여기서 막는다.
# 거는 법(맥마다 한 번): .git/hooks/pre-push 가 이 파일을 부른다.
# 쓰는 법: sh scan/pre_push_check.sh            (올라갈 커밋의 worker.js)
#          sh scan/pre_push_check.sh <파일>     (그 파일을 검사: 시험용)
# 문법 오류일 때만 1로 끝나 막는다. 검사 도구가 없거나 결과를 못 읽으면 알리고 통과시킨다(예약 올리기를 막지 않게).
JSC=/System/Library/Frameworks/JavaScriptCore.framework/Versions/Current/Helpers/jsc
ROOT=$(git rev-parse --show-toplevel 2>/dev/null) || exit 0
# 휴장일 목록이 앱·서버·holidays.json에서 서로 다르면 막음 (2026-12-25)
if [ -z "$1" ] && [ -f "$ROOT/scan/closed_day.py" ]; then
  python3 -B "$ROOT/scan/closed_day.py" same >&2 || { echo "올리기 막음: 휴장일 목록을 같게 맞춰요" >&2; exit 1; }
fi
[ -x "$JSC" ] || { echo "올리기 전 검사: jsc가 없어 건너뜀" >&2; exit 0; }
[ -f "$ROOT/scan/check_worker.js" ] || exit 0
if [ -n "$1" ]; then
  OUT=$("$JSC" "$ROOT/scan/check_worker.js" -- "$1" 2>&1)
else
  TMP=$(mktemp -t worker_check) || exit 0
  git -C "$ROOT" show HEAD:worker.js > "$TMP" 2>/dev/null || { rm -f "$TMP"; exit 0; }
  OUT=$("$JSC" "$ROOT/scan/check_worker.js" -- "$TMP" 2>&1)
  rm -f "$TMP"
fi
case "$OUT" in
  SYNTAX*) echo "올리기 막음: worker.js 문법 오류 → $OUT" >&2; exit 1 ;;
  OK*) exit 0 ;;
  *) echo "올리기 전 검사: 결과를 못 읽어 건너뜀 ($OUT)" >&2; exit 0 ;;
esac
