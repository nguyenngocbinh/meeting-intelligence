import os,tempfile
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.database import Base,get_db
from app.main import app
@pytest.fixture
def client():
    from app import models
    fd,path=tempfile.mkstemp(suffix='.db'); os.close(fd)
    engine=create_engine(f'sqlite:///{path}',connect_args={'check_same_thread':False}); Base.metadata.create_all(engine)
    factory=sessionmaker(bind=engine,expire_on_commit=False)
    def override():
        db=factory()
        try: yield db
        finally: db.close()
    app.dependency_overrides[get_db]=override
    with TestClient(app) as c: yield c
    app.dependency_overrides.clear(); engine.dispose(); os.unlink(path)
