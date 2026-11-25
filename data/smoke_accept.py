import requests, io, json, zipfile, os
from datetime import date, timedelta, datetime
base='http://127.0.0.1:8999'
s=requests.Session()

def req(method,path,expect=200,**kw):
    r=s.request(method,base+path,timeout=30,**kw)
    if r.status_code!=expect:
        print('\nFAIL',method,path,r.status_code,'expected',expect, '\n', r.text[:2000])
        raise SystemExit(1)
    print('PASS',method,path,r.status_code)
    return r

req('GET','/health')
r=req('GET','/'); assert 'RecruitIQ' in r.text
r=req('POST','/api/auth/login', json={'username':'admin','password':'admin'})
assert r.cookies.get('recruitiq_session') or s.cookies.get('recruitiq_session')
data=r.json(); assert data['must_change_password'] is True
req('GET','/api/auth/me')
# change bootstrap password before calling protected business APIs
req('POST','/api/auth/change-password',json={'current_password':'admin','new_password':'AdminPass123!'})
req('GET','/api/options')
req('GET','/api/company-profile')
# candidate CRUD + audit
cand={'first_name':'Rahul','last_name':'Sharma','phone':'9876543210','email':'rahul@example.com','city':'Gurgaon','state':'Haryana','current_company':'ABC Tech','designation':'Senior Java Developer','total_experience':6.4,'relevant_experience':6.0,'current_ctc':18,'expected_ctc':21,'notice_period':15,'joining_date':'2024-11-15','contract_start':str(date.today()-timedelta(days=30)),'contract_end':str(date.today()+timedelta(days=20)),'employment_type':'Contract','availability':'Not Working','source':'Referral','recruiter':'Admin','status':'Active','tags':'Java,AWS','remarks':'Smoke test','preferred_location':'Gurgaon','work_mode':'Hybrid'}
r=req('POST','/api/candidates',json=cand); cid=r.json()['id']; code=r.json()['candidate_code']
r=req('GET',f'/api/candidates/{cid}'); assert r.json()['employment_type']=='Contract'; assert r.json()['availability']=='Not Working'
cand2=dict(cand); cand2['current_ctc']=20
req('PUT',f'/api/candidates/{cid}',json=cand2)
# history/audit
hist=req('GET',f'/api/audit/entity/Candidate/{cid}').json(); assert any(x['action']=='update' for x in hist)
# client + contact
r=req('POST','/api/clients',json={'name':'ABC Technologies','industry':'IT','city':'Gurgaon','status':'Active'}); clid=r.json()['id']
r=req('POST',f'/api/clients/{clid}/contacts',json={'name':'Rohit Mehta','designation':'HR Manager','email':'rohit@abc.test','phone':'9999999999','contact_type':'HR'}); contact_id=r.json()['id']
# job
job={'client_id':clid,'title':'Senior Java Developer','department':'IT','location':'Gurgaon','work_mode':'Hybrid','min_experience':5,'max_experience':8,'required_skills':'Java,Spring Boot,AWS','preferred_skills':'Docker','min_ctc':15,'max_ctc':22,'openings':2,'open_date':str(date.today()),'target_closure':str(date.today()+timedelta(days=14)),'employment_type':'Contract','contract_duration':'12 Months','notice_requirement':30,'recruiter':'Admin','priority':'High','status':'Open','description':'Backend role','remarks':'Smoke','sla_submission_hours':24,'sla_feedback_hours':24}
r=req('POST','/api/jobs',json=job); jid=r.json()['id']; job_code=r.json()['job_code']
# doc upload resume
buf=io.BytesIO(b'Rahul Sharma\nSenior Java Developer\nJava Spring Boot AWS Docker\nGurgaon')
r=req('POST',f'/api/candidates/{cid}/documents',files={'file':('Rahul_Sharma_Resume.txt',buf,'text/plain')},data={'category':'Resume','expiry_date':''}); did=r.json()['document_id']
r=req('GET',f'/api/candidates/{cid}'); assert len(r.json()['documents'])==1
# generic document vault upload
req('GET','/api/documents')
# matching
r=req('GET',f'/api/jobs/{jid}/matching-candidates',params={'availability':'Not Working','location':'Gurgaon'}); matches=r.json(); assert any(x['id']==cid for x in matches), 'candidate should match'
# selection + add
req('POST',f'/api/jobs/{jid}/candidate-selection',json={'candidate_id':cid,'flag':'Ready to Submit','shortlisted':True,'do_not_submit':False,'notes':'Smoke'})
r=req('POST',f'/api/jobs/{jid}/candidates',json={'candidate_id':cid,'stage':'Shortlisted','flag':'Ready to Submit','shortlisted':True,'do_not_submit':False}); jcid=r.json()['id']
# interview, offer, contract, placement
r=req('POST','/api/interviews',json={'job_candidate_id':jcid,'scheduled_at':(datetime.now()+timedelta(days=1)).isoformat(),'round':'Technical','interviewer':'Tech Lead','meeting_link':'https://meet.test','status':'Feedback Pending','feedback':''}); iid=r.json()['id']
r=req('POST','/api/offers',json={'job_candidate_id':jcid,'offer_date':str(date.today()),'salary':2200000,'joining_date':str(date.today()+timedelta(days=7)),'status':'Pending','decline_reason':'','notes':'Smoke'}); oid=r.json()['id']
r=req('POST','/api/contracts',json={'candidate_id':cid,'client_id':clid,'job_id':jid,'start_date':str(date.today()),'end_date':str(date.today()+timedelta(days=20)),'billing_rate':250000,'salary':180000,'notice_period':30,'renewal_status':'Not Started','renewal_date':'','status':'Active','notes':'Smoke','exit_date':'','exit_reason':'','bench_status':'Not Bench','resource_status':'Active'}); contract_id=r.json()['id']
r=req('POST','/api/placements',json={'candidate_id':cid,'client_id':clid,'job_id':jid,'joining_date':str(date.today()),'salary':2200000,'billing_amount':2600000,'recruitment_fee':100000,'invoice_number':'INV-001','invoice_date':str(date.today()),'payment_due_date':str(date.today()+timedelta(days=30)),'payment_status':'Pending','guarantee_end':str(date.today()+timedelta(days=90)),'replacement_status':'Not Applicable','remarks':'Smoke'}); placement_id=r.json()['id']
# task/calendar
r=req('POST','/api/tasks',json={'title':'Follow up Rahul','description':'Smoke','due_at':datetime.now().isoformat(),'priority':'High','status':'Pending','assigned_user_id':1,'entity_type':'Candidate','entity_id':cid}); task_id=r.json()['id']
req('GET','/api/tasks')
req('GET','/api/tasks/calendar')
# communications
req('POST','/api/communications',json={'candidate_id':cid,'client_id':clid,'job_id':jid,'channel':'Email','direction':'outbound','recipient':'rahul@example.com','subject':'Smoke','message':'Hello','status':'Logged'})
req('GET','/api/communications')
# saved search/template/workflow
req('POST','/api/saved-searches',json={'name':'Smoke candidates','entity':'candidates','filters':{'availability':'Not Working'},'shared':True})
req('GET','/api/saved-searches')
r=req('POST','/api/email-templates',json={'name':'Smoke Template','subject':'{{job_title}}','body':'Hello {{candidate_name}}','active':True}); tpl_id=r.json()['id']
req('PUT',f'/api/email-templates/{tpl_id}',json={'name':'Smoke Template 2','subject':'Test','body':'Body','active':True})
r=req('POST','/api/workflow-rules',json={'name':'Smoke 1','event_type':'contract_expiry_days','condition_value':'20','action_type':'create_task','action_config':{'title':'Renew contract','priority':'High'},'active':True}); rule_id=r.json()['id']
req('POST','/api/workflows/run')
# company profile update + branding
cp=req('GET','/api/company-profile').json(); cp2=dict(cp); cp2['display_name']='Smoke Recruitment Pvt Ltd'; cp2['legal_name']='Smoke Recruitment Pvt Ltd'; cp2['email_signature']='Regards, Smoke Recruitment'; cp2['footer_text']='Confidential'; req('PUT','/api/company-profile',json=cp2)
assert 'Smoke Recruitment' in req('GET','/').text
# exports candidates/jobs/clients/interviews/contracts/placements
for entity in ['candidates','clients','jobs','interviews','contracts','placements']:
    r=req('GET',f'/api/export/{entity}.xlsx'); assert len(r.content)>100
    r=req('GET',f'/api/export/{entity}.csv'); assert len(r.content)>20
