import sys
import time
from korcen import korcen

sys.stdin.reconfigure(encoding='utf-8', errors='replace')
sys.stdout.reconfigure(encoding='utf-8')

start_time = time.time()

total = 0
correct = 0
false_positive = 0
false_negative = 0

for line in sys.stdin:
    line = line.strip()
    if "|" not in line:
        continue

    payload, label = line.rsplit("|", 1)
    label = label.strip()
    if label not in ("0", "1"):
        continue

    expected = (label == "1")

    if "<<<DICT_HIT>>>" in payload:
        predicted = True
    else:
        variants = payload.split("<<<NORM>>>")
        predicted = any(korcen.check(v) for v in variants)

    total += 1
    if predicted == expected:
        correct += 1
    elif predicted and not expected:
        false_positive += 1
    elif not predicted and expected:
        false_negative += 1

elapsed = time.time() - start_time

print("=" * 55)
print("[벤치마크 결과] korcen 파이프라인 성적표")
print("=" * 55)
print(f"총 검사 문장 수            : {total:,}개 (소요 시간: {elapsed:.2f}초)")
print(f"정답 맞힌 개수             : {correct:,}개")
print(f"-> 최종 정확도             : {(correct / total) * 100:.2f}%")
print("-" * 55)
print(f"1. 정상 문장 오탐지 (오류) : {false_positive:,}개")
print(f"2. 실제 욕설 미탐지 (누락) : {false_negative:,}개")
print("=" * 55)