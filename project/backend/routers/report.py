"""
리포??조회 ?�우??
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from db import get_db
 
from models.schema import User, Presentation, AnalysisResult
from core.security import get_current_user

router = APIRouter(prefix="/report", tags=["report"])


@router.get("/{presentation_id}")
def get_report(
    presentation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    발표 분석 리포??조회
    
    Args:
        presentation_id: 발표 ID
        current_user: ?�재 로그?�한 ?�용??
        db: ?�이?�베?�스 ?�션
    
    Returns:
        분석 결과 ?�는 ?�태 ?�보
    
    Raises:
        HTTPException: 발표 ?�음(404) ?�는 권한 ?�음(403)
    """
    try:
        # Presentation 존재 + 본인 ?�유 ?�인
        presentation = db.query(Presentation).filter(
            Presentation.id == presentation_id
        ).first()
        
        if not presentation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="발표�?찾을 ???�습?�다."
            )
        
        if presentation.user_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="??발표???�???�근 권한???�습?�다."
            )
        
        # status???�라 분기
        if presentation.status == "uploaded":
            return {
                "status": "uploaded",
                "message": "분석???�작?�주?�요."
            }
        
        elif presentation.status == "analyzing":
            return {
                "status": "analyzing",
                "message": "분석 중입니다."
            }
        
        elif presentation.status == "stt_failed":
            # STT 실패 — AnalysisResult는 존재하나 NLP 필드가 비어 있음
            analysis = db.query(AnalysisResult).filter(
                AnalysisResult.presentation_id == presentation_id
            ).first()
            return {
                "status": "stt_failed",
                "message": "음성 분석에 실패했습니다. 영상을 60분 이내로 줄이거나 다시 시도해주세요.",
                "error_message": analysis.error_message if analysis else None,
            }

        elif presentation.status == "error":
            return {
                "status": "error",
                "message": "분석 중 오류가 발생했습니다."
            }
        
        elif presentation.status == "done":
            # AnalysisResult 조회
            analysis = db.query(AnalysisResult).filter(
                AnalysisResult.presentation_id == presentation_id
            ).first()
            
            if not analysis:
                return {
                    "status": "done",
                    "message": "분석 결과를 찾을 수 없습니다."
                }
            
            # ── 성장 추이 동적 조회 ──────────────────────────────
            history_trend = []
            try:
                user_id = presentation.user_id
                past_presentations = db.query(Presentation).filter(
                    Presentation.user_id == user_id,
                    Presentation.status == "done"
                ).order_by(Presentation.created_at.asc()).all()

                for idx, pres in enumerate(past_presentations, 1):
                    past_analysis = db.query(AnalysisResult).filter(
                        AnalysisResult.presentation_id == pres.id
                    ).first()
                    if past_analysis:
                        history_trend.append({
                            "session": idx,
                            "score": past_analysis.total_score,
                            "created_at": pres.created_at.isoformat() if pres.created_at else "",
                        })
                print(f"[REPORT] 히스토리 조회 결과: {len(history_trend)}개 (user_id={user_id})")
            except Exception as e:
                print(f"[REPORT] 히스토리 조회 오류: {e}")

            # AnalysisResult 전체 반환
            return {
                "total_score": analysis.total_score,
                "grade": analysis.grade,
                "video_title": presentation.video_title,
                "gaze_score": analysis.gaze_score,
                "gesture_count": analysis.gesture_count,
                "posture_score": analysis.posture_score,
                "filler_count": analysis.filler_count,
                "filler_rate": analysis.filler_rate,
                "wpm": analysis.wpm,
                "logic_score": analysis.logic_score,
                "transcript": analysis.transcript,
                "ai_comment": analysis.ai_comment,
                "corrections": analysis.corrections or [],
                "radar_data": analysis.radar_data or {},
                "filler_timeline": analysis.filler_timeline or [],
                "gaze_heatmap": analysis.gaze_heatmap or [],
                "wpm_timeline": analysis.wpm_timeline or [],
                "improvement_tips": analysis.improvement_tips or [],
                "emotion_category": analysis.emotion_category or "SERIOUS",
                "error_message": analysis.error_message,
                "history_trend": history_trend,
            }
        
        else:
            return {
                "status": presentation.status,
                "message": "?????�는 ?�태?�니??"
            }
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"리포??조회 �??�류가 발생?�습?�다: {str(e)}"
        )


