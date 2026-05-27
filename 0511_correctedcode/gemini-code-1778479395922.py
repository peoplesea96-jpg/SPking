def extract_audio(video_path: str, start_time: float = None, end_time: float = None) -> str:
    try:
        try:
            from moviepy.editor import VideoFileClip, AudioFileClip
        except ImportError:
            from moviepy.video.io.VideoFileClip import VideoFileClip
            from moviepy.audio.io.AudioFileClip import AudioFileClip

        video_path = os.path.abspath(video_path)
        temp_dir = "uploads/temp"
        os.makedirs(temp_dir, exist_ok=True)
        import uuid
        audio_path = os.path.join(temp_dir, f"{uuid.uuid4()}.wav")

        if video_path.endswith((".m4a", ".mp3", ".wav")):
            with AudioFileClip(video_path) as audio:
                if start_time is not None or end_time is not None:
                    try:
                        audio = audio.subclipped(start_time or 0, end_time or audio.duration)
                    except AttributeError:
                        audio = audio.subclip(start_time or 0, end_time or audio.duration)
                audio.write_audiofile(audio_path, logger=None)
            return audio_path

        with VideoFileClip(video_path) as video:
            if start_time is not None or end_time is not None:
                try:
                    video = video.subclipped(start_time or 0, min(end_time or video.duration, video.duration - 0.001))
                except AttributeError:
                    video = video.subclip(start_time or 0, min(end_time or video.duration, video.duration - 0.001))
            video.audio.write_audiofile(audio_path, codec='pcm_s16le', logger=None)
        
        return audio_path

    except Exception as e:
        print(f"[NLP 오류] 오디오 추출 실패: {e}")
        return None