"""
NLP 분석 모듈
영상에서 오디오를 추출하고, 청크 기반 STT + Gemini 논리흐름 평가 수행

변경 이력 (2026-04-21):
- SttFailedException 도입 — API 키 있음 + 실제 호출 실패 시 Mock 은폐 금지
- 3단계 재시도:
    1차: 원본 오디오 그대로 전송
    2차: 120초 청크로 분할 후 순차 병합  (청크별 2회 재시도)
    3차: 전체 실패 → SttFailedException raise
- 청크 실패율 20% 초과 시 전체 실패 판정
- 청크 타임스탬프 오프셋 보정
- exponential backoff (1s, 3s) 적용
- Mock 모드(API 키 없음)는 개발 편의상 유지
"""
import os
import json
import re
import time
import tempfile
from uuid import uuid4
from typing import List, Dict, Any, Optional

# ── moviepy 2.x 호환 import ────────────────────────────────
MOVIEPY_AVAILABLE = False
VideoFileClip = None

try:
    from moviepy import VideoFileClip as _VFC
    VideoFileClip = _VFC
    MOVIEPY_AVAILABLE = True
    print("[NLP] moviepy 로드 성공")
except ImportError:
    try:
        from moviepy.editor import VideoFileClip as _VFC
        VideoFileClip = _VFC
        MOVIEPY_AVAILABLE = True
        print("[NLP] moviepy 로드 성공 (editor 경로)")
    except ImportError:
        print("[NLP] ⚠ moviepy 미설치 — Mock 모드로 동작")

# ── pydub (오디오 청킹) ─────────────────────────────────────
PYDUB_AVAILABLE = False
try:
    from pydub import AudioSegment
    PYDUB_AVAILABLE = True
    print("[NLP] pydub 로드 성공")
except ImportError:
    print("[NLP] ❌ CRITICAL: pydub 미설치 - 오디오 청킹 비활성화됨! ffmpeg와 pydub이 필요합니다. 폴백 모드(원본 전송)로 동작합니다.")

# ── Gemini 공용 클라이언트 ──────────────────────────────────
from core.gemini_client import call_audio, GEMINI_AVAILABLE

# 발표 유형별 WPM 기준
WPM_BASELINE = {
    "interview": (180, 240),
    "academic":  (150, 200),
    "sales":     (200, 280),
    "general":   (160, 230),
}

# 추임새 목록
FILLER_WORDS = [
    "어", "음", "그", "저", "뭐", "아",
    "이제", "그냥", "약간", "사실", "뭔가"
]

# ── 감정 키워드 (팀 컨벤션 표준) ────────────────────────────
_POSITIVE_KW = ["확신", "자신", "열정", "기쁨", "성공", "희망", "가능", "감사",
                "좋은", "훌륭", "긍정", "활기", "자랑", "행복", "도움", "혁신"]
_NEGATIVE_KW = ["걱정", "불안", "우려", "실패", "어렵", "힘들", "부족",
                "미흡", "안타깝", "위기", "문제", "한계", "나쁜"]

# STT 청크 길이 설정
_CHUNK_SEC_STAGE2 = 120   # 2차 시도: 120초 단위
_CHUNK_SEC_STAGE3 = 60    # (향후 확장용)
_MAX_FAIL_RATIO   = 0.20  # 청크 실패율 한계
STT_COMPLETENESS_THRESHOLD = 0.6  # STT 단어 수 완전성 기준

# ============================================================
# 커스텀 예외
# ============================================================

class SttFailedException(Exception):
    """API 키가 있음에도 STT 최종 실패했을 때 발생"""
    pass


# ============================================================
# 감정 분류 (팀 컨벤션)
# ============================================================

def _classify_text_emotion(text: str) -> str:
    """텍스트 감정 카테고리 → POSITIVE / SERIOUS / NEGATIVE"""
    if not text:
        return "SERIOUS"
    pos = sum(1 for w in _POSITIVE_KW if w in text)
    neg = sum(1 for w in _NEGATIVE_KW if w in text)
    if pos > neg:
        return "POSITIVE"
    if neg > pos:
        return "NEGATIVE"
    return "SERIOUS"


