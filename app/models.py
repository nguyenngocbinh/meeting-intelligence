import enum,uuid
from datetime import datetime,timezone
from sqlalchemy import DateTime,Enum,ForeignKey,Integer,String,Text
from sqlalchemy.orm import Mapped,mapped_column,relationship
from app.database import Base

def utcnow(): return datetime.now(timezone.utc)
class MeetingStatus(str,enum.Enum):
    CREATED='CREATED'; WAITING_RECORDING='WAITING_RECORDING'; RECORDING_AVAILABLE='RECORDING_AVAILABLE'; AUDIO_PROCESSING='AUDIO_PROCESSING'; STT_PROCESSING='STT_PROCESSING'; TRANSCRIPT_READY='TRANSCRIPT_READY'; AI_ANALYZING='AI_ANALYZING'; MINUTES_GENERATED='MINUTES_GENERATED'; PENDING_APPROVAL='PENDING_APPROVAL'; APPROVED='APPROVED'; PUBLISHED='PUBLISHED'; FAILED='FAILED'
class JobStatus(str,enum.Enum): QUEUED='QUEUED'; RUNNING='RUNNING'; SUCCEEDED='SUCCEEDED'; FAILED='FAILED'
class Meeting(Base):
    __tablename__='meeting'
    id:Mapped[str]=mapped_column(String(36),primary_key=True,default=lambda:str(uuid.uuid4()))
    teams_meeting_id:Mapped[str|None]=mapped_column(String(255),unique=True)
    subject:Mapped[str]=mapped_column(String(500),default='Untitled meeting')
    organizer_name:Mapped[str|None]=mapped_column(String(255))
    start_time:Mapped[datetime|None]=mapped_column(DateTime(timezone=True))
    end_time:Mapped[datetime|None]=mapped_column(DateTime(timezone=True))
    status:Mapped[MeetingStatus]=mapped_column(Enum(MeetingStatus,native_enum=False),default=MeetingStatus.CREATED,index=True)
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=utcnow)
    recordings:Mapped[list['Recording']]=relationship(back_populates='meeting',cascade='all,delete-orphan')
    jobs:Mapped[list['ProcessingJob']]=relationship(back_populates='meeting',cascade='all,delete-orphan')
class Recording(Base):
    __tablename__='recording'
    id:Mapped[str]=mapped_column(String(36),primary_key=True,default=lambda:str(uuid.uuid4()))
    meeting_id:Mapped[str]=mapped_column(ForeignKey('meeting.id',ondelete='CASCADE'),index=True)
    original_filename:Mapped[str]=mapped_column(String(255)); storage_path:Mapped[str]=mapped_column(String(1000))
    content_type:Mapped[str|None]=mapped_column(String(100)); size_bytes:Mapped[int]=mapped_column(Integer); sha256:Mapped[str]=mapped_column(String(64),index=True)
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=utcnow)
    meeting:Mapped[Meeting]=relationship(back_populates='recordings')
class ProcessingJob(Base):
    __tablename__='processing_job'
    id:Mapped[str]=mapped_column(String(36),primary_key=True,default=lambda:str(uuid.uuid4()))
    meeting_id:Mapped[str]=mapped_column(ForeignKey('meeting.id',ondelete='CASCADE'),index=True)
    job_type:Mapped[str]=mapped_column(String(50)); status:Mapped[JobStatus]=mapped_column(Enum(JobStatus,native_enum=False),default=JobStatus.QUEUED)
    error_message:Mapped[str|None]=mapped_column(Text); created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=utcnow)
    meeting:Mapped[Meeting]=relationship(back_populates='jobs')
class Transcript(Base):
    __tablename__='transcript'
    id:Mapped[str]=mapped_column(String(36),primary_key=True,default=lambda:str(uuid.uuid4()))
    meeting_id:Mapped[str]=mapped_column(ForeignKey('meeting.id',ondelete='CASCADE'),index=True)
    language:Mapped[str]=mapped_column(String(16),default='vi'); engine:Mapped[str]=mapped_column(String(50)); text:Mapped[str]=mapped_column(Text,default='')
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=utcnow)
    segments:Mapped[list['TranscriptSegment']]=relationship(back_populates='transcript',cascade='all,delete-orphan')
class Speaker(Base):
    __tablename__='speaker'
    id:Mapped[str]=mapped_column(String(36),primary_key=True,default=lambda:str(uuid.uuid4()))
    meeting_id:Mapped[str]=mapped_column(ForeignKey('meeting.id',ondelete='CASCADE'),index=True)
    external_speaker_id:Mapped[str|None]=mapped_column(String(255)); display_name:Mapped[str]=mapped_column(String(255),default='Unknown speaker')
class TranscriptSegment(Base):
    __tablename__='transcript_segment'
    id:Mapped[str]=mapped_column(String(36),primary_key=True,default=lambda:str(uuid.uuid4()))
    transcript_id:Mapped[str]=mapped_column(ForeignKey('transcript.id',ondelete='CASCADE'),index=True)
    speaker_id:Mapped[str|None]=mapped_column(ForeignKey('speaker.id'),nullable=True)
    start_seconds:Mapped[float]=mapped_column(); end_seconds:Mapped[float]=mapped_column(); text:Mapped[str]=mapped_column(Text); confidence:Mapped[float|None]=mapped_column()
    transcript:Mapped[Transcript]=relationship(back_populates='segments')
class Decision(Base):
    __tablename__='decision'
    id:Mapped[str]=mapped_column(String(36),primary_key=True,default=lambda:str(uuid.uuid4()))
    meeting_id:Mapped[str]=mapped_column(ForeignKey('meeting.id',ondelete='CASCADE'),index=True)
    description:Mapped[str]=mapped_column(Text); source_segment_id:Mapped[str|None]=mapped_column(ForeignKey('transcript_segment.id')); confidence:Mapped[float|None]=mapped_column()
class ActionItem(Base):
    __tablename__='action_item'
    id:Mapped[str]=mapped_column(String(36),primary_key=True,default=lambda:str(uuid.uuid4()))
    meeting_id:Mapped[str]=mapped_column(ForeignKey('meeting.id',ondelete='CASCADE'),index=True)
    task:Mapped[str]=mapped_column(Text); owner_name:Mapped[str|None]=mapped_column(String(255)); deadline:Mapped[datetime|None]=mapped_column(DateTime(timezone=True)); status:Mapped[str]=mapped_column(String(30),default='OPEN'); source_segment_id:Mapped[str|None]=mapped_column(ForeignKey('transcript_segment.id'))
class MeetingMinutes(Base):
    __tablename__='meeting_minutes'
    id:Mapped[str]=mapped_column(String(36),primary_key=True,default=lambda:str(uuid.uuid4()))
    meeting_id:Mapped[str]=mapped_column(ForeignKey('meeting.id',ondelete='CASCADE'),index=True)
    version:Mapped[int]=mapped_column(Integer,default=1); status:Mapped[str]=mapped_column(String(30),default='DRAFT'); content_json:Mapped[str]=mapped_column(Text); document_path:Mapped[str|None]=mapped_column(String(1000))
