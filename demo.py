import os
import sys
import argparse
from korcen import korcen
import korcen_norm as kn

# 윈도우 터미널에서 한글 입출력 및 ANSI 색상 정상 표시 설정
os.system("")
sys.stdin.reconfigure(encoding='utf-8', errors='replace')
sys.stdout.reconfigure(encoding='utf-8')

RED = "\033[91m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
CYAN = "\033[96m"
BOLD = "\033[1m"
RESET = "\033[0m"


def fmt_result(is_profane):
    if is_profane:
        return f"{RED}{BOLD}욕설 탐지 (True){RESET}"
    return f"{GREEN}정상 판정 (False){RESET}"


def main():
    parser = argparse.ArgumentParser(description="korcen 개선 파이프라인 실시간 비교 시연")
    parser.add_argument("--strict", action="store_true", help="엄격 모드 활성화")
    parser.add_argument("--dict", dest="dict_path", default=None, help="사용자 사전 파일 경로")
    args = parser.parse_args()

    custom_words = kn.load_custom_dict(args.dict_path) if args.dict_path else []

    mode_info = "기본 음운·유니코드 정규화"
    if args.strict:
        mode_info += " + 엄격 모드(--strict)"
    if args.dict_path:
        mode_info += f" + 사용자 사전({args.dict_path})"

    print("=" * 64)
    print(f"{BOLD}{CYAN}  [실시간 비교 시연] 원본 korcen vs 개선 파이프라인{RESET}")
    print(f"  적용 모드 : {mode_info}")
    print("  종료 방법 : q 또는 exit 입력")
    print("=" * 64)

    while True:
        try:
            text = input(f"\n{BOLD}문장 입력 > {RESET}").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n시연을 종료합니다.")
            break

        if not text:
            continue
        if text.lower() in ("q", "exit", "quit"):
            print("시연을 종료합니다.")
            break

        # 1. 원본 korcen 단독 검사
        orig_hit = korcen.check(text)

        # 2. 개선 파이프라인 정규화 및 검사
        variants = kn.generate_variants(text, strict=args.strict)
        norm_text = variants[-1]

        dict_hit = bool(custom_words and any(w in v for v in variants for w in custom_words))
        pipe_hit = dict_hit or any(korcen.check(v) for v in variants)

        # 탐지 근거 표시
        reason = ""
        if pipe_hit and not orig_hit:
            if dict_hit and not any(korcen.check(v) for v in variants):
                reason = f"  {YELLOW}◀ 사용자 사전 + 정규화로 추가 탐지!{RESET}"
            else:
                reason = f"  {YELLOW}◀ 음운·유니코드 정규화로 추가 탐지!{RESET}"

        print("-" * 64)
        print(f"  입력 원문       : {text}")
        if norm_text != text:
            print(f"  정규화 변환 결과: {CYAN}{norm_text}{RESET}")
        else:
            print(f"  정규화 변환 결과: (변환 없음)")
        print(f"  [1] 원본 korcen : {fmt_result(orig_hit)}")
        print(f"  [2] 개선 필터   : {fmt_result(pipe_hit)}{reason}")
        print("-" * 64)


if __name__ == "__main__":
    main()