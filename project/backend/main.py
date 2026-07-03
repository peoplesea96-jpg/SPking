from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

from core.config import settings
from db import create_tables
from routers import users, upload, analysis, report, youtube, mentor, project
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app: FastAPI):
    """애플리케이션 시작 시 실행"""
    create_tables()
    print("✓ 데이터베이스 테이블이 생성/확인되었습니다.")
    yield

app = FastAPI(
    title="AI 발표 코칭 플랫폼",
    description="AI를 통한 발표 분석 및 코칭 플랫폼",
    version="0.1.0",
    lifespan=lifespan
)

# CORS 설정
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3001", "http://localhost:5173", settings.FRONTEND_URL],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 라우터 등록
app.include_router(users.router)
app.include_router(upload.router)
app.include_router(analysis.router)
app.include_router(report.router)
app.include_router(youtube.router, prefix="/youtube", tags=["YouTube"])
app.include_router(mentor.router)
app.include_router(project.router)

# 정적 파일(프론트엔드 빌드) 제공
try:
    app.mount("/static", StaticFiles(directory="static"), name="static")
except Exception:
    # 배포 전에 static 폴더가 없을 수 있으므로 무시
    pass


@app.get("/")
def serve_index():
    """루트로 접근하면 프론트엔드 index.html을 반환합니다."""
    index_path = "static/index.html"
    return FileResponse(index_path)


@app.get("/{full_path:path}")
def spa_fallback(full_path: str):
    """클라이언트 사이드 라우팅을 위해 알려진 API 경로가 아닌 경우 index.html 반환.
    다른 API 엔드포인트들과 충돌을 피하기 위해 몇 가지 접두사는 그대로 404를 반환하도록 둡니다.
    """
    api_prefixes = ("auth", "upload", "analyze", "report", "mentor", "project", "youtube", "static")
    if any(full_path.startswith(p) for p in api_prefixes):
        # FastAPI 라우터에서 처리되도록 404 반환
        from fastapi import HTTPException
        raise HTTPException(status_code=404)
    index_path = "static/index.html"
    return FileResponse(index_path)


@app.get("/")
def read_root():
    return {"message": "AI 발표 코칭 플랫폼 API"}


@app.get("/health")
def health_check():
    return {"status": "healthy"}


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=settings.BACKEND_PORT,
        reload=True
    )