# ============================================================
# 공개 메인 함수
# ============================================================

def analyze(video_path: str, pres_type: str) -> Dict[str, Any]:
    """
    메인 함수. 영상에서 오디오를 추출하고 전체 NLP 분석을 수행한다.
    SttFailedException: API 키 있음 + STT 최종 실패 시 raise (Mock 금지)
    """
    audio_path = None
    try:
        print("[NLP] NLP 분석 중...")

        # 1. 오디오 추출
        audio_path = _extract_audio(video_path)
        if not audio_path:
            raise ValueError("오디오 추출 실패")

        print(f"[NLP] 오디오 추출 완료: {audio_path}")

        # 2. 영상 길이 사전 계산 및 STT (3단계 재시도)
        duration = _get_duration(video_path, [])
        if duration <= 0 and PYDUB_AVAILABLE and audio_path:
            try:
                audio = AudioSegment.from_file(audio_path)
                duration = len(audio) / 1000.0
            except Exception:
                pass

        transcription = _transcribe_with_retry(audio_path, duration)
        transcript    = transcription.get("transcript", "")
        words         = transcription.get("words", [])
        is_incomplete = transcription.get("is_incomplete", False)

        print(f"[NLP] STT 완료 ({len(words)}개 단어)")

        # 3. 영상 길이 최종 확정
        if duration <= 0:
            duration = _get_duration(video_path, words)

        # 4. 추임새 분석
        filler_result = _analyze_fillers(words)
        print(f"[NLP] 추임새 분석 완료 (개수: {filler_result['filler_count']})")

        # 5. WPM 분석
        wpm_result = _analyze_wpm(words, duration, pres_type)
        print(f"[NLP] WPM 분석 완료 (평균: {wpm_result['wpm']})")

        # 6. 논리흐름 평가
        logic_result = _evaluate_logic(transcript, pres_type)
        if is_incomplete:
            logic_result["ai_comment"] = "⚠ 일부 구간의 음성이 분석되지 않았을 수 있습니다. " + logic_result.get("ai_comment", "")
        print(f"[NLP] 논리흐름 평가 완료 (점수: {logic_result['logic_score']})")

        # 7. 감정 분류
        text_emotion_category = logic_result.get(
            "emotion_category", _classify_text_emotion(transcript)
        )

        return {
            "filler_count":          filler_result["filler_count"],
            "filler_rate":           filler_result["filler_rate"],
            "filler_timeline":       filler_result["filler_timeline"],
            "wpm":                   wpm_result["wpm"],
            "wpm_score":             wpm_result["wpm_score"],
            "wpm_timeline":          wpm_result["wpm_timeline"],
            "logic_score":           logic_result["logic_score"],
            "clarity_score":         logic_result.get("clarity_score", 50),
            "appropriateness_score": logic_result.get("appropriateness_score", 50),
            "sentiment":             logic_result.get("sentiment", "Neutral"),
            "sentiment_score":       logic_result.get("sentiment_score", 50),
            "text_emotion_category": text_emotion_category,
            "emotion_category":      text_emotion_category,
            "transcript":            transcript,
            "ai_comment":            logic_result["ai_comment"],
            "corrections":           logic_result["corrections"],
        }

    except SttFailedException:
        raise  # 상위(analysis.py)로 그대로 전파

    except Exception as e:
        print(f"❌ NLP 분석 중 오류: {str(e)}")
        return {
            "filler_count": 0, "filler_rate": 0.0, "filler_timeline": [],
            "wpm": 150, "wpm_score": 70, "wpm_timeline": [],
            "logic_score": 65, "clarity_score": 50, "appropriateness_score": 50,
            "sentiment": "Neutral", "sentiment_score": 50,
            "text_emotion_category": "SERIOUS", "emotion_category": "SERIOUS",
            "transcript": "",
            "ai_comment": "분석 중 오류가 발생했습니다.", "corrections": [],
        }

    finally:
        if audio_path:
            _cleanup_audio(audio_path)


