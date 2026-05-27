# 발표왕 (Spking) 프로젝트 현황 보고서 (README_0515)

## 1. 프로젝트 개요
- **프로젝트명**: 발표왕 (Spking)
- **한 줄 소개**: 영상 기반 AI 발표 분석 및 맞춤형 코칭 플랫폼
- **팀 구성**: 정민해(CV), 조봉희(NLP), 장은영(STAT)
- **현재 버전 및 최종 수정일**: v0.1.0 (2026-05-15 기준)

---

## 2. 기술 스택
- **프론트엔드**: React (18.2.0), TypeScript (5.1.6), Vite (8.0.8), React Router DOM (6.14.0), Axios (1.4.0), Recharts (2.7.2), TailwindCSS (3.3.2)
- **백엔드**: FastAPI, Uvicorn, SQLAlchemy, Pydantic, python-multipart, python-jose, passlib, aiofiles
- **AI/ML**: 
  - CV: OpenCV, MediaPipe
  - NLP/음성: OpenAI Whisper, Google Gemini API (google-genai), kiwipiepy, transformers
  - 오디오/비디오: moviepy, yt-dlp, pydub (0.25.1), ffmpeg
- **DB**: SQLite3 (파일: `presentation_coach.db`)

---

## 3. 프로젝트 구조
```text
project/
├── backend/
│   ├── main.py (FastAPI 엔트리포인트 및 CORS, 라우터 설정)
│   ├── db.py (DB 세션 및 테이블 생성 로직)
│   ├── requirements.txt (백엔드 패키지 의존성)
│   ├── presentation_coach.db (SQLite3 데이터베이스 파일)
│   ├── core/
│   │   ├── config.py (환경변수 설정)
│   │   ├── gemini_client.py (Gemini API 호출 클라이언트)
│   │   ├── security.py (JWT 인증 및 bcrypt 해싱)
│   │   └── youtube.py (유튜브 URL 검증 및 다운로드)
│   ├── models/
│   │   └── schema.py (DB 스키마 및 Pydantic 모델)
│   ├── modules/
│   │   ├── cv_module.py (CV: 시선, 제스처, 자세, 표정 분석)
│   │   ├── nlp_module.py (NLP: STT, 추임새, WPM, 논리평가)
│   │   ├── stats_module.py (STAT: 점수 통합 및 레이더/등급 산출)
│   │   ├── feedback_templates.py (개선 팁 템플릿)
│   │   └── *_backup.py / *_jo.py / *_jang.py (백업 및 개인 버전 파일들)
│   ├── routers/ (API 엔드포인트)
│   │   └── analysis.py, mentor.py, project.py, report.py, upload.py, users.py, youtube.py
│   └── uploads/ (비디오 파일 저장 경로)
└── frontend/
    ├── package.json (프론트엔드 의존성)
    ├── vite.config.js / tailwind.config.js (빌드 및 스타일 설정)
    └── src/
        ├── App.tsx (라우팅 및 Auth Guard)
        ├── api/client.ts (Axios 통신 클라이언트)
        ├── components/ (공통 UI, 차트, VideoUploader, WebcamRecorder 등)
        ├── pages/ (Home, AnalyzePage, Report, History, MentorPage, ProjectPage 등)
        └── types/index.ts (타입스크립트 인터페이스)
```

---

## 4. 핵심 기능 목록

### 4.1 발표 분석 (메인 기능)
- **파일 업로드**: 로컬 영상(mp4, mov, avi, webm)을 업로드 (webm은 ffmpeg로 mp4 변환 처리).
- **유튜브 URL 분석**: yt-dlp를 이용해 유튜브 메타데이터 조회 및 오디오/비디오 다운로드.
- **웹캠/마이크 실시간 녹화**: 브라우저 기반 실시간 녹화 및 분석 연동 (`WebcamRecorder.tsx`).
- **CV 분석**: MediaPipe를 활용. 발표자 프레임 내 등장 비율, 시선 3x3 분산도 추적, 어깨 기울기를 통한 자세 평가, 표정(긍정/진지/부정) 감지 기능을 지원. 또한 동적 크롭(인물 영역 추출), Pose Wrist 폴백(손이 안 보일 때 팔목으로 제스처 추적), 장면 전환(Cut) 감지, WEBCAM/STAGE 모드 자동 판별 로직 탑재.
- **NLP 분석**: Whisper(로컬/API) 및 youtube-transcript-api로 STT 처리. kiwipiepy로 조사/어미를 제외한 추임새 탐지, 분당 음절(SPM/WPM) 계산. Gemini API로 논리점수 및 문장교정 리스트 도출. STT 실패 시 에러 메시지만 남기고 CV/STAT를 살리는 롤백 메커니즘 지원.
- **통계 분석**: 발표 유형별(일반, IR, 면접 등) 가중치를 부여하여 총점 및 A+~C 등급 산출. CV 표정과 NLP 텍스트 감정을 대조해 '언어감정변화 일치도' 계산. 6축 레이더 차트 및 개선팁 제공.
- **리포트 대시보드**: 위 모든 결과를 시각적으로 보여주고 html2canvas/jspdf로 PDF/PNG 내보내기 지원.

