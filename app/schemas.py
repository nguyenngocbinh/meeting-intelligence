from datetime import datetime
from pydantic import BaseModel,ConfigDict,Field
class MeetingCreate(BaseModel):
    subject:str=Field(default='Untitled meeting',max_length=500)
    organizer_name:str|None=Field(default=None,max_length=255)
    start_time:datetime|None=None
    teams_meeting_id:str|None=Field(default=None,max_length=255)
class MeetingRead(BaseModel):
    model_config=ConfigDict(from_attributes=True)
    id:str; subject:str; organizer_name:str|None; start_time:datetime|None; end_time:datetime|None; status:str; created_at:datetime
class JobRead(BaseModel):
    model_config=ConfigDict(from_attributes=True)
    id:str; meeting_id:str; job_type:str; status:str; error_message:str|None; created_at:datetime
class SegmentRead(BaseModel):
    model_config=ConfigDict(from_attributes=True)
    id:str; speaker_id:str|None; start_seconds:float; end_seconds:float; text:str; confidence:float|None
class TranscriptRead(BaseModel):
    id:str; meeting_id:str; language:str; engine:str; text:str; segments:list[SegmentRead]; created_at:datetime
