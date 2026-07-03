import os
import re
import json
import uuid
import logging
import traceback
import time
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

# ── 커스텀 예외 ──────────────────────────────────────────────
class SttFailedException(Exception):
    """API 키가 있음에도 STT 최종 실패했을 때 발생"""
    pass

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
    "실비아일 스텝 표":     "실비아헬스",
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
    if not text: return text
    match = re.search(r'[가-힣\d]', text)
    if match and 0 < match.start() < 50:
        text = text[match.start():]
    text = re.sub(r'(?<=[가-힣\s])\b[A-Z]{2,}\b(?=[\s가-힣])', '', text)
    text = re.sub(r'[a-zA-Z]+\d+|\d+[a-zA-Z]+', '', text)
    return text.strip()

def fix_number_errors(text: str) -> str:
    """숫자/단위 오인식 교정"""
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
    if not video_id: 
        raise ValueError("YouTube URL 형식이 올바르지 않습니다.")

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

    if not segments: 
        raise SttFailedException("데이터가 없습니다.")
        
    transcript_text = structure_transcript(transcript_text)
    return _process_final_result(segments, transcript_text, pres_type, segments[-1]["end"] - segments[0]["start"])

def analyze(video_path: str, pres_type: str = "general", start_time: float = None, end_time: float = None, custom_corrections: dict = None, whisper_hints: str = WHISPER_HINT, **kwargs) -> dict:
    pres_type = kwargs.get("presentation_type", pres_type)
    
    # 경로 정규화 (절대 경로 변환)
    video_path = os.path.abspath(video_path)
    
    # f136 (video-only) 대응: 오디오 파일이 따로 있는 경우 탐색
    if ".f136.mp4" in video_path and not os.path.exists(video_path):
        audio_only_path = video_path.replace(".f136.mp4", ".f140.m4a")
        if os.path.exists(audio_only_path):
            logger.info(f"비디오 파일 없음. 오디오 전용 파일 발견: {audio_only_path}")
            video_path = audio_only_path # 오디오 파일로 대체하여 진행

    audio_path = extract_audio(video_path, start_time=start_time, end_time=end_time)
    try:
        stt_result = transcribe(audio_path, whisper_hints=whisper_hints)
        transcript_text = apply_correction_dict(clean_transcript(stt_result["text"]), custom_corrections)
        segments = stt_result["segments"]
        if not segments: 
            raise SttFailedException("음성이 인식되지 않았습니다.")
        
        total_sec = (end_time - start_time) if (start_time is not None and end_time is not None) else segments[-1]["end"]
        transcript_text = structure_transcript(transcript_text)
        return _process_final_result(segments, transcript_text, pres_type, total_sec)
    except Exception as e:
        import traceback
        print(f"[NLP analyze 오류 상세] {traceback.format_exc()}")
        raise e
    finally:
        if os.path.exists(audio_path): os.remove(audio_path)

