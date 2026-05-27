"""
YouTube 영상 다운로드 라우터
"""
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.orm import Session
from pydantic import BaseModel

from db import get_db
 
from core.youtube import (
    validate_youtube_url,
    get_video_info,
    download_video,
    format_duration,
    MAX_DURATION_SEC,
    WARN_DURATION_SEC,
)
from models.schema import User, Presentation
from core.security import get_current_user
from routers.analysis import run_full_analysis

router = APIRouter()


class YoutubeInfoRequest(BaseModel):
    url: str


class YoutubeDownloadRequest(BaseModel):
    url: str
    pres_type: str = None  # deprecated
    presentation_type: str = "GENERAL"


@router.get("/info")
async def get_youtube_info(
    url: str,
    db: Session = Depends(get_db)
):
    """
    YouTube URL의 메타데이터를 미리 보여준다.
    다운로드하지 않고 정보만 반환.

    - 쿼리 파라미터: url (str)
    """
    try:
        if not validate_youtube_url(url):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "code": "INVALID_URL",
                    "message": "올바른 YouTube URL 형식이 아닙니다."
                }
            )

        info = get_video_info(url)

        # 60분 초과 시 거부
        if info.get("duration", 0) > MAX_DURATION_SEC:
            minutes = info["duration"] // 60
            seconds = info["duration"] % 60
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "code": "VIDEO_TOO_LONG",
                    "message": f"영상 길이가 60분을 초과합니다(현재 {minutes}분 {seconds}초). 더 짧은 영상을 사용해주세요.",
                    "duration_seconds": info.get("duration", 0),
                    "limit_seconds": MAX_DURATION_SEC
                }
            )

        duration = info.get("duration", 0)
        return {
            "title":          info.get("title", "제목 없음"),
            "duration":       duration,
            "duration_str":   format_duration(duration),
            "thumbnail":      info.get("thumbnail", ""),
            "channel":        info.get("channel", ""),
            "view_count":     info.get("view_count", 0),
            "is_downloadable": True,
            "is_long_video":  duration > WARN_DURATION_SEC,  # 30분 초과 시 경고 플래그
        }

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "YOUTUBE_INFO_ERROR", "message": str(e)}
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"code": "INTERNAL_ERROR", "message": "영상 정보를 가져올 수 없습니다."}
        )


@router.post("/download")
def download_youtube_video(
    request: YoutubeDownloadRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    YouTube 영상을 다운로드하고 DB에 Presentation 레코드를 생성한다.
    - body: { "url": str, "pres_type": str }
    """
    try:
        if not validate_youtube_url(request.url):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"code": "INVALID_URL", "message": "올바른 YouTube URL 형식이 아닙니다."}
            )

        info = get_video_info(request.url)
        if info.get("duration", 0) > MAX_DURATION_SEC:
            minutes = info["duration"] // 60
            seconds = info["duration"] % 60
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "code": "VIDEO_TOO_LONG",
                    "message": f"영상 길이가 60분을 초과합니다(현재 {minutes}분 {seconds}초). 더 짧은 영상을 사용해주세요.",
                    "duration_seconds": info.get("duration", 0),
                    "limit_seconds": MAX_DURATION_SEC
                }
            )

        download_result = download_video(request.url, current_user.id)
        if not download_result:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail={"code": "DOWNLOAD_FAILED", "message": "영상 다운로드에 실패했습니다."}
            )

        presentation = Presentation(
            user_id=current_user.id,
            title=download_result["title"],
            video_title=download_result["title"],
            video_path=download_result["video_path"],
            pres_type=(request.pres_type or request.presentation_type).upper(),
            status="uploaded",
            duration_sec=download_result["duration"]
        )

        db.add(presentation)
        db.commit()
        db.refresh(presentation)

        return {
            "presentation_id": presentation.id,
            "status": "uploaded",
            "title": presentation.title,
            "duration": presentation.duration_sec
        }

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "YOUTUBE_DOWNLOAD_ERROR", "message": str(e)}
        )
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"code": "INTERNAL_ERROR", "message": "영상 다운로드 처리 중 오류가 발생했습니다."}
        )


@router.post("/download-and-analyze")
def download_and_analyze_youtube_video(
    request: YoutubeDownloadRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    다운로드와 분석을 한 번에 실행한다.
    - body: { "url": str, "pres_type": str }
    """
    try:
        if not validate_youtube_url(request.url):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"code": "INVALID_URL", "message": "올바른 YouTube URL 형식이 아닙니다."}
            )

        info = get_video_info(request.url)
        if info.get("duration", 0) > MAX_DURATION_SEC:
            minutes = info["duration"] // 60
            seconds = info["duration"] % 60
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "code": "VIDEO_TOO_LONG",
                    "message": f"영상 길이가 60분을 초과합니다(현재 {minutes}분 {seconds}초). 더 짧은 영상을 사용해주세요.",
                    "duration_seconds": info.get("duration", 0),
                    "limit_seconds": MAX_DURATION_SEC
                }
            )

        download_result = download_video(request.url, current_user.id)
        if not download_result:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail={"code": "DOWNLOAD_FAILED", "message": "영상 다운로드에 실패했습니다."}
            )

        presentation = Presentation(
            user_id=current_user.id,
            title=download_result["title"],
            video_title=download_result["title"],
            video_path=download_result["video_path"],
            pres_type=(request.pres_type or request.presentation_type).upper(),
            status="analyzing",
            duration_sec=download_result["duration"]
        )

        db.add(presentation)
        db.commit()
        db.refresh(presentation)

        # 백그라운드에서 분석 시작
        background_tasks.add_task(
            run_full_analysis,
            presentation.id,
            db
        )

        return {
            "presentation_id": presentation.id,
            "status": "analyzing",
            "title": presentation.title,
            "message": "다운로드 완료. 분석을 시작합니다."
        }

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "YOUTUBE_DOWNLOAD_ERROR", "message": str(e)}
        )
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"code": "INTERNAL_ERROR", "message": "영상 다운로드 및 분석 시작 중 오류가 발생했습니다."}
        )
