"""
사용자 인증 관련 라우터 (회원가입, 로그인)
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr

from db import get_db
from models.schema import User, UserResponse
from core.security import (
    hash_password,
    verify_password,
    create_access_token,
    get_current_user
)

router = APIRouter(prefix="/auth", tags=["auth"])


# ============================================================================
# Pydantic Request Models
# ============================================================================

class AuthRequest(BaseModel):
    """회원가입/로그인 요청 모델"""
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    """토큰 응답 모델"""
    access_token: str
    token_type: str = "bearer"


# ============================================================================
# 엔드포인트
# ============================================================================

@router.post("/register", response_model=TokenResponse)
def register(request: AuthRequest, db: Session = Depends(get_db)):
    """
    회원가입
    
    Args:
        request: 이메일과 비밀번호
        db: 데이터베이스 세션
    
    Returns:
        access_token과 token_type
    
    Raises:
        HTTPException: 이메일이 이미 존재하는 경우
    """
    try:
        # 이메일 중복 체크
        existing_user = db.query(User).filter(User.email == request.email).first()
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="이미 등록된 이메일입니다."
            )
        
        # 새 사용자 생성
        hashed_password = hash_password(request.password)
        new_user = User(
            email=request.email,
            hashed_password=hashed_password,
            plan="free"
        )
        
        db.add(new_user)
        db.commit()
        db.refresh(new_user)
        
        # JWT 토큰 생성
        access_token = create_access_token(data={"sub": str(new_user.id)})
        
        return TokenResponse(access_token=access_token, token_type="bearer")
    
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"회원가입 처리 중 오류가 발생했습니다: {str(e)}"
        )


@router.post("/login", response_model=TokenResponse)
def login(request: AuthRequest, db: Session = Depends(get_db)):
    """
    로그인
    
    Args:
        request: 이메일과 비밀번호
        db: 데이터베이스 세션
    
    Returns:
        access_token과 token_type
    
    Raises:
        HTTPException: 이메일 또는 비밀번호가 올바르지 않음
    """
    try:
        # 사용자 조회
        user = db.query(User).filter(User.email == request.email).first()
        
        # 이메일 또는 비밀번호 검증
        if not user or not verify_password(request.password, user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="이메일 또는 비밀번호가 올바르지 않습니다."
            )
        
        # JWT 토큰 생성
        access_token = create_access_token(data={"sub": str(user.id)})
        
        return TokenResponse(access_token=access_token, token_type="bearer")
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"로그인 처리 중 오류가 발생했습니다: {str(e)}"
        )


@router.get("/me", response_model=UserResponse)
def get_current_user_info(current_user: User = Depends(get_current_user)):
    """
    현재 로그인한 사용자 정보 조회
    
    Args:
        current_user: 현재 로그인한 사용자
    
    Returns:
        UserResponse (id, email, plan, created_at)
    """
    return current_user
