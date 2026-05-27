# 실시간 웹캠 기능 추출 - 의존성 패키지

본 패키지들은 웹캠 영상의 녹화 및 처리(.webm 업로드 등)를 위해 필요한 핵심 라이브러리들입니다.

### 1. Backend (Python - requirements.txt 관련)
- **fastapi & uvicorn**: 파일 업로드 API 엔드포인트 구축
- **python-multipart**: `FormData`를 통한 비디오 파일(`.webm`) 수신 (Form Data 파싱 필수 패키지)
- **aiofiles**: 용량이 큰 비디오 파일의 비동기 I/O 디스크 저장
- **moviepy**: 저장된 비디오 파일의 메타데이터(영상 길이 등) 추출

### 2. Frontend (React/TypeScript - package.json 관련)
현재 실시간 웹캠/마이크 캡처는 브라우저 내장 API인 `navigator.mediaDevices`와 `MediaRecorder`를 사용하므로 **별도의 외부 패키지 설치가 요구되지 않습니다**. 

- 브라우저 Web API (별도 설치 불필요):
  - `MediaStream`
  - `MediaRecorder`
  - `Blob` / `File` API

*(참고: UI나 통신 처리를 위한 `react-router-dom`, `axios` 등은 기존 프로젝트에 이미 설치되어 있을 것으로 가정합니다.)*
