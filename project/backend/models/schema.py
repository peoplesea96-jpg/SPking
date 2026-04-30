"""
데이터베이스 스키마 및 Pydantic 모델 정의
"""
from datetime import datetime
from typing import Optional, Dict, Any, List
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from pydantic import BaseModel, EmailStr, Field

Base = declarative_base()


# ============================================================================
# SQLAlchemy ORM Models
# ============================================================================

class User(Base):
    """사용자 테이블"""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    email = Column(String(255), unique=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    plan = Column(String(50), default="free")  # "free" | "premium" | "pro" | "b2b"
    created_at = Column(DateTime, default=datetime.utcnow)

    # 관계
    presentations = relationship("Presentation", back_populates="user", cascade="all, delete-orphan")


class Presentation(Base):
    """발표 영상 정보 테이블"""
    __tablename__ = "presentations"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=True)
    title = Column(String(255))
    video_title = Column(String(255), nullable=True)
    video_path = Column(String(500))
    duration_sec = Column(Integer, nullable=True)
    pres_type = Column(String(50), default="GENERAL")  # "WEBCAM" | "STAGE" | "GENERAL"
    status = Column(String(50), default="uploaded")  # "uploaded" | "analyzing" | "done" | "error" | "stt_failed"
    created_at = Column(DateTime, default=datetime.utcnow)

    # 관계
    user = relationship("User", back_populates="presentations")
    project = relationship("Project", back_populates="presentations")
    analysis_result = relationship("AnalysisResult", back_populates="presentation", uselist=False, cascade="all, delete-orphan")


class AnalysisResult(Base):
    """분석 결과 테이블"""
    __tablename__ = "analysis_results"

    id = Column(Integer, primary_key=True, autoincrement=True)
    presentation_id = Column(Integer, ForeignKey("presentations.id"), unique=True, nullable=False)

    # Computer Vision 관련
    gaze_score = Column(Integer, default=0)
    gesture_count = Column(Integer, default=0)
    posture_score = Column(Integer, default=0)
    gaze_heatmap = Column(JSON, nullable=True)

    # NLP 관련
    filler_count = Column(Integer, default=0)
    filler_rate = Column(Integer, default=0)
    filler_timeline = Column(JSON, nullable=True)
    wpm = Column(Integer, default=0)
    wpm_timeline = Column(JSON, nullable=True)
    logic_score = Column(Integer, default=0)
    transcript = Column(Text, nullable=True)
    ai_comment = Column(Text, nullable=True)
    corrections = Column(JSON, nullable=True)
    emotion_category = Column(String(50), nullable=True)

    # 통계 관련
    total_score = Column(Integer, default=0)
    grade = Column(String(10), default="C")
    radar_data = Column(JSON, nullable=True)
    improvement_tips = Column(JSON, nullable=True)
    # 오류 정보 (stt_failed 등 부분 실패 시 원인 저장)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # 관계
    presentation = relationship("Presentation", back_populates="analysis_result")


