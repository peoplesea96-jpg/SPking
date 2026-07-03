"""
Gemini API 공용 클라이언트
모든 Gemini 호출은 이 파일의 함수만 사용한다.

변경 이력 (2026-04-21):
- max_output_tokens=8192 명시로 토큰 잘림 방지
- temperature=0.0 고정 (결정론적 JSON 출력)
- JSON 파싱 실패 시 json-repair로 1회 복구 시도
- 복구도 실패하면 예외를 상위로 전파 (Mock 은폐 금지)
"""
import os
import json

# 환경변수에서 직접 읽기
GEMINI_API_KEY     = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL_FLASH = os.getenv("GEMINI_MODEL_FLASH", "gemini-2.5-flash")
GEMINI_MODEL_PRO   = os.getenv("GEMINI_MODEL_PRO",   "gemini-1.5-pro")

# ── 새 SDK import ──────────────────────────────────────────
GEMINI_AVAILABLE = False
_client          = None

try:
    from google import genai
    from google.genai import types

    if GEMINI_API_KEY:
        _client          = genai.Client(api_key=GEMINI_API_KEY)
        GEMINI_AVAILABLE = True
        print("[Gemini] 클라이언트 초기화 성공")
    else:
        print("[Gemini] ⚠ API 키 없음 — Mock 모드로 동작")

except ImportError:
    print("[Gemini] ⚠ google-genai 미설치 — Mock 모드로 동작")


# ── json-repair import (선택적) ─────────────────────────────
try:
    from json_repair import repair_json as _repair_json
    JSON_REPAIR_AVAILABLE = True
except ImportError:
    JSON_REPAIR_AVAILABLE = False
    print("[Gemini] ⚠ json-repair 미설치 — 복구 기능 비활성")


def _parse_json_robust(text: str) -> dict:
    """
    JSON 파싱을 2단계로 시도한다.
    1차: 표준 json.loads (strip만 적용)
    2차: json-repair로 잘린/손상된 JSON 복구 시도
    복구도 실패하면 ValueError를 상위로 전파.
    """
    text = text.strip()

    # 1차 시도: 표준 파싱
    try:
        return json.loads(text)
    except json.JSONDecodeError as e:
        first_error = e

    # 2차 시도: json-repair
    if JSON_REPAIR_AVAILABLE:
        try:
            repaired = _repair_json(text, return_objects=True)
            if isinstance(repaired, dict):
                print("[Gemini] [JSON 손상 감지] -> json-repair로 복구 성공")
                return repaired
        except Exception:
            pass

    # 모두 실패 → 상위로 전파
    raise ValueError(
        f"[Gemini] JSON 파싱 실패 (json-repair 복구도 불가): {first_error}"
    )


def call_json(prompt: str, use_pro: bool = False) -> dict:
    """
    Gemini에게 프롬프트를 보내고 JSON dict를 반환한다.
    API 키 없거나 실패 시 빈 dict 반환.
    파싱 실패는 ValueError로 상위 전파.
    """
    if not GEMINI_AVAILABLE or _client is None:
        return {}

    model = GEMINI_MODEL_PRO if use_pro else GEMINI_MODEL_FLASH

    try:
        response = _client.models.generate_content(
            model=model,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                max_output_tokens=8192,
                temperature=0.0,
            ),
        )
        return _parse_json_robust(response.text)

    except ValueError:
        raise  # JSON 파싱 실패는 그대로 전파
    except Exception as e:
        print(f"[Gemini/텍스트] 오류: {e}")
        return {}


def call_audio(audio_path: str, prompt: str) -> dict:
    """
    오디오 파일을 Gemini 멀티모달로 분석한다.
    실패 시 빈 dict 반환. 파싱 실패는 ValueError로 상위 전파.
    """
    if not GEMINI_AVAILABLE or _client is None:
        return {}

    try:
        with open(audio_path, "rb") as f:
            audio_bytes = f.read()

        response = _client.models.generate_content(
            model=GEMINI_MODEL_FLASH,
            contents=[
                types.Part.from_bytes(
                    data=audio_bytes,
                    mime_type="audio/wav",
                ),
                prompt,
            ],
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                max_output_tokens=8192,
                temperature=0.0,
            ),
        )
        return _parse_json_robust(response.text)

    except ValueError:
        raise  # JSON 파싱 실패는 그대로 전파
    except Exception as e:
        print(f"[Gemini/오디오] 오류: {e}")
        raise  # 호출 실패도 상위로 전파 (청크 재시도 로직이 처리)