from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel
from datetime import datetime

from db import get_db
from core.security import get_current_user
from models.schema import (
    User, Presentation, AnalysisResult, Project,
    ProjectCreateRequest, ProjectResponse, ProjectDetailResponse,
    ProjectTrendResponse, TrendPresentation
)

router = APIRouter(prefix="/project", tags=["Project"])

class AddPresentationRequest(BaseModel):
    presentation_ids: List[int]

@router.post("/create", response_model=ProjectResponse)
def create_project(
    req: ProjectCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    project = Project(
        user_id=current_user.id,
        name=req.name,
        description=req.description,
        mentor_id=req.mentor_id
    )
    db.add(project)
    db.commit()
    db.refresh(project)
    return project

@router.get("/list", response_model=List[ProjectResponse])
def get_projects(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    projects = db.query(Project).filter(Project.user_id == current_user.id).order_by(Project.created_at.desc()).all()
    
    result = []
    for p in projects:
        presentations = db.query(Presentation).filter(
            Presentation.project_id == p.id,
            Presentation.status == "done"
        ).all()
        
        latest_score = 0
        if presentations:
            latest_pres = db.query(Presentation).filter(
                Presentation.project_id == p.id,
                Presentation.status == "done"
            ).order_by(Presentation.created_at.desc()).first()
            
            if latest_pres:
                analysis = db.query(AnalysisResult).filter(AnalysisResult.presentation_id == latest_pres.id).first()
                if analysis:
                    latest_score = analysis.total_score

        # Pydantic 모델로 변환 (속성 직접 할당 또는 dict 전달)
        res_data = {
            "id": p.id,
            "user_id": p.user_id,
            "name": p.name,
            "description": p.description,
            "mentor_id": p.mentor_id,
            "created_at": p.created_at,
            "presentation_count": len(presentations),
            "latest_score": latest_score
        }
        result.append(ProjectResponse(**res_data))
    return result

@router.get("/{id}", response_model=ProjectDetailResponse)
def get_project_detail(id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    project = db.query(Project).filter(Project.id == id, Project.user_id == current_user.id).first()
    if not project:
        raise HTTPException(status_code=404, detail="프로젝트를 찾을 수 없습니다.")
    return project

@router.delete("/{id}")
def delete_project(id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    project = db.query(Project).filter(Project.id == id, Project.user_id == current_user.id).first()
    if not project:
        raise HTTPException(status_code=404, detail="프로젝트를 찾을 수 없습니다.")
    
    db.query(Presentation).filter(Presentation.project_id == id).update({"project_id": None})
    db.delete(project)
    db.commit()
    return {"message": "프로젝트가 삭제되었습니다."}

@router.post("/{id}/add-presentation")
def add_presentations_to_project(
    id: int,
    req: AddPresentationRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    project = db.query(Project).filter(Project.id == id, Project.user_id == current_user.id).first()
    if not project:
        raise HTTPException(status_code=404, detail="프로젝트를 찾을 수 없습니다.")
    
    for pres_id in req.presentation_ids:
        presentation = db.query(Presentation).filter(
            Presentation.id == pres_id, 
            Presentation.user_id == current_user.id
        ).first()
        
        if presentation and presentation.status == "done":
            presentation.project_id = project.id
    
    db.commit()
    return {"message": f"{len(req.presentation_ids)}개의 발표가 프로젝트에 연결되었습니다."}

@router.delete("/{id}/presentation/{pid}")
def remove_presentation_from_project(
    id: int,
    pid: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    presentation = db.query(Presentation).filter(
        Presentation.id == pid,
        Presentation.project_id == id,
        Presentation.user_id == current_user.id
    ).first()
    
    if not presentation:
        raise HTTPException(status_code=404, detail="연결된 발표를 찾을 수 없습니다.")
    
    presentation.project_id = None
    db.commit()
    return {"message": "발표가 프로젝트에서 제외되었습니다."}

@router.get("/{id}/trend", response_model=ProjectTrendResponse)
def get_project_trend(id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    project = db.query(Project).filter(Project.id == id, Project.user_id == current_user.id).first()
    if not project:
        raise HTTPException(status_code=404, detail="프로젝트를 찾을 수 없습니다.")
        
    presentations = db.query(Presentation).filter(
        Presentation.project_id == id,
        Presentation.status == "done"
    ).order_by(Presentation.created_at.asc()).all()
    
    trend_data = []
    for idx, p in enumerate(presentations, 1):
        analysis = db.query(AnalysisResult).filter(AnalysisResult.presentation_id == p.id).first()
        if not analysis:
            continue
            
        filler_score = 100 - min(analysis.filler_rate * 10, 100)
        gesture_score = min(analysis.gesture_count * 5, 100)
        emotion_score = analysis.radar_data.get("언어감정변화 일치도", 80) if analysis.radar_data else 80
        
        trend_data.append(TrendPresentation(
            id=p.id,
            order=idx,
            title=p.title,
            date=p.created_at,
            total_score=analysis.total_score if analysis.total_score else 80,
            gaze=analysis.gaze_score,
            gesture=gesture_score,
            posture=analysis.posture_score,
            filler=filler_score,
            logic=analysis.logic_score,
            emotion=emotion_score
        ))
        
    most_improved = None
    needs_work = None
    
    items = ["gaze", "gesture", "posture", "filler", "logic", "emotion"]
    labels = {
        "gaze": "시선안정성", "gesture": "제스처", "posture": "자세",
        "filler": "추임새", "logic": "논리흐름", "emotion": "감정일치도"
    }

    if len(trend_data) >= 2:
        first = trend_data[0]
        last = trend_data[-1]
        
        improvements = {item: getattr(last, item) - getattr(first, item) for item in items}
        most_improved_item = max(improvements, key=improvements.get)
        if improvements[most_improved_item] > 0:
            most_improved = labels[most_improved_item]
            
        scores = {item: getattr(last, item) for item in items}
        needs_work_item = min(scores, key=scores.get)
        needs_work = labels[needs_work_item]
    elif len(trend_data) == 1:
        last = trend_data[0]
        scores = {item: getattr(last, item) for item in items}
        needs_work_item = min(scores, key=scores.get)
        needs_work = labels[needs_work_item]

    return ProjectTrendResponse(
        presentations=trend_data,
        most_improved=most_improved,
        needs_work=needs_work
    )
