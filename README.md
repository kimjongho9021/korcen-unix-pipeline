# korcen-unix-pipeline

한글 유니코드·음운 정규화 유닉스 파이프라인(`|`)을 활용하여 오픈소스 한국어 비속어 필터([korcen](https://github.com/Tanat05/Korcen))의 변형·우회 탐지 성능을 개선한 프로젝트입니다.

---

## 1. 프로젝트 개요

기존 `korcen` 라이브러리는 기본적인 비속어와 일부 초성 표현은 빠르게 판별하지만, 실제 온라인 환경에서 빈번히 발생하는 **된소리 표기(`씨발`), 단어 내 노이즈 삽입(`시1발`), 자모 분리(`ㅅㅣ발`, `시바ㄹ`), 모음 장음화(`시이이발`)** 등 다양한 변형 표현을 놓치는 한계가 있습니다.

본 프로젝트는 원본 `korcen` 패키지를 직접 수정하지 않고, 유닉스 표준 입출력 파이프라인 앞단에 경량 전처리 필터(`korcen_norm.py`)를 결합하여 **실시간 처리 속도(0.18~1.80초)**를 유지하면서 3종의 공개 데이터셋 모두에서 일관된 성능 향상을 달성했습니다.

```text
[데이터 공급]             [전처리 필터]                             [판별 및 채점]
dataset.txt  ──(pipe)──▶  korcen_norm.py [--dict] [--strict]  ──▶  benchmark_pipe.py (korcen)
```

---

## 2. 주요 개선 내용 및 핵심 원리

### 1) 한글 유니코드 기반 6단계 정규화 알고리즘 (`korcen_norm.py`)
한글 완성형 음절의 유니코드 수식($\text{0xAC00} + \text{초성}\times 588 + \text{중성}\times 28 + \text{종성}$)을 활용해 글자를 초·중·종성 단위로 분해·재조립합니다.

1. **투명 문자 및 유사 문자 정리:** 제로폭 공백(`\u200b`, `ㅤ`), 원문자 한글(`㉥` → `ㅂ`), 시각적 유사 문자(`人` → `ㅅ`, `I` → `ㅣ`, `r` → `ㅏ`) 복원
2. **단어 내 노이즈 제거:** 한글 사이에 삽입된 단일 숫자(1자리) 또는 기호(1~2글자) 정밀 제거 (`시1발`, `시..발` → `시발`)
3. **자모 및 단독 종성 조합 오토마타:** 분리된 자모(`ㅅㅣ발` → `시발`) 및 받침 없는 음절 뒤 단독 자음(`시바ㄹ` → `시발`, `병시ㄴ` → `병신`) 자동 결합
4. **반복 초성 축약:** 일상 표현(`ㅋㅋ`, `ㅎㅎ`, `ㅇㅇ`, `ㄴㄴ`)을 제외한 연속 중복 초성 압축 (`ㅅㅅㅂㅂ` → `ㅅㅂ`)
5. **모음 장음화 압축:** 받침 없는 음절 뒤 같은 모음 계열의 `ㅇ` 초성 음절을 흡수·압축 (`시이이발` → `시발`, `벼어엉신` → `병신`)
6. **된소리 평음화 및 끝소리 대표음화:** 된소리 초성(`씨발` → `시발`)과 겹받침(`시밟` → `시발`)을 표준 발음으로 통일 (정상 동사 `쫓`/`쫒` 충돌 예외 처리 포함)

### 2) 이중 뷰(Dual-View) 프로토콜 (`<<<NORM>>>`)
정규화 과정에서 기존에 잘 탐지되던 원본 표현(`개새끼` 등)이 손실되는 것을 막기 위해, `원본<<<NORM>>>정규화본` 형태로 파이프에 전달하여 후단 `korcen.check()`에서 둘 중 하나라도 탐지되면 욕설로 판정합니다.

### 3) 선택형 외부 사용자 사전 (`--dict`)
원본 `korcen`에서 정책상 제외된 대표 비속어(`존나` 등)를 서비스 환경에 따라 유연하게 추가할 수 있도록 `--dict` CLI 옵션을 제공합니다. 앞단 6단계 정규화가 먼저 수행되므로 사전에 `존나` 한 줄만 등록해도 `조오온나`, `존1나`, `쫀나`, `ㅈㅗㄴㄴㅏ`까지 자동으로 탐지되며, 일치 시 `<<<DICT_HIT>>>` 신호로 후단 검사를 생략해 속도를 최적화합니다.

---

## 3. 파일 구성

| 파일명 | 설명 |
| :--- | :--- |
| `korcen_norm.py` | 6단계 한글 유니코드·음운 정규화 및 `--dict`, `--strict` CLI 옵션을 지원하는 전처리 필터 |
| `benchmark_pipe.py` | 파이프로 전달된 문장을 순정 `korcen`으로 판정하고 정확도·오탐지·미탐지·소요 시간을 집계 |
| `demo.py` | 사용자가 직접 입력한 문장에 대해 원본 `korcen`과 개선 필터의 판정 결과를 실시간 비교 시연 |
| `prepare_datasets.py` | 외부 공개 데이터셋(UnSmile, LoL 리스트)을 파이프라인 표준 형식(`문장\|라벨`)으로 변환 |
| `custom_dict.txt` | `--dict` 옵션 테스트용 외부 사용자 금칙어 사전 (`존나` 1개 등록) |

---

## 4. 설치 및 실행 방법

### 1) 환경 설정
```bash
# Python 3.8 이상 권장
pip install -r requirements.txt
```

### 2) 실시간 대화형 비교 시연 (`demo.py`)
```powershell
# 기본 순수 알고리즘 모드 시연
python demo.py

# 사용자 사전(--dict) 포함 모드 시연
python demo.py --dict custom_dict.txt
```

### 3) 유닉스 파이프라인 벤치마크 실행
**Windows (CMD / Anaconda Prompt)**
```powershell
chcp 65001
type dataset.txt | python korcen_norm.py | python benchmark_pipe.py
type dataset.txt | python korcen_norm.py --dict custom_dict.txt | python benchmark_pipe.py
```

**Linux / macOS**
```bash
cat dataset.txt | python3 korcen_norm.py | python3 benchmark_pipe.py
cat dataset.txt | python3 korcen_norm.py --dict custom_dict.txt | python3 benchmark_pipe.py
```

---

## 5. 3종 공개 데이터셋 벤치마크 결과

| 데이터셋 | 순정 `korcen` (Before) | 기본 모드 (정규화 필터) | `--dict` 모드 (필터+사전) | 최종 변화 (Before 대비) |
| :--- | :---: | :---: | :---: | :---: |
| **`dataset.txt`** (5,825건) | 81.58%<br>(FP 49 / FN 1,024 / 0.73초) | **82.54%**<br>(FP 50 / FN 967 / 1.18초) | **84.17%**<br>(FP 58 / FN 864 / 1.13초) | **+2.59%p**<br>(FN -160건) |
| **`unsmile_dataset.txt`** (8,603건) | 68.37%<br>(FP 102 / FN 2,619 / 1.10초) | **70.09%**<br>(FP 104 / FN 2,469 / 1.80초) | **70.14%**<br>(FP 164 / FN 2,405 / 1.75초) | **+1.77%p**<br>(FN -214건) |
| **`lol_dataset.txt`** (3,272건) | 29.83%<br>(FP 0 / FN 2,296 / 0.13초) | **35.42%**<br>(FP 0 / FN 2,113 / 0.20초) | **35.57%**<br>(FP 0 / FN 2,108 / 0.18초) | **+5.74%p**<br>(FN -188건) |

---

## 6. 참고 오픈소스 및 데이터셋 출처

* **원본 오픈소스 (`korcen`):** https://github.com/Tanat05/Korcen.git
* **커뮤니티 댓글 데이터셋 (`dataset.txt`):** https://github.com/2runo/Curse-detection-data.git
* **스마일게이트 AI 혐오 표현 데이터셋 (`UnSmile`):** https://github.com/smilegate-ai/korean_unsmile_dataset.git
* **LoL 게임 채팅 필터링 리스트 (`LoL`):** https://github.com/Tanat05/korean-profanity-resources.git