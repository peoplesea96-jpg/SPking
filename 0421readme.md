# Spking — AI 발표 코칭 플랫폼

> **작성일**: 2026-04-21  
> **작성자**: 조봉희 (백엔드 · 통합 담당)  
> **버전**: 0.2.0  

---

## 📌 프로젝트 개요

**Spking**은 발표 영상을 AI로 분석하여 실시간 피드백을 제공하는 웹 기반 발표 코칭 플랫폼입니다.  
사용자는 발표 영상을 직접 업로드하거나 YouTube URL을 입력하면, 시스템이 다음 세 모듈을 병렬로 실행합니다.

| 모듈 | 역할 |
|---|---|
| **CV (Computer Vision)** | 시선 안정성 · 제스처 · 자세 · 표정 감정 분석 |
| **NLP (Natural Language Processing)** | 음성 전사(STT) · 추임새 감지 · 발화 속도(WPM) · 논리흐름 평가 |
| **STAT (Statistics)** | CV + NLP 결과를 받아 종합 점수 · 레이더 차트 · 개선 팁 산출 |

분석이 끝나면 대시보드 리포트를 화면에 표시하고, **PDF 또는 PNG 파일**로 저장할 수 있습니다.

---

## 🗂 디렉토리 구조

```
0415/
├── project/
│   ├── backend/                   # FastAPI 백엔드
│   │   ├── main.py                # 앱 진입점 · 라우터 등록
│   │   ├── db.py                  # SQLAlchemy 세션 · 테이블 생성
│   │   ├── requirements.txt       # Python 의존성
│   │   ├── .env                   # 환경변수 (API 키 등)
│   │   ├── core/
│   │   │   ├── config.py          # 설정값 (pydantic-settings)
│   │   │   ├── gemini_client.py   # Gemini API 공용 클라이언트
│   │   │   ├── security.py        # JWT 인증
│   │   │   └── youtube.py         # yt-dlp 다운로드 · 메타데이터 조회
│   │   ├── models/
│   │   │   └── schema.py          # SQLAlchemy ORM + Pydantic 모델
│   │   ├── modules/               # 핵심 분석 모듈
│   │   │   ├── cv_module.py       # Computer Vision 분석
│   │   │   ├── nlp_module.py      # NLP 분석
│   │   │   └── stats_module.py    # 통계 종합
│   │   ├── routers/
│   │   │   ├── users.py           # 회원가입 · 로그인
│   │   │   ├── upload.py          # 영상 파일 업로드
│   │   │   ├── analysis.py        # 분석 실행 (백그라운드 태스크)
│   │   │   ├── report.py          # 리포트 조회 · Mock 데이터
│   │   │   └── youtube.py         # YouTube URL 처리
│   │   └── uploads/               # 업로드된 영상 저장소
│   │
│   └── frontend/                  # React + TypeScript 프론트엔드
│       ├── src/
│       │   ├── App.tsx            # 메인 라우터
│       │   ├── pages/
│       │   │   ├── Home.tsx       # 영상 업로드 홈
│       │   │   ├── Report.tsx     # 분석 결과 + 다운로드
│       │   │   ├── History.tsx    # 발표 이력
│       │   │   └── Pricing.tsx    # 요금제 안내
│       │   ├── components/
│       │   │   ├── AnalysisProgress.tsx  # 분석 중 로딩 화면
│       │   │   ├── ReportDashboard.tsx   # 결과 대시보드
│       │   │   ├── RadarChart.tsx        # 레이더 차트
│       │   │   ├── WpmTimeline.tsx       # WPM 타임라인 차트
│       │   │   ├── GazeHeatmap.tsx       # 시선 히트맵
│       │   │   ├── VideoUploader.tsx     # 업로드 UI (파일/YouTube)
│       │   │   ├── Header.tsx
│       │   │   ├── Card.tsx
│       │   │   └── Button.tsx
│       │   ├── hooks/
│       │   │   └── usePolling.ts  # 분석 완료 폴링
│       │   ├── api/               # Axios API 함수
│       │   └── types/
│       │       └── index.ts       # TypeScript 타입 정의
│       └── package.json
│
├── TEAM_CONVENTION.md             # ← 팀 코딩 컨벤션 (2026-04-21)
└── 0417 정민해 patch_notes.md    # 0417 패치 노트
```

---

## 🔧 기술 스택

### Backend
| 항목 | 기술 |
|---|---|
| 언어 | Python 3.11 |
| 웹 프레임워크 | FastAPI + Uvicorn |
| DB | SQLite (SQLAlchemy ORM) |
| 영상 처리 | OpenCV, MoviePy |
| 얼굴/자세 분석 | MediaPipe (FaceMesh · Hands · Pose) |
| STT · 논리평가 | Google Gemini API (`gemini-2.5-flash`) |
| YouTube 다운로드 | yt-dlp |
| 인증 | JWT (python-jose) |