def _process_final_result(segments: list, transcript_text: str, pres_type: str, total_sec: float) -> dict:
    total_min = total_sec / 60 if total_sec > 0 else 1
    filler_res = analyze_fillers(segments)
    spm_res    = analyze_spm(segments, total_min, pres_type)
    logic_res  = evaluate_logic(transcript_text, pres_type, filler_res["filler_count"], spm_res["spm"])
    style_res  = analyze_speech_style(transcript_text, segments)

    # 감정 키 매핑 및 정규화 (POSITIVE, SERIOUS, NEGATIVE)
    sentiment = logic_res.get("sentiment", "Neutral")
    emotion_map = {
        "Positive": "POSITIVE", "Neutral": "SERIOUS", "Serious": "SERIOUS", 
        "Negative": "NEGATIVE", "Confident": "POSITIVE"
    }
    norm_emotion = emotion_map.get(sentiment, "SERIOUS")

    return {
        "success": True,
        "filler_count": filler_res["filler_count"],
        "filler_rate": filler_res["filler_rate"],
        "filler_timeline": filler_res["filler_timeline"],
        "spm": spm_res["spm"],
        "wpm": spm_res["spm"],  # 호환성 위해 추가
        "spm_timeline": spm_res["spm_timeline"],
        "wpm_timeline": spm_res["spm_timeline"], # 호환성 위해 추가
        "logic_score": logic_res.get("logic_score", 70),
        "clarity_score": logic_res.get("clarity_score", 50),
        "appropriateness_score": logic_res.get("appropriateness_score", 50),
        "sentiment": sentiment,
        "nlp_emotion": sentiment, # stats_module_jang 호환
        "sentiment_score": logic_res.get("sentiment_score", 50),
        "emotion_category": norm_emotion,      # stats_module 호환
        "text_emotion_category": norm_emotion, # stats_module 호환
        "speech_style": style_res,
        "improved_script": logic_res.get("improved_script", []),
        "transcript": transcript_text,
        "ai_comment": logic_res.get("ai_comment", "분석이 완료되었습니다."),
        "corrections": logic_res.get("corrections", []),
        "intervals": _generate_nlp_intervals(segments, spm_res["spm_timeline"], filler_res["filler_timeline"]),
        "logic_breakdown": logic_res.get("logic_breakdown", {}),
        "clarity_breakdown": logic_res.get("clarity_breakdown", {}),
        "appropriateness_breakdown": logic_res.get("appropriateness_breakdown", {}),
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
    from moviepy import VideoFileClip, AudioFileClip
    video_path = os.path.abspath(video_path)
    temp_dir = "uploads/temp"
    os.makedirs(temp_dir, exist_ok=True)
    audio_path = os.path.join(temp_dir, f"{uuid.uuid4()}.wav")
    
    # 오디오 전용 파일(.m4a 등)인 경우 바로 추출
    if video_path.endswith((".m4a", ".mp3", ".wav")):
        with AudioFileClip(video_path) as audio:
            if start_time is not None or end_time is not None:
                audio = audio.subclipped(start_time or 0, end_time or audio.duration)
            audio.write_audiofile(audio_path, logger=None)
        return audio_path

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

def _split_transcript(transcript: str, chunk_size: int = 4000) -> list:
    """
    대본을 문장 단위로 분할하여 chunk_size 이내의 청크 리스트를 생성.
    마지막 청크가 500자 미만이면 직전 청크에 병합.
    """
    if not transcript:
        return []
    
    # 문장 종결 부호 기준으로 분할
    sentences = re.split(r'(?<=[.?!])\s+', transcript)
    chunks = []
    current_chunk = []
    current_len = 0
    
    for sentence in sentences:
        s_len = len(sentence)
        if current_len + s_len > chunk_size and current_chunk:
            chunks.append(" ".join(current_chunk))
            current_chunk = [sentence]
            current_len = s_len
        else:
            current_chunk.append(sentence)
            current_len += s_len
            
    if current_chunk:
        chunks.append(" ".join(current_chunk))
        
    # 마지막 청크가 500자 미만이고 청크가 여러 개인 경우 병합
    if len(chunks) > 1 and len(chunks[-1]) < 500:
        chunks[-2] += " " + chunks[-1]
        chunks.pop()
        
    return chunks

def _build_logic_prompt(pres_type_label: str, script: str) -> str:
    return f"""당신은 발표 전문 코치이자 감정 분석 전문가입니다.
발표 유형: {pres_type_label}

아래 발표 스크립트의 일부를 분석하여 논리적 완성도와 전달력을 평가해주세요.

스크립트:
{script}

반드시 아래 JSON 스키마를 엄격히 준수하세요:
{{
  "logic_score": 0~100 사이 정수 (논리 구조 점수),
  "clarity_score": 0~100 사이 정수 (명확성 점수),
  "appropriateness_score": 0~100 사이 정수 (적절성 점수),
  "sentiment": "Positive" | "Neutral" | "Serious" | "Confident" 중 하나,
  "sentiment_score": 0~100 사이 정수,
  "emotion_category": "POSITIVE" | "SERIOUS" | "NEGATIVE" 중 하나,
  "ai_comment": "3문장 이내의 구체적이고 실용적인 피드백. 강점과 개선점을 모두 언급하세요.",
  "logic_breakdown": {{
    "structure": "도입-본론-결론 구조의 완성도 평가",
    "coherence": "문장 간 연결성의 자연스러움 평가"
  }},
  "clarity_breakdown": {{
    "delivery": "전달력과 문장 표현의 명확성 평가",
    "vocabulary": "어휘 선택 및 표현의 다양성 평가"
  }},
  "appropriateness_breakdown": {{
    "audience": "청중에 맞춘 어조와 격식 수준 평가",
    "context": "발표 상황 및 주제에 대한 적합성 평가"
  }}
}}

출력 형식을 지키지 않고 부가적인 설명을 넣거나 JSON 구조를 변경할 경우 시스템 오류가 발생합니다. 반드시 JSON 스키마 그대로 출력하십시오.
"""

def _build_corrections_prompt(pres_type_label: str, script: str) -> str:
    return f"""당신은 발표 문장 교정 전문가입니다.
발표 유형: {pres_type_label}

아래 발표 스크립트를 보고, 문법 오류, 어색한 표현, 구어체 중 복잡한 문장, 또는 Whisper STT 오인식으로 보이는 부분을 수정할 대상을 선정하십시오.

스크립트:
{script}

반드시 아래 JSON 스키마를 엄격히 준수하세요:
{{
  "corrections": [
    {{
      "original": "원래 스크립트 문장 (Whisper STT 오인식 또는 구어체 어색함이 드러나는 한 문장)",
      "revised": "교정 제안 문장 (발표에 적합하고 매끄러운 격식 있는 문장으로 교정한 내용)",
      "reason": "교정 사유 (예: '~라고 발음이 오인식된 것으로 보여 격식 있는 용어로 변경함' 또는 '구어체 중언부언을 문맥에 맞게 축약 및 명확히 다듬음')"
    }}
  ]
}}

최대 5개까지의 문장을 선정하여 corrections에 포함하십시오.
교정할 문장이 없거나 발표 내용이 너무 짧은 경우 빈 배열 []로 설정하십시오.
부가 설명 없이 순수한 JSON 결과만 반환하십시오.
"""

def _is_invalid_repetition(text: str) -> bool:
    """
    무한 반복(Degeneration) 패턴이 감지되면 True를 반환합니다.
    """
    if not text:
        return False
    # 1. 1~3글자의 동일한 문자 패턴이 4회 이상 반복되는 경우 방어
    # 예: "ㅋ. ㅋ. ㅋ. ㅋ.", "음.. 음.. 음.. 음.."
    # 공백이나 온점 등이 있어도 매칭되도록 함
    import re
    pattern = r"(\b\w{1,3}\b)[\s.,?!~]*\1[\s.,?!~]*\1[\s.,?!~]*\1"
    if re.search(pattern, text):
        return True
    
    # 2. 문자의 연속 반복 (예: ㅋㅋㅋㅋㅋㅋㅋ)
    char_pattern = r"(.)\1{5,}"
    if re.search(char_pattern, text):
        return True
        
    return False

def _clean_repaired_logic_result(result: dict) -> dict:
    """
    json-repair에 의해 복구되거나 불안정하게 온 JSON 딕셔너리의 키를 
    기본 스키마에 맞게 정제하고, 중첩된 구조를 해제합니다.
    """
    if not isinstance(result, dict):
        return {}

    # 1. 2중 중첩된 구조 해제 (예: {"result": {...}} 또는 {"data": {...}})
    while len(result) == 1:
        first_key = list(result.keys())[0]
        if isinstance(result[first_key], dict):
            result = result[first_key]
        else:
            break

    # 2. 키 매핑 클렌징
    key_mappings = {
        "comment": "ai_comment",
        "feedback": "ai_comment",
        "logic": "logic_score",
        "clarity": "clarity_score",
        "appropriateness": "appropriateness_score",
        "sentiment_val": "sentiment_score"
    }
    
    cleaned = {}
    for k, v in result.items():
        mapped_key = key_mappings.get(k, k)
        cleaned[mapped_key] = v

    return cleaned

def _normalize_logic_result(result: dict, transcript: str) -> dict:
    """
    논리평가 결과를 정제하고 점수 범위 클램핑 및 최저값 보정을 처리합니다.
    """
    cleaned = _clean_repaired_logic_result(result)
    
    # 1. 점수 기본값 정의
    logic_score = cleaned.get("logic_score", 0)
    clarity_score = cleaned.get("clarity_score", 0)
    appropriateness_score = cleaned.get("appropriateness_score", 0)
    sentiment_score = cleaned.get("sentiment_score", 50)
    
    try: logic_score = int(logic_score)
    except: logic_score = 0
        
    try: clarity_score = int(clarity_score)
    except: clarity_score = 0
        
    try: appropriateness_score = int(appropriateness_score)
    except: appropriateness_score = 0
        
    try: sentiment_score = int(sentiment_score)
    except: sentiment_score = 50

    # 2. AI 코멘트 확인 및 점수 예외 폴백
    # 점수가 모두 0점이지만 ai_comment가 유효하게 존재한다면 최저 50점으로 보정
    ai_comment = cleaned.get("ai_comment", "").strip()
    
    has_valid_comment = (
        ai_comment and 
        len(ai_comment) > 10 and 
        "분석이 완료되었습니다" not in ai_comment and
        "네트워크 연결을 확인" not in ai_comment
    )
    
    if has_valid_comment:
        if logic_score == 0: logic_score = 50
        if clarity_score == 0: clarity_score = 50
        if appropriateness_score == 0: appropriateness_score = 50
    else:
        # ai_comment가 없으면 디폴트 코멘트 설정
        if not ai_comment:
            ai_comment = "분석이 완료되었습니다."
            
    # 3. 점수 클램핑 (0 ~ 100)
    logic_score = max(0, min(100, logic_score))
    clarity_score = max(0, min(100, clarity_score))
    appropriateness_score = max(0, min(100, appropriateness_score))
    sentiment_score = max(0, min(100, sentiment_score))
    
    # 4. 기타 기본값 보장
    cleaned["logic_score"] = logic_score
    cleaned["clarity_score"] = clarity_score
    cleaned["appropriateness_score"] = appropriateness_score
    cleaned["sentiment_score"] = sentiment_score
    cleaned["ai_comment"] = ai_comment
    
    if "sentiment" not in cleaned:
        cleaned["sentiment"] = "Neutral"
    if "emotion_category" not in cleaned:
        cleaned["emotion_category"] = "SERIOUS"
        
    if cleaned["emotion_category"] not in ("POSITIVE", "SERIOUS", "NEGATIVE"):
        cleaned["emotion_category"] = _classify_text_emotion(transcript)
        
    return cleaned

def _merge_chunk_results(chunk_results: list, transcript: str) -> dict:
    """
    여러 청크의 평가 결과를 평균 및 단락 연결을 통해 최종 결과로 합칩니다.
    """
    if not chunk_results:
        return {
            "logic_score": 70,
            "clarity_score": 50,
            "appropriateness_score": 50,
            "sentiment": "Neutral",
            "sentiment_score": 50,
            "emotion_category": "SERIOUS",
            "ai_comment": "분석이 완료되었습니다.",
            "logic_breakdown": {},
            "clarity_breakdown": {},
            "appropriateness_breakdown": {}
        }
        
    count = len(chunk_results)
    
    # 점수 평균 계산
    logic_sum = sum(r.get("logic_score", 70) for r in chunk_results)
    clarity_sum = sum(r.get("clarity_score", 50) for r in chunk_results)
    approp_sum = sum(r.get("appropriateness_score", 50) for r in chunk_results)
    sent_sum = sum(r.get("sentiment_score", 50) for r in chunk_results)
    
    # 코멘트 병합 (청크별로 문장이 이어지도록)
    comments = []
    for r in chunk_results:
        c = r.get("ai_comment", "").strip()
        if c and c not in comments:
            comments.append(c)
    
    merged_comment = " ".join(comments)
    if not merged_comment:
        merged_comment = "분석이 완료되었습니다."
        
    # 감정 카테고리 다수결
    from collections import Counter
    emotions = [r.get("emotion_category", "SERIOUS") for r in chunk_results]
    emotion_mode = Counter(emotions).most_common(1)[0][0]
    
    sentiments = [r.get("sentiment", "Neutral") for r in chunk_results]
    sentiment_mode = Counter(sentiments).most_common(1)[0][0]
    
    # 세부 브레이크다운 병합
    logic_breakdown = {}
    clarity_breakdown = {}
    appropriateness_breakdown = {}
    
    for r in chunk_results:
        if isinstance(r.get("logic_breakdown"), dict):
            logic_breakdown.update(r["logic_breakdown"])
        if isinstance(r.get("clarity_breakdown"), dict):
            clarity_breakdown.update(r["clarity_breakdown"])
        if isinstance(r.get("appropriateness_breakdown"), dict):
            appropriateness_breakdown.update(r["appropriateness_breakdown"])
            
    return {
        "logic_score": int(logic_sum / count),
        "clarity_score": int(clarity_sum / count),
        "appropriateness_score": int(approp_sum / count),
        "sentiment": sentiment_mode,
        "sentiment_score": int(sent_sum / count),
        "emotion_category": emotion_mode,
        "ai_comment": merged_comment,
        "logic_breakdown": logic_breakdown,
        "clarity_breakdown": clarity_breakdown,
        "appropriateness_breakdown": appropriateness_breakdown
    }

def evaluate_logic(transcript: str, pres_type: str, filler_count: int = 0, spm: int = 0) -> dict:
    """
    Gemini API로 논리흐름 평가 + AI 피드백 + 문장 교정을 수행한다.
    core/gemini_client.py의 call_json을 통일 사용.
    """
    print(f"[NLP] Gemini API 키 로드: {'OK' if GEMINI_API_KEY else 'MISSING'}")

    if GEMINI_API_KEY:
        try:
            from core.gemini_client import call_json, GEMINI_AVAILABLE
            from core.enums import PresentationType

            if not GEMINI_AVAILABLE:
                print("[NLP] Gemini 클라이언트 초기화 실패 — 폴백으로 전환")
                raise RuntimeError("Gemini 클라이언트 미사용 가능")

            # 1. 발표 유형 정규화
            mode = PresentationType.normalize(pres_type)

            # 2. 대본 청킹 (4000자 기준)
            chunks = _split_transcript(transcript)
            print(f"[NLP] transcript {len(transcript)}자 → {len(chunks)}청크로 분할 (Gemini 호출 {len(chunks)}회 예정)")

            chunk_results = []
            for i, chunk in enumerate(chunks):
                print(f"[NLP] 청크 {i + 1}/{len(chunks)} 평가 중 ({len(chunk)}자)")
                prompt = _build_logic_prompt(mode.label_ko, chunk)
                result = call_json(prompt)
                
                # 정제 및 정규화
                if result:
                    normalized = _normalize_logic_result(result, chunk)
                    chunk_results.append(normalized)
                else:
                    print(f"[NLP] 청크 {i + 1} 응답이 비어있어 폴백 값 적용")
                    chunk_results.append({
                        "logic_score": 70,
                        "clarity_score": 50,
                        "appropriateness_score": 50,
                        "sentiment": "Neutral",
                        "sentiment_score": 50,
                        "emotion_category": _classify_text_emotion(chunk),
                        "ai_comment": "발표 청크의 논리적 피드백을 구성하지 못했습니다.",
                        "logic_breakdown": {},
                        "clarity_breakdown": {},
                        "appropriateness_breakdown": {}
                    })

            # 3. 청크 결과 병합
            merged_result = _merge_chunk_results(chunk_results, transcript)

            # 4. corrections(문장 교정) 단일 호출 (최대 4000자만 사용)
            corrections_input = transcript[:4000]
            print(f"[NLP] corrections 단일 호출 진행 (입력 길이: {len(corrections_input)})")
            corr_prompt = _build_corrections_prompt(mode.label_ko, corrections_input)
            corr_res = call_json(corr_prompt)
            
            raw_corrections = []
            if corr_res and isinstance(corr_res, dict):
                cleaned_corr_res = _clean_repaired_logic_result(corr_res)
                raw_corrections = cleaned_corr_res.get("corrections", [])
                if not isinstance(raw_corrections, list):
                    raw_corrections = []

            # 무한 반복 오염 항목 필터링
            valid_corrections = []
            for item in raw_corrections:
                if not isinstance(item, dict):
                    continue
                orig = item.get("original", "")
                rev = item.get("revised", "")
                reason = item.get("reason", "")
                
                if _is_invalid_repetition(orig) or _is_invalid_repetition(rev) or _is_invalid_repetition(reason):
                    print(f"[NLP] 무한 반복 감지되어 교정 제안 제거: {repr(item)}")
                    continue
                
                valid_corrections.append({
                    "original": orig,
                    "revised": rev,
                    "reason": reason
                })

            merged_result["corrections"] = valid_corrections[:5]
            merged_result["improved_script"] = merged_result["corrections"]
            
            return merged_result

        except Exception as e:
            import traceback
            logger.warning(f"Gemini API 호출 실패: {e}")
            print(f"[NLP Gemini 오류] {e}")
            print(f"[Gemini API 오류 상세] {traceback.format_exc()}")

    # ── Gemini 호출 실패 시 폴백: 계산된 수치 기반 요약 코멘트 ──
    mode_label = {"WEBCAM": "WEBCAM", "STAGE": "STAGE"}.get(pres_type, pres_type)

    if spm == 0:
        speed_comment = "발화 속도를 측정할 수 없었습니다."
    elif 270 <= spm <= 350:
        speed_comment = "발화 속도가 적절합니다."
    elif spm < 270:
        speed_comment = "발화 속도가 다소 느립니다. 조금 더 빠르게 말해보세요."
    else:
        speed_comment = "발화 속도가 다소 빠릅니다. 조금 더 천천히 말해보세요."

    default_comment = (
        f"[{mode_label} 모드] 발화 속도 {spm} 음절/분, 추임새 {filler_count}회. "
        f"{speed_comment} "
        f"AI 상세 분석을 위해 네트워크 연결을 확인해주세요."
    )

    print(f"[NLP] Gemini 폴백 사용 — ai_comment: {default_comment[:80]}...")

    return {
        "logic_score": 70,
        "clarity_score": 50,
        "appropriateness_score": 50,
        "sentiment": "Neutral",
        "sentiment_score": 50,
        "emotion_category": _classify_text_emotion(transcript),
        "ai_comment": default_comment,
        "improved_script": [],
        "corrections": [],
        "logic_breakdown": {},
        "clarity_breakdown": {},
        "appropriateness_breakdown": {}
    }

def _generate_nlp_intervals(segments: list, spm_timeline: list, filler_timeline: list) -> list:
    return []

def _default_result(error_msg: str = "") -> dict:
    return {"success": False, "error": error_msg}
