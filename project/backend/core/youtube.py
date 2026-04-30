"""
유튜브 영상 다운로드 및 메타데이터 조회 모듈
"""
import yt_dlp
import os
import re
from uuid import uuid4
from core.config import settings

# 허용할 최대 영상 길이 (초)
MAX_DURATION_SEC  = 3600  # 60분
WARN_DURATION_SEC = 1800  # 30분 초과 시 프론트에 경고 토스트 표시

def validate_youtube_url(url: str) -> bool:
    """
    유튜브 URL 형식인지 검증한다.
    지원 형식:
    - https://www.youtube.com/watch?v=VIDEO_ID
    - https://youtu.be/VIDEO_ID
    - https://www.youtube.com/shorts/VIDEO_ID
    """
    patterns = [
        r"^https?://(www\.)?youtube\.com/watch\?v=[\w-]{11}",
        r"^https?://youtu\.be/[\w-]{11}",
        r"^https?://(www\.)?youtube\.com/shorts/[\w-]{11}",
    ]
    return any(re.match(p, url) for p in patterns)


def get_video_info(url: str) -> dict:
    """
    다운로드 없이 영상 메타데이터만 가져온다.
    반환: {
        "title": str,
        "duration": int,      # 초
        "thumbnail": str,     # 썸네일 URL
        "channel": str,
        "view_count": int,
        "description": str
    }
    영상 정보를 가져올 수 없으면 빈 dict 반환.
    """
    try:
        ydl_opts = {
            "quiet": True,
            "no_warnings": True,
            "skip_download": True,
            "socket_timeout": 10,
        }
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            return {
                "title": info.get("title", "제목 없음"),
                "duration": info.get("duration", 0),
                "thumbnail": info.get("thumbnail", ""),
                "channel": info.get("uploader", ""),
                "view_count": info.get("view_count", 0),
                "description": info.get("description", "")[:200],
            }
    except yt_dlp.utils.DownloadError as e:
        error_msg = str(e).lower()
        if "private" in error_msg:
            raise ValueError("비공개 영상은 분석할 수 없습니다.")
        elif "unavailable" in error_msg or "not available" in error_msg:
            raise ValueError("존재하지 않거나 삭제된 영상입니다.")
        elif "members only" in error_msg or "membership" in error_msg:
            raise ValueError("멤버십 전용 영상은 다운로드할 수 없습니다.")
        elif "copyright" in error_msg:
            raise ValueError("저작권으로 인해 다운로드가 차단된 영상입니다.")
        else:
            raise ValueError("영상 정보를 가져올 수 없습니다.")
    except Exception as e:
        print(f"[유튜브] 메타데이터 조회 실패: {e}")
        raise ValueError("영상 정보를 가져올 수 없습니다.")


def download_video(url: str, user_id: int) -> dict:
    """
    유튜브 영상을 mp4로 다운로드한다.
    저장 경로: uploads/{user_id}/{uuid}.mp4
    반환: {
        "video_path": str,    # 저장된 파일 경로
        "title": str,
        "duration": int
    }
    실패 시 빈 dict 반환.
    """
    try:
        # 저장 디렉토리 생성
        save_dir = os.path.join(settings.UPLOAD_DIR, str(user_id))
        os.makedirs(save_dir, exist_ok=True)

        file_id = str(uuid4())
        output_path = os.path.join(save_dir, f"{file_id}.mp4")

        def duration_filter(info, *, incomplete):
            duration = info.get("duration")
            if duration and duration > MAX_DURATION_SEC:
                minutes = duration // 60
                return f"영상 길이가 60분을 초과합니다. (현재: {minutes}분)"
            return None

        ydl_opts = {
            # 화질: 720p 이하 mp4 우선 선택 (용량·속도 균형)
            "format": "bestvideo[height<=720][ext=mp4]+bestaudio[ext=m4a]/best[height<=720][ext=mp4]/best[height<=720]",
            "outtmpl": output_path,
            "merge_output_format": "mp4",
            "ffmpeg_location": "C:\\ffmpeg\\bin",
            "quiet": True,
            "no_warnings": True,
            "max_filesize": 500 * 1024 * 1024, # 최대 500MB
            "match_filter": duration_filter,
            # 다운로드 속도 제한 없음
            "ratelimit": None,
            # 진행 상황 콜백
            "progress_hooks": [_progress_hook],
        }

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            return {
                "video_path": output_path,
                "title": info.get("title", "유튜브 영상"),
                "duration": info.get("duration", 0),
            }

    except yt_dlp.utils.DownloadError as e:
        error_msg = str(e).lower()
        if "private" in error_msg:
            raise ValueError("비공개 영상은 분석할 수 없습니다.")
        elif "unavailable" in error_msg or "not available" in error_msg:
            raise ValueError("존재하지 않거나 삭제된 영상입니다.")
        elif "members only" in error_msg or "membership" in error_msg:
            raise ValueError("멤버십 전용 영상은 다운로드할 수 없습니다.")
        elif "copyright" in error_msg:
            raise ValueError("저작권으로 인해 다운로드가 차단된 영상입니다.")
        elif "network" in error_msg or "connection" in error_msg:
            raise ValueError("영상 다운로드 중 오류가 발생했습니다. 잠시 후 다시 시도해주세요.")
        else:
            raise ValueError("영상 다운로드에 실패했습니다.")
    except OSError as e:
        if "disk" in str(e).lower() or "space" in str(e).lower():
            raise ValueError("서버 저장 공간이 부족합니다. 관리자에게 문의해주세요.")
        else:
            raise ValueError("파일 저장 중 오류가 발생했습니다.")
    except Exception as e:
        print(f"[유튜브] 알 수 없는 오류: {e}")
        raise ValueError("영상 다운로드에 실패했습니다.")


def _progress_hook(d: dict):
    """다운로드 진행 상황을 출력한다."""
    if d["status"] == "downloading":
        percent = d.get("_percent_str", "").strip()
        speed   = d.get("_speed_str", "").strip()
        print(f"[유튜브] 다운로드 중: {percent} ({speed})")
    elif d["status"] == "finished":
        print(f"[유튜브] 다운로드 완료: {d['filename']}")


def format_duration(seconds: int) -> str:
    """
    초를 "X분 Y초" 형태로 변환한다.
    """
    if seconds < 60:
        return f"{seconds}초"
    minutes = seconds // 60
    remaining_seconds = seconds % 60
    if remaining_seconds == 0:
        return f"{minutes}분"
    return f"{minutes}분 {remaining_seconds}초"