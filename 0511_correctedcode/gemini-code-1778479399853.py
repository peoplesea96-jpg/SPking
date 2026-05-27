try:
    import mediapipe as mp
    # 모든 분석 모듈(자세, 손, 얼굴)을 한꺼번에 로드
    mp_pose = mp.solutions.pose
    mp_hands = mp.solutions.hands
    mp_face_mesh = mp.solutions.face_mesh
    mp_drawing = mp.solutions.drawing_utils
    
    MEDIAPIPE_AVAILABLE = True
    print("[CV] ✓ MediaPipe 모든 모듈 로드 성공")
except Exception as e:
    MEDIAPIPE_AVAILABLE = False
    print(f"[CV] ⚠ MediaPipe 로드 실패: {e}")