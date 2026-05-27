# 실시간(웹캠/마이크) 기능 통합 가이드

**⚠️ 주의 및 안내 사항**
요청하신 "실시간 분석" 기능(WebSocket/SSE 등)을 탐색한 결과, 현재 프로젝트에는 백엔드로 실시간 스트리밍을 보내고 결과를 바로 받아오는 형태의 기능은 구현되어 있지 않습니다. 
대신, 브라우저 상에서 **`MediaRecorder API`를 이용해 웹캠과 마이크로 실시간 녹화를 진행하고**, 이를 하나의 `.webm` 비디오 파일로 만들어 서버에 업로드 후 **일괄 분석(Batch Analysis)**을 진행하는 **"직접 녹화(Direct Recording)"** 기능이 "웹캠/마이크 실시간 발표" 기능으로서 구현되어 있습니다.
따라서 본 문서와 추출된 파일은 해당 **웹캠 녹화 및 업로드 기능**을 중심으로 정리되었습니다.

---

## 1. 추출된 파일 목록과 역할

- **`frontend/components/VideoUploader.tsx`**
  - **역할**: 프론트엔드 웹캠/마이크 제어 및 영상 녹화 컴포넌트
  - **핵심 기술**: 
    - `navigator.mediaDevices.getUserMedia`: 웹캠/마이크 접근
    - `MediaRecorder`: 영상 실시간 캡처 및 `.webm` 변환
  - **분리점**: 기존에 있는 '파일 업로드' 및 '유튜브 URL' 기능이 함께 있으므로 통합 시 `activeTab === "record"`와 관련된 상태 및 로직(`startCamera`, `startRecording`, `stopRecording`)만 분리하여 사용해야 합니다.

- **`backend/routers/upload.py`**
  - **역할**: 녹화된 웹캠 영상(`.webm`)을 서버로 받아 저장하고 메타데이터를 DB에 기록하는 엔드포인트입니다.
  - **엔드포인트**: `POST /upload/`
  - **특징**: `.webm` 포맷의 업로드를 허용(`ALLOWED_EXTENSIONS`)하며, `aiofiles`를 통해 비동기로 영상을 저장합니다. 프론트엔드에서 녹화된 데이터를 서버로 보낼 때 `fetch`(혹은 Axios를 통한 `FormData`) 방식을 사용합니다.

---

## 2. 기존 프로젝트에 합칠 때 필요한 수정 사항

### [프론트엔드] 컴포넌트 분리
`VideoUploader.tsx`에서 녹화 기능만 추출하여 `WebcamRecorder.tsx`와 같은 새로운 컴포넌트로 분리하는 것을 권장합니다.
1. `stream`, `mediaRecorder`, `recordedChunks`, `isRecording` 상태만 가져옵니다.
2. 녹화가 완료된 파일(`File` 객체)을 상위 컴포넌트로 전달하거나, 기존 발표왕 프로젝트의 파일 업로드 API(`uploadVideo`)로 즉시 전송하도록 변경해야 합니다.

### [백엔드] 라우터 통합
1. 기존 프로젝트의 업로드 API에서 `webm` 포맷을 지원하도록 허용 확장자 목록(`ALLOWED_EXTENSIONS`)에 `".webm"`을 추가해야 합니다.
2. 기존 프로젝트 영상 처리 모듈(예: MoviePy, OpenCV)이 `webm` 코덱을 정상적으로 읽을 수 있도록 내장 `ffmpeg` 설정(`os.environ["IMAGEIO_FFMPEG_EXE"]`)이 필요할 수 있습니다.

---

## 3. main.py 및 App.tsx 라우터 추가 가이드

**[Backend] main.py**
업로드 기능이 분리된 라우터로 존재한다면 다음과 같이 등록합니다.
```python
from routers import upload
# ...
app.include_router(upload.router)
```
*(참고: 기존 발표왕 프로젝트에 이미 파일 업로드 API가 존재한다면, 라우터를 새로 등록하기보다는 기존 업로드 API에 .webm 지원만 추가하는 것이 충돌을 피할 수 있습니다.)*

**[Frontend] App.tsx**
기존 프로젝트 내에 웹캠 발표 전용 페이지를 새로 만든다면 다음과 같이 라우팅합니다.
```tsx
import WebcamRecordPage from './pages/WebcamRecordPage';

function App() {
  return (
    <Routes>
      {/* ... 기존 라우트 ... */}
      <Route path="/record" element={<WebcamRecordPage />} />
    </Routes>
  );
}
```

---

## 4. DB 스키마 변경 필요 여부
- 기존 발표 테이블(예: `Presentation`)에 **발표 유형**을 구분하는 컬럼이 필요합니다.
- `pres_type: str` 필드에 `"WEBCAM"`과 같은 값을 저장하여 일반 업로드와 웹캠 녹화를 구분하는 로직이 추가되어야 합니다.

---

## 5. 충돌 가능성 및 주의사항
1. **함수명 충돌**: `upload_video`와 같은 엔드포인트명이나 API 함수명은 기존 프로젝트와 충돌할 가능성이 높으므로, `upload_webcam_video` 등으로 분리하거나 기존 로직에 병합(Merge)해야 합니다.
2. **동시성(WebSocket) 필요 여부**: 만약 "완전한 실시간 분석 결과 반환"이 필요하다면, 현재의 "녹화 후 업로드" 방식 대신 `FastAPI WebSocket` 엔드포인트를 새로 구축하고, 프론트엔드에서 `MediaRecorder`의 `ondataavailable` 이벤트를 이용해 Chunk 단위로 스트리밍하는 아키텍처로 완전히 **재작성**해야 합니다.
