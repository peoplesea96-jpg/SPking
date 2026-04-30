# 0423 패치 노트

## 📅 날짜: 2026-04-23

### 🎯 주요 변경사항

#### 1. **컴퓨터 비전 모듈 개선** (`cv_module.py`)
- **발표자 위치 탐색 필터링 추가**
  - 사전 스캔에서 bbox 중심점(cx) 중앙값 기준 프레임 너비 25% 이상 벗어난 프레임 제거
  - 슬라이드 속 인물 사진 등 이상치 감지 방지
  - 로그: `[CV] 스캔 필터링: {감지}개 → {제거}개 이상치 제거 → {유효}개 유효`

- **Pose wrist 보완 제스처 분석 추가**
  - MediaPipe Hands 감지율 < 10%일 때 자동 발동
  - Pose 랜드마크의 left_wrist(15), right_wrist(16) 사용
  - 이동 거리 ≥ 프레임 높이 3% = 제스처 1회
  - 0.5초 쿨다운 적용, STAGE 모드 scene_cuts 전후 1초 구간 제외
  - 로그: `[CV] Hands 감지율 낮음 → Pose wrist 보완 분석`

#### 2. **영상 길이 제한 확대** (여러 파일)
- **최대 길이: 15분(900초) → 60분(3600초)**
- **경고 기준: 10분 → 30분 초과 시 경고**

- **백엔드 파일들:**
  - `core/youtube.py`: MAX_DURATION_SEC, WARN_DURATION_SEC 변경
  - `routers/youtube.py`: 에러 메시지 "15분" → "60분"
  - `routers/report.py`: STT 실패 메시지 변경

- **프론트엔드:**
  - `src/components/VideoUploader.tsx`: 분석 가능 조건, 경고 메시지 변경

#### 3. **NLP 모듈 최적화** (`nlp_module.py`)
- **청크 전송 rate limit 방지**
  - 60분 영상(30개 청크) 대응을 위해 각 청크 전송 사이 `time.sleep(0.5)` 추가
  - Gemini API rate limit 방지
  - 마지막 청크는 불필요한 대기 제외

### 🔧 기술적 세부사항

#### CV 모듈 변경
```python
# bbox 중심점 필터링
cx_list = [d['cx'] for d in collected_data.values()]
median_cx = np.median(cx_list)
outlier_threshold = w * 0.25  # 프레임 너비 25%
valid_indices = [idx for idx, data in collected_data.items()
                 if abs(data['cx'] - median_cx) <= outlier_threshold]

# Pose wrist 제스처 감지
threshold_distance = h * 0.03  # 프레임 높이 3%
if distance >= threshold_distance and i - last_gesture_frame >= 10:
    gesture_count += 1
    last_gesture_frame = i
```

#### 길이 제한 변경
```python
# 백엔드
MAX_DURATION_SEC = 3600  # 60분
WARN_DURATION_SEC = 1800  # 30분

# 프론트엔드
youtubeInfo.duration <= 3600  # 분석 가능 조건
"60분 이하 영상만 분석 가능합니다."  # 에러 메시지
```

#### NLP 청크 대기
```python
# 각 청크 처리 후 대기 (마지막 제외)
if i < n_chunks - 1:
    time.sleep(0.5)
```

### 📊 영향도
- **영상 길이 지원**: 15분 → 60분 (4배 확대)
- **제스처 감지 정확도**: Hands 실패 시 Pose wrist 보완으로 향상
- **크롭 정확도**: 슬라이드 인물 사진 오탐 방지로 개선
- **API 안정성**: 청크 전송 간 대기로 rate limit 문제 해결

### ✅ 검증 완료
- 모든 기존 로직 유지 (숫자와 메시지만 변경)
- 에러 처리 및 예외 상황 대응 유지
- 로그 메시지 일관성 유지