**발표왕(Spking) — 2026-06-22 검증 리포트**

이 문서는 팀의 2차 계획서(원본: `1팀_2차_계획서.pdf`)에 명시된 내용이 실제 코드에서 얼마나 구현/발전했는지를 객관적으로 검증한 결과를 정리합니다.

※ 주의: 작업 전 리포트 대상인 `1팀_2차_계획서.pdf` 파일을 작업공간에서 찾을 수 없었습니다. 따라서 계획서에 적힌 원문 내용을 직접 읽어 대조할 수 없었고, 계획서에서 주장한 세부 항목은 "미확인"으로 표기했습니다. 코드에서 확인 가능한 구현사항/증거만 기술합니다.

**1. 프로젝트 소개**
- 발표왕(Spking)은 비디오 기반 발표 분석·코칭 플랫폼으로, 업로드/녹화된 발표 영상을 CV(시선·제스처·자세) + NLP(STT·논리/스타일)로 분석하고, 통계(종합점수·레이더)와 피드백을 제공하는 서비스 구조로 구현되어 있습니다. (코드 근거: [project/backend/routers/analysis.py](project/backend/routers/analysis.py#L1-L200))

**2. 주요 기능 (코드에서 실제로 확인된 항목만)**
- 비디오 업로드(서버 저장 + DB 레코드 생성): [project/backend/routers/upload.py](project/backend/routers/upload.py#L1-L200) — 업로드 허용 확장자 검사, webm→mp4 변환 시도 포함
- 웹캠 녹화 및 업로드(프론트엔드): `WebcamRecorder` 컴포넌트 — [project/frontend/src/components/WebcamRecorder.tsx](project/frontend/src/components/WebcamRecorder.tsx#L1-L200)
- CV 분석 모듈: `modules/cv_module.py` — `analyze()` 및 gaze/gesture/posture 등 반환 키 확인
  (근거: [project/backend/modules/cv_module.py](project/backend/modules/cv_module.py#L1-L120))
- NLP 분석 모듈: `modules/nlp_module.py` — STT(whisper/OpenAI), 전처리, Gemini 호출 폴백, 반환 키 확인
  (근거: [project/backend/modules/nlp_module.py](project/backend/modules/nlp_module.py#L1-L120))
- 통계 통합 모듈: `modules/stats_module.py` — CV+NLP 통합, total_score·radar 등 산출
  (근거: [project/backend/modules/stats_module.py](project/backend/modules/stats_module.py#L1-L60))
- 전체 분석 파이프라인(병렬 CV+NLP → STAT → DB 저장): [project/backend/routers/analysis.py](project/backend/routers/analysis.py#L1-L200)
- 리포트 조회, 히스토리, mock 데이터 제공: [project/backend/routers/report.py](project/backend/routers/report.py#L1-L200)
- YouTube 다운로드 및 (다운로드 + 분석) 엔드포인트: [project/backend/routers/youtube.py](project/backend/routers/youtube.py#L1-L200)
- 멘토 등록/비교 기능: [project/backend/routers/mentor.py](project/backend/routers/mentor.py#L1-L60)
- 프로젝트(프로젝트 단위 묶음/트렌드) 기능: [project/backend/routers/project.py](project/backend/routers/project.py#L1-L80)
- DB 모델(테이블·컬럼): `models/schema.py` — `users`, `presentations`, `analysis_results`, `projects`, `mentors`, `comparisons` 등 정의
  (근거: [project/backend/models/schema.py](project/backend/models/schema.py#L1-L80))
- 로컬 실행 스크립트: `start_server.bat` — 프론트엔드 `npm start`, 백엔드 `.venv` Python으로 `main.py` 실행
  (근거: [start_server.bat](start_server.bat#L1-L40))

**3. 기술 스택 (코드/매니페스트에 명시된 실제 값 기준)**
- Backend `requirements.txt` 주요 항목: `fastapi`, `uvicorn[standard]`, `sqlalchemy`, `passlib[bcrypt]`, `bcrypt==4.0.1`, `opencv-python`, `mediapipe` (버전 미지정), `moviepy`, `google-genai`, `json-repair`, `openai-whisper`, `kiwipiepy` 등
  (근거: [project/backend/requirements.txt](project/backend/requirements.txt#L1-L40))
- Frontend `package.json` 주요 항목: `react: ^18.2.0`, `react-dom: ^18.2.0`, `react-router-dom: ^6.14.0`, `recharts`, `vite`, `tailwindcss` 등
  (근거: [project/frontend/package.json](project/frontend/package.json#L1-L60))
- 주의: `mediapipe` 패키지가 `requirements.txt`에 있지만 특정 버전(예: `0.10.9`)이 명시되어 있지 않습니다 → 계획서에 특정 버전이 적혀있었다면 코드 상의 `requirements.txt`에서 확인 불가(미확인)

**4. 시스템 아키텍처 (코드에 구현된 실제 흐름)**
- 입력: 사용자가 업로드하거나 웹캠으로 녹화한 비디오를 서버에 저장 → DB `presentations` 레코드 생성
- 분석 실행: `analysis` 엔드포인트가 호출되면 백그라운드 작업으로 `run_full_analysis` 실행
- 병렬 처리: CV(`modules/cv_module.analyze`)와 NLP(`modules/nlp_module.analyze`)를 ThreadPoolExecutor로 병렬 실행(최대 2스레드)
- 결과 통합: CV/NLP 결과를 `modules/stats_module.analyze` 에서 통합해 `AnalysisResult`로 DB 저장
- 프론트엔드: 분석 결과를 받아 리포트/멘토/프로젝트 페이지에 시각화
  (코드 근거: [project/backend/routers/analysis.py](project/backend/routers/analysis.py#L1-L200), [project/backend/modules/stats_module.py](project/backend/modules/stats_module.py#L1-L40))

**5. 계획 대비 구현 현황 (요약 표)**

| 계획서 항목 | 계획(원문) | 구현 상태 | 실제 구현 위치/근거 | 비고 |
|---|---:|:---:|---|---|
| 영상 업로드(서버) | 미확인 (원본 PDF 미발견) | ✅완료 | [project/backend/routers/upload.py](project/backend/routers/upload.py#L1-L200) | webm→mp4 변환 시도 포함 |
| 웹캠 녹화 및 업로드 (프론트) | 미확인 | ✅완료 | [project/frontend/src/components/WebcamRecorder.tsx](project/frontend/src/components/WebcamRecorder.tsx#L1-L200) | MediaRecorder로 webm 생성 |
| CV 모듈: gaze/gesture/posture 분석 | 미확인 | ✅완료 | [project/backend/modules/cv_module.py](project/backend/modules/cv_module.py#L1-L120) | `analyze()` 반환 키 확인 |
| NLP 모듈: STT → 논리/감정 분석 (Gemini 연동) | 미확인 | ✅부분 (통합 + 폴백 구현) | [project/backend/modules/nlp_module.py](project/backend/modules/nlp_module.py#L1-L120) | Gemini 호출 고려, 키 없음 시 폴백 로직 존재 |
| 통계(종합점수·레이더) 파이프라인 | 미확인 | ✅완료 | [project/backend/modules/stats_module.py](project/backend/modules/stats_module.py#L1-L40) | 가중치 기반 총점 산출 |
| 분석 파이프라인 동시처리(병렬) | 미확인 | ✅완료 | [project/backend/routers/analysis.py](project/backend/routers/analysis.py#L1-L200) | ThreadPoolExecutor 사용 |
| DB 스키마(제안된 테이블/컬럼) | 미확인 | ✅완료 | [project/backend/models/schema.py](project/backend/models/schema.py#L1-L120) | presentations, analysis_results 등 정의 |
| YouTube 다운로드 + 분석 자동화 | 미확인 | ✅완료 | [project/backend/routers/youtube.py](project/backend/routers/youtube.py#L1-L120) | 다운로드 후 백그라운드 분석 지원 |
| 멘토 등록/비교 기능 | 미확인 | ✅완료 | [project/backend/routers/mentor.py](project/backend/routers/mentor.py#L1-L40) | 멘토 등록, 비교, 삭제 엔드포인트 |
| 프론트엔드 주요 페이지 (멘토·프로젝트·리포트) | 미확인 | ✅완료 | [project/frontend/src/pages](project/frontend/src/pages) | `MentorPage.tsx`, `ProjectPage.tsx`, `Report.tsx` 등 구현 |
| 일정 마일스톤 (Day3/7/10/12/16) | 미확인 | ❌미검증(계획서 원문 확인 불가) | 미확인 | 계획서 원문 미발견으로 검증 불가 |

**6. 계획 이후 추가된 발전 (코드에서 실제 확인된 항목)**
- `json-repair` 사용: NLP의 Gemini 응답 복구/정제 로직에 `json-repair` 활용 흔적 — [project/backend/modules/nlp_module.py](project/backend/modules/nlp_module.py#L1-L120)
- Pose wrist 폴백: Hands 감지율 낮을 때 Pose의 wrist 랜드마크로 제스처 보완 분석 구현 — [project/backend/modules/cv_module.py](project/backend/modules/cv_module.py#L400-L520)
- webm→mp4 변환 시도(업로드 시 ffmpeg 호출) — [project/backend/routers/upload.py](project/backend/routers/upload.py#L1-L200)
- 멘토·프로젝트 비교·트렌드 기능 추가 — [project/backend/routers/mentor.py](project/backend/routers/mentor.py#L1-L40), [project/backend/routers/project.py](project/backend/routers/project.py#L1-L40)

**7. 남은 작업 / 알려진 이슈 (코드 및 주석에서 확인된 항목)**
- `1팀_2차_계획서.pdf` 원본 부재 — 계획서 기반 검증 불가
- mediapipe 호환성: `cv_module`에 MediaPipe import 실패 시 Mock 모드 처리 로직 존재 — 런타임 환경에 따라 실제 동작성 확인 필요
- .webm E2E 검증 (프론트→백엔드 업로드 후 OpenCV 처리 흐름) — 업로드 코드에 변환 시도 있음, E2E 테스트 미확인
- Docker 관련 구성 파일은 `project/docker-compose.yml` 존재하지만 현 작업에서 검증되지 않음 (실행 테스트 필요)
- CORS·인증 옵션, OAuth 등 외부 인증은 제한적 구현(기본 이메일/비밀번호 JWT) — 확장 필요

**8. 설치 및 실행 방법 (코드 기반 권장)**

Backend: Python 3.11 권장, `.venv` 경로에 Python이 있다고 가정

1) 가상환경 설정(이미 `.venv`가 있다고 가정하면 생략)

2) 의존성 설치
```bash
python -m pip install -r project/backend/requirements.txt
```

3) 환경 변수
- `.env`에 `OPENAI_API_KEY=`(빈값 허용), Gemini는 `GEMINI_API_KEY`로 설정(코드상 변수 명칭 참조)

4) 서버 시작(로컬 편의 스크립트)
```bash
start_server.bat
```

프론트엔드(개발):
```bash
cd project/frontend
npm install
npm run start
```

접속: http://localhost:3000

**9. 프로젝트 구조(요약)**
- project/
  - backend/
    - main.py, db.py, requirements.txt
    - core/, modules/, models/, routers/, uploads/
  - frontend/
    - src/components (WebcamRecorder, Sidebar, MentorRadarChart 등)
    - package.json

**10. 팀 구성 및 역할**
- 원본 계획서 내 팀원·역할 정보는 현재 저장소에서 확인할 수 없으므로 '미확인'입니다.

---

작성자: 코드베이스 직접 검증 (자동 생성)
검증일: 2026-06-22
