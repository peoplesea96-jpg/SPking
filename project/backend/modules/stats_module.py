import numpy as np
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from datetime import datetime

from models.schema import Presentation, AnalysisResult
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

# ── 감정 일치도 테이블 (팀 컨벤션 표준) ────────────────────────────
_CONGRUENCE_TABLE = {
    ("POSITIVE", "POSITIVE"): 100,
    ("POSITIVE", "SERIOUS"):   65,
    ("POSITIVE", "NEGATIVE"):  10,
    ("SERIOUS",  "POSITIVE"):  75,
    ("SERIOUS",  "SERIOUS"):  100,
    ("SERIOUS",  "NEGATIVE"):  40,
    ("NEGATIVE", "POSITIVE"):  25,
    ("NEGATIVE", "SERIOUS"):   80,
    ("NEGATIVE", "NEGATIVE"):  55,
}

def analyze(presentation_id: int, cv_result: dict, nlp_result: dict, pres_type: str = "general", db: Session = None, ref_data: dict = None, is_reference: bool = False) -> dict:
    """
    CV와 NLP 데이터를 통합하여 최종 점수와 리포트 생성
    is_reference: True일 경우 모델용 영상으로 간주하여 감점을 적용하지 않음
    """
    try:
        print(f"[STATS] 통계 분석 시작 (ID: {presentation_id}, 유형: {pres_type})")
        
        # 1. 지표 점수화
        if is_reference:
            # [모델용 영상] 모든 지표를 100점으로 설정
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
            radar_raw.get("시선안정성", 50) * weights["gaze"] +
            radar_raw.get("제스처", 50) * weights["gesture"] +
            radar_raw.get("자세", 50) * weights["posture"] +
            radar_raw.get("언어-표현 감정 일치도", 50) * weights["emotion"] +
            radar_raw.get("추임새", 50) * weights["filler"] +
            radar_raw.get("논리흐름", 50) * weights["logic"]
        )
        total_score = int(min(100, max(0, total_score)))
        
        # 3. 등급 산출 (기존 체계 유지: A+ ~ C)
        grade = "C"
        if total_score >= 90: grade = "A+"
        elif total_score >= 80: grade = "A"
        elif total_score >= 70: grade = "B+"
        elif total_score >= 60: grade = "B"
        
        # 4. 개선 팁 추출 (점수가 낮은 순서대로)
        improvement_tips = get_improvement_tips(radar_raw)

        # 5. 성장 추이 조회
        history_trend = []
        if db:
            history_trend = _get_history_trend(presentation_id, db)

        # 6. 최종 결과 조합 (프론트엔드 키 호환성 확보)
        return {
            "presentation_id": presentation_id,
            "total_score": total_score,
            "grade": grade,
            "radar_data": radar_raw,
            "improvement_tips": improvement_tips,
            "history_trend": history_trend,
            "ai_comment": nlp_result.get("ai_comment", "분석이 완료되었습니다."),
            "corrections": nlp_result.get("corrections", []),
            "wpm_timeline": nlp_result.get("wpm_timeline", []),
            "gaze_heatmap": cv_result.get("gaze_heatmap", []),
            "filler_timeline": nlp_result.get("filler_timeline", []),
            # 상세 지표 필드들
            "gaze_score": radar_raw.get("시선안정성", 0),
            "gesture_count": cv_result.get("gesture_count", 0),
            "posture_score": radar_raw.get("자세", 0),
            "filler_count": nlp_result.get("filler_count", 0),
            "filler_rate": nlp_result.get("filler_rate", 0.0),
            "wpm": nlp_result.get("wpm", 0),
            "logic_score": radar_raw.get("논리흐름", 0),
            "emotion_congruence": int(radar_raw.get("언어-표현 감정 일치도", 0)),
            "nlp_emotion": nlp_result.get("emotion_category", "SERIOUS"),
            "cv_emotion": cv_result.get("face_emotion_category", "SERIOUS"),
            "transcript": nlp_result.get("transcript", "")
        }
    except Exception as e:
        import traceback
        print(f"❌ 통계 분석 중 오류: {e}")
        print(traceback.format_exc())
        return {
            "total_score": 50,
            "grade": "C",
            "radar_data": {},
            "improvement_tips": [],
            "history_trend": [],
            "ai_comment": "분석 중 오류가 발생했습니다."
        }

