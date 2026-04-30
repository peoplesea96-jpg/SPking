import os
import re
import json
import uuid
import logging
import traceback
from datetime import datetime
from dotenv import load_dotenv
from kiwipiepy import Kiwi

load_dotenv()

# ── 로깅 설정 ──────────────────────────────────────────────
logger = logging.getLogger(__name__)
kiwi = Kiwi()

# ── 환경 설정 ─────────────────────────────────────────────────────
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
WHISPER_MODEL  = os.getenv("WHISPER_MODEL", "tiny")

# ── 상수 ─────────────────────────────────────────────────────────
BENCHMARKS = {
    "filler_per_minute": {
        "excellent": 0.5,
        "good":      1.5,
        "average":   3.0,
        "poor":      5.0
    },
    "spm": {
        "too_slow":    230,
        "optimal_min": 270,
        "optimal_max": 350,
        "too_fast":    400
    },
    "logic_score": {
        "ted_average":      82,
        "startup_pitch":    75,
        "general_lecture":  70
    },
    "persuasion_score": {
        "excellent": 80,
        "good":      65,
        "average":   50
    }
}

# 감정 분석 모델 (첫 호출 시 1회 로딩)
_sentiment_pipeline = None

def _get_sentiment_pipeline():
    """감정 분석 파이프라인 지연 로딩"""
    global _sentiment_pipeline
    if _sentiment_pipeline is None:
        try:
            from transformers import pipeline
            _sentiment_pipeline = pipeline(
                "text-classification",
                model="monologg/koelectra-base-finetuned-sentiment",
                top_k=None
            )
            logger.info("감정 분석 모델 로딩 완료")
        except Exception as e:
            logger.warning(f"감정 모델 로딩 실패: {e}")
            _sentiment_pipeline = "unavailable"
    return _sentiment_pipeline

# 고유명사 교정 사전 (안정 버전)
CORRECTION_DICT = {
    "임상역":   "임상역량",
    "아기네게":   "악인에게",
    "아기에게":   "악인에게",
    "머거써요":   "먹었어요",
    "여거":       "여기",
    "이써요":     "있어요",
    "업써요":     "없어요",
    "가써요":     "갔어요",
    "구거":       "국어",
    "하권":       "학원",
    "동닙":       "독립",
    "왜냐면은":   "왜냐하면",
    "그러니깐":   "그러니까",
    "그니깐":     "그러니까",
    "그니까":     "그러니까",
    "진짜루":     "진짜로",
    "어떻게보면": "어떻게 보면",
    "말씀드리께": "말씀드리겠습니다",
    "말씀드리게": "말씀드리겠습니다",
    "봐주십시오": "봐 주십시오",
    "달려왔는데 요": "달려왔는데요",
    "안 conna outified 쌀- 소83 당연히 바다 Sans 변호히 quais이 맞춰날리 오케이 ": "",
    "BANG DETHER ": "",
    "실비아일 스텝표":      "실비아헬스",
    "좁은 원님":            "조부모님",
    "육가대하게":           "의과대학에",
    "독건호인":             "독거노인",
    "방문질리어":           "방문진료",
    "필란 데에 스토드리기반": "핀란드 스터디 기반",
    "스토드리기반":         "스터디 기반",
    "서울약을 윗가대학":    "서울대학교 의과대학",
    "컨드공학학사":         "컴퓨터공학학사",
    "임상역량 두꺼움":      "임상연구 두 건",
    "속으천과":             "서구청과",
    "건차녁":               "권찬혁",
    "인공지는":             "인공지능",
    "비투시 시장":          "B2C 시장",
    "치의 전당회":          "치매 전단계",
    "실별스":               "실비아헬스",
    "실비아일스":           "실비아헬스",
}

WHISPER_HINT = (
    "실비아, 치매, 핀란드, 솔루션, 오프라인, 텐센트, "
    "하버드, 인지건강, 중장년, 맞춤형, 비대면, "
    "임상, 기저질환, 트레이닝, 플랫폼, 스타트업, "
)

FILLER_WORDS = [
    "어", "음", "그", "저", "이제", "막",
    "뭐", "약간", "진짜", "사실",
    "그니까", "그러니까", "아무튼", "아"
]

# ── 텍스트 감정 카테고리 키워드 ───────────────────────────────────────
_POSITIVE_KW = ["확신", "자신", "열정", "기쁨", "성공", "희망", "가능", "감사",
                "좋은", "훌륭", "긍정", "활기", "자랑", "행복", "도움", "혁신"]
_NEGATIVE_KW = ["걱정", "불안", "우려", "실패", "어렵", "힘들", "부족",
                "미흡", "안타깝", "위기", "문제", "한계", "나쁜"]

