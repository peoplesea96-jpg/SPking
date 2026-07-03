# 조봉희 버전(SPking-main) NLP 모듈 병합 계획 (Merge Plan)

이 문서는 조봉희 버전(`SPking-main`)의 고도화된 NLP 모듈을 내 프로젝트(`backend/modules/`)로 안전하게 병합하기 위한 분석 결과를 정리한 것입니다.

---

## 1. 가져올 파일 목록 (신규 / 수정 / 삭제)

| 상태 | 파일 경로 | 주요 역할 및 의존성 |
|---|---|---|
| **[수정]** | [nlp_module.py](file:///c:/Users/ComHolic/Desktop/intel/0415/project/backend/modules/nlp_module.py) | NLP 분석 파이프라인(STT, 감정, 휴지, SPM, 피드백 등) 코어 모듈 |
| **[신규]** | [enums.py](file:///c:/Users/ComHolic/Desktop/intel/0415/project/backend/core/enums.py) | 발표 모드(`PresentationType`) Enum 정의 파일 (수정된 `nlp_module.py`가 직접 임포트하여 의존) |

> [!NOTE]
> CV 모듈, 통계(STAT) 모듈, DB 마이그레이션 스크립트, 그리고 사용자 사전 API 라우터 등은 병합 범위(NLP 모듈 및 직접 의존성)에서 제외하여 코드 수정 없이 진행합니다.

---

## 2. 각 파일의 핵심 변경 요약

### 1) `backend/modules/nlp_module.py` [수정]
- **Gemini LLM 호출 통합 및 최적화**: 기존 OpenAI + Gemini 2회 호출 구조에서 Gemini 1회 통합 호출로 변경. 프롬프트 청크 분할(`_split_transcript`) 및 병합(`_merge_chunk_results`) 로직이 추가되어 긴 발표 대본도 누락 없이 분석 가능.
- **결정론적 점수 산출**: 기존 LLM 응답에 의존하던 점수 산출 방식을 LLM 분석 결과(breakdown)의 존재 여부를 기반으로 하여 파이썬 코드가 결정론적으로 계산(`compute_logic_score`, `compute_clarity_score` 등)하여 표준편차를 0으로 고정.
- **음성학적 속도/휴지 지표 도입**: 
  - Word-level timestamp 기반으로 실제 발화 중의 속도인 `articulation_rate`(휴지 제외)와 전체 기준 속도 `speech_rate`(= spm) 분리.
  - 인접 단어 간의 공백을 계산하여 무음 구간인 휴지(`pauses`)를 추출 및 분류(`short`, `medium`, `strategic`).
- **추임새 필터링 고도화**: kiwi 형태소 분석 시 단순 단어 매칭 대신 직후 토큰 품사 검사를 통해 강조 부사(예: "진짜 좋다"의 "진짜")를 추임새에서 필터링하고 늘어진 발음(`prolongation`)과 반복 발음(`repetition`)을 정밀하게 구분.
- **발표학적 지표 추가**: 문장 길이/격식 여부(`sentence_diversity`) 및 전환어 균등도(`transition_distribution`) 추가 분석.
- **인터벌 분석 활성화**: 10초 윈도우별로 spm/filler/pause 신호를 결합한 '흥미 구간'(`intervals`) 추출 알고리즘 실제 구현.
- **사용자별 사전 연동 준비**: 분석 파라미터로 `custom_corrections` 및 `whisper_hints`를 주입받아 STT 후처리 및 Whisper STT의 `initial_prompt`에 자동 반영하도록 지원.

### 2) `backend/core/enums.py` [신규]
- 발표 모드를 나타내는 `PresentationType` Enum 클래스(`WEBCAM`, `STAGE`, `GENERAL`)를 정의.
- 입력 값을 안전하게 변환하는 `normalize()` 메서드 및 한국어 라벨 속성 `label_ko`를 제공하여 레거시 입력값 호환성을 보장.

---

## 3. NLP 반환 dict 키 변화 및 기존 계약 대조

조봉희 버전의 NLP 모듈은 **기존 계약(기존 API 스펙)의 모든 키를 온전히 유지(호환성 제공)하면서 다양한 고도화 지표 키들을 추가**하여 반환합니다.

### 1) 기존 계약 키 대조표

| 기존 계약 키 | 조봉희 버전 지원 여부 | 조봉희 버전에서의 처리 및 호환성 |
|---|---|---|
| `success` | 지원함 | `True` 고정 반환 |
| `filler_count` | 지원함 | 총 추임새 수 (필터링 적용 후) |
| `filler_rate` | 지원함 | 분당 추임새 비율 |
| `filler_timeline` | 지원함 | `[{word, timestamp, type}]` 형태로 확장되어 호환 유지 |
| `spm` | 지원함 | 전체 기준 분당 음절 수 |
| `wpm` | 지원함 | 호환성 유지를 위해 `spm` 값과 동일하게 복사하여 반환 |
| `spm_timeline` | 지원함 | 10초 단위 `spm` 타임라인 |
| `wpm_timeline` | 지원함 | 호환성 유지를 위해 `spm_timeline` 값과 동일하게 복사하여 반환 |
| `logic_score` | 지원함 | 결정론적 로직으로 점수 계산 및 반환 |
| `sentiment` | 지원함 | Gemini 분석 결과 (`Positive`/`Neutral`/`Serious`/`Confident`) |
| `nlp_emotion` | 지원함 | 호환성 유지를 위해 `sentiment` 값 복사 반환 |
| `sentiment_score` | 지원함 | 감정 점수 (0-100) |
| `emotion_category` | 지원함 | 감정 카테고리 (`POSITIVE`/`SERIOUS`/`NEGATIVE`) |
| `text_emotion_category` | 지원함 | 호환성 유지를 위해 `emotion_category` 값 복사 반환 |
| `speech_style` | 지원함 | 기존 발화 스타일 분석 결과 딕셔너리 유지 반환 |
| `improved_script` | 지원함 | 호환성 유지를 위해 `corrections` 리스트 복사 반환 |
| `transcript` | 지원함 | **Gemini가 STT 연음/오인식을 최종 교정하여 구조화한 텍스트** |
| `ai_comment` | 지원함 | 평문 피드백 코멘트 |
| `corrections` | 지원함 | `[{original, revised, reason}]` 형태의 교정 리스트 (최대 5개) |
| `intervals` | 지원함 | 기존 빈 배열(`[]`)에서 **10초 단위 속도/추임새/휴지 신호 결합 라벨 리스트**로 실체화 |
| `error` | 지원함 | 에러 메시지 (성공 시 `None`) |

### 2) 추가된 신규 분석 키 목록

- **세부 추임새 통계**: `filler_count_by_type` (형태별 개수), `prolongation_count` (늘어진 발음 수), `repetition_count` (반복 단어 수)
- **정밀 속도 분석**: `speech_rate` (전체 SPM), `articulation_rate` (휴지 제외 SPM), `spoken_seconds` (실제 발화 시간)
- **정밀 휴지(Pause) 분석**: 
  - `pauses`: 상세 휴지 구간 정보 `[{start, duration, type, position, prev_word}]`
  - `pause_count`: 총 휴지 횟수
  - `pause_count_by_type`: 휴지 유형별 통계 (`short`, `medium`, `strategic`)
  - `pause_count_by_position`: 휴지 위치별 통계 (`between_sentences`, `mid_sentence`)
  - `strategic_pause_per_minute`: 분당 의도된 침묵(1.0~3.0초)의 횟수
  - `pause_score`: 휴지 패턴 종합 점수 (0-100)
- **세부 평가지표 및 피드백**: 
  - `clarity_score`, `appropriateness_score`: 명확성 및 적합성 점수 (0-100)
  - `logic_breakdown`, `clarity_breakdown`, `appropriateness_breakdown`: 세부 항목 진단 결과 딕셔너리
  - `summary`: 발표 내용의 2~3문장 요약문
  - `feedback`: 세부 피드백 리스트 `{strengths[], improvements[], next_actions[]}`
  - `emotion_source`: 감정 판정 근거 소스 (`gemini`, `keyword_fallback`, `partial_fallback`)
- **텍스트 분석**: 
  - `raw_transcript`: Gemini 교정을 거치지 않은 사용자 사전만 반영된 순수 STT 원본 (디버깅/비교용)
  - `sentence_diversity`: 문장 단위 종결어미(격식/비격식 비율) 및 단장문 분포 분석 결과
  - `transition_distribution`: 발표 내 전환어 등장 분포 및 균등도 지표

---

## 4. requirements 추가 / 변경 패키지

기존 프로젝트의 [requirements.txt](file:///c:/Users/ComHolic/Desktop/intel/0415/project/backend/requirements.txt)와 비교하여 신규 모듈 구동에 필요한 의존성을 추가해야 합니다.

| 패키지 | 최소 요구 버전/값 | 용도 |
|---|---|---|
| `kiwipiepy` | (최신 권장) | 한국어 형태소 분석 (추임새 정밀 감지) |
| `youtube-transcript-api` | (최신 권장) | YouTube 자막 다운로드 및 번역 지원 |
| `json-repair` | (최신 권장) | Gemini의 손상된 JSON 문자열 응답 자동 복구 |
| `openai-whisper` | (최신 권장) | 로컬 Whisper STT 및 Word-level Timestamp 추출 |
| `bcrypt` | `==4.0.1` | passlib 라이브러리와의 호환성 버그 해결 (Day 0) |

> [!WARNING]
> 로컬 STT(`openai-whisper`) 최초 구동 시 Whisper 가중치 모델(기본 `small` 모델, 약 244MB)이 서버 환경에 다운로드되므로 이에 따른 초기 구동 시간이 소요될 수 있습니다.

---

## 5. 기존 프로젝트 글루(Glue)와의 충돌 및 어댑터 필요 여부

### 1) spm ↔ wpm 매핑 및 호환 키 처리
- **충돌 여부**: 없음.
- **분석**: 기존 프로젝트의 `routers/analysis.py` L170-177에는 구버전 NLP 모듈 대응을 위한 수동 키 복사 글루 코드가 구현되어 있습니다. 
  ```python
  # 조봉희 NLP 모듈 키 매핑 (spm -> wpm, improved_script -> corrections, spm_timeline -> wpm_timeline)
  if "spm" in nlp_result:
      nlp_result["wpm"] = nlp_result["spm"]
  if "spm_timeline" in nlp_result:
      nlp_result["wpm_timeline"] = nlp_result["spm_timeline"]
  if "improved_script" in nlp_result:
      nlp_result["corrections"] = nlp_result["improved_script"]
  ```
  조봉희 버전의 `nlp_module.py`는 내부에 이미 `wpm`, `wpm_timeline`, `improved_script` 키를 모두 복사하여 반환하므로 **어댑터(래퍼)는 불필요**합니다. 라우터의 해당 글루 코드가 유지되어도 중복 덮어쓰기만 발생하므로 정상 작동하지만, 병합 완료 후에는 라우터단의 글루 코드를 완전히 제거(cleanup)하여 단순화할 것을 권장합니다.

### 2) 오디오 경로 탐색 (.mp4 / .m4a)
- **충돌 여부**: 없음.
- **분석**:
  - `routers/analysis.py`는 디렉토리 내에 `.m4a` 오디오 전용 파일이 있을 경우 비디오 파일(`.mp4`) 대신 오디오 경로를 찾아 `nlp_module.analyze()`로 전달하는 글루 코드를 포함하고 있습니다.
  - 조봉희 버전의 `nlp_module.py` 내부 `analyze()` 및 `extract_audio()`에서도 파일 확장자가 `.m4a`로 끝나면 오디오 파일로 정확히 판별하여 불필요한 비디오 프레임 디코딩 없이 직접 WAV 추출을 수행합니다.
  - 또한 `nlp_module.py` 내부에 `f136.mp4`(영상 전용)가 실존하지 않고 오디오 전용 `f140.m4a`가 존재하는 특수 환경에 대한 폴백 로직도 2중으로 보호되어 있어 충돌 없이 동작합니다.

### 3) 어댑터(래퍼) 필요 여부
- **최종 결론**: **별도의 래퍼(Wrapper)나 어댑터는 불필요합니다.**
- **이유**:
  1. 기존의 호출 스펙(`analyze_from_url`, `analyze`)의 파라미터 시그니처와 반환 딕셔너리 구조가 기존 인터페이스와 100% 호환됩니다.
  2. 기존 라우터에서 전달하는 `pres_type` 문자열 인수(예: `general`, `WEBCAM`, `STAGE`)는 신규 모듈의 `PresentationType.normalize()` 메서드에 의해 내부적으로 안전하게 정규화되므로, 라우터 수준의 호출 규격 변경이 필요하지 않습니다.
