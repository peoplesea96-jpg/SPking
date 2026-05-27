from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Dict, Any

from db import get_db
from core.security import get_current_user
from models.schema import User, Presentation, AnalysisResult, Mentor, Comparison
from models.schema import MentorCreateRequest, MentorResponse, ComparisonCreateRequest, ComparisonResponse

router = APIRouter(prefix="/mentor", tags=["Mentor"])

import traceback

@router.post("/register", response_model=MentorResponse)
def register_mentor(
    req: MentorCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    
    """
    분석이 완료된 내 발표를 멘토(비교 대상)로 등록
    """
    try:
        print(f"[멘토 등록 요청] name={req.name}, presentation_id={req.presentation_id}")
        presentation = db.query(Presentation).filter(Presentation.id == req.presentation_id).first()
        if not presentation:
            raise HTTPException(status_code=404, detail="발표를 찾을 수 없습니다.")
        if presentation.status != "done":
            raise HTTPException(status_code=400, detail="분석이 완료된 발표만 멘토로 등록할 수 있습니다.")
        
        analysis = db.query(AnalysisResult).filter(AnalysisResult.presentation_id == req.presentation_id).first()
        if not analysis:
            raise HTTPException(status_code=404, detail="분석 결과를 찾을 수 없습니다.")

        filler_score = 100 - min(analysis.filler_rate * 10, 100)
        gesture_score = min(analysis.gesture_count * 5, 100)
        emotion_score = analysis.total_score if analysis.total_score else 80

        mentor = Mentor(
            user_id=current_user.id,
            name=req.name,
            presentation_id=req.presentation_id,
            gaze_score=analysis.gaze_score,
            gesture_score=gesture_score,
            posture_score=analysis.posture_score,
            filler_score=filler_score,
            logic_score=analysis.logic_score,
            emotion_score=emotion_score
        )
        db.add(mentor)
        db.commit()
        db.refresh(mentor)
        return mentor
    except HTTPException:
        raise
    except Exception as e:
        print(f"[멘토 등록 오류] {traceback.format_exc()}")
        raise HTTPException(status_code=500, detail="서버 오류가 발생했습니다.")


@router.get("/list", response_model=List[MentorResponse])
def get_mentors(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    내가 등록한 멘토 목록 조회
    """
    mentors = db.query(Mentor).filter(Mentor.user_id == current_user.id).all()
    return mentors


@router.post("/compare", response_model=ComparisonResponse)
def compare_mentor(
    req: ComparisonCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    멘토와 나의 발표 비교
    """
    mentor = db.query(Mentor).filter(Mentor.id == req.mentor_id).first()
    if not mentor:
        raise HTTPException(status_code=404, detail="멘토를 찾을 수 없습니다.")
    
    my_pres = db.query(Presentation).filter(Presentation.id == req.my_presentation_id).first()
    if not my_pres or my_pres.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="나의 발표를 찾을 수 없거나 권한이 없습니다.")
    if my_pres.status != "done":
        raise HTTPException(status_code=400, detail="분석이 완료된 발표만 비교할 수 있습니다.")
    
    my_analysis = db.query(AnalysisResult).filter(AnalysisResult.presentation_id == req.my_presentation_id).first()
    if not my_analysis:
        raise HTTPException(status_code=404, detail="나의 분석 결과를 찾을 수 없습니다.")

    # 내 점수 환산
    my_filler_score = 100 - min(my_analysis.filler_rate * 10, 100)
    my_gesture_score = min(my_analysis.gesture_count * 5, 100)
    my_emotion_score = my_analysis.total_score if my_analysis.total_score else 80

    scores = [
        ("gaze_score", my_analysis.gaze_score, mentor.gaze_score),
        ("gesture_score", my_gesture_score, mentor.gesture_score),
        ("posture_score", my_analysis.posture_score, mentor.posture_score),
        ("filler_score", my_filler_score, mentor.filler_score),
        ("logic_score", my_analysis.logic_score, mentor.logic_score),
        ("emotion_score", my_emotion_score, mentor.emotion_score)
    ]

    comparison_data = {}
    total_rate = 0
    count = 0
    for key, my_s, m_s in scores:
        if m_s > 0:
            rate = min((my_s / m_s) * 100, 100)
        else:
            rate = 100 if my_s > 0 else 0
            
        comparison_data[key] = {
            "my_score": my_s,
            "mentor_score": m_s,
            "achievement_rate": round(rate, 2)
        }
        total_rate += rate
        count += 1
    
    avg_rate = total_rate / count if count > 0 else 0
    
    # AI Comment 간단 생성
    if avg_rate >= 90:
        comment = f"훌륭합니다! 멘토 '{mentor.name}'의 발표 스타일과 매우 유사합니다."
    elif avg_rate >= 70:
        comment = f"좋은 발표입니다. 멘토 '{mentor.name}'의 장점을 잘 흡수하고 있습니다."
    else:
        comment = f"멘토 '{mentor.name}'의 자세와 스피치를 조금 더 참고해보세요."

    comparison = Comparison(
        user_id=current_user.id,
        mentor_id=req.mentor_id,
        my_presentation_id=req.my_presentation_id,
        comparison_data=comparison_data,
        ai_comment=comment
    )
    db.add(comparison)
    db.commit()
    db.refresh(comparison)

    return comparison


@router.get("/compare/{id}", response_model=ComparisonResponse)
def get_comparison(
    id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    특정 비교 결과 조회
    """
    comparison = db.query(Comparison).filter(Comparison.id == id, Comparison.user_id == current_user.id).first()
    if not comparison:
        raise HTTPException(status_code=404, detail="비교 결과를 찾을 수 없거나 권한이 없습니다.")
    return comparison


@router.delete("/{id}")
def delete_mentor(
    id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    멘토 삭제 (비교 기록도 함께 삭제)
    """
    mentor = db.query(Mentor).filter(Mentor.id == id, Mentor.user_id == current_user.id).first()
    if not mentor:
        raise HTTPException(status_code=404, detail="멘토를 찾을 수 없거나 권한이 없습니다.")
    
    # 해당 멘토와 관련된 비교 기록 모두 삭제
    db.query(Comparison).filter(Comparison.mentor_id == id, Comparison.user_id == current_user.id).delete()
    
    # 멘토 삭제
    db.delete(mentor)
    db.commit()
    
    return {"message": "삭제되었습니다"}
