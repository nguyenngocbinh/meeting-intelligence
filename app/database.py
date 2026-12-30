from collections.abc import Generator
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase,Session,sessionmaker
from app.config import get_settings

class Base(DeclarativeBase): pass

cfg=get_settings()
engine=create_engine(cfg.database_url,connect_args={'check_same_thread':False} if cfg.database_url.startswith('sqlite') else {'pool_pre_ping':True,'pool_recycle':1800})
SessionLocal=sessionmaker(bind=engine,autoflush=False,autocommit=False,expire_on_commit=False)

def get_db()->Generator[Session,None,None]:
    db=SessionLocal()
    try: yield db
    finally: db.close()