# job-specific exports
for ext in ['xlsx','csv']:
    r=req('GET',f'/api/jobs/{jid}/matching-candidates.{ext}',params={'location':'Gurgaon','availability':'Not Working','include_linked':'true','candidate_ids':str(cid)}); assert len(r.content)>100
r=req('POST',f'/api/jobs/{jid}/submission-pack',json={'candidate_ids':[cid]}); assert r.status_code==200 and len(r.content)>100
# import preview + import + rollback with temp candidate
xlsx=io.BytesIO();
import pandas as pd
pd.DataFrame([{'First Name':'ImportTest','Last Name':'Candidate','Phone':'9000000001','Email':'import@example.com','City':'Delhi','Status':'Active'}]).to_excel(xlsx,index=False);xlsx.seek(0)
r=req('POST','/api/import/candidates/preview',files={'file':('import.xlsx',xlsx.getvalue(),'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')})
xlsx.seek(0);r=req('POST','/api/import/candidates',files={'file':('import.xlsx',xlsx.getvalue(),'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')}); batch=r.json()['batch_id']; assert r.json()['created']>=1
req('POST',f'/api/import-batches/{batch}/rollback')
# reports
for path in ['/api/reports/summary','/api/reports/recruiter','/api/reports/client','/api/reports/funnel','/api/reports/data-quality','/api/system/health','/api/alerts']:
    req('GET',path)
# telegram recipient management without sending
r=req('POST','/api/telegram/recipients',json={'name':'Smoke TG','recipient_type':'group','chat_id':'-100123456789','username':'','phone_number':'','title':'Smoke','notes':'','active':False}); rid=r.json()['id']
req('PUT',f'/api/telegram/recipients/{rid}',json={'name':'Smoke TG Updated','recipient_type':'group','chat_id':'-100123456789','username':'','phone_number':'','title':'Smoke','notes':'','active':False})
# admin user create/deactivate
r=req('POST','/api/admin/users',json={'username':'smokerecruiter','password':'Recruiter123!','role':'recruiter','active':True,'full_name':'Smoke Recruiter','email':'smoke@test'}); uid=r.json()['id']
req('PUT',f'/api/admin/users/{uid}',json={'username':'smokerecruiter','password':'Recruiter123!','role':'recruiter','active':True,'full_name':'Smoke Recruiter 2','email':'smoke@test'})
req('DELETE',f'/api/admin/users/{uid}')
# candidate delete (must include all linked records)
req('DELETE',f'/api/candidates/{cid}')
req('GET',f'/api/candidates/{cid}',404)
print('\nALL SMOKE TESTS PASSED')
