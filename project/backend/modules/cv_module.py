"""
Computer Vision 분석 모듈
OpenCV + MediaPipe를 활용한 시선, 제스처, 자세 분석
"""
import cv2
import numpy as np
from typing import List, Dict, Any

# 발표 유형별 제스처 기준값 (분당 횟수)
GESTURE_BASELINE = {
    "interview": {"min": 5,  "max": 15},
    "academic":  {"min": 3,  "max": 12},
    "sales":     {"min": 10, "max": 25},
    "general":   {"min": 5,  "max": 20},
}

# ── MediaPipe import 시도 — 실패 시 Mock 모드 ──────────────
MEDIAPIPE_AVAILABLE = False
mp_face_mesh = None
mp_hands     = None
mp_pose      = None
mp_drawing   = None

try:
    import mediapipe as mp
    # 신버전 패키지 구조 (python 서브패키지)
    try:
        from mediapipe.python.solutions import face_mesh, hands, pose, drawing_utils
        mp_face_mesh = face_mesh
        mp_hands = hands
        mp_pose = pose
        mp_drawing = drawing_utils
    except ImportError:
        # 구버전 패키지 구조
        mp_face_mesh = mp.solutions.face_mesh
        mp_hands = mp.solutions.hands
        mp_pose = mp.solutions.pose
        mp_drawing = mp.solutions.drawing_utils
    MEDIAPIPE_AVAILABLE = True
    print("[CV] [OK] MediaPipe 로드 성공")
except Exception as e:
    MEDIAPIPE_AVAILABLE = False
    print(f"[CV] [Warning] MediaPipe 호환 불가 - Mock 모드로 동작 ({e})")


def _smile_score_to_face_emotion(smile_score: float, tension_score: float) -> str:
    """
    smile_score / tension_score → POSITIVE | SERIOUS | NEGATIVE
    팀 컨벤션 표준 3-value 변환 헬퍼.
    """
    if smile_score > 0.3:
        return "POSITIVE"
    if tension_score > 0.7:
        return "NEGATIVE"
    return "SERIOUS"


def _detect_scene_changes(frames: List, threshold: float = 30.0) -> List[int]:
    """
    영상에서 장면 전환(카메라 컷)을 감지하는 함수.
    연속 프레임 간 히스토그램 차이가 지정된 임계값을 초과하면 컷으로 판단한다.
    """
    cut_indices = []
    if not frames:
        return cut_indices
        
    prev_hist = None
    for i, frame in enumerate(frames):
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        hist = cv2.calcHist([hsv], [0, 1], None, [50, 50], [0, 180, 0, 256])
        cv2.normalize(hist, hist, 0, 1, cv2.NORM_MINMAX)
        
        if prev_hist is not None:
            diff = cv2.compareHist(prev_hist, hist, cv2.HISTCMP_CHISQR)
            if diff > threshold:
                cut_indices.append(i)
        
        prev_hist = hist
        
    print(f"[CV] 장면 전환 감지: {len(cut_indices)}개 컷 포인트")
    return cut_indices


