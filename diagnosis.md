# 발표 분석 문장 개선 제안(corrections) 무한 반복 버그 진단 보고서 (Diagnosis Report)

발표 분석 결과 화면에서 "AI 피드백(ai_comment)"은 정상적으로 표출되나, "문장 개선 제안(corrections / improved_script)" 필드만 "ㅋ. ㅋ. ㅋ..." 와 같이 단일 문자가 무한 반복되는 현상에 대한 원인 분석 및 기술 진단 결과입니다.

---

## 1. NLP 모듈 내 관련 변수 생성 및 호출 흐름 추적

분석 API 진입점인 `nlp_module.py` 내의 `analyze()` 혹은 `analyze_from_url()` 함수로부터 최종 결과가 DB에 적재되기까지의 데이터 흐름은 다음과 같습니다.

```mermaid
graph TD
    A[analyze / analyze_from_url] --> B[_process_final_result]
    B --> C[evaluate_logic]
    C --> D[_split_transcript 청크 분할]
    D --> E[call_json 호출 core/gemini_client.py]
    E --> F[Gemini API 호출 - 단일 JSON 응답]
    F --> G[_normalize_logic_result 각 청크 정규화]
    G --> H[_merge_chunk_results 청크 머지 및 키 매핑]
    H --> I[_process_final_result 반환 딕셔너리 구성]
    I --> J[analysis.py 라우터에서 DB 저장 및 프론트 전달]
```

