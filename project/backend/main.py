from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

from core.config import settings
from db import create_tables
from routers import users, upload, analysis, report, youtube, mentor, project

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
