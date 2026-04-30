"""
통계 분석 모듈
CV·NLP 결과를 받아 종합 점수, 등급, 레이더 차트, 개선 팁, 성장 추이를 산출한다.
"""
from typing import List, Dict, Any
from sqlalchemy.orm import Session
from datetime import datetime

from models.schema import Presentation, AnalysisResult

# ── 감정 일치도 테이블 (팀 컨벤션 — 절대 수정 금지) ────────────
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

# 항목별 개선 팁 (레이더 키명과 반드시 일치)
IMPROVEMENT_TIPS_MAP = {
    "시선안정성":           "카메라를 눈높이에 맞추고 3초마다 렌즈를 직접 응시해보세요.",
    "제스처":              "손을 허리 위로 올려 자연스러운 제스처를 연습해보세요.",
    "자세":                "어깨를 펴고 양쪽이 수평이 되도록 의식적으로 자세를 잡아보세요.",
    "언어감정변화 일치도":  "말하는 내용의 감정과 표정이 일치하는지 거울을 보고 연습해보세요.",
    "추임새":              "발표 전 스크립트를 소리내어 읽으며 추임새 구간에 표시해두세요.",
    "논리흐름":             "도입-본론-결론 3단계로 스크립트를 재구성해보세요.",
}


def analyze(
    presentation_id: int,
    cv_result: Dict[str, Any],
    nlp_result: Dict[str, Any],
    pres_type: str,
    db: Session
) -> Dict[str, Any]:
    """
    CV·NLP 결과를 받아 통계 분석 결과를 반환한다.

    Args:
        presentation_id: 현재 발표의 ID
        cv_result: Computer Vision 분석 결과
        nlp_result: NLP 분석 결과
        pres_type: 발표 유형
        db: 데이터베이스 세션

    Returns:
        통계 분석 결과 딕셔너리
    """
    try:
        print("[STATS] 통계 분석 중...")

        # 1. 레이더 차트 데이터 구성
        radar_data = _build_radar(cv_result, nlp_result)

        # 2. 종합 점수 계산
        total_score = _calculate_total(radar_data)

        # 3. 등급 결정
        grade = _get_grade(total_score)

        # 4. 개선 팁 생성
        improvement_tips = _generate_tips(radar_data)

        # 5. 성장 추이 조회
        history_trend = _get_history_trend(presentation_id, db)

        result = {
            "total_score":      total_score,
            "grade":            grade,
            "radar_data":       radar_data,
            "improvement_tips": improvement_tips,
            "history_trend":    history_trend,
        }

        print(f"[STATS] 통계 분석 완료 (총점: {total_score}, 등급: {grade})")
        return result

    except Exception as e:
        print(f"❌ 통계 분석 중 오류: {str(e)}")
        return {
            "total_score": 50,
            "grade": "C",
            "radar_data": {},
            "improvement_tips": [],
            "history_trend": [],
        }


def _build_radar(cv_result: Dict[str, Any], nlp_result: Dict[str, Any]) -> Dict[str, int]:
    """
    6개 항목 레이더 차트 데이터를 구성한다.
    감정 일치도는 _CONGRUENCE_TABLE 기반으로 산출한다.
    """
    try:
        # 1. 추임새 점수: filler_rate가 높을수록 점수 낮음
        filler_rate  = nlp_result.get("filler_rate", 0)
        filler_score = max(0, int(100 - filler_rate * 5))

        # 2. 언어감정변화 일치도 — _CONGRUENCE_TABLE 사용 (팀 컨벤션 표준)
        text_emotion = nlp_result.get("text_emotion_category",
                       nlp_result.get("emotion_category", "SERIOUS"))
        face_emotion = cv_result.get("face_emotion_category",
                       cv_result.get("face_emotion", "SERIOUS"))

        # 값 검증: 허용 외 값이 오면 SERIOUS로 안전 처리
        _allowed = {"POSITIVE", "SERIOUS", "NEGATIVE"}
        text_emotion = text_emotion if text_emotion in _allowed else "SERIOUS"
        face_emotion = face_emotion if face_emotion in _allowed else "SERIOUS"

        congruence_score = _CONGRUENCE_TABLE.get((text_emotion, face_emotion), 50)

        radar_data = {
            "시선안정성":          cv_result.get("gaze_score",    50),
            "제스처":             cv_result.get("gesture_score", 50),
            "자세":               cv_result.get("posture_score", 50),
            "언어감정변화 일치도": congruence_score,               # ← 팀 컨벤션 표준 키명
            "추임새":             filler_score,
            "논리흐름":            nlp_result.get("logic_score",  50),
        }

        print(f"[STATS] 레이더 데이터 생성 "
              f"(일치도: {congruence_score}, 텍스트: {text_emotion}, 표정: {face_emotion})")
        return radar_data

    except Exception as e:
        print(f"❌ 레이더 차트 생성 중 오류: {str(e)}")
        return {
            "시선안정성": 50, "제스처": 50, "자세": 50,
            "언어감정변화 일치도": 50, "추임새": 50, "논리흐름": 50,
        }


