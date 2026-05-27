import os
# ffmpeg 경로 강제 인식
os.environ["IMAGEIO_FFMPEG_EXE"] = os.path.join(os.getcwd(), "ffmpeg.exe")
import aiofiles