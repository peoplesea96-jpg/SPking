# 프로젝트 구조 및 실행 가이드 (Spking)

이 문서는 AI 발표 코칭 플랫폼 프로젝트의 시스템 구조, 핵심 모듈, 그리고 실행 순서를 정리한 가이드입니다.

---

## 1. 프로젝트 전체 구조

```text
project/
├── backend/                # FastAPI 기반 백엔드 서버
│   ├── core/               # 설정 및 공통 유틸리티 (Config, Gemini Client)
│   ├── models/             # DB 스키마 및 Pydantic 모델 (schema.py)
│   ├── modules/            # AI 분석 핵심 모듈 (CV, NLP, Stats)
│   ├── routers/            # API 엔드포인트 (분석, 리포트, 유튜브 등)
│   ├── uploads/            # 업로드된 영상 및 추출된 데이터 저장
│   ├── main.py             # 백엔드 진입점
│   └── requirements.txt    # 파이썬 의존성 패키지
├── frontend/               # React 기반 프론트엔드 애플리케이션
│   ├── src/                # UI 컴포넌트 및 페이지 로직
│   └── package.json        # 노드 의존성 패키지
├── run_project.ps1         # 전체 실행 스크립트 (PowerShell)
├── run_project.bat         # 전체 실행 스크립트 (Batch)
└── README.md               # 프로젝트 개요
```

---

## 2. 핵심 분석 모듈 (Backend)

## 2. 핵심 분석 모듈 상세 동작 원리

분석은 크게 3단계의 파이프라인으로 구성되며, 각 모듈은 독립적으로 실행된 후 Stats 모듈에서 통합됩니다.

### 1. CV 모듈 (Computer Vision) - `cv_module.py`
영상에서 발표자의 시각적 요소를 분석합니다.
*   **시선 처리 (Gaze)**: MediaPipe의 얼굴 랜드마크를 활용하여 동공의 위치와 얼굴의 회전 각도를 추적합니다. 시선이 중앙(카메라)에서 얼마나 벗어나는지, 특정 방향에 고착되는지를 분석하여 **시선 안정성** 점수를 산출합니다.
*   **제스처 (Gesture)**: 손과 팔의 움직임을 감지합니다. 발표 유형(WEBCAM/STAGE)에 따라 손의 위치와 빈도를 계산하여, 강조를 위한 적절한 움직임인지 혹은 불안정한 산만한 움직임인지를 평가합니다.
*   **자세 (Posture)**: 몸의 중심축 기울기를 분석합니다. 어깨의 수평도와 몸의 흔들림을 측정하여 발표자가 얼마나 당당하고 안정적인 자세를 유지하는지 확인합니다.
*   **시선 히트맵 (Heatmap)**: 발표 시간 동안 시선이 머문 영역을 좌표 데이터로 기록하여 시각화 데이터를 생성합니다.

### 2. NLP 모듈 (Natural Language Processing) - `nlp_module.py`
영상에서 추출된 음성을 바탕으로 언어적 요소를 분석합니다.
*   **음성 전사 (STT)**: `openai-whisper` 또는 OpenAI API를 통해 음성을 텍스트로 변환합니다. 유튜브의 경우 자막 API를 우선 활용하고 실패 시 오디오를 추출합니다.
*   **추임새 분석 (Filler Words)**: 형태소 분석기(`kiwipiepy`)를 사용하여 문맥상 불필요한 감탄사(어, 음, 저기 등)를 정교하게 찾아냅니다. 
*   **발화 속도 (WPM/SPM)**: 분당 음절 수(SPM)를 계산하여 발표 속도가 청중이 이해하기 적절한 수준(보통 270~350 SPM)인지 평가합니다.
*   **논리 및 감정 평가**: Gemini 2.5 Flash 모델에 스크립트를 전달하여 내용의 **논리 흐름, 설득력, 감정 톤**을 분석합니다. 또한 인공지능이 더 나은 표현으로 문장을 교정(`corrections`)해 줍니다.

### 3. Stats 모듈 (Statistics & Scoring) - `stats_module.py`
CV와 NLP에서 도출된 개별 지표를 통합하여 최종 통계를 생성합니다.
*   **종합 점수 및 등급**: 사전에 정의된 가중치(예: 시선 20%, 제스처 15%, 논리 15% 등)를 적용하여 100점 만점의 총점을 계산하고, 점수 구간에 따라 등급(S, A, B, C)을 부여합니다.
*   **감정 일치도 (Congruence)**: CV에서 분석된 표정과 NLP에서 분석된 텍스트의 감정이 서로 일치하는지(예: 긍정적인 말에 웃는 표정)를 분석하여 신뢰도 지표로 활용합니다.
*   **맞춤형 피드백 생성**: `feedback_templates.py`에 정의된 룰셋을 바탕으로, 낮은 점수를 받은 항목에 대해 구체적인 진단과 실천 가능한 개선 팁(Action Items)을 매칭합니다.