### 상세 흐름 및 함수 위치
1. **`evaluate_logic()` ([nlp_module.py:L1423-1506](file:///c:/Users/ComHolic/Desktop/intel/0415/project/backend/modules/nlp_module.py#L1423-1506))**
   - STT 원본 텍스트(`transcript`)를 입력받아 `_split_transcript()`로 최대 4,000자 단위 청크로 분할합니다.
   - 각 청크별로 `_build_logic_prompt()` 프롬프트를 사용하여 `call_json(prompt)`를 통해 Gemini API를 호출합니다.
2. **`_normalize_logic_result()` ([nlp_module.py:L1171-1202](file:///c:/Users/ComHolic/Desktop/intel/0415/project/backend/modules/nlp_module.py#L1171-1202))**
   - Gemini의 응답 딕셔너리에서 `corrections`가 누락된 경우 빈 배열(`[]`)로 기본값을 보장합니다.
3. **`_merge_chunk_results()` ([nlp_module.py:L1205-1336](file:///c:/Users/ComHolic/Desktop/intel/0415/project/backend/modules/nlp_module.py#L1205-1336))**
   - 분할 분석된 각 청크의 `corrections`들을 중복(`original` 기준) 제거하여 병합하고, 최종 반환 딕셔너리의 `corrections` 및 `improved_script` 키에 동일하게 할당합니다.
4. **`_process_final_result()` ([nlp_module.py:L434-507](file:///c:/Users/ComHolic/Desktop/intel/0415/project/backend/modules/nlp_module.py#L434-507))**
   - `evaluate_logic`에서 병합된 `corrections` 및 `improved_script` 결과를 받아 최종 결과 딕셔너리를 구성하여 반환합니다.

---

## 2. Gemini 호출 구조 및 생성 설정 비교

현재 적용된 조봉희 버전 모듈에서 `ai_comment`와 `corrections`는 개별 API Request로 분리되어 있지 않으며, **동일한 단일 Gemini 호출을 통해 일괄 생성**됩니다.

| 항목 | `ai_comment` 생성 호출 | `corrections` 생성 호출 |
|---|---|---|
| **호출 함수** | `call_json` (동일 호출) | `call_json` (동일 호출) |
| **프롬프트 요건** | "3문장 이내의 구체적이고 실용적인 피드백. 강점과 개선점을 모두 언급하세요." | `[{"original": "교정 전 문장", "revised": "교정 후 문장", "reason": "교정 사유"}]` (두드러진 교정 최대 5개, 없으면 `[]`) |
| **Temperature** | `0.0` (결정론적 출력 설정) | `0.0` (결정론적 출력 설정) |
| **Max Output Tokens** | `8192` (토큰 누락 방지 설정) | `8192` (토큰 누락 방지 설정) |
| **JSON 강제 여부** | `response_mime_type="application/json"` (강제됨) | `response_mime_type="application/json"` (강제됨) |
| **Response Schema** | 미사용 (프롬프트 내 텍스트 스키마 지침 준수) | 미사용 (프롬프트 내 텍스트 스키마 지침 준수) |
| **호출 간의 차이점** | **차이점 없음.** 단일 API Request 내의 서로 다른 JSON key-value로 동시에 요청되어 동일한 LLM 컨텍스트 하에서 생성됩니다. |

---

## 3. JSON 응답 파싱 및 실패 대응 로직 추적

Gemini API 응답 결과는 `gemini_client.py` 내의 `_parse_json_robust()` 함수를 거칩니다.

### 1) JSON 파싱 로직 ([gemini_client.py:L47-75](file:///c:/Users/ComHolic/Desktop/intel/0415/project/backend/core/gemini_client.py#L47-75))
- **1차 시도 (표준 파싱)**: `json.loads(text)`를 사용하여 표준적인 파싱을 시도합니다.
- **2차 시도 (복구 파싱)**: 표준 파싱에 실패하면, `json-repair` 라이브러리의 `repair_json(text, return_objects=True)`를 통해 손상되었거나 끊긴(truncated) JSON 텍스트의 복구를 시도합니다.
- **최종 실패**: 복구마저 불가능한 경우 `ValueError`를 상위로 throw합니다.

### 2) 파싱 실패 시 폴백 렌더링 존재 여부
- **폴백 없음**: `ValueError`가 발생하면 상위 호출자인 `evaluate_logic`에서 예외가 포착(`except Exception`)됩니다. 
- 예외 발생 시, [nlp_module.py:L1490-1506](file:///c:/Users/ComHolic/Desktop/intel/0415/project/backend/modules/nlp_module.py#L1490-1506)의 하드코딩된 폴백 데이터가 작동하여 **`corrections: []`(빈 리스트) 및 네트워크 오류 안내 코멘트**를 반환합니다. 
- 따라서 JSON 파싱이 **완전히 실패했다면 화면에 "ㅋ. ㅋ. ㅋ..."와 같은 오염된 데이터 자체가 노출되는 대신 빈 교정 목록이 나타나야 합니다.** 오염된 텍스트가 화면에 출력되었다는 것은 **`json-repair`에 의해 JSON 구조가 복구에 성공하여 정상적인 데이터로 무사 통과했음**을 뜻합니다.

---

## 4. `transcript` 입력 흐름 및 Whisper 오염 가능성

- `clean_transcript(stt_result["text"])`를 통해 1차 정제된 원본 발화 텍스트가 `evaluate_logic`에 스크립트(`transcript`)로 전달되며, 이는 프롬프트의 `{chunk}` 영역에 그대로 삽입되어 Gemini의 컨텍스트로 주입됩니다.
- **Whisper 환각(Hallucination)에 의한 오염 가능성 검증**:
  - Whisper는 무음 구간이 길어질 경우 "ㅋㅋㅋ"나 "..." 같은 무의미한 자모/부호를 무한 반복하여 출력하는 알려진 환각 버그가 있습니다.
  - 하지만 만약 Whisper 결과물 자체가 "ㅋ. ㅋ. ㅋ..."로 채워진 채 Gemini로 유입되었다면, Gemini는 해당 텍스트를 기반으로 정상적인 분석을 수행할 수 없으므로 `ai_comment` 필드 역시 "정상적이고 논리적인 발표 피드백"을 생성하는 것이 불가능합니다.
  - 따라서 **`ai_comment`가 정상적인 코칭 문장으로 완성되어 반환되었다는 사실**은 Gemini에 주입된 원본 발표 스크립트(`transcript`)가 오염되지 않은 **정상적인 한국어 상태**였음을 명백하게 증명합니다.

---

## 5. 기존 모듈과의 매핑 및 반환 형식 차이

- 조봉희 버전 NLP 모듈의 `_process_final_result`와 `_merge_chunk_results`는 레거시 인터페이스와의 호환성을 높이기 위해 `improved_script`와 `corrections` 양쪽 키에 모두 동일한 교정 데이터 리스트(`merged_corrections`)를 바인딩하여 반환하도록 설계되어 있습니다.
- 따라서 이전 버전에서 쓰이던 `improved_script`와 현재의 `corrections` 간의 데이터 불일치나 매핑 누락으로 인한 포맷 깨짐 현상은 발생하지 않습니다.

---

## 6. 진단 결론 (Root Cause)

이 버그는 **(B) corrections 생성 시 Gemini의 반복 루프(Degeneration) 현상과 json-repair 복구 로직의 결합**으로 인해 발생한 현상입니다.

### 1) 버그 발생 메커니즘
1. Gemini API가 단일 JSON 출력 요청을 받아 `structured_transcript`, `summary`, `ai_comment` 등의 상위 필드들을 정상적으로 생성해 나갑니다.
2. 마지막 배열 항목인 `corrections` 필드를 생성하는 도중, `temperature=0.0` 상태에서 동일 토큰 선택 확률 루프에 빠져 특정 단일 문자(예: "ㅋ")를 무한 반복 생성하는 **모델 Degeneration(환각 루프)** 현상이 일어납니다.
3. 무한 루프로 인해 모델이 `max_output_tokens=8192` 제한에 도달하여, 닫는 중괄호와 대괄호가 생략된 채 응답이 강제로 끊깁니다. (Incomplete JSON 발생)
4. `gemini_client.py`는 이를 받아서 파싱하려다 JSONDecodeError를 마주하지만, `json-repair`가 작동하여 끊긴 문자열의 따옴표(`"`)와 대괄호/중괄호(`]`, `}`)를 뒤에 강제로 닫아 **정상적인 JSON 구조로 자동 복구**합니다.
5. 파이프라인은 예외(Exception)를 감지하지 못하고 정상 처리로 인식하여, 앞부분에 잘 생성된 정상 `ai_comment`와 루프 상태로 잘린 `corrections`("ㅋ. ㅋ. ㅋ...") 데이터를 그대로 DB에 저장하고 프론트엔드로 내려주어 화면에 노출되게 만듭니다.

### 2) 명확한 분기 판단 기준 (확인 방법)
- **판단 지점**: [project/backend/routers/analysis.py:L98](file:///c:/Users/ComHolic/Desktop/intel/0415/project/backend/routers/analysis.py#L98) 부근의 `nlp_video_path`를 통해 생성된 Whisper STT 결과 또는 `nlp_module.py`의 `evaluate_logic` 시작부의 `transcript` 값을 로그나 디버거로 직접 한 줄 찍어 봅니다.
  - **로그에 정상 발표 한국어 문장이 출력되는 경우**: **(B)**가 확실한 원인입니다. (Gemini의 출력 도중 Degeneration 발생)
  - **로그에 이미 "ㅋ. ㅋ. ㅋ..."로 채워져 있는 경우**: **(A)**가 원인입니다. (Whisper STT가 무음 구간에서 환각을 일으켜 오염된 transcript를 넘김)