# ============================================================
# STT — 3단계 재시도
# ============================================================

# Mock STT 결과 (API 키 없을 때 개발 편의용)
_MOCK_STT = {
    "transcript": "안녕하세요. 오늘 발표 주제는 AI 기술의 발전입니다. 최근 AI 기술이 빠르게 발전하고 있습니다.",
    "words": [
        {"word": "안녕하세요", "start": 0.0},
        {"word": "오늘",      "start": 0.5},
        {"word": "발표",      "start": 1.0},
        {"word": "주제는",    "start": 1.5},
        {"word": "AI",       "start": 2.0},
        {"word": "기술의",   "start": 2.5},
        {"word": "발전입니다", "start": 3.0},
    ]
}

_STT_PROMPT = """이 오디오는 한국어 발표 녹음입니다.
발화 내용 전체를 전사하고, 각 단어의 시작 시간(초)을 포함해서
반드시 아래 JSON 형식으로만 응답하세요. 다른 텍스트는 포함하지 마세요.
{
  "transcript": "전체 발화 텍스트",
  "words": [{"word": "단어", "start": 0.0}]
}"""


def _transcribe_with_retry(audio_path: str, duration: float) -> Dict[str, Any]:
    """
    3단계 STT 재시도 전략.

    1차: 원본 오디오 그대로 Gemini 전송
    2차: 120초 청크로 분할 + 병합 (청크별 2회 재시도)
    3차: SttFailedException raise (API 키 있는 경우)
         API 키 없는 경우에만 Mock 반환

    exponential backoff: 1차→2차 1초, 2차→3차 3초 대기
    """
    # ── API 키 없음 → 개발용 Mock ─────────────────────────────
    if not GEMINI_AVAILABLE:
        print("[NLP] Gemini API 미설정 → Mock STT 반환 (개발 모드)")
        return _MOCK_STT

    # ── 1차 시도: 원본 오디오 전송 ───────────────────────────
    print("[NLP] STT 1차 시도: 원본 오디오...")
    try:
        result = call_audio(audio_path, _STT_PROMPT)
        if result and result.get("words"):
            actual_words = len(result["words"])
            expected = int(duration * 2)
            if expected > 0:
                ratio = actual_words / expected
                if ratio < STT_COMPLETENESS_THRESHOLD:
                    print(f"[NLP] ⚠ STT 결과 불완전 ({actual_words}/{expected} 예상, {ratio*100:.1f}%) → 청킹 재시도")
                else:
                    print(f"[NLP] STT 완전성 검증 통과 ({actual_words}/{expected}, {ratio*100:.1f}%)")
                    return result
            else:
                print(f"[NLP] 1차 STT 성공 ({actual_words}개 단어)")
                return result
    except Exception as e:
        print(f"[NLP] 1차 STT 실패: {e}")

    # 1차→2차 backoff
    print("[NLP] 1초 대기 후 2차 시도 (청크 분할)...")
    time.sleep(1)

    # ── 2차 시도: 120초 청크 병합 ────────────────────────────
    if PYDUB_AVAILABLE:
        print(f"[NLP] STT 2차 시도: {_CHUNK_SEC_STAGE2}초 단위 청크 분할...")
        try:
            result = _transcribe_chunked(audio_path, chunk_sec=_CHUNK_SEC_STAGE2)
            if result and result.get("words"):
                actual_words = len(result["words"])
                expected = int(duration * 2)
                if expected > 0:
                    ratio = actual_words / expected
                    if ratio < STT_COMPLETENESS_THRESHOLD:
                        print(f"[NLP] ⚠ 2차 청킹 결과도 불완전 ({actual_words}/{expected} 예상, {ratio*100:.1f}%)")
                        result["is_incomplete"] = True
                    else:
                        print(f"[NLP] STT 완전성 검증 통과 ({actual_words}/{expected}, {ratio*100:.1f}%)")
                else:
                    print(f"[NLP] 2차 STT 성공 ({actual_words}개 단어)")
                
                return result
        except SttFailedException:
            pass  # 청크 실패율 초과 → 3차로
        except Exception as e:
            print(f"[NLP] 2차 STT 실패: {e}")
    else:
        print("[NLP] pydub 미설치 — 청크 분할 불가, 3차로 진행")

    # 2차→3차 backoff
    print("[NLP] 3초 대기 후 최종 실패 처리...")
    time.sleep(3)

    # ── 3차: 최종 실패 ───────────────────────────────────────
    raise SttFailedException(
        "STT 최종 실패: 원본 전송 및 청크 분할 모두 실패했습니다. "
        "영상을 15분 이내로 줄이거나 다시 시도해주세요."
    )