### 4.2 멘토 비교 기능
- **멘토 등록/삭제/목록 조회**: 분석이 완료된 내 발표를 멘토(기준점)로 등록.
- **멘토 대비 달성률 비교**: 나의 최근 발표와 멘토 발표를 비교해 항목별 달성률(%) 제공.
- **비교 리포트**: 두 발표의 6축 점수를 겹쳐 보여주는 레이더 차트 오버레이 및 AI 코멘트.
- **관련 라우터**: `/mentor/register`, `/mentor/list`, `/mentor/compare`, `/mentor/{id}`

### 4.3 프로젝트 트래킹 기능
- **프로젝트 생성/삭제/목록**: 다수의 발표를 그룹화하여 관리하는 프로젝트 기능.
- **결과 추가/제거**: 분석 완료된 발표를 특정 프로젝트에 할당.
- **6개 항목별 점수 변화 추이**: 프로젝트 내 발표들의 총점 및 6축 데이터를 선형 그래프(Recharts)로 비교.
- **AI 총체적 평가**: 가장 발전한 항목(Most Improved)과 노력이 필요한 항목(Needs Work) 자동 계산.
- **관련 라우터**: `/project/create`, `/project/list`, `/project/{id}/add-presentation`, `/project/{id}/trend`

---

## 5. 전체 API 엔드포인트 목록

| 메서드 | 경로 | 설명 | 인증 필요 |
|---|---|---|---|
| POST | `/auth/register` | 이메일/비밀번호 회원가입 | X |
| POST | `/auth/login` | 이메일/비밀번호 로그인 (JWT 발급) | X |
| GET | `/auth/me` | 현재 사용자 정보 조회 | O |
| POST | `/upload/` | 로컬 비디오/오디오 파일 업로드 | O |
| POST | `/analyze/{presentation_id}` | 백그라운드 발표 분석 시작 | O |
| GET | `/report/{presentation_id}` | 단일 분석 결과(리포트) 조회 | O |
| GET | `/report/` | 사용자의 전체 발표 히스토리 조회 | O |
| GET | `/report/mock/data` | 프론트 개발용 목업 데이터 조회 | X |
| GET | `/youtube/info` | 유튜브 URL 메타데이터 검증/조회 | X |
| POST | `/youtube/download` | 유튜브 비디오 다운로드 | O |
| POST | `/youtube/download-and-analyze`| 유튜브 다운로드 및 즉시 분석 시작 | O |
| POST | `/mentor/register` | 멘토 등록 | O |
| GET | `/mentor/list` | 멘토 목록 조회 | O |
| POST | `/mentor/compare` | 특정 멘토와 나의 발표 비교 데이터 생성 | O |
| GET | `/mentor/compare/{id}` | 비교 결과 조회 | O |
| DELETE | `/mentor/{id}` | 멘토 및 관련 비교 기록 삭제 | O |
| POST | `/project/create` | 프로젝트 생성 | O |
| GET | `/project/list` | 프로젝트 목록 조회 | O |
| GET | `/project/{id}` | 특정 프로젝트 상세 조회 | O |
| DELETE | `/project/{id}` | 프로젝트 삭제 | O |
| POST | `/project/{id}/add-presentation` | 프로젝트에 발표 포함 | O |
| DELETE | `/project/{id}/presentation/{pid}` | 프로젝트에서 발표 제거 | O |
| GET | `/project/{id}/trend` | 프로젝트 성장 추이(Trend) 통계 조회 | O |

---

## 6. DB 스키마 (`models/schema.py`)

- **User**: `id`, `email`, `hashed_password`, `plan`, `created_at`
- **Presentation**: `id`, `user_id`, `project_id`, `title`, `video_title`, `video_path`, `duration_sec`, `pres_type` (WEBCAM/STAGE/GENERAL), `status` (uploaded/analyzing/done/error/stt_failed)
- **AnalysisResult**: `presentation_id` (FK), `gaze_score`, `gesture_count`, `posture_score`, `gaze_heatmap`, `filler_count`, `filler_rate`, `filler_timeline`, `wpm`, `wpm_timeline`, `logic_score`, `transcript`, `ai_comment`, `corrections`, `emotion_category`, `total_score`, `grade`, `radar_data`, `improvement_tips`, `error_message`
- **Project**: `id`, `user_id`, `name`, `description`, `mentor_id`
- **Mentor**: `id`, `user_id`, `name`, `presentation_id`, 6축 개별 스코어들
- **Comparison**: `user_id`, `mentor_id`, `my_presentation_id`, `comparison_data` (JSON), `ai_comment`