### Frontend
| 항목 | 기술 |
|---|---|
| 언어 | TypeScript 5 |
| 프레임워크 | React 18 + Vite |
| 스타일링 | Tailwind CSS 3 |
| 차트 | Recharts |
| HTTP | Axios |
| 라우팅 | React Router v6 |
| 리포트 내보내기 | html2canvas + jsPDF |

---

## ⚙️ 환경 설정 및 실행 방법

### 0. 필수 시스템 의존성
오디오 추출 및 STT 안정화(청킹)를 위해 **FFmpeg**가 반드시 시스템에 설치되어 있어야 합니다.
- **Windows**: `choco install ffmpeg` 실행 또는 공식 바이너리 다운로드 후 환경변수 PATH 추가
- **macOS**: `brew install ffmpeg`
- **Linux**: `sudo apt install ffmpeg`

### 1. 환경변수 설정 (`backend/.env`)

```env
GEMINI_API_KEY=your_gemini_api_key_here
SECRET_KEY=your_jwt_secret_key
DATABASE_URL=sqlite:///./presentation_coach.db
BACKEND_PORT=8000
FRONTEND_URL=http://localhost:3000
```

### 2. 백엔드 실행

```bash
cd project/backend
pip install -r requirements.txt
python main.py
# → http://localhost:8000
# → Swagger UI: http://localhost:8000/docs
```

### 3. 프론트엔드 실행

```bash
cd project/frontend
npm install
npm run start
# → http://localhost:3000
```

### 4. 일괄 실행 (Windows)

```powershell
.\project\run_project.ps1
# 또는
.\project\run_project.bat
```

---

## 🔄 분석 파이프라인

```
사용자
  │
  ├─[파일 업로드]──── POST /upload/         →  영상 저장 + presentations DB 레코드 생성
  └─[YouTube URL]─── POST /youtube/analyze  →  yt-dlp 다운로드 + 동일 파이프라인
                                                         │
  POST /analyze/{id}  ──────────────────────────── BackgroundTask 시작
                                                         │
                          ┌──────────┬───────────────────┘
                          ▼          ▼
                     cv_module   nlp_module
                  (MediaPipe)  (Gemini STT + 평가)
                          │          │
                          └────┬─────┘
                               ▼
                          stats_module
                     (_CONGRUENCE_TABLE 기반 감정 일치도 계산)
                               │
                    AnalysisResult DB 저장 + status="done"
                               │
  GET /report/{id}  ←──────────┘   (프론트가 폴링으로 완료 감지)
```

---

## 📊 분석 항목 및 점수 체계

### 레이더 차트 6개 항목

| 항목 | 담당 모듈 | 설명 |
|---|---|---|
| **시선안정성** | CV | 3×3 그리드 중 중앙 응시 비율 |
| **제스처** | CV | 손목 이동거리 기반 분당 제스처 횟수 |
| **자세** | CV | 어깨 수평 기울기 |
| **언어감정변화 일치도** | STAT | 텍스트 감정 × 표정 감정 → `_CONGRUENCE_TABLE` |
| **추임새** | NLP | 추임새 비율이 낮을수록 고득점 |
| **논리흐름** | NLP | Gemini가 스크립트 구조·명확성·적절성 평가 |

### 가중치 (종합 점수)

```
시선안정성  20%  ·  제스처  15%  ·  자세  15%
언어감정변화 일치도  20%  ·  추임새  15%  ·  논리흐름  15%
```

### 등급 기준

| 점수 | 등급 |
|---|---|
| 90 이상 | A+ |
| 80 이상 | A |
| 70 이상 | B+ |
| 60 이상 | B |
| 60 미만 | C |

---

## 🎭 감정 카테고리 컨벤션 (팀 표준 — `TEAM_CONVENTION.md` 기준)

팀 전체가 다음 **3개 값**으로 감정을 통일합니다.

| 값 | 의미 |
|---|---|
| `POSITIVE` | 긍정 · 확신 · 열정 |
| `SERIOUS` | 중립 · 진지 · 일반 (기본값) |
| `NEGATIVE` | 걱정 · 불안 · 부정 |

- **NLP** → `text_emotion_category` 에 위 3개 값으로 반환
- **CV** → `face_emotion` / `face_emotion_category` 에 위 3개 값으로 반환
- **STAT** → `_CONGRUENCE_TABLE[(text_emotion, face_emotion)]` 로 일치도 점수 결정

> ⚠️ `Confident`, `Nervous`, `Neutral`, `Positive`(소문자 시작) 등은 **절대 사용 금지**  
> → 테이블 키와 불일치 → 일치도 점수 0점 버그 발생

---

## 🌐 주요 API 엔드포인트