def _transcribe_chunked(audio_path: str, chunk_sec: int) -> Dict[str, Any]:
    """
    오디오를 chunk_sec 단위로 분할하여 각 청크를 Gemini로 전송하고
    결과를 시간순으로 병합한다.

    청크별 재시도: 2회
    청크 실패율 > 20%: SttFailedException raise
    """
    audio = AudioSegment.from_file(audio_path)
    total_ms  = len(audio)
    chunk_ms  = chunk_sec * 1000
    n_chunks  = (total_ms + chunk_ms - 1) // chunk_ms

    print(f"[NLP] 총 길이 {total_ms/1000:.0f}초 → {n_chunks}개 청크")

    all_words    : List[Dict] = []
    all_texts    : List[str]  = []
    failed_chunks: int        = 0
    tmp_files    : List[str]  = []

    try:
        for i in range(n_chunks):
            start_ms   = i * chunk_ms
            end_ms     = min(start_ms + chunk_ms, total_ms)
            offset_sec = start_ms / 1000.0

            chunk_audio = audio[start_ms:end_ms]

            # 청크를 임시 WAV 파일로 저장
            tmp_path = os.path.join(tempfile.gettempdir(), f"chunk_{uuid4()}.wav")
            chunk_audio.export(tmp_path, format="wav")
            tmp_files.append(tmp_path)

            # 청크별 2회 재시도
            chunk_result = None
            for attempt in range(2):
                try:
                    print(f"[NLP] 청크 {i+1}/{n_chunks} 전송 (시작: {offset_sec:.0f}s, 시도: {attempt+1})")
                    res = call_audio(tmp_path, _STT_PROMPT)
                    if res and res.get("words"):
                        chunk_result = res
                        break
                except Exception as e:
                    print(f"[NLP] 청크 {i+1} 시도 {attempt+1} 실패: {e}")
                    if attempt == 0:
                        time.sleep(1)

            if chunk_result is None:
                print(f"[NLP] ⚠ 청크 {i+1}/{n_chunks} 최종 실패 — skip")
                failed_chunks += 1
            else:
                # 타임스탬프 오프셋 보정
                for w in chunk_result.get("words", []):
                    w["start"] = float(w.get("start", 0.0)) + offset_sec
                    all_words.append(w)
                if chunk_result.get("transcript"):
                    all_texts.append(chunk_result["transcript"])

            # ── Gemini API rate limit 방지: 청크 전송 사이 대기 ──
            if i < n_chunks - 1:
                time.sleep(0.5)

        # 실패율 검사
        fail_ratio = failed_chunks / n_chunks if n_chunks > 0 else 1.0
        if fail_ratio > _MAX_FAIL_RATIO:
            raise SttFailedException(
                f"STT 청크 실패율 {fail_ratio:.0%} > {_MAX_FAIL_RATIO:.0%} 한계 초과"
            )

        # 단어 시간순 정렬
        all_words.sort(key=lambda w: w.get("start", 0.0))

        return {
            "transcript": " ".join(all_texts),
            "words":      all_words,
        }

    finally:
        # 임시 청크 파일 정리
        for f in tmp_files:
            try:
                if os.path.exists(f):
                    os.remove(f)
            except Exception:
                pass


# ============================================================
# 내부 헬퍼 함수들
# ============================================================

def _get_duration(video_path: str, words: List[Dict]) -> float:
    """영상 길이(초)를 반환한다. 실패 시 단어 수 기반 추정값 반환."""
    if MOVIEPY_AVAILABLE and VideoFileClip:
        try:
            video    = VideoFileClip(video_path)
            duration = video.duration
            video.close()
            return duration
        except Exception:
            pass
    return len(words) / 2.5


