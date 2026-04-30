"""
데이터베이스 연결 및 세션 관리
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from core.config import settings
from models.schema import Base

# 데이터베이스 엔진 생성
engine = create_engine(
    settings.DATABASE_URL,
    connect_args={"check_same_thread": False} if "sqlite" in settings.DATABASE_URL else {}
)

# 세션 팩토리 생성
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db():
    """데이터베이스 세션 생성 제너레이터"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def create_tables():
    """모든 테이블 자동 생성 및 마이그레이션"""
    Base.metadata.create_all(bind=engine)
    
    # 마이그레이션: 컬럼 및 테이블 추가
    from sqlalchemy import text
    with engine.connect() as conn:
        try:
            conn.execute(text("ALTER TABLE presentations ADD COLUMN video_title TEXT"))
            conn.commit()
            print("✓ presentations 테이블에 video_title 컬럼이 추가되었습니다.")
        except Exception:
            pass
            
        try:
            conn.execute(text("ALTER TABLE presentations ADD COLUMN project_id INTEGER"))
            conn.commit()
            print("✓ presentations 테이블에 project_id 컬럼이 추가되었습니다.")
        except Exception:
            pass
            
        try:
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS projects (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    name TEXT,
                    description TEXT,
                    mentor_id INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """))
            conn.commit()
            print("✓ projects 테이블이 생성되거나 이미 존재합니다.")
        except Exception:
            pass
