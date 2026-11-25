"""Use disposable ATS fixtures; never change live candidates or interview results."""
import runpy
from pathlib import Path

fixture = runpy.run_path(str(Path(__file__).with_name('test_ats_inputs.py')))
from app.main import app, SessionLocal, User, hash_password, Placement
from datetime import date
from fastapi.testclient import TestClient

cid = fixture['candidate_id']
with TestClient(app) as c:
    assert c.get(f'/api/candidates/{cid}/interview-status-history').status_code == 401
    assert c.post('/api/auth/login', json={'username':'admin','password':'TestOnly!234'}).status_code == 200
    interview = c.get('/api/interviews').json()[0]
    iid = interview['id']
    fields = ['job_candidate_id','scheduled_at','round','interviewer','meeting_link','mode','location','score','client_feedback','candidate_feedback','notes','status','feedback']
    payload = {key:interview[key] for key in fields}
    for status in ['Confirmed','Qualified','On Hold','Rejected']:
        payload['status'] = status
        response = c.put(f'/api/interviews/{iid}', json=payload)
        assert response.status_code == 200, response.text
    events = c.get(f'/api/interviews/{iid}/status-history').json()
    assert [e['status'] for e in events] == ['Scheduled','Confirmed','Qualified','On Hold','Rejected'], events
    assert [e['previous_status'] for e in events] == ['', 'Scheduled','Confirmed','Qualified','On Hold']
    assert all(e['changed_by']=='admin' and e['changed_at'] and e['company']=='ATS Test Client' for e in events)
    assert all(set(e).isdisjoint({'details','email','ip_address','password'}) for e in events)
    assert c.get(f'/api/candidates/{cid}/interview-status-history').json() == events
    # Feedback-only saves and repeated saves must not create fake status changes.
    payload['feedback'] = 'Fixture feedback only'
    assert c.put(f'/api/interviews/{iid}', json=payload).status_code == 200
    assert c.put(f'/api/interviews/{iid}', json=payload).status_code == 200
    assert c.get(f'/api/interviews/{iid}/status-history').json() == events
    assert c.get('/api/interviews').json()[0]['status'] == 'Rejected'
    assert all(e['scheduled_at'] == '2026-10-01T10:30:00' for e in events)
    # Rescheduling must not rewrite the appointment date of earlier events.
    payload.update(status='Rescheduled', scheduled_at='2026-10-08T14:15')
    assert c.put(f'/api/interviews/{iid}', json=payload).status_code == 200
    dated = c.get(f'/api/interviews/{iid}/status-history').json()
    assert all(e['scheduled_at'] == '2026-10-01T10:30:00' for e in dated[:-1])
    assert dated[-1]['scheduled_at'] == '2026-10-08T14:15:00'
    # A Joined status alone is not an actual joining date.
    payload['status'] = 'Joined'
    assert c.put(f'/api/interviews/{iid}', json=payload).status_code == 200
    assert c.get(f'/api/interviews/{iid}/status-history').json()[-1]['joining_date'] == ''
    offer = c.post('/api/offers', json={'job_candidate_id':payload['job_candidate_id'],'joining_date':'2026-10-20','status':'Accepted'})
    assert offer.status_code == 200, offer.text
    joined = c.get(f'/api/interviews/{iid}/status-history').json()[-1]
    assert joined['joining_date'] == '2026-10-20' and joined['joining_date_source'] == 'Offer (planned)'
    with SessionLocal() as db:
        # Candidate-level placements without this requirement are not borrowed.
        db.add(Placement(candidate_id=cid, job_id=None, joining_date=date(2026,10,19)))
        db.commit()
    assert c.get(f'/api/interviews/{iid}/status-history').json()[-1]['joining_date_source'] == 'Offer (planned)'
    with SessionLocal() as db:
        db.add(Placement(candidate_id=cid, job_id=fixture['jid'], joining_date=date(2026,10,21)))
        db.commit()
    joined = c.get(f'/api/candidates/{cid}/interview-status-history').json()[-1]
    assert joined['joining_date'] == '2026-10-21' and joined['joining_date_source'] == 'Placement'
    assert c.get('/api/interviews/999999/status-history').status_code == 404
    assert c.get('/api/candidates/999999/interview-status-history').status_code == 404
    with SessionLocal() as db:
        db.add(User(username='history_no_access',password_hash=hash_password('FixtureOnly!234'),role='no_permissions',active=True,must_change_password=False))
        db.commit()
    with TestClient(app) as reader:
        assert reader.post('/api/auth/login',json={'username':'history_no_access','password':'FixtureOnly!234'}).status_code == 200
        assert reader.get(f'/api/interviews/{iid}/status-history').status_code == 403
        assert reader.get(f'/api/candidates/{cid}/interview-status-history').status_code == 403

print('PASS: Interview status sequence, previous values, author/time, existing audits, no-op saves, privacy and permissions')