def _extract_audio(video_path: str) -> Optional[str]:
    """moviepy로 영상에서 오디오를 WAV 형식으로 추출한다."""
    try:
        if not MOVIEPY_AVAILABLE or VideoFileClip is None:
            print("[NLP] moviepy 미설치 — 오디오 추출 불가")
            return None

        print("[NLP] 오디오 추출 중...")

        video = VideoFileClip(video_path)

        if video.audio is None:
            print("[NLP] 영상에 오디오 없음")
            video.close()
            return None

        temp_dir   = tempfile.gettempdir()
        audio_path = os.path.join(temp_dir, f"audio_{uuid4()}.wav")

        video.audio.write_audiofile(audio_path, logger=None)
        video.close()

        print(f"[NLP] 오디오 추출 완료: {audio_path}")
        return audio_path

    except Exception as e:
        print(f"❌ 오디오 추출 중 오류: {str(e)}")
        return None


def _analyze_fillers(words: List[Dict]) -> Dict[str, Any]:
    """추임새를 탐지하고 분석한다."""
    try:
        filler_timeline = []
        filler_count    = 0

        for i, word_obj in enumerate(words):
            word = word_obj.get("word", "").strip()
            if word in FILLER_WORDS:
                filler_count += 1
                start_time = float(word_obj.get("start", 0.0))
                end_time   = float(
                    words[i + 1].get("start", start_time + 0.5)
                    if i + 1 < len(words) else start_time + 0.5
                )
                filler_timeline.append({
                    "word":       word,
                    "timestamp":  start_time,
                    "start_time": start_time,
                    "end_time":   end_time,
                })

        total_words = len(words)
        filler_rate = round(filler_count / total_words * 100, 1) if total_words > 0 else 0.0

        print(f"[NLP] 추임새 분석 완료 (개수: {filler_count}, 비율: {filler_rate}%)")
        return {
            "filler_count":    filler_count,
            "filler_rate":     filler_rate,
            "filler_timeline": filler_timeline,
        }

    except Exception as e:
        print(f"❌ 추임새 분석 중 오류: {str(e)}")
        return {"filler_count": 0, "filler_rate": 0.0, "filler_timeline": []}


def _analyze_wpm(words: List[Dict], duration: float, pres_type: str) -> Dict[str, Any]:
    """WPM을 계산하고 30초 단위 타임라인을 생성한다."""
    try:
        if duration <= 0:
            return {"wpm": 150, "wpm_score": 70, "wpm_timeline": []}

        # 타임스탬프 등 문자열("12.5")이 섞여 들어올 경우를 대비해 float() 캐스팅
        valid_words = []
        for w in words:
            try:
                start_val = float(w.get("start", w.get("start_time", 0)))
                # end_time 필요 시 같이 처리 가능
                if "end_time" in w:
                    w["end_time"] = float(w["end_time"])
                w["start"] = start_val
                valid_words.append(w)
            except (ValueError, TypeError):
                continue

        words = valid_words

        total_wpm        = (len(words) / duration) * 60
        baseline         = WPM_BASELINE.get(pres_type, WPM_BASELINE["general"])
        min_wpm, max_wpm = baseline

        if total_wpm < min_wpm:
            wpm_score = int((total_wpm / min_wpm) * 50)
        elif total_wpm <= max_wpm:
            wpm_score = int(50 + ((total_wpm - min_wpm) / max(max_wpm - min_wpm, 1)) * 50)
        else:
            wpm_score = min(100, int(50 + 50 * (max_wpm / total_wpm)))

        wpm_score    = max(0, min(100, wpm_score))
        wpm_timeline = []

        for i in range(0, int(duration), 30):
            seg_words = [w for w in words if i <= w.get("start", 0) < i + 30]
            seg_wpm   = int((len(seg_words) / 30) * 60)
            wpm_timeline.append({"time": float(i), "wpm": seg_wpm})

        print(f"[NLP] WPM 분석 완료 (평균: {int(total_wpm)}, 점수: {wpm_score})")
        return {"wpm": int(total_wpm), "wpm_score": wpm_score, "wpm_timeline": wpm_timeline}

    except Exception as e:
        print(f"❌ WPM 계산 실패 → 기본값 사용 (원인: {str(e)})")
        return {"wpm": 150, "wpm_score": 70, "wpm_timeline": []}


