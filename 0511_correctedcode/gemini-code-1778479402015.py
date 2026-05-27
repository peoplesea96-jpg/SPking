def _smile_score_to_face_emotion(smile_score: float, tension_score: float) -> str:
    """미소와 긴장 점수를 바탕으로 감정 카테고리를 결정하며, 데이터 부족 시 기본값 처리"""
    if smile_score > 0.2:
        return "POSITIVE"
    elif tension_score > 0.3:
        return "NEGATIVE"
    elif smile_score == 0 and tension_score == 0:
        return "SERIOUS"  # 감지 불가 시 무표정(SERIOUS) 처리
    return "SERIOUS"

def _detect_scene_changes(frames: list) -> list:
    """
    영상 프레임 간의 차이를 계산하여 장면 전환(컷) 지점을 감지합니다.
    """
    try:
        import cv2
        scene_cuts = []
        if len(frames) < 2:
            return scene_cuts

        prev_hist = cv2.calcHist([frames[0]], [0], None, [256], [0, 256])
        cv2.normalize(prev_hist, prev_hist)

        for i in range(1, len(frames)):
            curr_hist = cv2.calcHist([frames[i]], [0], None, [256], [0, 256])
            cv2.normalize(curr_hist, curr_hist)

            correlation = cv2.compareHist(prev_hist, curr_hist, cv2.HISTCMP_CORREL)
            
            if correlation < 0.6:  # 임계값: 0.6 미만일 때 컷으로 판단
                scene_cuts.append(i)
            
            prev_hist = curr_hist

        return scene_cuts
    except Exception as e:
        print(f"[CV] 장면 전환 감지 중 오류 (무시함): {e}")
        return []