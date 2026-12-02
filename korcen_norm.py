import sys
import re
import argparse
import unicodedata

sys.stdin.reconfigure(encoding='utf-8', errors='replace')
sys.stdout.reconfigure(encoding='utf-8')

# 한글 유니코드 조합 테이블 (0xAC00 + 초성*588 + 중성*28 + 종성)
CHO_MAP = {ch: i for i, ch in enumerate("ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ")}
JUNG_MAP = {ch: i for i, ch in enumerate("ㅏㅐㅑㅒㅓㅔㅕㅖㅗㅘㅙㅚㅛㅜㅝㅞㅟㅠㅡㅢㅣ")}
JONG_LIST = [
    "", "ㄱ", "ㄲ", "ㄳ", "ㄴ", "ㄵ", "ㄶ", "ㄷ", "ㄹ", "ㄺ", "ㄻ", "ㄼ",
    "ㄽ", "ㄾ", "ㄿ", "ㅀ", "ㅁ", "ㅂ", "ㅄ", "ㅅ", "ㅆ", "ㅇ", "ㅈ", "ㅊ",
    "ㅋ", "ㅌ", "ㅍ", "ㅎ"
]
JONG_MAP = {ch: i for i, ch in enumerate(JONG_LIST) if ch}

# 장음화 압축용 모음 계열 매핑
VOWEL_GROUPS = {
    0: {0}, 2: {0}, 9: {0},
    4: {4}, 6: {4}, 14: {4},
    8: {8}, 12: {8},
    13: {13}, 17: {13},
    18: {18},
    20: {20}, 19: {20}, 16: {20},
    1: {1}, 5: {5}
}

# [기본 안전] 된소리 -> 평음
FORTIS_CHO_MAP = {1: 0, 4: 3, 8: 7, 10: 9, 13: 12}  # ㄲ->ㄱ, ㄸ->ㄷ, ㅃ->ㅂ, ㅆ->ㅅ, ㅉ->ㅈ
FORTIS_JAMO_MAP = str.maketrans("ㄲㄸㅃㅆㅉ", "ㄱㄷㅂㅅㅈ")

# [기본 안전] 한국어 끝소리 규칙 / 겹받침 대표음화
CODA_REPRESENT_MAP = {
    2: 1, 3: 1, 24: 1,          # ㄲ, ㄳ, ㅋ -> ㄱ (개샊 -> 개색)
    11: 8, 12: 8, 13: 8, 15: 8, # ㄼ, ㄽ, ㄾ, ㅀ -> ㄹ (시밟 -> 시발)
    18: 17, 26: 17,             # ㅄ, ㅍ -> ㅂ (앂 -> 씹)
}

# [--strict 전용] 거센소리 평음화 및 유사모음 통합
ASPIRATED_CHO_MAP = {14: 12, 15: 0, 16: 3, 17: 7}
VOWEL_UNIFY_MAP = {5: 1, 10: 1, 15: 1, 16: 20, 19: 20, 9: 0}
ALL_CONSONANT_JAMO_MAP = str.maketrans("ㄲㄸㅃㅆㅉㅊㅋㅌㅍ", "ㄱㄷㅂㅅㅈㅈㄱㄷㅂ")

# [알고리즘 1~5] 정규표현식 규칙
INVISIBLE_RE = re.compile(r"[\u200b-\u200f\u2060\ufeff\u115f\u1160\u3164\uffa0]+")
ENCLOSED_HANGUL_RE = re.compile(r"[\u3200-\u321E\u3260-\u327E]")
HOMOGLYPH_ZERO_RE = re.compile(r"(?<=[가-힣ㄱ-ㅎ])0(?=[가-힣ㄱ-ㅎIl|])")
HOMOGLYPH_R_RE = re.compile(r"(?<=[ㄱ-ㅎ])r(?![a-zA-Z])")
HOMOGLYPH_I_RE = re.compile(r"(?<=[ㄱ-ㅎ])[Il|](?![a-zA-Z])")
INWORD_NOISE_RE = re.compile(
    r"(?<=[가-힣ㄱ-ㅎㅏ-ㅣ])(?:[0-9\uFF10-\uFF19\u2460-\u2473]|[@#$%^&*.,_\-~`=+;:'\"/\\|!]{1,2})(?=[가-힣ㄱ-ㅎㅏ-ㅣ])"
)
REPEAT_CONSONANT_RE = re.compile(r"([ㄱㄲㄷㄸㄹㅁㅂㅃㅅㅆㅈㅉㅊㅌㅍ])\1+")
REPEAT_SYLLABLE_RE = re.compile(r"([가-힣])\1+")


def clean_invisible_and_homoglyphs(text):
    text = unicodedata.normalize("NFC", text)
    text = INVISIBLE_RE.sub("", text)
    text = ENCLOSED_HANGUL_RE.sub(
        lambda m: unicodedata.normalize("NFKC", m.group(0)).strip("()"), text
    )
    text = text.replace("人", "ㅅ")
    text = HOMOGLYPH_ZERO_RE.sub("ㅇ", text)
    text = HOMOGLYPH_R_RE.sub("ㅏ", text)
    text = HOMOGLYPH_I_RE.sub("ㅣ", text)
    return text


