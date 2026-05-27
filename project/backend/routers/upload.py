"""
파일 업로드 라우터
"""
import os
import aiofiles
from uuid import uuid4
from fastapi import APIRouter, UploadFile, File, Form, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel

from db import get_db
from core.config import settings
 
from models.schema import User, Presentation, PresentationResponse
from core.security import get_current_user

router = APIRouter(prefix="/upload", tags=["upload"])

# 허용하는 비디오 확장자
ALLOWED_EXTENSIONS = {".mp4", ".mov", ".avi", ".webm"}


# ============================================================================
# Response Models
# ============================================================================

class UploadResponse(BaseModel):
    """업로드 응답 모델"""
    presentation_id: int
    status: str


# ============================================================================
# 엔드포인트
# ============================================================================

@router.post("/", response_model=UploadResponse)
async def upload_video(
    file: UploadFile = File(...),
    presentation_type: str = Form(default="GENERAL"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    비디오 파일 업로드
    
    Args:
        file: 업로드할 비디오 파일
        pres_type: 발표 유형 ("interview" | "academic" | "sales" | "general")
        db: 데이터베이스 세션
    
    Returns:
        UploadResponse (presentation_id, status)
    
    Raises:
        HTTPException: 파일 형식 또는 크기 초과
    """
    try:
        # 1. 파일명 검사
        file_name = file.filename or "video"
        file_ext = os.path.splitext(file_name)[1].lower()
        
        if file_ext not in ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"code": "INVALID_EXTENSION", "message": "mp4, mov, avi 파일만 업로드 가능합니다."}
            )
        
        # 2. 파일 크기 검사
        # file.size가 먼저 확인
        if file.size and file.size > settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail={"code": "FILE_TOO_LARGE", "message": f"파일 크기는 {settings.MAX_UPLOAD_SIZE_MB}MB 이하여야 합니다."}
            )
        
        # 3. 사용자 디렉토리 생성
        user_dir = os.path.join(settings.UPLOAD_DIR, str(current_user.id))
        os.makedirs(user_dir, exist_ok=True)
        
        # 4. 고유한 파일명 생성 (uuid + 원본 확장자)
        unique_filename = f"{uuid4()}{file_ext}"
        file_path = os.path.join(user_dir, unique_filename)
        
        # 5. 파일 저장 (aiofiles로 비동기 저장)
        contents = await file.read()
        
        # 파일 크기 재확인 (바이트 단위)
        if len(contents) > settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail={"code": "FILE_TOO_LARGE", "message": f"파일 크기는 {settings.MAX_UPLOAD_SIZE_MB}MB 이하여야 합니다."}
            )
        
        async with aiofiles.open(file_path, "wb") as f:
            await f.write(contents)
        
        # 5.1. webm 파일의 경우 OpenCV 호환성 문제 방지를 위해 mp4로 변환
        if file_ext == ".webm":
            import subprocess
            mp4_path = file_path.replace('.webm', '.mp4')
            try:
                subprocess.run(['ffmpeg', '-i', file_path, '-y', mp4_path], capture_output=True, check=True)
                # 변환 성공 시 기존 file_path와 file_name 업데이트
                if os.path.exists(mp4_path):
                    try:
                        os.remove(file_path)
                    except:
                        pass
                    file_path = mp4_path
                    file_name = file_name.replace('.webm', '.mp4')
                    file_ext = '.mp4'
            except (subprocess.SubprocessError, FileNotFoundError) as e:
                print(f"ffmpeg conversion failed: {e}. Using original webm file.")
        
        # 6. DB에 Presentation 레코드 생성
        presentation = Presentation(
            user_id=current_user.id,
            title=file_name,
            video_title=os.path.splitext(file_name)[0],
            video_path=file_path,
            pres_type=presentation_type.upper(),
            status="uploaded"
        )
        
        db.add(presentation)
        db.commit()
        db.refresh(presentation)
        
        return UploadResponse(
            presentation_id=presentation.id,
            status="uploaded"
        )
    
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"code": "INTERNAL_ERROR", "message": f"파일 업로드 중 오류가 발생했습니다: {str(e)}"}
        )