---

## 7. CV 모듈 상세 (`cv_module.py`)

- **입/출력**: `analyze(video_path, pres_type)` → 딕셔너리 반환
- **사용 모델**: MediaPipe FaceMesh (시선/표정), Hands (제스처), Pose (자세/인물감지)
- **모드 판별**: 프레임 간 색상 히스토그램 기반 카메라 컷(Cut)이 3개 이상이면 STAGE, 시선 점수가 높으면 WEBCAM 모드로 자동 판별.
- **동적 크롭**: Pose 랜드마크 분포의 중앙값을 구해 이상치를 배제하고 발표자의 실제 활동 영역만을 잘라내어 정밀 분석 수행 (배경 노이즈 제거).
- **Pose Wrist 폴백**: Hand 모듈에서 손 감지율이 10% 미만일 경우 Pose의 15/16번(Wrist) 좌표 이동량을 계산해 제스처로 인정.
- **장면 전환 감지**: OpenCV `calcHist` 및 `compareHist`로 프레임별 치제곱 거리를 측정.
- **반환키**: `final_mode`, `presenter_ratio`, `gaze_score`, `gesture_count`, `gesture_score`, `posture_score`, `face_emotion`, `gaze_heatmap` 등.

---

## 8. NLP 모듈 상세 (`nlp_module.py`)

- **입/출력**: `analyze(video_path, pres_type, ...)` → 딕셔너리 반환
- **STT 처리**: OpenAI Whisper API가 최우선. 실패 시 로컬 모델(tiny 등) 폴백. YouTube는 `youtube-transcript-api` 시도. 
- **추임새 탐지**: `kiwipiepy` 형태소 분석을 통해 "어", "음" 등이 감탄사(IC)나 일반부사(MAG)로 쓰일 때만 탐지하여 오탐지 방지.
- **발화속도 계산**: 정규식(`[가-힣a-zA-Z0-9]`)을 이용해 10초 단위 윈도우로 SPM(분당 음절) 계산 후 WPM 키로 매핑.
- **논리평가**: Gemini API (`gemini-2.5-flash` 등)의 Structured Output(JSON)을 사용해 논리력, 명확성, 텍스트 감정을 판단.
- **문장 교정**: 하드코딩된 `CORRECTION_DICT`로 고유명사/인식오류를 1차 치환하고 Gemini가 문맥상 교정 배열 반환.
- **에러 핸들링**: STT 추출 불가 시 `SttFailedException`을 던져, NLP를 기본값(0점)으로 롤백하고 프로그램 종료 없이 반환.
- **반환키**: `filler_count`, `wpm_timeline`, `logic_score`, `emotion_category`, `improved_script` (corrections), `transcript`, `ai_comment` 등.

---

## 9. STAT 모듈 상세 (`stats_module.py`)

- **입/출력**: `analyze(presentation_id, cv_result, nlp_result, pres_type, db)` → 딕셔너리 반환
- **점수 산출**: `WEIGHT_CONFIGS` 딕셔너리에 따라 발표 유형별(general, ir, interview, intro)로 6개 지표 가중치를 곱해 100점 만점으로 환산.
- **감정 일치도**: CV의 표정(POSITIVE/SERIOUS/NEGATIVE)과 NLP의 텍스트 감정(POSITIVE/SERIOUS/NEGATIVE)을 크로스 매칭하는 9구간 `_CONGRUENCE_TABLE`을 통해 10~100점 맵핑.
- **등급 체계**: 90이상 A+, 80이상 A, 70이상 B+, 60이상 B, 미만 C등급 판정.
- **성장 추이**: DB Session을 받아 사용자의 과거 완료(done)된 발표 이력들을 날짜순으로 정렬 후 배열에 담아 리턴.
- **반환키**: `total_score`, `grade`, `radar_data`, `improvement_tips`, `history_trend`, `emotion_congruence` 등.

---

## 10. 프론트엔드 구조

- **페이지 컴포넌트 (`src/pages/`)**: `Home.tsx`, `AnalyzePage.tsx`, `Report.tsx`, `History.tsx`, `MentorPage.tsx`, `ProjectPage.tsx`, `ProjectDetailPage.tsx`, `Login.tsx`, `Register.tsx`
- **공통 컴포넌트 (`src/components/`)**: `Header`, `Sidebar`, `Layout` 뼈대 외, 6축 `RadarChart`, `WpmTimeline`, 커스텀 캔버스 `GazeHeatmap`, 업로드/녹화용 `VideoUploader` 및 `WebcamRecorder`.
- **API 클라이언트 (`src/api/client.ts`)**: Axios 인터셉터를 설정하여 로컬 스토리지의 `token`을 Bearer 토큰으로 헤더에 주입. 모든 API 호출(login, getReport, compareMentor 등)을 함수로 추상화.
- **차트 라이브러리**: Recharts를 메인으로 사용해 레이더, 라인(SPM), 바 차트를 구현.