@router.get("/")
def get_history(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    ?�재 ?�용?�의 발표 ?�력 조회
    
    Args:
        current_user: ?�재 로그?�한 ?�용??
        db: ?�이?�베?�스 ?�션
    
    Returns:
        발표 ?�력 리스??(최신??
    """
    try:
        # ?�재 ?��???Presentation ?�체 조회 (최신??
        presentations = db.query(Presentation).filter(
            Presentation.user_id == current_user.id
        ).order_by(Presentation.created_at.desc()).all()
        
        history = []
        for pres in presentations:
            # 분석 결과 조회
            analysis = db.query(AnalysisResult).filter(
                AnalysisResult.presentation_id == pres.id
            ).first()
            
            history.append({
                "id": pres.id,
                "title": pres.title,
                "pres_type": pres.pres_type,
                "status": pres.status,
                "total_score": analysis.total_score if analysis else None,
                "grade": analysis.grade if analysis else None,
                "created_at": pres.created_at.isoformat() if pres.created_at else ""
            })
        
        return history
    
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"?�력 조회 �??�류가 발생?�습?�다: {str(e)}"
        )


@router.get("/mock/data")
def get_mock_report():
    """
    Mock 리포트 데이터 (프론트엔드 개발용)
    인증 불필요
    """
    return {
        "total_score": 74,
        "grade": "B+",
        "gaze_score": 82,
        "gesture_count": 12,
        "gesture_score": 70,
        "posture_score": 78,
        "filler_count": 17,
        "filler_rate": 4.2,
        "wpm": 156,
        "wpm_score": 60,
        "logic_score": 65,
        "radar_data": {
            "시선안정성": 82,
            "제스처": 70,
            "자세": 78,
            "언어감정변화 일치도": 90,
            "추임새": 65,
            "논리흐름": 65
        },
        "transcript": "안녕하세요. 저는 오늘 AI 발표코칭 플랫폼을 소개하겠습니다. 이 사회에서 발표 능력은 매우 중요합니다. 저희 플랫폼은 최신 AI 기술을 활용하여 여러분의 발표를 분석하고 개선 방안을 제시합니다.",
        "ai_comment": "발표 전반적으로 논리 구조는 갖추고 있으나 도입부가 너무 짧습니다. 발화 시 감정 표현이 풍부하여 신용도가 높습니다. 추임새를 줄이면 전달력이 크게 향상됩니다.",
        "corrections": [
            {"original": "어 그 저희가 만든 플랫폼은요", "revised": "저희가 개발한 플랫폼은"},
            {"original": "뭔가 이런 기능들이 있어요", "revised": "이러한 핵심 기능들을 제공합니다"}
        ],
        "filler_timeline": [
            {"word": "어", "timestamp": 3.2},
            {"word": "그", "timestamp": 8.7},
            {"word": "음", "timestamp": 15.1},
            {"word": "저", "timestamp": 22.4},
            {"word": "뭔가", "timestamp": 31.8}
        ],
        "gaze_heatmap": [
            {"x": 0.5, "y": 0.5, "weight": 0.6},
            {"x": 0.3, "y": 0.4, "weight": 0.2},
            {"x": 0.7, "y": 0.6, "weight": 0.2}
        ],
        "wpm_timeline": [
            {"second": 0,   "wpm": 142},
            {"second": 30,  "wpm": 155},
            {"second": 60,  "wpm": 163},
            {"second": 90,  "wpm": 148},
            {"second": 120, "wpm": 171},
            {"second": 150, "wpm": 158},
            {"second": 180, "wpm": 145},
            {"second": 210, "wpm": 162},
            {"second": 240, "wpm": 153},
            {"second": 270, "wpm": 149}
        ],
        "improvement_tips": [
            {
                "item": "언어감정변화 일치도",
                "score": 90,
                "tip": "내용의 감정과 표정이 잘 일치하고 있습니다. 지금처럼 확신 있는 표정을 유지하세요."
            },
            {
                "item": "추임새",
                "score": 65,
                "tip": "추임새를 줄이세요. 발표 전 스크립트를 소리내어 읽으며 추임새 구간에 표시해두세요."
            },
            {
                "item": "논리흐름",
                "score": 65,
                "tip": "논리 흐름을 강화하세요. 도입-본론-결론 3단계로 재구성해보세요."
            }
        ],
        "history_trend": [
            {"session": 1, "score": 58, "created_at": "2025-03-01"},
            {"session": 2, "score": 63, "created_at": "2025-03-05"},
            {"session": 3, "score": 68, "created_at": "2025-03-10"},
            {"session": 4, "score": 71, "created_at": "2025-03-14"},
            {"session": 5, "score": 74, "created_at": "2025-03-18"}
        ]
    }