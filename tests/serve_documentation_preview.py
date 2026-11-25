"""Fictional screenshot fixtures on localhost only. Never uses live app data."""
import os
import runpy
from datetime import date, timedelta
from pathlib import Path

for key,value in {'SMTP_ENABLED':'false','SMTP_HOST':'smtp.example.test','SMTP_USERNAME':'training@example.test',
                  'SMTP_PASSWORD':'','SMTP_FROM_EMAIL':'training@example.test','TELEGRAM_ENABLED':'false',
                  'TELEGRAM_BOT_TOKEN':'','TELEGRAM_CHAT_ID':'','ADMIN_RECOVERY_PASSWORD':''}.items():
    os.environ[key]=value
fixture=runpy.run_path(str(Path(__file__).with_name('test_ats_inputs.py')))
from app.main import app
from fastapi.testclient import TestClient


def checked(response):
    assert response.status_code==200, response.text
    return response.json()


with TestClient(app) as c:
    checked(c.post('/api/auth/login',json={'username':'admin','password':'TestOnly!234'}))
    cid,jid,client_id=fixture['candidate_id'],fixture['jid'],fixture['cid']
    checked(c.post('/api/ats/client',json={'record_id':client_id,'core':{'name':'Example Systems','industry':'IT / Software','account_manager':'Training Recruiter'},'extra':{'primary_name':'Anita Example','primary_designation':'HR Manager','primary_email':'anita@example.test','locations_handled':'Pune, Remote','submission_format':'Standard CV','agreement_status':'Draft'}}))
    checked(c.post(f'/api/clients/{client_id}/contacts',json={'name':'Anita Example','designation':'HR Manager','email':'anita@example.test'}))
    checked(c.post('/api/ats/job',json={'record_id':jid,'core':{'title':'Python Developer','required_skills':'Python, FastAPI, SQL','preferred_skills':'Docker','location':'Pune','min_experience':2,'max_experience':6,'min_ctc':6,'max_ctc':12,'status':'Open','recruiter':'Training Recruiter'},'extra':{'interview_date':'2026-10-20','interview_time':'10:30','tat':'2','tat_unit':'Days','cvs_required':'5'}}))
    checked(c.post('/api/ats/candidate',json={'record_id':cid,'core':{'first_name':'Priya','last_name':'Example','email':'priya@example.test','phone':'0000000000','city':'Pune','total_experience':4,'current_company':'Example Software','designation':'Python Developer','current_ctc':8,'expected_ctc':10,'notice_period':15,'availability':'Available','status':'Active','recruiter':'Training Recruiter'},'extra':{'highest_qualification':'B.Tech'}}))
    for skill in ['Python','SQL','FastAPI']:
        checked(c.post(f'/api/candidates/{cid}/skills',json={'skill':skill,'years':3,'skill_type':'Primary'}))
    checked(c.post(f'/api/candidates/{cid}/education',json={'degree':'B.Tech','specialization':'Computer Science','institution':'Example Institute','year':'2022','qualification_type':'Academic'}))
    for interview in checked(c.get('/api/interviews')):
        fields=['job_candidate_id','scheduled_at','round','interviewer','meeting_link','mode','location','score','client_feedback','candidate_feedback','notes','status','feedback']
        payload={key:interview[key] for key in fields}
        payload.update(scheduled_at='2026-10-20T10:30',status='Confirmed',round='Technical',interviewer='Example Panel')
        checked(c.put(f"/api/interviews/{interview['id']}",json=payload))
    other_client=checked(c.post('/api/ats/client',json={'core':{'name':'Example Analytics'}}))['id']
    other_job=checked(c.post('/api/ats/job',json={'core':{'title':'API Engineer','client_id':other_client,'required_skills':'Python, SQL','location':'Remote','status':'Open','min_experience':3,'max_experience':7}}))['id']
    checked(c.post(f'/api/jobs/{other_job}/candidates',json={'candidate_id':cid,'stage':'Submitted','flag':'Priority'}))
    checked(c.post('/api/offers',json={'job_candidate_id':checked(c.get(f'/api/jobs/{jid}/candidates'))[0]['id'],'joining_date':'2026-11-02','salary':10,'status':'Pending'}))
    checked(c.post('/api/contracts',json={'candidate_id':cid,'client_id':client_id,'job_id':jid,'start_date':'2026-11-02','end_date':'2027-05-02','salary':50000,'billing_rate':70000,'status':'Active'}))
    checked(c.post('/api/tasks',json={'title':'Confirm interview availability','description':'Training example only','due_at':'2026-10-19T09:00','priority':'High','assigned_user_id':1,'entity_type':'candidate','entity_id':cid}))
    today=date.today().isoformat()
    for action,offset in [('Call candidate for availability',0),('Request updated resume',2)]:
        followup=checked(c.post('/api/recruitment/followups',json={'candidate_id':cid,'next_action':action,'due_date':(date.today()+timedelta(days=offset)).isoformat(),'recruiter':'Training Recruiter','notes':'Fictional training action'}))
        if offset==2:
            checked(c.put(f"/api/recruitment/followups/{followup['id']}",json={'status':'Completed','note':'Resume received for training example'}))
    checked(c.post('/api/communications',json={'candidate_id':cid,'client_id':client_id,'job_id':jid,'channel':'Phone','direction':'outbound','recipient':'Priya Example','subject':'Interview availability','message':'Training example: candidate confirmed the appointment.'}))
    joined=checked(c.post('/api/ats/candidate',json={'core':{'first_name':'Ravi','last_name':'Example','email':'ravi@example.test','status':'Active'}}))['id']
    checked(c.post('/api/placements',json={'candidate_id':joined,'client_id':client_id,'job_id':jid,'joining_date':'2026-10-10','recruitment_fee':10000,'salary':8,'payment_status':'Pending'}))
    checked(c.put(f'/api/recruitment/candidates/{joined}/work',json={'status':'Completed','outcome':'Joined','note':'Fictional joining example','clear_followups':True}))
    checked(c.post('/api/workflow-rules',json={'name':'Training feedback reminder','event_type':'interview_feedback_hours','condition_value':'24','action_type':'create_task','action_config':{'title':'Collect interview feedback'},'active':False}))
    checked(c.put('/api/recruitment/status-colours',json={'enabled':True}))
print('Fictional documentation fixtures ready; external delivery disabled',flush=True)

if __name__=='__main__':
    import uvicorn
    uvicorn.run(app,host='127.0.0.1',port=8018)