def analyze(video_path: str, pres_type: str) -> Dict[str, Any]:
    """
    메인 분석 함수. 영상에서 시선, 제스처, 자세를 분석하여 결과를 반환한다.
    """
    # MediaPipe 사용 불가 시 Mock 반환
    if not MEDIAPIPE_AVAILABLE:
        print("[CV] Mock 모드 동작 중 (MediaPipe 미지원 Python 버전)")
        return {
            "gaze_score":           50,
            "gesture_count":        0,
            "gesture_score":        50,
            "posture_score":        50,
            "gaze_heatmap":         [],
            "face_emotion":         "SERIOUS",
            "face_emotion_category": "SERIOUS",
        }

    try:
        print("[CV] 영상 분석 중...")

        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise ValueError(f"영상 파일을 열 수 없음: {video_path}")

        fps             = cap.get(cv2.CAP_PROP_FPS) or 30
        sample_interval = max(1, int(fps / 2))
        frames          = []
        frame_count     = 0

        while True:
            ret, frame = cap.read()
            if not ret:
                break
            if frame_count % sample_interval == 0:
                frames.append(frame)
            frame_count += 1

        cap.release()

        if not frames:
            raise ValueError("프레임 추출 실패")

        print(f"[CV] 총 {len(frames)}개 프레임 샘플링 (fps: {fps}, interval: {sample_interval})")

        # ──────────────────────────────────────────────────────
        # 1. 발표자 존재 프레임 전수 스캔 (샘플링된 프레임 대상)
        # ──────────────────────────────────────────────────────
        presenter_frame_indices = []
        with mp_pose.Pose(model_complexity=0, min_detection_confidence=0.5) as pose:
            for idx, frame in enumerate(frames):
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                res = pose.process(rgb)
                if res.pose_landmarks:
                    presenter_frame_indices.append(idx)

        total_sample_count = len(frames)
        presenter_count = len(presenter_frame_indices)
        presenter_ratio = presenter_count / total_sample_count if total_sample_count > 0 else 0

        print(f"[CV] 발표자 등장 프레임: {total_sample_count}개 중 {presenter_count}개 ({int(presenter_ratio * 100)}%)")
        if presenter_count < total_sample_count:
            print(f"[CV] 비등장 구간 {total_sample_count - presenter_count}개 프레임 제외하고 분석")

        presenter_low_reliability = presenter_ratio < 0.1

        # ──────────────────────────────────────────────────────
        # 2. 크롭 영역 산출 (이상치 필터링 포함)
        # ──────────────────────────────────────────────────────
        h, w = frames[0].shape[:2] if frames else (0, 0)

        global_min_x, global_max_x = w, 0
        global_min_y, global_max_y = h, 0

        crop_box = None

        if presenter_count > 0:
            # 크롭을 위한 정밀 스캔 (속도 유지를 위해 일부만 샘플링)
            crop_scan_step = max(1, presenter_count // 20)
            crop_scan_indices = presenter_frame_indices[::crop_scan_step]

            # 첫 번째 루프: 모든 bbox와 중심점 수집
            collected_data = {}  # idx -> {min_x, max_x, min_y, max_y, cx}
            with mp_pose.Pose(model_complexity=0, min_detection_confidence=0.5) as pose:
                for idx in crop_scan_indices:
                    frame = frames[idx]
                    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    res = pose.process(rgb)
                    if res.pose_landmarks:
                        lms = res.pose_landmarks.landmark
                        pts = [lms[0], lms[11], lms[12], lms[23], lms[24]]
                        px_pts_x = [p.x * w for p in pts]
                        px_pts_y = [p.y * h for p in pts]

                        wrist_detected = False
                        if len(lms) > 16:
                            if lms[15].visibility > 0.5:
                                px_pts_x.append(lms[15].x * w)
                                px_pts_y.append(lms[15].y * h)
                                wrist_detected = True
                            if lms[16].visibility > 0.5:
                                px_pts_x.append(lms[16].x * w)
                                px_pts_y.append(lms[16].y * h)
                                wrist_detected = True

                        min_x, max_x = min(px_pts_x), max(px_pts_x)
                        min_y, max_y = min(px_pts_y), max(px_pts_y)
                        if not wrist_detected:
                            max_y += h * 0.2

                        cx = (min_x + max_x) / 2
                        collected_data[idx] = {
                            'min_x': min_x,
                            'max_x': max_x,
                            'min_y': min_y,
                            'max_y': max_y,
                            'cx': cx
                        }

            # ── 이상치 필터링: 슬라이드 속 인물 오탐 제거 ──
            if collected_data:
                cx_list = [d['cx'] for d in collected_data.values()]
                median_cx = float(np.median(cx_list))
                outlier_threshold = w * 0.25

                valid_indices = []
                for idx, data in collected_data.items():
                    if abs(data['cx'] - median_cx) <= outlier_threshold:
                        valid_indices.append(idx)

                removed_count = len(collected_data) - len(valid_indices)
                print(f"[CV] 스캔 필터링: {len(collected_data)}개 감지 → {removed_count}개 이상치 제거 → {len(valid_indices)}개 유효")

                # 유효한 데이터로 union bbox 재계산
                for idx in valid_indices:
                    data = collected_data[idx]
                    global_min_x = min(global_min_x, data['min_x'])
                    global_max_x = max(global_max_x, data['max_x'])
                    global_min_y = min(global_min_y, data['min_y'])
                    global_max_y = max(global_max_y, data['max_y'])
            else:
                print("[CV] 스캔 필터링: 0개 감지 → 0개 이상치 제거 → 0개 유효")

            global_min_x = max(0, int(global_min_x))
            global_max_x = min(w, int(global_max_x))
            global_min_y = max(0, int(global_min_y))
            global_max_y = min(h, int(global_max_y))

            union_w = global_max_x - global_min_x
            union_h = global_max_y - global_min_y
            union_area_ratio = (union_w * union_h) / (w * h) if w * h > 0 else 0

            # ── 적응형 마진 ──
            if union_area_ratio < 0.1:
                margin_ratio = 1.0
            elif union_area_ratio < 0.25:
                margin_ratio = 0.5
            elif union_area_ratio < 0.4:
                margin_ratio = 0.3
            else:
                margin_ratio = 0.2

            if union_area_ratio < 0.6:
                margin_x = int(union_w * margin_ratio)
                margin_y = int(union_h * margin_ratio)
                crop_x1 = max(0, global_min_x - margin_x)
                crop_x2 = min(w, global_max_x + margin_x)
                crop_y1 = max(0, global_min_y - margin_y)
                crop_y2 = min(h, global_max_y + margin_y)

                crop_area_ratio = (crop_x2 - crop_x1) * (crop_y2 - crop_y1) / (w * h)
                if crop_area_ratio <= 0.7:
                    # 최소 크기 보장: 400x400
                    crop_w = crop_x2 - crop_x1
                    crop_h = crop_y2 - crop_y1
                    if crop_w < 400:
                        center_x = (crop_x1 + crop_x2) // 2
                        crop_x1 = max(0, center_x - 200)
                        crop_x2 = min(w, center_x + 200)
                    if crop_h < 400:
                        center_y = (crop_y1 + crop_y2) // 2
                        crop_y1 = max(0, center_y - 200)
                        crop_y2 = min(h, center_y + 200)

                    crop_box = (crop_x1, crop_y1, crop_x2, crop_y2)
                    print(f"[CV] 크롭 활성화: ({crop_x1},{crop_y1})~({crop_x2},{crop_y2}), "
                          f"{crop_x2-crop_x1}x{crop_y2-crop_y1}px, 프레임의 {int(crop_area_ratio*100)}%")
                else:
                    print(f"[CV] 크롭 영역이 프레임의 70% 초과({int(crop_area_ratio*100)}%) → 크롭 포기")
            else:
                print(f"[CV] 발표자가 프레임 대부분 차지 (활동영역 {int(union_area_ratio*100)}%) → 크롭 안 함")
        else:
            print("[CV] 발표자 등장 프레임 없음 → 전체 프레임 사용")

        if crop_box:
            x1, y1, x2, y2 = crop_box
            cropped_frames = [f[y1:y2, x1:x2] for f in frames]
        else:
            cropped_frames = frames

        # ──────────────────────────────────────────────────────
        # 3. 모드 판별 및 분석 실행
        # ──────────────────────────────────────────────────────
        cut_indices = _detect_scene_changes(frames)

        final_mode = pres_type.upper()
        if final_mode == "GENERAL":
            if len(cut_indices) >= 3:
                final_mode = "STAGE"
            else:
                final_mode = "PENDING_GAZE"

        if final_mode == "PENDING_GAZE":
            temp_gaze = _analyze_gaze(cropped_frames, cut_indices, "WEBCAM", presenter_frame_indices)
            if temp_gaze["gaze_score"] >= 30:
                final_mode = "WEBCAM"
            else:
                final_mode = "STAGE"
            print(f"[CV] 자동 판별: 컷 {len(cut_indices)}개, 시선 {temp_gaze['gaze_score']}점 → {final_mode} 모드 적용")
            gaze_result = temp_gaze if final_mode == "WEBCAM" else _analyze_gaze(cropped_frames, cut_indices, "STAGE", presenter_frame_indices)
        else:
            if final_mode == "GENERAL":
                final_mode = "STAGE"
            print(f"[CV] 모드 적용: {final_mode} (컷 {len(cut_indices)}개)")
            gaze_result = _analyze_gaze(cropped_frames, cut_indices, final_mode, presenter_frame_indices)

        gesture_result = _analyze_gesture(cropped_frames, final_mode, cut_indices, presenter_frame_indices)

        # ── Hands 감지율 확인 → 낮으면 Pose wrist 보완 ──
        hands_detection_rate = gesture_result.get("hands_detection_rate", 0.0)
        if hands_detection_rate < 0.1:
            gesture_result = _analyze_gestures_pose_wrist(cropped_frames, final_mode, cut_indices, presenter_frame_indices)

        posture_result    = _analyze_posture(frames, presenter_frame_indices)
        expression_result = _analyze_expression(cropped_frames, presenter_frame_indices)

        face_emotion_category = expression_result["face_emotion"]

        result = {
            "final_mode":            final_mode,
            "presenter_ratio":       presenter_ratio,
            "presenter_low_reliability": presenter_low_reliability,
            "gaze_score":            gaze_result["gaze_score"],
            "gesture_count":         gesture_result["gesture_count"],
            "gesture_score":         gesture_result["gesture_score"],
            "posture_score":         posture_result["posture_score"],
            "face_emotion":          face_emotion_category,
            "face_emotion_category": face_emotion_category,
            "gaze_heatmap":          gaze_result["gaze_heatmap"],
        }

        print("[CV] 분석 완료")
        return result

    except Exception as e:
        print(f"❌ CV 분석 중 오류: {str(e)}")
        return {
            "gaze_score":            50,
            "gesture_count":         0,
            "gesture_score":         50,
            "posture_score":         50,
            "face_emotion":          "SERIOUS",
            "face_emotion_category": "SERIOUS",
            "gaze_heatmap":          [],
        }


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 개별 분석 함수들
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def _analyze_gaze(frames: List, cut_indices: List[int], mode: str, presenter_indices: List[int]) -> Dict[str, Any]:
    """
    MediaPipe FaceMesh로 시선 점수를 추적한다.
    - WEBCAM 모드: 3x3 그리드 중앙 체류 비율.
    - STAGE 모드: 컷 단위 시선 분산도 측정 (안정성 평가).
    """
    try:
        print("[CV] 시선 분석 중...")

        gaze_heatmap   = []
        center_count   = 0
        total_detected = 0
        frame_coords   = []

        with mp_face_mesh.FaceMesh(
            max_num_faces=1,
            refine_landmarks=True,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5,
        ) as face_mesh:

            for i in presenter_indices:
                if i >= len(frames):
                    continue
                frame = frames[i]
                rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                results   = face_mesh.process(rgb_frame)

                if not results.multi_face_landmarks:
                    continue

                landmarks = results.multi_face_landmarks[0].landmark
                if len(landmarks) <= 473:
                    continue

                left_pupil  = landmarks[468]
                right_pupil = landmarks[473]

                gaze_x = (left_pupil.x + right_pupil.x) / 2
                gaze_y = (left_pupil.y + right_pupil.y) / 2
                confidence = float(min(1.0, abs((left_pupil.z + right_pupil.z) / 2) * 10))

                gaze_heatmap.append({
                    "x":          float(gaze_x),
                    "y":          float(gaze_y),
                    "confidence": confidence,
                })
                frame_coords.append({"idx": i, "x": float(gaze_x), "y": float(gaze_y)})

                if mode == "WEBCAM":
                    grid_x = min(2, max(0, int(gaze_x * 3)))
                    grid_y = min(2, max(0, int(gaze_y * 3)))
                    if grid_x == 1 and grid_y == 1:
                        center_count += 1

                total_detected += 1

        if total_detected == 0:
            return {"gaze_score": 50, "gaze_heatmap": gaze_heatmap}

        if mode == "WEBCAM":
            gaze_score = int((center_count / total_detected) * 100)
            gaze_score = max(0, min(100, gaze_score))
        else:
            # STAGE 모드: 컷 단위 시선 분산도
            cuts = [0] + cut_indices + [len(frames)]
            chunk_scores = []
            chunk_weights = []

            for c_idx in range(len(cuts) - 1):
                start_i = cuts[c_idx]
                end_i = cuts[c_idx + 1]

                chunk_coords = [c for c in frame_coords if start_i <= c["idx"] < end_i]
                if not chunk_coords:
                    continue

                xs = [c["x"] for c in chunk_coords]
                ys = [c["y"] for c in chunk_coords]

                std_x = float(np.std(xs)) if len(xs) > 1 else 0.0
                std_y = float(np.std(ys)) if len(ys) > 1 else 0.0
                std_deg = np.sqrt(std_x**2 + std_y**2) * 60.0

                if std_deg < 5.0:
                    c_score = 100
                elif std_deg < 15.0:
                    c_score = 80
                elif std_deg < 30.0:
                    c_score = 60
                elif std_deg < 45.0:
                    c_score = 40
                else:
                    c_score = 20

                chunk_scores.append(c_score)
                chunk_weights.append(len(chunk_coords))

            if sum(chunk_weights) > 0:
                weighted_sum = sum(s * w for s, w in zip(chunk_scores, chunk_weights))
                gaze_score = max(0, min(100, int(weighted_sum / sum(chunk_weights))))
            else:
                gaze_score = 50

        print(f"[CV] 시선 분석 완료 (모드: {mode}, 점수: {gaze_score}, 감지: {total_detected}/{len(presenter_indices)})")
        return {"gaze_score": gaze_score, "gaze_heatmap": gaze_heatmap}

    except Exception as e:
        print(f"❌ 시선 분석 중 오류: {str(e)}")
        return {"gaze_score": 50, "gaze_heatmap": []}


def _analyze_gesture(frames: List, mode: str, cut_indices: List[int], presenter_indices: List[int]) -> Dict[str, Any]:
    """
    MediaPipe Hands로 손 제스처를 감지하고 gesture_score를 산출한다.
    STAGE 모드일 때 컷 발생 전후 프레임은 오동작 방지를 위해 제외한다.
    """
    try:
        print("[CV] 제스처 분석 중...")

        gesture_count  = 0
        prev_wrist_pos = None
        hands_detected_count = 0
        last_gesture_idx = -999

        exclusion_indices = set()
        if mode == "STAGE":
            for cut in cut_indices:
                exclusion_indices.update([cut - 2, cut - 1, cut, cut + 1, cut + 2])

        with mp_hands.Hands(
            max_num_hands=2,
            min_detection_confidence=0.3,
            min_tracking_confidence=0.5,
        ) as hands_detector:

            for i in presenter_indices:
                if i >= len(frames):
                    continue
                frame = frames[i]
                h, w = frame.shape[:2]
                if w > 0 and w < 480:
                    scale = 480 / w
                    target_w = 480
                    target_h = int(h * scale)
                    proc_frame = cv2.resize(frame, (target_w, target_h), interpolation=cv2.INTER_LINEAR)
                    h, w = target_h, target_w
                else:
                    proc_frame = frame
                rgb_frame = cv2.cvtColor(proc_frame, cv2.COLOR_BGR2RGB)
                results   = hands_detector.process(rgb_frame)

                if not results.multi_hand_landmarks:
                    prev_wrist_pos = None
                    continue

                hands_detected_count += 1
                for hand_landmarks in results.multi_hand_landmarks:
                    wrist          = hand_landmarks.landmark[0]
                    curr_wrist_pos = (wrist.x * w, wrist.y * h)

                    if prev_wrist_pos is not None:
                        dx       = curr_wrist_pos[0] - prev_wrist_pos[0]
                        dy       = curr_wrist_pos[1] - prev_wrist_pos[1]
                        distance = np.sqrt(dx ** 2 + dy ** 2)
                        if distance >= 80:
                            if i not in exclusion_indices and (i - last_gesture_idx) >= 10:
                                gesture_count += 1
                                last_gesture_idx = i

                    prev_wrist_pos = curr_wrist_pos

        # 발표자 등장 시간 기준 (1초 = 2프레임 샘플링)
        video_duration_sec = len(presenter_indices) / 2
        gesture_per_minute = (gesture_count / video_duration_sec * 60) if video_duration_sec > 0 else 0

        gesture_score = _calc_gesture_score(gesture_per_minute)

        detection_rate = hands_detected_count / len(presenter_indices) if len(presenter_indices) > 0 else 0.0
        print(f"[CV] 제스처 분석 완료 (횟수: {gesture_count}, 분당: {gesture_per_minute:.1f}, "
              f"점수: {gesture_score}, Hands 감지율: {detection_rate:.1%})")

        return {
            "gesture_count": int(gesture_count),
            "gesture_score": gesture_score,
            "hands_detection_rate": detection_rate
        }

    except Exception as e:
        print(f"❌ 제스처 분석 중 오류: {str(e)}")
        return {"gesture_count": 0, "gesture_score": 50, "hands_detection_rate": 0.0}


def _analyze_gestures_pose_wrist(frames: List, mode: str, cut_indices: List[int], presenter_indices: List[int]) -> Dict[str, Any]:
    """
    MediaPipe Pose의 wrist 랜드마크로 제스처를 보완 분석한다.
    Hands 감지율이 10% 미만일 때 대체 수단으로 사용.

    - left_wrist(15), right_wrist(16) 좌표 추적
    - 연속 프레임 간 wrist 이동 거리 >= 프레임 높이의 3% → 제스처 1회
    - 0.5초 쿨다운 (중복 감지 병합)
    - STAGE 모드: scene_cuts 전후 1초 구간 제외
    """
    try:
        print("[CV] Hands 감지율 낮음 → Pose wrist 보완 분석")

        gesture_count      = 0
        prev_wrist_pos     = {}   # wrist_idx -> (x, y)
        last_gesture_frame = -999

        exclusion_indices = set()
        if mode == "STAGE":
            for cut in cut_indices:
                for offset in range(-15, 16):
                    idx = cut + offset
                    if 0 <= idx < len(frames):
                        exclusion_indices.add(idx)

        with mp_pose.Pose(model_complexity=0, min_detection_confidence=0.5, min_tracking_confidence=0.5) as pose:
            for i in presenter_indices:
                if i >= len(frames):
                    continue
                frame = frames[i]
                h, w = frame.shape[:2]
                threshold_distance = h * 0.03  # 프레임 높이의 3%

                rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                results = pose.process(rgb_frame)

                if not results.pose_landmarks:
                    prev_wrist_pos = {}
                    continue

                landmarks = results.pose_landmarks.landmark

                for wrist_idx in [15, 16]:
                    if landmarks[wrist_idx].visibility < 0.5:
                        prev_wrist_pos.pop(wrist_idx, None)
                        continue

                    curr_pos = (landmarks[wrist_idx].x * w, landmarks[wrist_idx].y * h)

                    if wrist_idx in prev_wrist_pos:
                        dx = curr_pos[0] - prev_wrist_pos[wrist_idx][0]
                        dy = curr_pos[1] - prev_wrist_pos[wrist_idx][1]
                        distance = np.sqrt(dx ** 2 + dy ** 2)

                        if distance >= threshold_distance:
                            if i - last_gesture_frame >= 10:  # 0.5초 쿨다운
                                if i not in exclusion_indices:
                                    gesture_count += 1
                                    last_gesture_frame = i

                    prev_wrist_pos[wrist_idx] = curr_pos

        video_duration_sec = len(presenter_indices) / 2
        gesture_per_minute = (gesture_count / video_duration_sec * 60) if video_duration_sec > 0 else 0

        gesture_score = _calc_gesture_score(gesture_per_minute)

        print(f"[CV] Pose wrist 분석 완료 (횟수: {gesture_count}, 분당: {gesture_per_minute:.1f}, 점수: {gesture_score})")
        return {"gesture_count": int(gesture_count), "gesture_score": gesture_score}

    except Exception as e:
        print(f"❌ Pose wrist 분석 중 오류: {str(e)}")
        return {"gesture_count": 0, "gesture_score": 50}


def _calc_gesture_score(gesture_per_minute: float) -> int:
    """제스처 분당 횟수 → 점수 변환 (공통 공식)"""
    baseline    = GESTURE_BASELINE.get("general", GESTURE_BASELINE["general"])
    min_gesture = baseline["min"]
    max_gesture = baseline["max"]

    if gesture_per_minute < min_gesture:
        score = int((gesture_per_minute / max(min_gesture, 1)) * 50)
    elif gesture_per_minute <= max_gesture:
        score = int(50 + ((gesture_per_minute - min_gesture) / max(max_gesture - min_gesture, 1)) * 50)
    else:
        over_ratio = (gesture_per_minute - max_gesture) / max(max_gesture, 1)
        score = max(0, int(100 - over_ratio * 30))

    return max(0, min(100, score))


def _analyze_posture(frames: List, presenter_indices: List[int]) -> Dict[str, Any]:
    """
    MediaPipe Pose로 어깨 기울기를 분석하고 posture_score를 산출한다.
    """
    try:
        print("[CV] 자세 분석 중...")

        shoulder_diffs = []

        with mp_pose.Pose(
            model_complexity=0,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5,
        ) as pose:

            for i in presenter_indices:
                if i >= len(frames):
                    continue
                frame = frames[i]
                rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                results   = pose.process(rgb_frame)

                if not results.pose_landmarks:
                    continue

                landmarks        = results.pose_landmarks.landmark
                left_shoulder_y  = landmarks[11].y
                right_shoulder_y = landmarks[12].y
                shoulder_diffs.append(abs(left_shoulder_y - right_shoulder_y))

        if shoulder_diffs:
            avg_diff      = float(np.mean(shoulder_diffs))
            posture_score = max(0, int(100 - avg_diff * 1000))
            posture_score = max(0, min(100, posture_score))
        else:
            posture_score = 50

        print(f"[CV] 자세 분석 완료 (점수: {posture_score})")
        return {"posture_score": posture_score}

    except Exception as e:
        print(f"❌ 자세 분석 중 오류: {str(e)}")
        return {"posture_score": 50}


def _analyze_expression(frames: List, presenter_indices: List[int]) -> Dict[str, Any]:
    """
    MediaPipe FaceMesh로 표정 감정을 추정한다.
    팀 컨벤션 표준: face_emotion = "POSITIVE" | "SERIOUS" | "NEGATIVE"
    """
    try:
        print("[CV] 표정 분석 중...")

        smile_counts   = 0
        tension_counts = 0
        total_detected = 0

        with mp_face_mesh.FaceMesh(
            max_num_faces=1,
            refine_landmarks=True,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5,
        ) as face_mesh:

            for i in presenter_indices:
                if i >= len(frames):
                    continue
                frame = frames[i]
                rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                results   = face_mesh.process(rgb_frame)

                if not results.multi_face_landmarks:
                    continue

                landmarks = results.multi_face_landmarks[0].landmark

                left_corner  = landmarks[61].y
                right_corner = landmarks[291].y
                upper_lip    = landmarks[13].y

                left_brow_eye  = abs(landmarks[70].y  - landmarks[159].y)
                right_brow_eye = abs(landmarks[300].y - landmarks[386].y)
                avg_brow_eye   = (left_brow_eye + right_brow_eye) / 2

                if (left_corner < upper_lip) or (right_corner < upper_lip):
                    smile_counts += 1
                elif avg_brow_eye < 0.005:
                    tension_counts += 1

                total_detected += 1

        if total_detected > 0:
            smile_score   = smile_counts   / total_detected
            tension_score = tension_counts / total_detected
        else:
            smile_score   = 0.0
            tension_score = 0.0

        face_emotion = _smile_score_to_face_emotion(smile_score, tension_score)

        print(f"[CV] 표정 분석 완료 (감정: {face_emotion}, "
              f"미소: {smile_score:.2f}, 긴장: {tension_score:.2f})")
        return {
            "smile_score":   smile_score,
            "tension_score": tension_score,
            "face_emotion":  face_emotion,
        }

    except Exception as e:
        print(f"❌ 표정 분석 중 오류: {str(e)}")
        return {
            "smile_score":   0.0,
            "tension_score": 0.0,
            "face_emotion":  "SERIOUS",
        }