def _rule_based_logic(transcript: str, pres_type: str) -> Dict[str, Any]:
    """Gemini 미사용 시 규칙 기반 로직 평가 fallback."""
    emotion_category = _classify_text_emotion(transcript)
    return {
        "logic_score":            70,
        "clarity_score":          50,
        "appropriateness_score":  50,
        "sentiment":              "Neutral",
        "sentiment_score":        50,
        "emotion_category":       emotion_category,
        "ai_comment":             "Gemini API 키를 설정하면 실제 피드백을 받을 수 있습니다.",
        "corrections":            [],
    }


def _evaluate_logic(transcript: str, pres_type: str) -> Dict[str, Any]:
    """Gemini로 논리흐름을 평가한다. API 키 없으면 규칙 기반 fallback."""
    if not GEMINI_AVAILABLE or not transcript:
        print("[NLP] Gemini API 미설정 — 규칙 기반 fallback")
        return _rule_based_logic(transcript, pres_type)

    try:
        from core.gemini_client import call_json

        print("[NLP] 논리흐름 및 감정 평가 중 (Gemini)...")

        pres_label = {"interview": "면접", "academic": "학술", "sales": "영업", "general": "일반"}

        prompt = f"""당신은 발표 전문 코치이자 감정 분석 전문가입니다.
발표 유형: {pres_label.get(pres_type, '일반')}

아래 발표 스크립트를 분석해주세요.

스크립트:
{transcript}

반드시 아래 JSON 스키마를 엄격히 준수하세요:
{{
  "logic_score": 0~100 사이 정수,
  "clarity_score": 0~100 사이 정수,
  "appropriateness_score": 0~100 사이 정수,
  "sentiment": "Positive" | "Neutral" | "Serious" | "Confident" 중 하나,
  "sentiment_score": 0~100 사이 정수,
  "emotion_category": "POSITIVE" | "SERIOUS" | "NEGATIVE" 중 하나,
  "ai_comment": "3문장 이내 구체적 피드백",
  "corrections": [
    {{"original": "교정 전 문장", "revised": "교정 후 문장"}}
  ]
}}"""

        result = call_json(prompt)

        if not result:
            return _rule_based_logic(transcript, pres_type)

        result["logic_score"]           = max(0, min(100, int(result.get("logic_score", 70))))
        result["clarity_score"]         = max(0, min(100, int(result.get("clarity_score", 50))))
        result["appropriateness_score"] = max(0, min(100, int(result.get("appropriateness_score", 50))))
        result["sentiment_score"]       = max(0, min(100, int(result.get("sentiment_score", 50))))

        result.setdefault("emotion_category",      "SERIOUS")
        result.setdefault("clarity_score",         50)
        result.setdefault("appropriateness_score", 50)
        result.setdefault("sentiment_score",       50)
        result.setdefault("corrections",           [])

        if result["emotion_category"] not in ("POSITIVE", "SERIOUS", "NEGATIVE"):
            result["emotion_category"] = _classify_text_emotion(transcript)

        print(f"[NLP] 평가 완료 (논리: {result['logic_score']}, 감정: {result['emotion_category']})")
        return result

    except Exception as e:
        print(f"[NLP] Gemini 평가 오류 — 규칙 기반 fallback: {e}")
        return _rule_based_logic(transcript, pres_type)


def _cleanup_audio(audio_path: str):
    """임시 오디오 파일을 삭제한다."""
    try:
        if audio_path and os.path.exists(audio_path):
            os.remove(audio_path)
            print(f"[NLP] 임시 파일 삭제: {audio_path}")
    except Exception as e:
        print(f"⚠ 임시 파일 삭제 실패: {str(e)}")