---

## 11. 실행 방법

- **요구사항**: Python 3.8+, Node.js 16+, FFmpeg 설치 필수.
- **초기 세팅**:
  - `backend`: `pip install -r requirements.txt` (및 kiwipiepy, whisper, youtube-transcript-api 추가 설치 필요할 수 있음)
  - `backend/.env` 파일 구성 (GEMINI_API_KEY, SECRET_KEY 등)
  - `frontend`: `npm install`
- **실행**: 프로젝트 루트의 `start_server.bat` 또는 `run_project.ps1`을 실행하여 백엔드(포트 8000)와 프론트엔드(포트 3000) 동시 기동. 접속 URL: http://localhost:3000

---

## 12. 초기 기획 대비 변경 사항 요약

| 구분 | 주요 내용 |
|---|---|
| **기획에서 변경된 기능** | • WPM(발화속도) 단일 평가 축 ➔ '언어감정변화 일치도'로 평가 축 변경<br>• NLP API 변경 (OpenAI 단일 ➔ Gemini 2.5 Flash 메인 평가 + Whisper 텍스트 추출로 이원화) |
| **기획에 없었는데 추가된 기능 (12개)** | 1. 유튜브 URL 입력 및 영상 자동 다운로드 기능<br>2. 동적 크롭 (발표자 활동 영역 Bounding Box 자동 최적화)<br>3. 손 감지 실패 시 팔목(Pose Wrist) 움직임으로 제스처를 감지하는 폴백 로직<br>4. 장면 전환/컷(Cut) 감지를 통한 WEBCAM / STAGE 자동 판별<br>5. 멘토 지정 및 내 발표와의 달성률(%) 비교 시스템<br>6. 여러 발표를 묶어 관리하는 프로젝트 트래킹 시스템<br>7. kiwipiepy 형태소 기반 정밀 추임새 필터링 (조사/어미 오탐지 방지)<br>8. STT/음성인식 실패 시 다운되지 않고 CV 결과만이라도 살려내는 롤백 구조<br>9. CV 표정 × NLP 텍스트 감정 일치도 대조 매트릭스 (`_CONGRUENCE_TABLE`)<br>10. 고유명사 강제 교정 사전 (`CORRECTION_DICT`)<br>11. html2canvas + jsPDF 기반 PDF 및 PNG 리포트 내보내기<br>12. 웹캠/마이크 브라우저 실시간 녹화 모듈 (`WebcamRecorder`) |
| **기획에 있었지만 미구현된 기능 (6개)** | 1. Pricing(요금제) 결제 시스템 실 연동 (UI만 존재)<br>2. 백엔드 실시간(Realtime/WebSocket) 스트리밍 분석 (현재 모듈로 분리 추출 상태)<br>3. 다국어 지원 (현재 한국어 스크립트 전용)<br>4. 데이터베이스 프로덕션 이관 (PostgreSQL/MySQL 등 미전환, 현재 SQLite 유지)<br>5. 비밀번호 재설정 및 회원정보 수정 기능<br>6. 모바일 및 태블릿을 위한 완벽한 반응형 뷰 (대형 차트 레이아웃 등) |

---

## 13. 알려진 이슈 및 제한사항

- **하드코딩 및 환경 변수**: `.env`에 등록된 `GEMINI_API_KEY` 외 일부 코드(예: `WHISPER_HINT` 등)는 소스에 포함됨. 프론트엔드 localStorage 토큰 키가 일부 문서에선 `access_token`으로 명시되나 코드상은 `token`으로 구동 중.
- **성능 한계**: `cv_module`, `nlp_module`, `stats_module`이 직렬로 순차 처리되고 있어 긴 영상일 경우 백그라운드 분석 시간이 길어짐.
- **호환성**: MediaPipe 버전 파편화로 인해 python 서브패키지와 solutions 패키지 두 형태를 모두 시도함. `webm` 업로드 시 moviepy 충돌 방지를 위해 ffmpeg를 활용한 `mp4` 강제 변환 프로세스가 개입됨.
- **보안**: bcrypt 72바이트 룰로 인해 긴 패스워드 에러가 있어 문자열을 72바이트로 강제 절삭(Truncation) 후 해싱하는 임시 조치가 `security.py`에 적용되어 있음. (라이브러리 재설치 권장)
- **미완성 기능**: NLP 모듈에서 오디오 파일 경로 탐색 시 `.m4a` 확장자를 우선 탐색하여, 다른 포맷의 오디오로 떨어질 경우 원본 비디오를 처리하려고 시도해 부하가 발생할 수 있음.
