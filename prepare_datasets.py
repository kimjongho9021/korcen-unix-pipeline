import csv
import urllib.request
import urllib.parse

HEADERS = {"User-Agent": "Mozilla/5.0"}

URLS = {
    "dataset": "https://raw.githubusercontent.com/2runo/Curse-detection-data/master/dataset.txt",
    "unsmile_train": "https://raw.githubusercontent.com/smilegate-ai/korean_unsmile_dataset/main/unsmile_train_v1.0.tsv",
    "unsmile_valid": "https://raw.githubusercontent.com/smilegate-ai/korean_unsmile_dataset/main/unsmile_valid_v1.0.tsv",
}

LOL_FILENAME = urllib.parse.quote("리그오브레전드_필터링리스트_2020.txt")
LOL_URLS = [
    f"https://raw.githubusercontent.com/Tanat05/korean-profanity-resources/main/{LOL_FILENAME}",
    f"https://raw.githubusercontent.com/Tanat05/korean-profanity-resources/master/{LOL_FILENAME}",
]


def download_text(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.read().decode("utf-8", errors="replace")


def build_2runo_dataset():
    print("[1/3] 2runo 악성 댓글 데이터셋(dataset.txt) 다운로드 중...")
    raw = download_text(URLS["dataset"])
    lines = [ln.strip() for ln in raw.splitlines() if "|" in ln]
    with open("dataset.txt", "w", encoding="utf-8") as f:
        for ln in lines:
            f.write(ln + "\n")
    print(f"  -> 완료: dataset.txt ({len(lines):,}건)")


def build_unsmile_dataset():
    print("[2/3] Smilegate AI UnSmile 데이터셋(unsmile_dataset.txt) 다운로드 및 변환 중...")
    out_lines = []
    for key in ("unsmile_train", "unsmile_valid"):
        raw = download_text(URLS[key])
        reader = csv.DictReader(raw.splitlines(), delimiter="\t")
        for row in reader:
            text = row.get("문장", "").replace("|", " ").strip()
            if not text:
                continue
            if row.get("악플/욕설", "0").strip() == "1":
                out_lines.append(f"{text}|1")
            elif row.get("clean", "0").strip() == "1":
                out_lines.append(f"{text}|0")
    with open("unsmile_dataset.txt", "w", encoding="utf-8") as f:
        for ln in out_lines:
            f.write(ln + "\n")
    print(f"  -> 완료: unsmile_dataset.txt ({len(out_lines):,}건)")


def build_lol_dataset():
    print("[3/3] Tanat05 게임 채팅 변형 데이터셋(lol_dataset.txt) 다운로드 및 변환 중...")
    raw = None
    last_err = None
    for url in LOL_URLS:
        try:
            raw = download_text(url)
            break
        except Exception as e:
            last_err = e
    if raw is None:
        raise last_err

    words = [w.replace("|", " ").strip() for w in raw.splitlines() if w.strip()]
    with open("lol_dataset.txt", "w", encoding="utf-8") as f:
        for w in words:
            f.write(f"{w}|1\n")
    print(f"  -> 완료: lol_dataset.txt ({len(words):,}건)")


if __name__ == "__main__":
    build_2runo_dataset()
    build_unsmile_dataset()
    build_lol_dataset()
    print("\n모든 벤치마크 데이터셋(3종) 준비가 완료되었습니다.")