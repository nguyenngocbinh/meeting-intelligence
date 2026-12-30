from fastapi import FastAPI
from app.config import get_settings
from app.routers import health,meetings
cfg=get_settings(); app=FastAPI(title=cfg.app_name,version=cfg.app_version)
app.include_router(health.router); app.include_router(meetings.router,prefix=cfg.api_v1_prefix)
@app.get('/')
def root(): return {'name':cfg.app_name,'version':cfg.app_version,'docs':'/docs'}