def _classify_text_emotion(text: str) -> str:
    if not text: return "SERIOUS"
    pos = sum(1 for w in _POSITIVE_KW if w in text)
    neg = sum(1 for w in _NEGATIVE_KW if w in text)
    if pos > neg: return "POSITIVE"
    if neg > pos: return "NEGATIVE"
    return "SERIOUS"

# ════════════════════════════════════════════════════════════════
# 텍스트 정제 및 스타일 분석
# ════════════════════════════════════════════════════════════════

def remove_pre_speech_noise(text: str) -> str:
    """발화 전 소음 제거"""
    import re
    if not text: return text
    match = re.search(r'[가-힣\d]', text)
    if match and 0 < match.start() < 50:
        text = text[match.start():]
    text = re.sub(r'(?<=[가-힣\s])\b[A-Z]{2,}\b(?=[\s가-힣])', '', text)
    text = re.sub(r'[a-zA-Z]+\d+|\d+[a-zA-Z]+', '', text)
    return text.strip()

def fix_number_errors(text: str) -> str:
    """숫자/단위 오인식 교정"""
    import re
    if not text: return text
    KOREAN_NUM = {
        "일만": "10000", "이만": "20000", "삼만": "30000", "오만": "50000",
        "일천": "1000", "이천": "2000", "삼천": "3000", "오천": "5000",
        "일백": "100", "이백": "200", "삼백": "300"
    }
    for kor, num in KOREAN_NUM.items():
        text = text.replace(kor, num)
    text = re.sub(r'(\d+)\s+(분|초|명|개|가구|건|배|회|번|년|월|일|세|%)', r'\1\2', text)
    return text


def clean_transcript(text: str) -> str:
    if not text: return text
    text = remove_pre_speech_noise(text)
    text = fix_number_errors(text)
    return text.strip()

def apply_correction_dict(text: str, custom_corrections: dict = None) -> str:
    if not text: return ""
    for wrong, right in CORRECTION_DICT.items():
        text = text.replace(wrong, right)
    if custom_corrections:
        for wrong, right in custom_corrections.items():
            text = text.replace(wrong, right)
    return text

def analyze_speech_style(transcript: str, segments: list) -> dict:
    """발화 스타일 분석"""
    import re
    if not transcript:
        return {"style_score": 0, "style_feedback": ["분석할 텍스트가 없습니다."]}

    emphasis_words = ["정말", "매우", "특히", "가장", "중요한", "반드시", "꼭", "핵심"]
    emp_count = sum(transcript.count(w) for w in emphasis_words)
    ques_count = transcript.count("?")
    num_count = len(re.findall(r"\d+(개|원|명|%|퍼센트|배|건|가구|대)", transcript))

    score = min(emp_count * 5, 25) + min(ques_count * 10, 25) + min(num_count * 5, 25)
    
    return {
        "emphasis_count": emp_count,
        "question_count": ques_count,
        "number_count": num_count,
        "style_score": score,
        "style_feedback": ["강조와 수치를 적절히 섞어보세요."] if score < 50 else ["좋은 발화 스타일입니다."]
    }

# ════════════════════════════════════════════════════════════════
# 공개 API (분석 실행)
# ════════════════════════════════════════════════════════════════

def analyze_from_url(url: str, pres_type: str = "general", start_time: float = None, end_time: float = None, custom_corrections: dict = None, whisper_hints: str = WHISPER_HINT, **kwargs) -> dict:
    pres_type = kwargs.get("presentation_type", pres_type)
    video_id = _extract_youtube_video_id(url)
    if not video_id: return _default_result("YouTube URL 형식이 올바르지 않습니다.")

    raw_transcript = _get_youtube_transcript(video_id)
    segments = []
    
    if not raw_transcript:
        audio_path = _download_youtube_audio(video_id)
        try:
            stt_result = transcribe(audio_path, whisper_hints=whisper_hints)
            segments = stt_result["segments"]
            transcript_text = clean_transcript(stt_result["text"])
        finally:
            if os.path.exists(audio_path): os.remove(audio_path)
    else:
        segments = [{"text": i.get("text", ""), "start": i.get("start", 0), "end": i.get("start", 0) + i.get("duration", 0)} for i in raw_transcript]
        transcript_text = clean_transcript(" ".join(s["text"] for s in segments))

    transcript_text = apply_correction_dict(transcript_text, custom_corrections)
    if (start_time is not None or end_time is not None) and segments:
        st, et = (start_time or 0), (end_time or segments[-1]["end"])
        segments = [s for s in segments if s["end"] > st and s["start"] < et]
        transcript_text = " ".join(s["text"] for s in segments)

    if not segments: return _default_result("데이터가 없습니다.")
    transcript_text = structure_transcript(transcript_text)
    return _process_final_result(segments, transcript_text, pres_type, segments[-1]["end"] - segments[0]["start"])