| Method | Path | 설명 |
|---|---|---|
| `POST` | `/upload/` | 영상 파일 업로드 |
| `POST` | `/analyze/{id}` | 분석 시작 (백그라운드) |
| `GET` | `/report/{id}` | 리포트 조회 |
| `GET` | `/report/` | 발표 이력 전체 |
| `GET` | `/report/mock/data` | Mock 리포트 (프론트 개발용) |
| `POST` | `/youtube/info` | YouTube 메타데이터 조회 |
| `POST` | `/youtube/analyze` | YouTube URL로 분석 |
| `POST` | `/users/register` | 회원가입 |
| `POST` | `/users/login` | 로그인 (JWT 발급) |
| `GET` | `/health` | 서버 상태 확인 |

---

## 📅 진행 이력 (커밋 단위 주요 변경)

### v0.1.0 — 프로젝트 초기 구성 (2026-04-16 이전)
- FastAPI 백엔드 뼈대, SQLite DB, 기본 라우터 구성
- React + Vite + Tailwind 프론트엔드 초기 세팅
- CV (시선·제스처·자세), NLP (STT·추임새·WPM), STAT 기본 파이프라인 완성
- JWT 인증 시스템

### v0.1.1 — YouTube URL 지원 추가 (2026-04-16)
- `yt-dlp` 연동으로 YouTube 영상 URL 직접 분석 지원
- 업로드 UI에 파일 / YouTube 탭 전환 기능 추가
- YouTube 메타데이터 미리보기 (썸네일·제목·길이) 구현

### v0.1.2 — 멀티모달 감정 일치도 도입 (2026-04-17)
- **"발화 속도(WPM)" 지표 → "언어감정변화 일치도"** 로 교체
- NLP: Gemini로 스크립트 감정 톤 추출 (`dominant_emotion`)
- CV: MediaPipe FaceMesh로 미세 표정 분석 (`visual_emotion`)
- STAT: 감정 일치 여부를 대조하는 로직 추가
- Gemini JSON 파싱 오류 수정 (`response_mime_type="application/json"`)
- STT 자동 1회 재시도 로직
- 리포트 상단 "새 영상 분석하기" 버튼 추가
- 레이더 차트·WPM 타임라인 컴포넌트 분리

### v0.2.0 — 팀 컨벤션 전면 적용 + PDF/PNG 다운로드 (2026-04-21)

#### 컨벤션 통일 (`TEAM_CONVENTION.md` 기준)
- 감정 카테고리 `POSITIVE / SERIOUS / NEGATIVE` 3개 값으로 전체 통일
- `_classify_text_emotion()` 함수 표준 구현 (`nlp_module.py`)
- `_CONGRUENCE_TABLE` 기반 일치도 계산 (`stats_module.py`)
- CV 반환 키명 `visual_emotion` → `face_emotion`, `face_emotion_category` 추가
- 레이더 키명 `"언어-표현 감정 일치도"` → `"언어감정변화 일치도"` 통일
- `_evaluate_logic()` 프롬프트 스키마 업데이트 (clarity_score, appropriateness_score 추가)
- Gemini 누락 필드 `setdefault` 방어 코드 추가
- TypeScript `RadarData` 인터페이스 키명 동기화

#### UI 개선
- **분석 진행 화면**: 숫자 단계(1~5) 제거, `setTimeout` 기반 전진 전용 프로그레스바, 퍼센트(%)만 표시
- **리포트 다운로드**: PNG / PDF 버튼 추가 (`html2canvas` + `jsPDF`)
  - A4 자동 비율 조정
  - 내보내는 동안 버튼 비활성화
  - 파일명: `spking_report_{id}.pdf` / `.png`

---

## 🚧 알려진 한계 및 향후 계획

| 항목 | 상태 | 비고 |
|---|---|---|
| 사용자 인증 | ⚠️ 임시 (`user_id=1` 하드코딩) | JWT 연동 완성 필요 |
| MediaPipe Python ≥ 3.12 | ⚠️ Mock 모드 동작 | Python 3.10~3.11 권장 |
| Whisper 로컬 STT | 🔲 미구현 | 현재 Gemini Audio API 사용 |
| 발표 유형별 가중치 | 🔲 미최적화 | 면접·학술·영업 등 별도 조정 예정 |
| 모바일 반응형 | 🔲 일부 미지원 | 대형 차트 영역 |
| 다국어 지원 | 🔲 미계획 | 현재 한국어 전용 |

---

## 👥 팀 역할 분담

| 이름 | 담당 |
|---|---|
| 조봉희 | 백엔드 전반 · API 설계 · DB · 통합 |
| 정민해 | NLP 모듈 · Gemini 연동 · STT |
| (CV 담당) | CV 모듈 · MediaPipe · 표정 분석 |

---

## 📝 참고

- **Gemini API**: `google-genai` SDK 사용, `gemini-2.5-flash` 모델
- **YouTube 다운로드**: 30분 이하 영상만 허용, 720p 이하 mp4 선택
- **업로드 제한**: mp4 · mov · avi, 최대 500MB
- **DB**: SQLite (단일 파일 `presentation_coach.db`) — 프로덕션 전환 시 PostgreSQL 권장
