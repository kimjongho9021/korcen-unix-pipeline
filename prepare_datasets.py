import csv
import os

# 1. LoL 필터링 리스트 (3,272개 변형 비속어 -> 전부 라벨 1)
lol_src = os.path.join("data_lol", "리그오브레전드_필터링리스트_2020.txt")
lol_count = 0
with open(lol_src, "r", encoding="utf-8", errors="replace") as fin, \
     open("lol_dataset.txt", "w", encoding="utf-8") as fout:
    for line in fin:
        word = line.strip().replace("\n", " ").replace("\r", " ")
        if word:
            fout.write(f"{word}|1\n")
            lol_count += 1

print(f"[완료] lol_dataset.txt 생성: 총 {lol_count:,}개 (전부 변형 비속어)")

# 2. 스마일게이트 UnSmile (악플/욕설=1, clean=0 만 깔끔하게 추출)
unsmile_files = [
    os.path.join("data_unsmile", "unsmile_train_v1.0.tsv"),
    os.path.join("data_unsmile", "unsmile_valid_v1.0.tsv"),
]
bad_cnt, clean_cnt = 0, 0
with open("unsmile_dataset.txt", "w", encoding="utf-8") as fout:
    for path in unsmile_files:
        with open(path, "r", encoding="utf-8", errors="replace") as fin:
            reader = csv.DictReader(fin, delimiter="\t")
            for row in reader:
                text = row["문장"].strip().replace("\n", " ").replace("\r", " ")
                if not text:
                    continue
                is_bad = row.get("악플/욕설", "0").strip() == "1"
                is_clean = row.get("clean", "0").strip() == "1"

                if is_bad and not is_clean:
                    fout.write(f"{text}|1\n")
                    bad_cnt += 1
                elif is_clean and not is_bad:
                    fout.write(f"{text}|0\n")
                    clean_cnt += 1

print(f"[완료] unsmile_dataset.txt 생성: 총 {bad_cnt + clean_cnt:,}개 (악플/욕설 {bad_cnt:,}개, 정상 {clean_cnt:,}개)")