def analyze(video_path: str, pres_type: str = "general", start_time: float = None, end_time: float = None, custom_corrections: dict = None, whisper_hints: str = WHISPER_HINT, **kwargs) -> dict:
    pres_type = kwargs.get("presentation_type", pres_type)
    audio_path = extract_audio(video_path, start_time=start_time, end_time=end_time)
    try:
        stt_result = transcribe(audio_path, whisper_hints=whisper_hints)
        transcript_text = apply_correction_dict(clean_transcript(stt_result["text"]), custom_corrections)
        segments = stt_result["segments"]
        if not segments: return _default_result("음성이 인식되지 않았습니다.")
        
        total_sec = (end_time - start_time) if (start_time is not None and end_time is not None) else segments[-1]["end"]
        transcript_text = structure_transcript(transcript_text)
        return _process_final_result(segments, transcript_text, pres_type, total_sec)
    finally:
        if os.path.exists(audio_path): os.remove(audio_path)

def _process_final_result(segments: list, transcript_text: str, pres_type: str, total_sec: float) -> dict:
    total_min = total_sec / 60 if total_sec > 0 else 1
    filler_res = analyze_fillers(segments)
    spm_res    = analyze_spm(segments, total_min, pres_type)
    logic_res  = evaluate_logic(transcript_text, pres_type, filler_res["filler_count"], spm_res["spm"])
    style_res  = analyze_speech_style(transcript_text, segments)

    return {
        "success": True,
        "filler_count": filler_res["filler_count"],
        "filler_rate": filler_res["filler_rate"],
        "filler_timeline": filler_res["filler_timeline"],
        "spm": spm_res["spm"],
        "spm_timeline": spm_res["spm_timeline"],
        "logic_score": logic_res["logic_score"],
        "sentiment": logic_res.get("sentiment", "Neutral"),
        "sentiment_score": logic_res.get("sentiment_score", 50),
        "speech_style": style_res,
        "improved_script": logic_res.get("improved_script", []),
        "transcript": transcript_text,
        "ai_comment": logic_res["ai_comment"],
        "corrections": logic_res.get("corrections", []),
        "intervals": _generate_nlp_intervals(segments, spm_res["spm_timeline"], filler_res["filler_timeline"]),
        "error": None
    }

# ════════════════════════════════════════════════════════════════
# 내부 처리 로직 (YouTube & 오디오 & STT)
# ════════════════════════════════════════════════════════════════

def _extract_youtube_video_id(url: str) -> str:
    m = re.search(r"(?:v=|/v/|youtu\.be/|/embed/|/shorts/)([^&\n?#]{11})", url)
    return m.group(1) if m else ""

def _get_youtube_transcript(video_id: str) -> list:
    try:
        from youtube_transcript_api import YouTubeTranscriptApi
        transcript_list = YouTubeTranscriptApi().list(video_id)
        try: return list(transcript_list.find_transcript(["ko"]).fetch())
        except: pass
        try: return list(transcript_list.find_transcript(["en"]).translate("ko").fetch())
        except: return []
    except: return []

def _download_youtube_audio(video_id: str) -> str:
    import yt_dlp
    temp_dir = "uploads/temp"
    os.makedirs(temp_dir, exist_ok=True)
    output_base = os.path.join(temp_dir, f"yt_{video_id}_{uuid.uuid4().hex[:8]}")
    ydl_opts = {
        'format': 'bestaudio/best',
        'postprocessors': [{'key': 'FFmpegExtractAudio', 'preferredcodec': 'wav', 'preferredquality': '192'}],
        'outtmpl': output_base, 'quiet': True, 'noplaylist': True
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        ydl.download([f"https://www.youtube.com/watch?v={video_id}"])
    return output_base + ".wav"

def extract_audio(video_path: str, start_time: float = None, end_time: float = None) -> str:
    from moviepy import VideoFileClip
    temp_dir = "uploads/temp"
    os.makedirs(temp_dir, exist_ok=True)
    audio_path = os.path.join(temp_dir, f"{uuid.uuid4()}.wav")
    with VideoFileClip(video_path) as video:
        if start_time is not None or end_time is not None:
            video = video.subclipped(start_time or 0, min(end_time or video.duration, video.duration - 0.001))
        video.audio.write_audiofile(audio_path, logger=None)
    return audio_path

def transcribe(audio_path: str, whisper_hints: str = "") -> dict:
    if OPENAI_API_KEY:
        try: return _transcribe_openai(audio_path, whisper_hints=whisper_hints)
        except: pass
    return _transcribe_local(audio_path, whisper_hints=whisper_hints)

def _transcribe_openai(audio_path: str, whisper_hints: str = "") -> dict:
    from openai import OpenAI
    client = OpenAI(api_key=OPENAI_API_KEY)
    with open(audio_path, "rb") as f:
        resp = client.audio.transcriptions.create(
            model="whisper-1", file=f, language="ko", temperature=0, response_format="verbose_json", prompt=whisper_hints
        )
    return {"text": resp.text, "segments": [{"start": s.start, "end": s.end, "text": s.text} for s in resp.segments]}

def _transcribe_local(audio_path: str, whisper_hints: str = "") -> dict:
    import whisper
    import torch
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model = whisper.load_model(WHISPER_MODEL, device=device)
    result = model.transcribe(audio_path, language="ko", initial_prompt=whisper_hints, temperature=0.0, fp16=(device=="cuda"))
    return {"text": result["text"], "segments": result["segments"]}

def structure_transcript(transcript_text: str) -> str:
    if not OPENAI_API_KEY: return transcript_text
    try:
        from openai import OpenAI
        client = OpenAI(api_key=OPENAI_API_KEY)
        resp = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "당신은 한국어 STT 교정 전문가입니다. 연음 오인식과 전문용어를 문맥에 맞게 교정하고 문장 구조를 잡으세요."},
                {"role": "user", "content": transcript_text}
            ],
            temperature=0
        )
        return resp.choices[0].message.content
    except: return transcript_text

