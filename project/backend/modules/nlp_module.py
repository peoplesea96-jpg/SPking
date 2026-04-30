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

def evaluate_logic(transcript: str, pres_type: str, filler_count: int = 0, spm: int = 0) -> dict:
    """
    Gemini API로 논리흐름 평가 + AI 피드백 + 문장 교정을 수행한다.
    core/gemini_client.py의 call_json을 통일 사용.
    실패 시 계산된 수치 기반의 폴백 코멘트를 생성.
    """
    print(f"[NLP] Gemini API 키 로드: {'OK' if GEMINI_API_KEY else 'MISSING'}")

    if GEMINI_API_KEY:
        try:
            from core.gemini_client import call_json, GEMINI_AVAILABLE

            if not GEMINI_AVAILABLE:
                print("[NLP] Gemini 클라이언트 초기화 실패 — 폴백으로 전환")
                raise RuntimeError("Gemini 클라이언트 미사용 가능")

            pres_label = {
                "interview": "면접", "academic": "학술",
                "sales": "영업", "general": "일반",
                "WEBCAM": "웹캠 발표", "STAGE": "무대 발표"
            }

            prompt = f"""당신은 발표 전문 코치이자 감정 분석 전문가입니다.
발표 유형: {pres_label.get(pres_type, '일반')}

아래 발표 스크립트를 분석해주세요.

스크립트:
{transcript[:4000]}

반드시 아래 JSON 스키마를 엄격히 준수하세요:
{{
  "logic_score": 0~100 사이 정수 (논리 구조 점수),
  "clarity_score": 0~100 사이 정수 (명확성 점수),
  "appropriateness_score": 0~100 사이 정수 (적절성 점수),
  "sentiment": "Positive" | "Neutral" | "Serious" | "Confident" 중 하나,
  "sentiment_score": 0~100 사이 정수,
  "emotion_category": "POSITIVE" | "SERIOUS" | "NEGATIVE" 중 하나,
  "ai_comment": "3문장 이내의 구체적이고 실용적인 피드백. 강점과 개선점을 모두 언급하세요.",
  "corrections": [
    {{"original": "교정 전 문장", "revised": "교정 후 문장", "reason": "교정 사유"}}
  ]
}}

corrections에는 문법 오류, 어색한 표현, 발음 오인식으로 보이는 부분을 최대 5개까지 포함하세요.
교정할 내용이 없으면 빈 배열 []로 응답하세요."""

            print(f"[NLP] Gemini 논리평가 호출 중... (transcript 길이: {len(transcript)})")
            result = call_json(prompt)

            if not result:
                print("[NLP] Gemini 응답이 빈 dict — 폴백으로 전환")
                raise RuntimeError("Gemini 응답 비어있음")

            # 점수 범위 클램핑 및 기본값 보장
            result["logic_score"]           = max(0, min(100, int(result.get("logic_score", 70))))
            result["clarity_score"]         = max(0, min(100, int(result.get("clarity_score", 50))))
            result["appropriateness_score"] = max(0, min(100, int(result.get("appropriateness_score", 50))))
            result["sentiment_score"]       = max(0, min(100, int(result.get("sentiment_score", 50))))

            result.setdefault("sentiment", "Neutral")
            result.setdefault("emotion_category", "SERIOUS")
            result.setdefault("ai_comment", "분석이 완료되었습니다.")
            result.setdefault("corrections", [])
            result.setdefault("improved_script", result.get("corrections", []))

            # emotion_category 유효성 검증
            if result["emotion_category"] not in ("POSITIVE", "SERIOUS", "NEGATIVE"):
                result["emotion_category"] = _classify_text_emotion(transcript)

            print(f"[NLP] Gemini 평가 성공 (논리: {result['logic_score']}, "
                  f"감정: {result['emotion_category']}, "
                  f"ai_comment 길이: {len(result.get('ai_comment', ''))}, "
                  f"corrections 수: {len(result.get('corrections', []))})")
            return result

        except Exception as e:
            import traceback
            logger.warning(f"Gemini API 호출 실패: {e}")
            print(f"[NLP Gemini 오류] {e}")
            print(f"[Gemini API 오류 상세] {traceback.format_exc()}")

    # ── Gemini 호출 실패 시 폴백: 계산된 수치 기반 요약 코멘트 ──
    mode_label = {"WEBCAM": "WEBCAM", "STAGE": "STAGE"}.get(pres_type, pres_type)

    # SPM 기반 속도 판단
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
    }

def _generate_nlp_intervals(segments: list, spm_timeline: list, filler_timeline: list) -> list:
    return []

def _default_result(error_msg: str = "") -> dict:
    return {"success": False, "error": error_msg}
