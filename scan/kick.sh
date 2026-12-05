#!/bin/zsh
# 맥에서 GitHub 작업 깨우기 (해기 2026-12-04 "맥에서 깨워서")
# GitHub 예약 실행이 자주 빠져서(12/04 물길 공부 세 번·아침 물길 만들기 모두 안 돎), 맥의 launchd가 정해진 시간에 이걸 부른다.
# 지금 main 위에 'kick-<작업>-날짜' 표(태그)를 올리면 study.yml / flows.yml이 돌고, 다 돌면 표를 지운다.
# 토큰을 따로 쓰지 않고 평소 git push와 같은 로그인을 쓴다. 맥이 잠들어 있으면 깬 뒤 한 번 돈다(launchd).
# 쓰는 법: scan/kick.sh study | flows | scan | fill | preopen   (scan = 아침 스캔·두 계좌 주문, fill = 장 시작가 체결, preopen = Claude 장 전 판단)
export GIT_TERMINAL_PROMPT=0 PATH=/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin
w=$1
[[ $w == (study|flows|scan|fill|preopen) ]] || { echo "study · flows · scan · fill · preopen 중 하나"; exit 2; }
cd "${0:A:h}/.." || exit 1
t="kick-$w-$(date +%Y%m%d-%H%M)"
if git fetch -q origin main && git push -q origin "refs/remotes/origin/main:refs/tags/$t"; then
  echo "$(date '+%m/%d %H:%M') $t 보냄"
else
  echo "$(date '+%m/%d %H:%M') $t 실패"; exit 1
fi