---

## 3. 실행 방법 및 순서

### 1단계: 환경 설정
*   `backend/.env` 파일을 생성하고 필요한 API Key를 설정합니다. (OpenAI, Gemini 등)

### 2단계: 백엔드 실행
1.  `backend` 디렉토리로 이동합니다.
2.  가상환경을 생성하고 활성화합니다 (`venv`).
3.  필요한 패키지를 설치합니다:
    ```powershell
    pip install -r requirements.txt
    pip install kiwipiepy openai-whisper transformers torch youtube-transcript-api
    ```
4.  서버를 실행합니다:
    ```powershell
    python main.py
    ```

### 3단계: 프론트엔드 실행
1.  `frontend` 디렉토리로 이동합니다.
2.  패키지를 설치합니다: `npm install`
3.  애플리케이션을 실행합니다: `npm start`

### 편리한 실행 (통합 스크립트)
프로젝트 루트에서 제공되는 스크립트를 사용하여 백엔드와 프론트엔드를 동시에 실행할 수 있습니다.
*   **PowerShell**: `.\run_project.ps1`
*   **Windows Batch**: `run_project.bat`

---

## 4. 내부 분석 프로세스 (Internal Workflow)

사용자가 영상을 업로드하고 결과를 받기까지의 내부 실행 순서는 다음과 같습니다.

1.  **영상 수급**: 사용자가 로컬 파일을 업로드하거나 유튜브 URL을 입력합니다.
    *   유튜브의 경우 `yt-dlp`를 통해 영상/오디오를 다운로드합니다.
2.  **레코드 생성**: `presentations` 테이블에 데이터가 생성되며 초기 상태는 `uploaded`입니다.
3.  **분석 요청**: 사용자가 분석 시작 버튼을 누르면 `/analyze/{id}` 엔드포인트가 호출됩니다.
4.  **백그라운드 태스크 (`run_full_analysis`)**:
    *   **CV 분석**: `cv_module`이 프레임별로 시선, 제스처, 자세를 분석하여 점수화합니다.
    *   **NLP 분석**: `nlp_module`이 오디오를 추출(Whisper)하고, 텍스트 분석 및 Gemini AI를 통한 논리 평가를 수행합니다.
    *   **결과 통합**: `stats_module`이 위 두 결과를 취합하여 최종 점수와 등급을 산출하고 피드백 템플릿을 매칭합니다.
5.  **DB 저장**: 모든 결과가 `analysis_results` 테이블에 JSON 및 텍스트 형태로 저장됩니다.
6.  **결과 확인**: 사용자가 리포트 페이지에 접속하면 `/report/{id}`를 통해 DB에 저장된 최종 데이터를 가져옵니다.

---

## 5. API 명세 및 포트 정보

### 서버 포트 정보
*   **Backend**: `http://localhost:8000` (FastAPI)
*   **Frontend**: `http://localhost:3000` (React)
*   **API Docs**: `http://localhost:8000/docs` (Swagger UI)

### 주요 API 엔드포인트

| 기능 분류 | Method | 엔드포인트 (Endpoint) | 설명 |
| :--- | :--- | :--- | :--- |
| **인증** | POST | `/users/register` | 신규 사용자 회원가입 |
| | POST | `/users/login` | 로그인 및 토큰 발급 |
| **업로드** | POST | `/upload/video` | 로컬 영상 파일 업로드 |
| | POST | `/youtube/download` | 유튜브 영상 다운로드 및 등록 |
| **분석** | POST | `/analyze/{pres_id}` | 특정 영상에 대한 AI 분석 시작 |
| **리포트** | GET | `/report/{pres_id}` | 특정 영상의 최종 분석 결과 조회 |
| | GET | `/report/` | 사용자의 전체 분석 히스토리 조회 |

---

## 6. 데이터베이스 구조 (SQLite)

*   **users**: 사용자 정보 (이메일, 비밀번호 등)
*   **presentations**: 업로드된 영상 메타데이터 (제목, 경로, 상태)
*   **analysis_results**: AI 분석 결과 (시선, 추임새, WPM, AI 피드백, 타임라인 데이터 등)
    *   타임라인 및 히트맵 데이터는 **JSON** 컬럼 형식으로 저장되어 차트 시각화에 최적화되어 있습니다.