def _calculate_total(radar_data: Dict[str, int]) -> int:
    """
    가중 평균으로 종합 점수를 산출한다.

    가중치:
    - 시선안정성: 20%
    - 제스처: 15%
    - 자세: 15%
    - 언어감정변화 일치도: 20%
    - 추임새: 15%
    - 논리흐름: 15%
    """
    try:
        weights = {
            "시선안정성":          0.20,
            "제스처":             0.15,
            "자세":               0.15,
            "언어감정변화 일치도": 0.20,
            "추임새":             0.15,
            "논리흐름":            0.15,
        }

        total = 0
        for key, weight in weights.items():
            score = radar_data.get(key, 50)
            total += score * weight

        total = max(0, min(100, int(total)))
        return total

    except Exception as e:
        print(f"❌ 종합 점수 계산 중 오류: {str(e)}")
        return 50


def _get_grade(score: int) -> str:
    """
    점수를 등급 문자열로 변환한다.

    Args:
        score: 0~100의 점수

    Returns:
        등급 문자열 ("A+", "A", "B+", "B", "C")
    """
    try:
        if score >= 90:
            return "A+"
        elif score >= 80:
            return "A"
        elif score >= 70:
            return "B+"
        elif score >= 60:
            return "B"
        else:
            return "C"

    except Exception as e:
        print(f"❌ 등급 결정 중 오류: {str(e)}")
        return "C"


def _generate_tips(radar_data: Dict[str, int]) -> List[Dict[str, str]]:
    """
    점수가 낮은 항목 3개를 선택해 개선 팁 문구를 반환한다.

    Args:
        radar_data: 6개 항목의 점수

    Returns:
        개선 팁 리스트 (최대 3개)
    """
    try:
        # 점수가 낮은 순으로 정렬
        sorted_items = sorted(
            radar_data.items(),
            key=lambda x: x[1]
        )

        tips = []
        for key, score in sorted_items[:3]:  # 하위 3개
            tip_text = IMPROVEMENT_TIPS_MAP.get(key, "노력해보세요.")
            tips.append({
                "item":  key,
                "score": score,
                "tip":   tip_text,
            })

        print(f"[STATS] 개선 팁 생성 ({len(tips)}개)")
        return tips

    except Exception as e:
        print(f"❌ 개선 팁 생성 중 오류: {str(e)}")
        return []


def _get_history_trend(presentation_id: int, db: Session) -> List[Dict[str, Any]]:
    """
    동일 사용자의 과거 발표 이력을 시간순으로 반환한다.

    Args:
        presentation_id: 현재 발표의 ID
        db: 데이터베이스 세션

    Returns:
        성장 추이 리스트: [{"session": int, "score": int, "created_at": str}]
    """
    try:
        # 1. presentation_id로 현재 발표의 user_id 조회
        current_presentation = db.query(Presentation).filter(
            Presentation.id == presentation_id
        ).first()

        if not current_presentation:
            print("❌ 발표 정보를 찾을 수 없습니다.")
            return []

        user_id = current_presentation.user_id

        # 2. 해당 user_id의 Presentation 중 status="done"인 것들 조회
        presentations = db.query(Presentation).filter(
            Presentation.user_id == user_id,
            Presentation.status == "done"
        ).order_by(Presentation.created_at.asc()).all()

        # 3. 각 발표의 AnalysisResult.total_score 가져오기
        history_trend = []
        for idx, pres in enumerate(presentations, 1):
            analysis = db.query(AnalysisResult).filter(
                AnalysisResult.presentation_id == pres.id
            ).first()

            if analysis:
                history_trend.append({
                    "session":    idx,
                    "score":      analysis.total_score,
                    "created_at": pres.created_at.isoformat() if pres.created_at else "",
                })

        print(f"[STATS] 성장 추이 조회: {len(history_trend)}개 발표")
        return history_trend

    except Exception as e:
        print(f"❌ 성장 추이 조회 중 오류: {str(e)}")
        return []
