import numpy as np
from modules.feedback_templates import FEEDBACK_TEMPLATES

# --- 발표 유형별 가중치 설정 (Context-Aware Weighting) ---
# 각 지표의 합은 1.0이 되도록 설정
WEIGHT_CONFIGS = {
    "ir": { # IR 피칭: 논리, 제스처, 명확성 중점
        "gaze": 0.15, "gesture": 0.20, "posture": 0.10, 
        "emotion": 0.15, "filler": 0.15, "logic": 0.25
    },
    "interview": { # 면접/인터뷰: 시선, 자세, 논리 중점
        "gaze": 0.25, "gesture": 0.10, "posture": 0.20, 
        "emotion": 0.15, "filler": 0.10, "logic": 0.20
    },
    "intro": { # 자기소개: 감정 일치도, 발화 속도 중점
        "gaze": 0.15, "gesture": 0.15, "posture": 0.15, 
        "emotion": 0.25, "filler": 0.10, "logic": 0.20
    },
    "general": { # 일반 발표: 균등 배분
        "gaze": 0.15, "gesture": 0.15, "posture": 0.15, 
        "emotion": 0.15, "filler": 0.20, "logic": 0.20
    }
}

def analyze(presentation_id: int, cv_result: dict, nlp_result: dict, pres_type: str = "general", db=None, ref_data: dict = None, is_reference: bool = False) -> dict:
    """
    CV와 NLP 데이터를 통합하여 최종 점수와 리포트 생성
    is_reference: True일 경우 모델용 영상으로 간주하여 감점을 적용하지 않음
    """
    
    # 1. 지표 점수화
    if is_reference:
        # [모델용 영상] 감정/실수와 상관없이 기준점으로 활용하기 위해 모든 지표를 100점으로 설정 (프로파일링 목적)
        radar_raw = {
            "시선안정성": 100, "제스처": 100, "자세": 100,
            "언어-표현 감정 일치도": 100, "추임새": 100, "논리흐름": 100
        }
    elif ref_data:
        # [비교 모드] 레퍼런스 영상과의 일치도 기반 채점
        radar_raw = calculate_similarity_scores(cv_result, nlp_result, ref_data)
    else:
        # [일반 모드] 절대적 베스트 프랙티스 기반 채점
        radar_raw = calculate_objective_scores(cv_result, nlp_result)

    # 2. 발표 유형별 가중치 적용 (Total Score 산출)
    weights = WEIGHT_CONFIGS.get(pres_type, WEIGHT_CONFIGS["general"])
    total_score = (
        radar_raw["시선안정성"] * weights["gaze"] +
        radar_raw["제스처"] * weights["gesture"] +
        radar_raw["자세"] * weights["posture"] +
        radar_raw["언어-표현 감정 일치도"] * weights["emotion"] +
        radar_raw["추임새"] * weights["filler"] +
        radar_raw["논리흐름"] * weights["logic"]
    )
    total_score = int(min(100, max(0, total_score)))
    
    # 3. 등급 산출
    grade = "C"
    if total_score >= 95: grade = "S"
    elif total_score >= 85: grade = "A"
    elif total_score >= 70: grade = "B"
    
    # 4. 개선 팁 추출 (점수가 낮은 순서대로)
    improvement_tips = get_improvement_tips(radar_raw)

    return {
        "presentation_id": presentation_id,
        "total_score": total_score,
        "grade": grade,
        "radar_data": radar_raw,
        "improvement_tips": improvement_tips,
        "gaze_score": radar_raw["시선안정성"],
        "gesture_count": cv_result.get("gesture_count", 0),
        "posture_score": radar_raw["자세"],
        "filler_count": nlp_result.get("filler_count", 0),
        "filler_rate": nlp_result.get("filler_rate", 0.0),
        "filler_timeline": nlp_result.get("filler_timeline", []),
        "wpm": nlp_result.get("wpm", 0),
        "wpm_timeline": nlp_result.get("wpm_timeline", []),
        "logic_score": radar_raw["논리흐름"],
        "emotion_congruence": int(radar_raw["언어-표현 감정 일치도"]),
        "nlp_emotion": nlp_result.get("nlp_emotion", "Neutral"),
        "cv_emotion": cv_result.get("cv_emotion", "Neutral"),
        "transcript": nlp_result.get("transcript", ""),
        "ai_comment": nlp_result.get("ai_comment", "분석이 완료되었습니다.")
    }