def compose_jamo(text):
    res = []
    n = len(text)
    i = 0
    while i < n:
        ch = text[i]
        if ch in CHO_MAP and i + 1 < n and text[i + 1] in JUNG_MAP:
            cho = CHO_MAP[ch]
            jung = JUNG_MAP[text[i + 1]]
            jong = 0
            step = 2
            if i + 2 < n and text[i + 2] in JONG_MAP:
                if not (i + 3 < n and text[i + 3] in JUNG_MAP):
                    jong = JONG_MAP[text[i + 2]]
                    step = 3
            res.append(chr(0xAC00 + cho * 588 + jung * 28 + jong))
            i += step
        elif (
            res
            and '가' <= res[-1] <= '힣'
            and ch in JONG_MAP
            and ch not in {'ㅋ', 'ㅎ'}
            and not (i + 1 < n and text[i + 1] in JUNG_MAP)
            and not (i + 1 < n and text[i + 1] == ch)
        ):
            prev_code = ord(res[-1]) - 0xAC00
            if prev_code % 28 == 0:
                res[-1] = chr(0xAC00 + prev_code + JONG_MAP[ch])
                i += 1
                continue
            res.append(ch)
            i += 1
        else:
            res.append(ch)
            i += 1
    return "".join(res)


def compress_elongated_korean(text):
    res = []
    for ch in text:
        if res and '가' <= res[-1] <= '힣':
            prev_code = ord(res[-1]) - 0xAC00
            prev_cho = prev_code // 588
            prev_jung = (prev_code % 588) // 28
            prev_jong = prev_code % 28

            if '가' <= ch <= '힣' and prev_jong == 0:
                curr_code = ord(ch) - 0xAC00
                curr_cho = curr_code // 588
                curr_jung = (curr_code % 588) // 28
                curr_jong = curr_code % 28
                if curr_cho == 11 and curr_jung in VOWEL_GROUPS.get(prev_jung, set()):
                    res[-1] = chr(0xAC00 + prev_cho * 588 + prev_jung * 28 + curr_jong)
                    continue
            elif ch in JUNG_MAP and prev_jong == 0:
                if JUNG_MAP[ch] in VOWEL_GROUPS.get(prev_jung, set()):
                    continue
        res.append(ch)
    return "".join(res)


def normalize_fortis_and_coda(text):
    res = []
    for ch in text:
        if '가' <= ch <= '힣':
            code = ord(ch) - 0xAC00
            cho = code // 588
            jung = (code % 588) // 28
            jong = code % 28
            # '쫓'/'쫒' -> '좇'/'좆' 충돌 방지
            if cho in FORTIS_CHO_MAP and not (cho == 13 and jong in (22, 23)):
                cho = FORTIS_CHO_MAP[cho]
            jong = CODA_REPRESENT_MAP.get(jong, jong)
            ch = chr(0xAC00 + cho * 588 + jung * 28 + jong)
        res.append(ch)
    return "".join(res).translate(FORTIS_JAMO_MAP)


def normalize_strict_phonetic(text):
    res = []
    for ch in text:
        if '가' <= ch <= '힣':
            code = ord(ch) - 0xAC00
            cho = code // 588
            jung = (code % 588) // 28
            jong = code % 28
            jung = VOWEL_UNIFY_MAP.get(jung, jung)
            if not (cho == 13 and jong in (22, 23)):
                cho = FORTIS_CHO_MAP.get(cho, cho)
            cho = ASPIRATED_CHO_MAP.get(cho, cho)
            jong = CODA_REPRESENT_MAP.get(jong, jong)
            res.append(chr(0xAC00 + cho * 588 + jung * 28 + jong))
        else:
            res.append(ch.translate(ALL_CONSONANT_JAMO_MAP))
    return "".join(res)


def generate_variants(text, strict=False):
    pre = clean_invisible_and_homoglyphs(text)
    pre = INWORD_NOISE_RE.sub("", pre)
    pre = compose_jamo(pre)
    pre = REPEAT_CONSONANT_RE.sub(r"\1", pre)
    pre = compress_elongated_korean(pre)

    variants = [text, pre, normalize_fortis_and_coda(pre)]

    if strict:
        dedup = REPEAT_SYLLABLE_RE.sub(r"\1", pre)
        variants.append(normalize_strict_phonetic(dedup))

    return list(dict.fromkeys(variants))


def load_custom_dict(path):
    words = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            w = line.strip()
            if not w or w.startswith("#"):
                continue
            words.append(w)
            norm_w = normalize_fortis_and_coda(w)
            if norm_w != w:
                words.append(norm_w)
    return list(dict.fromkeys(words))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="한국어 유니코드·음운 규칙 기반 비속어 필터 전처리 파이프라인"
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="거센소리 평음화, 유사모음 통합, 중복 음절 축약 활성화",
    )
    parser.add_argument(
        "--dict",
        dest="dict_path",
        default=None,
        help="외부 사용자 금칙어 사전 파일 경로 (한 줄에 한 단어, # 주석 지원)",
    )
    args = parser.parse_args()

    custom_words = load_custom_dict(args.dict_path) if args.dict_path else []

    for line in sys.stdin:
        line = line.strip()
        if "|" not in line:
            continue
        text, label = line.rsplit("|", 1)
        label = label.strip()
        if label not in ("0", "1"):
            continue

        variants = generate_variants(text, strict=args.strict)
        payload = "<<<NORM>>>".join(variants)

        # 외부 사용자 사전 매칭 시 가짜 단어 주입 대신 전용 프로토콜 플래그 전달
        if custom_words and any(w in v for v in variants for w in custom_words):
            payload += "<<<DICT_HIT>>>"

        print(f"{payload}|{label}")