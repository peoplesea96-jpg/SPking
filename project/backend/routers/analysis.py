"""
분석 실행 라우터
"""
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.orm import Session
import os
import concurrent.futures
import time

from db import get_db
from models.schema import User, Presentation, AnalysisResult
from core.security import get_current_user
from modules import cv_module, nlp_module, stats_module
from modules.nlp_module import SttFailedException

router = APIRouter(prefix="/analyze", tags=["analyze"])


@router.post("/{presentation_id}")
async def analyze_presentation(
    presentation_id: int,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """발표 분석 시작"""
    try:
        presentation = db.query(Presentation).filter(
            Presentation.id == presentation_id
        ).first()

        if not presentation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="발표를 찾을 수 없습니다."
            )

        if presentation.user_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="이 발표에 대한 접근 권한이 없습니다."
            )

        presentation.status = "analyzing"
        db.commit()

        background_tasks.add_task(run_full_analysis, presentation_id, db)

        return {"status": "analyzing", "message": "분석이 시작되었습니다."}

    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"분석 시작 중 오류가 발생했습니다: {str(e)}"
        )


def run_full_analysis(presentation_id: int, db: Session):
    """
    백그라운드에서 전체 분석을 실행하는 함수.

    SttFailedException 발생 시:
      - Presentation.status = "stt_failed"
      - AnalysisResult에 error_message 저장 (나머지 CV/STAT 결과는 보존)
    일반 Exception:
      - Presentation.status = "error"
    """
    presentation = None
    try:
        print(f"[분석] 발표 {presentation_id} 분석 시작")

        presentation = db.query(Presentation).filter(
            Presentation.id == presentation_id
        ).first()

        if not presentation:
            print(f"[분석 오류] 발표 {presentation_id}를 찾을 수 없습니다.")
            return

        video_path = presentation.video_path
        pres_type  = presentation.pres_type

        # ── NLP용 오디오 파일 경로 탐색 (병렬 실행 전 사전 준비) ────────────────
        import glob
        video_dir = os.path.dirname(video_path)
        video_base = os.path.splitext(os.path.basename(video_path))[0]
        
        # .m4a 파일 찾기 (yt-dlp가 다운받은 오디오)
        audio_candidates = glob.glob(os.path.join(video_dir, video_base.split('.')[0] + '*.m4a'))
        if not audio_candidates:
            audio_candidates = glob.glob(os.path.join(video_dir, '*.m4a'))
        
        nlp_video_path = audio_candidates[0] if audio_candidates else video_path

        print(f"[DEBUG] NLP에 전달하는 경로: {nlp_video_path}")
        print(f"[DEBUG] 파일 존재: {os.path.exists(nlp_video_path)}")

        # ── CV + NLP 병렬 분석 실행 ─────────────────────────
        print("[분석] CV + NLP 병렬 실행 시작...")
        start_time = time.time()
        
        stt_failed_msg: str = ""
        cv_result = None
        nlp_result = None

        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
            cv_future = executor.submit(cv_module.analyze, video_path, pres_type)
            nlp_future = executor.submit(nlp_module.analyze, nlp_video_path, pres_type)
            
            # CV 결과 대기 및 예외 처리
            try:
                cv_result = cv_future.result(timeout=600)  # 최대 10분 대기
            except Exception as e:
                print(f"[분석] CV 모듈 실패: {e}")
                cv_result = None
            
            # NLP 결과 대기 및 예외 처리
            try:
                nlp_result = nlp_future.result(timeout=600)  # 최대 10분 대기
            except SttFailedException as e:
                import traceback
                stt_failed_msg = str(e)
                print(f"[분석] ⚠ STT 실패: {stt_failed_msg}")
                print(f"[분석 STT 오류 상세] {traceback.format_exc()}")
                nlp_result = None
            except Exception as e:
                print(f"[분석] NLP 모듈 실패: {e}")
                nlp_result = None

        elapsed = time.time() - start_time
        print(f"[분석] CV+NLP 병렬 완료 ({elapsed:.1f}초)")

        # ── 기본값 및 키 매핑 처리 ───────────────────────────
        if cv_result is None:
            cv_result = {
                "gaze_score": 0,
                "gesture_count": 0,
                "gesture_score": 0,
                "posture_score": 0,
                "face_emotion": "SERIOUS",
                "face_emotion_category": "SERIOUS",
                "presenter_ratio": 0,
                "gaze_heatmap": [],
                "final_mode": "WEBCAM"
            }

        if nlp_result is None:
            nlp_result = {
                "filler_count": 0,
                "filler_rate": 0.0,
                "filler_timeline": [],
                "wpm": 0,
                "wpm_score": 0,
                "wpm_timeline": [],
                "logic_score": 0,
                "clarity_score": 0,
                "appropriateness_score": 0,
                "sentiment": "Neutral",
                "sentiment_score": 0,
                "text_emotion_category": "SERIOUS",
                "emotion_category": "SERIOUS",
                "transcript": "",
                "ai_comment": "",
                "corrections": [],
            }
        else:
            # 조봉희 NLP 모듈 키 매핑 (spm -> wpm, improved_script -> corrections, spm_timeline -> wpm_timeline)
            if "spm" in nlp_result:
                nlp_result["wpm"] = nlp_result["spm"]
            if "spm_timeline" in nlp_result:
                nlp_result["wpm_timeline"] = nlp_result["spm_timeline"]
            if "improved_script" in nlp_result:
                nlp_result["corrections"] = nlp_result["improved_script"]

        # ── 통계 분석 ─────────────────────────────────────────
        print("[분석] 통계 모듈 실행 중...")
        final_mode = cv_result.get("final_mode", pres_type)
        stats_result = stats_module.analyze(
            presentation_id, cv_result, nlp_result, final_mode, db
        )
        
        mode_prefix = f"[{final_mode} 모드로 분석됨]\n\n" if final_mode in ["STAGE", "WEBCAM"] else ""
        final_ai_comment = mode_prefix + nlp_result.get("ai_comment", "")

        # ── 결과 저장 ─────────────────────────────────────────
        print("[분석] 결과 저장 중...")

        # 기존 결과 삭제
        existing = db.query(AnalysisResult).filter(
            AnalysisResult.presentation_id == presentation_id
        ).first()
        if existing:
            db.delete(existing)
            db.flush()

        analysis_result = AnalysisResult(
            presentation_id=presentation_id,
            # CV 결과
            gaze_score=cv_result.get("gaze_score", 50),
            gesture_count=cv_result.get("gesture_count", 0),
            posture_score=cv_result.get("posture_score", 50),
            gaze_heatmap=cv_result.get("gaze_heatmap", []),
            # NLP 결과
            filler_count=nlp_result.get("filler_count", 0),
            filler_rate=nlp_result.get("filler_rate", 0.0),
            filler_timeline=nlp_result.get("filler_timeline", []),
            wpm=nlp_result.get("wpm", 0),
            wpm_timeline=nlp_result.get("wpm_timeline", []),
            logic_score=nlp_result.get("logic_score", 0),
            transcript=nlp_result.get("transcript", ""),
            ai_comment=final_ai_comment,
            corrections=nlp_result.get("corrections", []),
            emotion_category=nlp_result.get("emotion_category", "SERIOUS"),
            # 통계 결과
            total_score=stats_result.get("total_score", 0),
            grade=stats_result.get("grade", "C"),
            radar_data=stats_result.get("radar_data", {}),
            improvement_tips=stats_result.get("improvement_tips", []),
            # 오류 정보
            error_message=stt_failed_msg if stt_failed_msg else None,
        )

        db.add(analysis_result)

        # ── status 결정 ───────────────────────────────────────
        if stt_failed_msg:
            presentation.status = "stt_failed"
            print(f"[분석] 발표 {presentation_id} → status=stt_failed")
        else:
            presentation.status = "done"
            print(f"[분석] 발표 {presentation_id} 분석 완료 (총점: {stats_result.get('total_score')})")

        db.commit()

    except Exception as e:
        import traceback
        print(f"[분석 오류 상세] {traceback.format_exc()}")
        try:
            if presentation:
                presentation.status = "error"
                db.commit()
        except Exception:
            pass
