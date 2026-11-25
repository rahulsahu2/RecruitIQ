"""Workflow acceptance checks; reuses the disposable ATS fixture, never production."""
import test_ats_inputs as fixture
from datetime import date, timedelta
from fastapi.testclient import TestClient
from app.main import app, SessionLocal, User, hash_password

today = date.today().isoformat()
with TestClient(app) as c:
    assert c.get('/api/recruitment/followups').status_code == 401
    assert c.put('/api/recruitment/status-colours', json={'enabled': True}).status_code == 401
    assert c.post('/api/auth/login', json={'username':'admin','password':'TestOnly!234'}).status_code == 200
    cid = fixture.candidate_id
    def state():
        return next(r for r in c.get('/api/recruitment/candidate-states').json() if r['candidate_id'] == cid)
    assert state()['colour'] == 'interview'
    new = c.post('/api/recruitment/followups', json={'candidate_id':cid,'next_action':'Get feedback','due_date':today})
    assert new.status_code == 200, new.text
    aid = new.json()['id']
    before = c.get('/api/dashboard').json()['followups']
    assert any(r['id']==aid for r in c.get('/api/dashboard/followups').json())
    assert c.put(f'/api/recruitment/followups/{aid}', json={'status':'Completed','note':'Feedback received'}).status_code == 200
    assert c.get('/api/dashboard').json()['followups'] == before-1
    assert not any(r['id']==aid for r in c.get('/api/dashboard/followups').json())
    row=next(r for r in c.get('/api/recruitment/followups?status=Completed').json() if r['id']==aid)
    assert row['date']==today and row['completion_note']=='Feedback received' and row['resolved_by']=='admin'
    assert c.put(f'/api/recruitment/followups/{aid}',json={'status':'Completed'}).status_code==200
    assert c.get('/api/dashboard').json()['followups']==before-1
    future=(date.today()+timedelta(days=5)).isoformat()
    assert c.put(f'/api/recruitment/followups/{aid}',json={'status':'Pending','due_date':future}).status_code==200
    assert any(r['id']==aid and r['date']==future for r in c.get('/api/recruitment/followups').json())
    assert not any(r['id']==aid for r in c.get('/api/dashboard/followups').json())
    assert c.put(f'/api/recruitment/followups/{aid}',json={'status':'Pending','due_date':today}).status_code==200
    assert c.put(f'/api/recruitment/followups/{aid}',json={'status':'Cancelled'}).status_code==200
    assert c.put(f'/api/recruitment/followups/{aid}',json={'status':'Pending'}).status_code==200
    assert c.put(f'/api/recruitment/candidates/{cid}/work',json={'status':'Completed','outcome':'Joined'}).status_code==409
    interview=fixture.interview.json()['id']
    link=fixture.linked.json()['id']
    assert c.put(f'/api/interviews/{interview}',json={'job_candidate_id':link,'scheduled_at':'2026-10-01T10:30','status':'Rejected'}).status_code==200
    job2=c.post('/api/ats/job',json={'core':{'title':'Second organization requirement','required_skills':'Python'}}).json()['id']
    link2=c.post(f'/api/jobs/{job2}/candidates',json={'candidate_id':cid}).json()['id']
    assert c.put(f'/api/recruitment/candidates/{cid}/work',json={'status':'Completed','outcome':'Rejected'}).status_code==409
    assert c.put(f'/api/job-candidates/{link2}',json={'candidate_id':cid,'stage':'Rejected'}).status_code==200
    assert c.put(f'/api/recruitment/candidates/{cid}/work',json={'status':'Completed'}).status_code==422
    assert c.put(f'/api/recruitment/candidates/{cid}/work',json={'status':'Completed','outcome':'Other'}).status_code==422
    done=c.put(f'/api/recruitment/candidates/{cid}/work',json={'status':'Completed','outcome':'Rejected','clear_followups':True})
    assert done.status_code==200,done.text
    assert state()['work_status']=='Completed' and state()['colour']=='rejected'
    assert c.get(f'/api/candidates/{cid}').json()['status']=='Rejected'
    assert not c.get(f'/api/recruitment/followups?candidate_id={cid}').json()
    assert c.post('/api/recruitment/followups',json={'candidate_id':cid,'next_action':'Closed case','due_date':today}).status_code==409
    assert c.put(f'/api/recruitment/followups/{aid}',json={'status':'Pending'}).status_code==409
    assert c.put(f'/api/recruitment/candidates/{cid}/work',json={'status':'Open'}).status_code==200
    assert c.get(f'/api/candidates/{cid}').json()['status']=='Active'
    assert c.put(f'/api/recruitment/followups/{aid}',json={'status':'Pending'}).status_code==200
    assert c.put(f'/api/recruitment/candidates/{cid}/work',json={'status':'Completed','outcome':'Joined','clear_followups':True}).status_code==200
    assert state()['colour']=='joined'
    assert c.get(f'/api/candidates/{cid}').json()['status']=='Joined'
    assert c.post(f'/api/candidates/{cid}/activities',json={'next_action':'Legacy path','next_action_date':today}).status_code==409
    assert c.post(f'/api/candidates/{cid}/skills',json={'skill':'Python','skill_type':'Primary'}).status_code==200
    job3=c.post('/api/ats/job',json={'core':{'title':'Future Python opportunity','required_skills':'Python'}}).json()['id']
    assert c.post(f'/api/jobs/{job3}/candidates',json={'candidate_id':cid}).status_code==409
    assert c.post('/api/interviews',json={'job_candidate_id':link,'scheduled_at':today+'T10:30'}).status_code==409
    assert not any(r['candidate_id']==cid for r in c.get('/api/dashboard/eligible-unscheduled').json())
    tracker=c.get('/api/candidate-tracker').json()
    assert not any(r['candidate_id']==cid and r['job_id']==job3 for r in tracker)
    assert any(r['candidate_id']==cid and r['job_id']==job2 for r in tracker)
    assert not any(r['job_id']==job3 for r in c.get(f'/api/candidates/{cid}').json()['eligible_jobs'])
    assert c.put(f'/api/recruitment/candidates/{cid}/work',json={'status':'Open'}).status_code==200
    assert any(r['candidate_id']==cid and r['job_id']==job3 for r in c.get('/api/candidate-tracker').json())
    assert c.get('/api/recruitment/status-colours').json()=={'enabled':False}
    assert c.put('/api/recruitment/status-colours',json={'enabled':True}).json()=={'enabled':True}
    assert c.get('/api/recruitment/status-colours').json()=={'enabled':True}
    assert c.put('/api/recruitment/status-colours',json={'enabled':False}).json()=={'enabled':False}
    assert c.put('/api/recruitment/followups/999999',json={'status':'Completed'}).status_code==404
    assert c.get('/api/recruitment/candidates/999999/work').status_code==404
    assert c.put(f'/api/recruitment/followups/{aid}',json={'status':'wrong'}).status_code==422
    assert c.get('/api/recruitment/followups?status=wrong').status_code==422
    # Separate login/preferences and mutation permissions.
    with SessionLocal() as db:
        user=User(username='workflow_readonly',password_hash=hash_password('FixtureOnly!234'),role='no_permissions',active=True,must_change_password=False)
        db.add(user);db.commit()
    with TestClient(app) as reader:
        assert reader.post('/api/auth/login',json={'username':'workflow_readonly','password':'FixtureOnly!234'}).status_code==200
        assert reader.get('/api/recruitment/status-colours').json()=={'enabled':False}
        assert reader.put('/api/recruitment/status-colours',json={'enabled':True}).status_code==200
        assert c.get('/api/recruitment/status-colours').json()=={'enabled':False}
        assert reader.get('/api/recruitment/candidate-states').status_code==403
        assert reader.get('/api/recruitment/followups').status_code==403
        assert reader.put(f'/api/recruitment/candidates/{cid}/work',json={'status':'Open'}).status_code==403
        assert reader.put(f'/api/recruitment/followups/{aid}',json={'status':'Completed'}).status_code==403
    audit=c.get(f'/api/audit/entity/Candidate/{cid}').json()
    assert any(r['action']=='followup_completed' for r in audit)
    assert any(r['action']=='recruitment_work_completed' for r in audit)
    # Both normal and bulk-delete paths must clear metadata even on legacy SQLite without FK cascades.
    assert c.delete(f'/api/candidates/{cid}').status_code==200
    replacement=c.post('/api/ats/candidate',json={'core':{'first_name':'Replacement fixture'}}).json()['id']
    assert c.get(f'/api/recruitment/candidates/{replacement}/work').json()['status']=='Open'
    assert not c.get(f'/api/recruitment/followups?candidate_id={replacement}&status=All').json()
print('PASS: Complete/cancel/reopen/reschedule follow-ups; due counts; multi-organization closure guards; reopen; audit; per-user colours and authorization')