class Project(Base):
    """프로젝트 테이블"""
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    mentor_id = Column(Integer, ForeignKey("mentors.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # 관계
    user = relationship("User", foreign_keys=[user_id])
    mentor = relationship("Mentor", foreign_keys=[mentor_id])
    presentations = relationship("Presentation", back_populates="project")


class Mentor(Base):
    """멘토(비교 대상) 테이블"""
    __tablename__ = "mentors"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    name = Column(String(255), nullable=False)
    presentation_id = Column(Integer, ForeignKey("presentations.id"), nullable=False)
    
    gaze_score = Column(Integer, default=0)
    gesture_score = Column(Integer, default=0)
    posture_score = Column(Integer, default=0)
    filler_score = Column(Integer, default=0)
    logic_score = Column(Integer, default=0)
    emotion_score = Column(Integer, default=0)
    
    created_at = Column(DateTime, default=datetime.utcnow)

    # 관계
    user = relationship("User", foreign_keys=[user_id])
    presentation = relationship("Presentation", foreign_keys=[presentation_id])


class Comparison(Base):
    """멘토 비교 결과 테이블"""
    __tablename__ = "comparisons"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    mentor_id = Column(Integer, ForeignKey("mentors.id"), nullable=False)
    my_presentation_id = Column(Integer, ForeignKey("presentations.id"), nullable=False)
    
    comparison_data = Column(JSON, nullable=False)
    ai_comment = Column(Text, nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)

    # 관계
    user = relationship("User", foreign_keys=[user_id])
    mentor = relationship("Mentor", foreign_keys=[mentor_id])
    my_presentation = relationship("Presentation", foreign_keys=[my_presentation_id])


# ============================================================================
# Pydantic Models - User
# ============================================================================

class UserCreateRequest(BaseModel):
    """사용자 생성 요청"""
    email: EmailStr
    password: str


class UserUpdateRequest(BaseModel):
    """사용자 수정 요청 (모두 선택사항)"""
    email: Optional[EmailStr] = None
    password: Optional[str] = None
    plan: Optional[str] = None


class UserResponse(BaseModel):
    """사용자 조회 응답"""
    id: int
    email: str
    plan: str
    created_at: datetime

    class Config:
        from_attributes = True


# ============================================================================
# Pydantic Models - Presentation
# ============================================================================

class PresentationCreateRequest(BaseModel):
    """발표 생성 요청"""
    title: str
    video_path: str
    duration_sec: Optional[int] = None
    pres_type: str = "GENERAL"


class PresentationUpdateRequest(BaseModel):
    """발표 수정 요청 (모두 선택사항)"""
    title: Optional[str] = None
    video_path: Optional[str] = None
    duration_sec: Optional[int] = None
    pres_type: Optional[str] = None
    status: Optional[str] = None


class PresentationResponse(BaseModel):
    """발표 조회 응답"""
    id: int
    user_id: int
    title: Optional[str]
    video_title: Optional[str]
    video_path: Optional[str]
    duration_sec: Optional[int]
    pres_type: str
    status: str
    created_at: datetime

    class Config:
        from_attributes = True


# ============================================================================
# Pydantic Models - AnalysisResult
# ============================================================================

class AnalysisResultCreateRequest(BaseModel):
    """분석 결과 생성 요청"""
    presentation_id: int
    gaze_score: int = 0
    gesture_count: int = 0
    posture_score: int = 0
    gaze_heatmap: Optional[Dict[str, Any]] = None
    filler_count: int = 0
    filler_rate: int = 0
    filler_timeline: Optional[Dict[str, Any]] = None
    wpm: int = 0
    wpm_timeline: Optional[Dict[str, Any]] = None
    logic_score: int = 0
    transcript: Optional[str] = None
    ai_comment: Optional[str] = None
    corrections: Optional[Dict[str, Any]] = None
    emotion_category: Optional[str] = None
    total_score: int = 0
    grade: str = "C"
    radar_data: Optional[Dict[str, Any]] = None
    improvement_tips: Optional[Dict[str, Any]] = None


class AnalysisResultUpdateRequest(BaseModel):
    """분석 결과 수정 요청 (모두 선택사항)"""
    gaze_score: Optional[int] = None
    gesture_count: Optional[int] = None
    posture_score: Optional[int] = None
    gaze_heatmap: Optional[Dict[str, Any]] = None
    filler_count: Optional[int] = None
    filler_rate: Optional[int] = None
    filler_timeline: Optional[Dict[str, Any]] = None
    wpm: Optional[int] = None
    wpm_timeline: Optional[Dict[str, Any]] = None
    logic_score: Optional[int] = None
    transcript: Optional[str] = None
    ai_comment: Optional[str] = None
    corrections: Optional[Dict[str, Any]] = None
    emotion_category: Optional[str] = None
    total_score: Optional[int] = None
    grade: Optional[str] = None
    radar_data: Optional[Dict[str, Any]] = None
    improvement_tips: Optional[Dict[str, Any]] = None


class AnalysisResultResponse(BaseModel):
    """분석 결과 조회 응답"""
    id: int
    presentation_id: int
    gaze_score: int
    gesture_count: int
    posture_score: int
    gaze_heatmap: Optional[Dict[str, Any]]
    filler_count: int
    filler_rate: int
    filler_timeline: Optional[Dict[str, Any]]
    wpm: int
    wpm_timeline: Optional[Dict[str, Any]]
    logic_score: int
    transcript: Optional[str]
    ai_comment: Optional[str]
    corrections: Optional[Dict[str, Any]]
    total_score: int
    grade: str
    radar_data: Optional[Dict[str, Any]]
    improvement_tips: Optional[Dict[str, Any]]
    emotion_category: Optional[str] = None
    video_title: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


# ============================================================================
# Pydantic Models - Mentor & Comparison
# ============================================================================

class MentorCreateRequest(BaseModel):
    """멘토 등록 요청"""
    name: str
    presentation_id: int


class MentorResponse(BaseModel):
    """멘토 조회 응답"""
    id: int
    user_id: int
    name: str
    presentation_id: int
    gaze_score: float
    gesture_score: float
    posture_score: float
    filler_score: float
    logic_score: float
    emotion_score: float
    created_at: datetime

    class Config:
        from_attributes = True


class ComparisonCreateRequest(BaseModel):
    """멘토 비교 생성 요청"""
    mentor_id: int
    my_presentation_id: int


class ComparisonResponse(BaseModel):
    """멘토 비교 조회 응답"""
    id: int
    user_id: int
    mentor_id: int
    my_presentation_id: int
    comparison_data: Dict[str, Any]
    ai_comment: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


# ============================================================================
# Pydantic Models - Project
# ============================================================================

class ProjectCreateRequest(BaseModel):
    """프로젝트 생성 요청"""
    name: str
    description: Optional[str] = None
    mentor_id: Optional[int] = None


class ProjectResponse(BaseModel):
    """프로젝트 조회 응답"""
    id: int
    user_id: int
    name: str
    description: Optional[str]
    mentor_id: Optional[int]
    created_at: datetime
    presentation_count: Optional[int] = 0
    latest_score: Optional[int] = 0
    
    class Config:
        from_attributes = True


class ProjectDetailResponse(ProjectResponse):
    """프로젝트 상세 조회 응답"""
    presentations: List[PresentationResponse] = []


class TrendPresentation(BaseModel):
    id: int
    order: int
    title: Optional[str]
    date: datetime
    total_score: int
    gaze: int
    gesture: int
    posture: int
    filler: int
    logic: int
    emotion: int

class ProjectTrendResponse(BaseModel):
    """프로젝트 점수 트렌드 응답"""
    presentations: List[TrendPresentation]
    most_improved: Optional[str]
    needs_work: Optional[str]
