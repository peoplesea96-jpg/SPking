# Spking AI 발표 코칭 플랫폼

발표 영상을 업로드하면 CV(비언어) + NLP(언어) + 통계 분석을 통해 6축 발표 역량을 진단하고 개선 가이드를 제공하는 풀스택 웹 애플리케이션입니다.

---

## 🏗 기술 스택

| 구분 | 기술 |
|------|------|
| Backend | Python 3.10+, FastAPI, SQLAlchemy, SQLite |
| CV 분석 | OpenCV, MediaPipe Holistic |
| NLP 분석 | OpenAI Whisper (STT), Google Gemini 2.0 (논리 평가), youtube-transcript-api |
| Frontend | React 18, TypeScript 5.6, Vite 6, Recharts, Tailwind CSS |

---

## 📊 6축 발표 역량 지표

| 축 | 분류 | 측정 방법 |
|----|------|-----------|
| 시선안정성 | CV | MediaPipe 머리 방향(Yaw/Pitch) + 홍채 추적 |
| 제스처 | CV | 손목 랜드마크 속도/빈도 |
| 자세 | CV | 어깨 수평도 + 거북목 각도 |
| **언어감정변화 일치도** | CV+NLP | 텍스트 감정 카테고리 × 표정 감정 카테고리 매트릭스 |
| 추임새 | NLP | 키워드 기반 필러워드(음, 어, 그…) 검출 |
| 논리흐름 | NLP | Gemini AI 구조 평가 (도입-본론-결론) |

### 언어감정변화 일치도 상세

영상 파일 분석 시: 30초 구간별 `(텍스트 감정, 표정 감정)` 카테고리 쌍을 매트릭스로 대조

| 텍스트 \ 표정 | POSITIVE | SERIOUS | NEGATIVE |
|---|:---:|:---:|:---:|
| **POSITIVE** | 100 | 65 | 10 |
| **SERIOUS** | 75 | 100 | 40 |
| **NEGATIVE** | 25 | 80 | 55 |

YouTube URL 분석 시: 영상 프레임 없음 → NLP 지표(감정·명확성·적합성·유창성) 가중 합산으로 대체

---

## 🛠 실행 방법

### 사전 요구사항
- ffmpeg 설치 (로컬 파일 NLP 분석 필수)
- `.env` 파일에 `GEMINI_API_KEY` 설정 (없으면 규칙 기반 fallback)

### 백엔드 (FastAPI)
```bash
cd app/backend
pip install -r requirements.txt
uvicorn main:app --reload
# http://localhost:8000
```

### 프론트엔드 (React + Vite)
```bash
cd app/frontend
npm install
npm run dev
# http://localhost:5173
```

---

## 🔄 분석 파이프라인

```
영상 업로드 (MP4/MOV/AVI 최대 500MB) 또는 YouTube URL 입력
  ↓
분석 항목 선택: 비언어(CV) / 언어(NLP) / 통합통계
  ↓
[CV] MediaPipe Holistic → 프레임별 시선·제스처·자세·표정 분석
[NLP] Whisper STT / YouTube자막 → 추임새·SPM·논리흐름·감정 분류
  ↓
[STAT] CV + NLP 인터벌 병합 → 6축 레이더 점수·등급·개선 팁
  ↓
결과 대시보드 (레이더 차트, 발화속도 추이, 시간대별 분석)
```

---

## 📁 디렉토리 구조

```
spking/
├── app/
│   ├── backend/
│   │   ├── main.py                  # FastAPI 진입점
│   │   ├── routers/
│   │   │   ├── upload.py            # 파일·URL 업로드
│   │   │   ├── analysis.py          # 분석 파이프라인
│   │   │   └── report.py            # 결과 조회
│   │   └── modules/
│   │       ├── cv_module.py         # CV 오케스트레이터
│   │       ├── nlp_module.py        # NLP 분석
│   │       ├── stats_module.py      # 6축 통계 집계
│   │       ├── feedback_templates.py
│   │       └── _cv/
│   │           ├── expression_analyzer.py  # 표정 감정 분석 (신규)
│   │           ├── gaze_analyzer.py
│   │           ├── gesture_analyzer.py
│   │           ├── posture_analyzer.py
│   │           ├── interval_builder.py
│   │           ├── frame_extractor.py
│   │           └── landmark_detector.py
│   └── frontend/
│       └── src/
│           ├── pages/       # Home, Report, Mobile
│           └── components/  # VideoUploader, ReportDashboard
└── README.md
```