def analyze_fillers(segments: list) -> dict:
    """
    형태소 분석 기반 추임새 감지.
    조사/어미는 절대 추임새로 인정하지 않음.
    """
    filler_count = 0
    filler_timeline = []
    
    for seg in segments:
        text = seg.get("text", "")
        if not text: continue
        
        tokens = kiwi.tokenize(text)
        for token in tokens:
            # 반드시 품사가 IC(감탄사) 또는 MAG(일반부사)인 경우만 인정
            if token.form in FILLER_WORDS and token.tag in ("IC", "MAG"):
                filler_count += 1
                filler_timeline.append({
                    "word": token.form,
                    "timestamp": round(seg["start"], 2)
                })
                
    total_sec = segments[-1]["end"] if segments else 1
    filler_rate = round(filler_count / (total_sec / 60), 2)
    
    return {
        "filler_count": filler_count,
        "filler_rate": filler_rate,
        "filler_timeline": filler_timeline
    }

def analyze_spm(segments: list, total_min: float, pres_type: str) -> dict:
    import re
    if not segments:
        return {"spm": 0, "spm_timeline": []}
        
    sylls = sum(len(re.findall(r"[가-힣a-zA-Z0-9]", s["text"])) for s in segments)
    avg_spm = int(sylls / total_min) if total_min > 0 else 0
    
    # SPM 타임라인 생성 (10초 단위)
    spm_timeline = []
    duration = segments[-1]["end"] if segments else 0
    for start_t in range(0, int(duration), 10):
        end_t = start_t + 10
        # 해당 구간에 시작하는 세그먼트들의 글자 수 합산
        window_sylls = sum(len(re.findall(r"[가-힣a-zA-Z0-9]", s["text"])) 
                          for s in segments if start_t <= s["start"] < end_t)
        window_spm = int(window_sylls * 6) # 10초 기준이므로 * 6
        spm_timeline.append({"second": start_t, "spm": window_spm})
            
    return {"spm": avg_spm, "spm_timeline": spm_timeline}

def evaluate_logic(transcript: str, pres_type: str, filler_count: int = 0, spm: int = 0) -> dict:
    if GEMINI_API_KEY:
        try:
            from google import genai
            from google.genai import types
            client = genai.Client(api_key=GEMINI_API_KEY)
            response = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=f"발표 유형: {pres_type}\n스크립트: {transcript[:4000]}\n전문가 평가를 JSON으로 수행해.",
                config=types.GenerateContentConfig(response_mime_type="application/json")
            )
            return json.loads(response.text)
        except Exception as e:
            logger.warning(f"Gemini API 호출 실패: {e}")

    # GPT/Gemini 호출 실패 시 기본값 (더 유용한 정보 제공)
    default_comment = (
        f"추임새 {filler_count}회, "
        f"평균 발화 속도 {spm} 음절/분으로 분석되었습니다. "
        f"{'발화 속도가 적절합니다.' if 270 <= spm <= 350 else '발화 속도 조절이 필요합니다.'}"
    )
    return {
        "logic_score": 70, 
        "ai_comment": default_comment, 
        "improved_script": [],
        "sentiment": "Neutral",
        "sentiment_score": 50
    }

def _generate_nlp_intervals(segments: list, spm_timeline: list, filler_timeline: list) -> list:
    return []

def _default_result(error_msg: str = "") -> dict:
    return {"success": False, "error": error_msg}
