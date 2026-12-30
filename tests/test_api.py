def test_health(client):
    assert client.get('/health/live').json()=={'status':'alive'}
def test_meeting_create_and_read(client):
    r=client.post('/api/v1/meetings',json={'subject':'PD model review'}); assert r.status_code==201
    mid=r.json()['id']; assert client.get(f'/api/v1/meetings/{mid}').json()['subject']=='PD model review'
def test_missing_meeting(client):
    assert client.get('/api/v1/meetings/not-found').status_code==404
