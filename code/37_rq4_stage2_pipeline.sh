#!/bin/bash
# RQ4 2단계 이어달리기(D32): 실험 150회가 다 모이면 가리기 → 사람 표본 → LLM 채점 A·B → 불일치표 → 읽기용 번역.
# 설정·기준서는 1단계와 같음. 단계마다 실패하면 멈춘다. 다시 실행하면 저장된 것은 건너뜀.
cd "$(dirname "$0")/.." || exit 1
export PYTHONUTF8=1
SC=etc/ai_experiment/scoring
n() { ls etc/ai_experiment/api_runs | grep -cE "r(1[1-9]|20)\.json"; }
alive() { powershell.exe -NoProfile -Command "if (Get-CimInstance Win32_Process -Filter \"name='python.exe'\" | ? { \$_.CommandLine -match '19b?_rq4' }) {exit 0} else {exit 1}"; }
for t in 1 2 3 4; do
  while true; do alive && { sleep 30; continue; }; sleep 20; alive || break; done  # 앞선 실행이 끝날 때까지(중복 실행 방지)
  [ "$(n)" -ge 150 ] && break
  echo "남은 실행 이어 감 ($t), 저장 $(n)회"
  python -u code/19b_rq4_resume_loop.py "" 2; r=$?
  [ $r -eq 2 ] && { echo "STOP 잔액·인증 문제"; exit 2; }
done
[ "$(n)" -eq 150 ] || { echo "STOP 실험 $(n)회"; exit 3; }
echo "EXPERIMENT_DONE $(date)"
python code/21_rq4_blind.py blind || exit 4
[ -f $SC/human_sample_codes_s2.csv ] || python code/36_rq4_stage2_sheets.py sample || exit 5
for s in A B; do
  for t in 1 2 3 4 5; do
    python -u code/31_rq4_llm_scoring.py score --scorer $s | tee /tmp/score_$s.txt | grep -v 완료 || true
    grep -q "남은 0개" /tmp/score_$s.txt && break
    sleep 60
  done
  grep -q "남은 0개" /tmp/score_$s.txt || { echo "STOP 채점자 $s 미완료"; exit 6; }
done
echo "SCORING_DONE $(date)"
python code/31_rq4_llm_scoring.py compare | grep 전체 ; python code/36_rq4_stage2_sheets.py disagree || exit 7
python code/32_rq4_translate_sample.py --set human_s2 | grep -v " ok \| skip"
python code/32_rq4_translate_sample.py --set adjudication_s2 | grep -v " ok \| skip"
echo "ALL_DONE $(date)"