def calculate_objective_scores(cv, nlp):
    """절대적 기준에 의한 점수 산출 (기존 로직 유지/강화)"""
    # 시선 점수
    gaze_score = cv.get("gaze_score", 80)
    
    # 제스처 점수 (30초당 1회 이상 권장)
    gesture_count = cv.get("gesture_count", 0)
    gesture_score = min(100, gesture_count * 15) if gesture_count > 0 else 50
    
    # 자세 점수
    posture_score = cv.get("posture_score", 85)
    
    # 감정 일치도 (NLP 감정과 CV 감정의 조화)
    # Simple Match: Positive-Positive = 100, Positive-Neutral = 70, etc.
    emotion_map = {"Positive": 1, "Neutral": 0, "Negative": -1}
    nlp_e = nlp.get("nlp_emotion", "Neutral")
    cv_e = cv.get("cv_emotion", "Neutral")
    
    if nlp_e == cv_e: emotion_congruence_score = 100
    elif abs(emotion_map.get(nlp_e, 0) - emotion_map.get(cv_e, 0)) <= 1: emotion_congruence_score = 70
    else: emotion_congruence_score = 40
    
    # 추임새 점수 (분당 1개 미만 100점, 이후 감점)
    filler_rate = nlp.get("filler_rate", 0.0)
    filler_score = max(0, 100 - int(filler_rate * 10))
    
    # 논리 점수
    logic_score = nlp.get("logic_score", 80)
    
    return {
        "시선안정성": int(gaze_score),
        "제스처": int(gesture_score),
        "자세": int(posture_score),
        "언어-표현 감정 일치도": int(emotion_congruence_score),
        "추임새": int(filler_score),
        "논리흐름": int(logic_score)
    }

def calculate_similarity_scores(cv, nlp, ref):
    """레퍼런스 영상과의 일치도(Similarity) 기반 점수 산출"""
    
    # 1. 발화 리듬(WPM) 일치도
    wpm_diff = abs(nlp.get("wpm", 0) - ref.get("wpm", 0))
    wpm_sim = max(0, 100 - (wpm_diff / 2)) # 차이가 클수록 감점
    
    # 2. 제스처 빈도 일치도
    gest_diff = abs(cv.get("gesture_count", 0) - ref.get("gesture_count", 0))
    gest_sim = max(0, 100 - (gest_diff * 10))
    
    # 3. 감정 톤 일치도
    nlp_e_match = 100 if nlp.get("nlp_emotion") == ref.get("nlp_emotion") else 50
    cv_e_match = 100 if cv.get("cv_emotion") == ref.get("cv_emotion") else 50
    emotion_sim = (nlp_e_match + cv_e_match) / 2
    
    # 4. 시선 및 자세 (레퍼런스의 수준을 타겟으로 함)
    gaze_sim = max(0, 100 - abs(cv.get("gaze_score", 80) - ref.get("gaze_score", 80)))
    posture_sim = max(0, 100 - abs(cv.get("posture_score", 85) - ref.get("posture_score", 85)))
    
    # 5. 논리 점수는 레퍼런스 유무와 상관없이 절대 점수 지향 (단, 레퍼런스 점수 이상이면 가점)
    logic_score = nlp.get("logic_score", 80)
    
    return {
        "시선안정성": int(gaze_sim),
        "제스처": int(gest_sim),
        "자세": int(posture_sim),
        "언어-표현 감정 일치도": int(emotion_sim),
        "추임새": int(wpm_sim), # 레퍼런스 모드에서는 리듬 일치도를 추임새 칸에 대체 또는 병합 가능
        "논리흐름": int(logic_score)
    }

def get_improvement_tips(radar_data: dict) -> list:
    """점수가 낮은 상위 3개 항목에 대해 팁 생성"""
    sorted_metrics = sorted(radar_data.items(), key=lambda x: x[1])
    tips = []
    
    for metric_name, score in sorted_metrics[:3]:
        template = FEEDBACK_TEMPLATES.get(metric_name)
        if template:
            diagnosis = template["diagnosis"]["improve"] if score < 70 else template["diagnosis"]["good"]
            tips.append({
                "metric": metric_name,
                "diagnosis": diagnosis,
                "action": template["action_item"]
            })
            
    return tips
