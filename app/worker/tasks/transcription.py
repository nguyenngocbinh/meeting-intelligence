from app.worker.celery_app import celery_app
@celery_app.task(bind=True,name='meeting.transcribe')
def transcribe_recording(self,recording_id:str)->dict:
    return {'recording_id':recording_id,'status':'blocked','reason':'TinyASR native adapter and persistence workflow pending'}
