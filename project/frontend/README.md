# AI 발표 코칭 플랫폼 - 프론트엔드

React + TypeScript + Tailwind CSS로 구축한 프론트엔드 애플리케이션입니다.

## 기술 스택

- **Framework**: React 18
- **Language**: TypeScript
- **Styling**: Tailwind CSS (다크 기조)
- **Routing**: react-router-dom
- **API**: Axios
- **Charts**: Recharts

## 프로젝트 구조

```
src/
├── api/
│   └── client.ts          # Axios API 클라이언트
├── types/
│   └── index.ts           # TypeScript 타입 정의
├── hooks/
│   └── usePolling.ts      # 폴링 커스텀 훅
├── pages/
│   ├── Home.tsx           # 메인 페이지
│   ├── Report.tsx         # 리포트 페이지
│   ├── History.tsx        # 이력 페이지
│   └── Pricing.tsx        # 요금제 페이지
├── components/
│   ├── Button.tsx
│   ├── Header.tsx
│   ├── Card.tsx
│   ├── RadarChart.tsx     # 레이더 차트
│   └── GazeHeatmap.tsx    # 시선 히트맵
├── App.tsx                # 라우터 설정
├── index.tsx              # 진입점
└── index.css              # 전역 스타일
```

## 라우터 구성

- `/` → Home (메인 페이지)
- `/report/:id` → Report (발표 리포트)
- `/history` → History (발표 이력)
- `/pricing` → Pricing (요금제)

## 환경 변수 설정

```bash
cp .env.example .env
```

`.env` 파일:
```
REACT_APP_API_URL=http://localhost:8000
```

## 설치 및 실행

### 1. 의존성 설치
```bash
npm install
```

### 2. 개발 서버 실행
```bash
npm start
```

### 3. 프로덕션 빌드
```bash
npm build
```

## API 클라이언트 (src/api/client.ts)

```typescript
// 로그인
login(email: string, password: string)

// 회원가입
register(email: string, password: string)

// 비디오 업로드 (진행률 콜백 지원)
uploadVideo(file: File, presType: string, onProgress?: (progress: number) => void)

// 분석 시작
startAnalysis(id: number)

// 리포트 조회
getReport(id: number)

// 발표 이력 조회
getHistory()

// Mock 리포트 (개발용)
getMockReport()
```

## 커스텀 훅

### usePolling
3초 간격으로 리포트를 폴링하는 훅
```typescript
const { data, status, isLoading } = usePolling(presentationId);
```

## 색상 정의

Tailwind CSS에 커스텀 색상 추가:
- Navy: `#0D1F3C` (배경)
- Slate: `#2D4059`
- Teal: `#028090`
- Mint: `#02C39A`
- MGray: `#8CA0B4`

## 다음 단계

- [ ] 페이지 UI 구현
- [ ] 컴포넌트 개발
- [ ] API 연동
- [ ] 폼 검증
- [ ] 에러 핸들링
- [ ] 테스트 작성

## 라이센스

MIT License
