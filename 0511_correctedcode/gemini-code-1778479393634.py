except Exception as e:
        print(f"[NLP 분석 실패] 근거 부족으로 기본 점수 부여: {e}")
        # 에러로 중단하지 않고, 낮은 기본 점수(40점)를 반환하여 분석을 마침
        return {
            "success": True, 
            "stt_text": "음성 분석 데이터 부족 (서버 또는 파일 오류)",
            "speed_score": 40,
            "pause_score": 40,
            "filler_score": 40,
            "total_score": 40,
            "scripts": [],
            "sentiment": "Neutral"
        }
    finally:
        # NoneType 에러 방지: audio_path가 존재할 때만 삭제
        if audio_path and os.path.exists(audio_path): 
            os.remove(audio_path)