def calculate_objective_scores(cv: dict, nlp: dict) -> dict:
    """절대적 기준에 의한 점수 산출"""
    # 시선 점수
    gaze_score = cv.get("gaze_score", 80)
    
    # 제스처 점수 (Jang 로직 유지)
    gesture_count = cv.get("gesture_count", 0)
    gesture_score = min(100, gesture_count * 15) if gesture_count > 0 else 50
    
    # 자세 점수
    posture_score = cv.get("posture_score", 85)
    
    # 감정 일치도 (팀 컨벤션 표준 테이블 적용)
    nlp_e = nlp.get("emotion_category", "SERIOUS").upper()
    cv_e = cv.get("face_emotion_category", "SERIOUS").upper()
    emotion_congruence_score = _CONGRUENCE_TABLE.get((nlp_e, cv_e), 50)
    
    # 추임새 점수 (분당 1개 미만 100점)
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

def calculate_similarity_scores(cv: dict, nlp: dict, ref: dict) -> dict:
    """레퍼런스 영상과의 일치도(Similarity) 기반 점수 산출"""
    # 1. 발화 리듬(WPM) 일치도
    wpm_diff = abs(nlp.get("wpm", 0) - ref.get("wpm", 0))
    wpm_sim = max(0, 100 - (wpm_diff / 2))
    
    # 2. 제스처 빈도 일치도
    gest_diff = abs(cv.get("gesture_count", 0) - ref.get("gesture_count", 0))
    gest_sim = max(0, 100 - (gest_diff * 10))
    
    # 3. 감정 톤 일치도
    nlp_e_match = 100 if nlp.get("emotion_category") == ref.get("emotion_category") else 50
    cv_e_match = 100 if cv.get("face_emotion_category") == ref.get("face_emotion_category") else 50
    emotion_sim = (nlp_e_match + cv_e_match) / 2
    
    # 4. 시선 및 자세 일치도
    gaze_sim = max(0, 100 - abs(cv.get("gaze_score", 80) - ref.get("gaze_score", 80)))
    posture_sim = max(0, 100 - abs(cv.get("posture_score", 85) - ref.get("posture_score", 85)))
    
    # 5. 논리 점수
    logic_score = nlp.get("logic_score", 80)
    
    return {
        "시선안정성": int(gaze_sim),
        "제스처": int(gest_sim),
        "자세": int(posture_sim),
        "언어-표현 감정 일치도": int(emotion_sim),
        "추임새": int(wpm_sim),
        "논리흐름": int(logic_score)
    }

def get_improvement_tips(radar_data: dict) -> list:
    """점수가 낮은 상위 3개 항목에 대해 팁 생성"""
    sorted_metrics = sorted(radar_data.items(), key=lambda x: x[1])
    tips = []
    
    for metric_name, score in sorted_metrics[:3]:
        template = FEEDBACK_TEMPLATES.get(metric_name)
        if template:
            # diagnosis 키가 존재하는지 확인 후 추출
            diagnosis_data = template.get("diagnosis", {})
            diagnosis = diagnosis_data.get("improve", "개선이 필요합니다.") if score < 70 else diagnosis_data.get("good", "양호합니다.")
            tips.append({
                "item": metric_name,
                "score": score,
                "diagnosis": diagnosis,
                "tip": template.get("action_item", "꾸준히 연습해보세요.")
            })
            
    return tips

def _get_history_trend(presentation_id: int, db: Session) -> List[Dict[str, Any]]:
    """사용자의 과거 발표 성과 추이 조회"""
    try:
        current_presentation = db.query(Presentation).filter(Presentation.id == presentation_id).first()
        if not current_presentation: return []

        user_id = current_presentation.user_id
        presentations = db.query(Presentation).filter(
            Presentation.user_id == user_id,
            Presentation.status == "done"
        ).order_by(Presentation.created_at.asc()).all()

        history_trend = []
        for idx, pres in enumerate(presentations, 1):
            analysis = db.query(AnalysisResult).filter(AnalysisResult.presentation_id == pres.id).first()
            if analysis:
                history_trend.append({
                    "session": idx,
                    "score": analysis.total_score,
                    "created_at": pres.created_at.isoformat() if pres.created_at else "",
                })
        return history_trend
    except Exception as e:
        print(f"❌ 성장 추이 조회 중 오류: {e}")
        return []
