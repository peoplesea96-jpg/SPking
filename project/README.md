# AI 발표 코칭 플랫폼

AI를 활용한 발표 분석 및 코칭을 제공하는 플랫폼입니다.

## 프로젝트 개요

이 플랫폼은 사용자의 발표 영상을 분석하여 다음과 같은 코칭을 제공합니다:
- 제스처 및 자세 분석 (Computer Vision)
- 음성 및 말투 분석 (NLP)
- 발표 내용 분석 (Gemini AI)
- 종합 평가 보고서 생성

## 기술 스택

### Backend
- **Framework**: FastAPI
- **Database**: SQLite (SQLAlchemy ORM)
- **Authentication**: JWT (Python-Jose)
- **AI**: Google Generative AI (Gemini)
- **Computer Vision**: OpenCV, MediaPipe
- **NLP**: Google Generative AI
- **Video Processing**: MoviePy

### Infrastructure
- Docker & Docker Compose

## 설치 및 실행 방법

### 1. 저장소 복제
```bash
git clone <repository-url>
cd project
```

### 2. 환경 변수 설정
```bash
cp backend/.env.example backend/.env
```

`.env` 파일을 열어서 필요한 값을 입력합니다:
- `GEMINI_API_KEY`: Google Generative AI API 키 (필수)
- 기타 항목은 필요에 따라 수정

### 3. Docker Compose로 실행
```bash
docker-compose up --build
```

### 4. 서버 확인
브라우저에서 http://localhost:8000 접속
- API 문서: http://localhost:8000/docs (Swagger UI)
- 상태 확인: http://localhost:8000/health

## 프로젝트 구조

```
project/
├── backend/
│   ├── main.py                 # FastAPI 애플리케이션
│   ├── db.py                   # 데이터베이스 설정
│   ├── requirements.txt         # Python 의존성
│   ├── .env.example             # 환경 변수 템플릿
│   ├── core/
│   │   ├── config.py           # 설정 (환경 변수)
│   │   ├── security.py         # 보안 관련
│   │   └── gemini_client.py    # Gemini API 클라이언트
│   ├── models/
│   │   └── schema.py           # Pydantic 스키마
│   ├── routers/
│   │   ├── upload.py           # 파일 업로드 엔드포인트
│   │   ├── analysis.py         # 분석 엔드포인트
│   │   ├── report.py           # 보고서 엔드포인트
│   │   └── users.py            # 사용자 관리 엔드포인트
│   └── modules/
│       ├── cv_module.py        # 컴퓨터 비전 모듈
│       ├── nlp_module.py       # NLP 모듈
│       └── stats_module.py     # 통계 분석 모듈
├── frontend/                    # 프론트엔드 (추후 개발)
├── docker-compose.yml           # Docker Compose 설정
└── README.md                    # 이 파일
```

## 개발 로드맵

- [x] 프로젝트 기본 구조 설정
- [ ] 데이터베이스 스키마 정의
- [ ] 사용자 인증 시스템 구현
- [ ] 파일 업로드 기능 구현
- [ ] Computer Vision 분석 모듈 구현
- [ ] NLP 분석 모듈 구현
- [ ] Gemini AI 통합
- [ ] 보고서 생성 기능 구현
- [ ] 프론트엔드 개발
- [ ] 테스트 작성
- [ ] 배포 설정

## 라이센스

MIT License

## 문의

프로젝트에 대한 질문이나 피드백은 이슈를 통해 주시기 바랍니다.
