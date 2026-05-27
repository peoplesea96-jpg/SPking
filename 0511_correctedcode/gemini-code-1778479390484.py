# 6. 비디오 길이 추출 (호환성 있는 임포트 및 예외 처리 적용)
        try:
            try:
                from moviepy.editor import VideoFileClip
            except ImportError:
                from moviepy.video.io.VideoFileClip import VideoFileClip
            
            with VideoFileClip(file_path) as video:
                duration_sec = int(video.duration)
        except Exception as e:
            print(f"[업로드] 영상 길이 추출 실패 (기본값 0 부여): {e}")
            duration_sec = 0