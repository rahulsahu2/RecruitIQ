"""Run directly against a disposable database, never the deployment database."""
import os
import sys
import tempfile
from io import BytesIO
from zipfile import ZipFile, ZIP_DEFLATED
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
root = Path(tempfile.mkdtemp(prefix='recruitiq_ats_'))
os.environ['DATABASE_URL'] = 'sqlite:///' + (root / 'test.db').as_posix()
os.environ['DOCUMENT_ROOT'] = str(root / 'documents')
os.environ['BACKUP_ROOT'] = str(root / 'backups')
os.environ['TELEGRAM_ENABLED'] = 'false'
os.environ['SMTP_ENABLED'] = 'false'
from fastapi.testclient import TestClient
from app.main import app

with TestClient(app) as c:
    assert c.get('/api/ats/client/1').status_code == 401
    assert c.post('/api/auth/login', json={'username':'admin','password':'admin'}).status_code == 200
    assert c.post('/api/auth/change-password', json={'current_password':'admin','new_password':'TestOnly!234'}).status_code == 200
    client = c.post('/api/ats/client', json={'core':{'name':'ATS Test Client'},'extra':{'primary_name':'Primary Test','primary_email':'primary@example.test','escalation_name':'Escalation Test','locations_handled':'Delhi, Mumbai','agreement_start':'2026-01-01','agreement_end':'2027-01-01'}})
    assert client.status_code == 200, client.text
    cid = client.json()['id']
    read = c.get(f'/api/ats/client/{cid}').json()
    assert read['data']['primary_name'] == 'Primary Test'
    assert read['code'].startswith('CLIENT-')
    job = c.post('/api/ats/job', json={'core':{'title':'ATS Test Job','client_id':cid},'extra':{'recruitment_requirement':'Both','cvs_required':'5','interview_date':'2026-10-01','interview_time':'10:30','interviewer_designation':'Manager','tat':'2','tat_unit':'Days','requirement_type':'Backfill'}})
    assert job.status_code == 200, job.text
    jid = job.json()['id']
    assert c.get(f'/api/ats/job/{jid}').json()['data']['interview_time'] == '10:30'
    candidate = c.post('/api/ats/candidate', json={'core':{'first_name':'ATS Test Candidate'},'extra':{'dob':'2000-01-01','gender':'Prefer not to say','highest_qualification':'B.Sc.','resume_url':'https://example.test/resume'}})
    assert candidate.status_code == 200, candidate.text
    candidate_id = candidate.json()['id']
    update = c.post('/api/ats/candidate', json={'record_id':candidate_id,'core':{'first_name':'ATS Updated'},'extra':{'highest_qualification':'M.Sc.'}})
    assert update.status_code == 200, update.text
    assert c.get(f'/api/candidates/{candidate_id}').json()['first_name'] == 'ATS Updated'
    assert c.get(f'/api/ats/candidate/{candidate_id}').json()['data']['highest_qualification'] == 'M.Sc.'
    assert c.get(f'/api/ats/candidate/{candidate_id}').json()['data']['dob'] == '2000-01-01'
    partial = c.post('/api/ats/client', json={'record_id':cid,'core':{'city':'Mumbai'},'extra':{'agreement_status':'Active'}})
    assert partial.status_code == 200, partial.text
    assert next(row for row in c.get('/api/clients').json() if row['id'] == cid)['name'] == 'ATS Test Client'
    assert c.get(f'/api/ats/client/{cid}').json()['data']['primary_name'] == 'Primary Test'
    invalid = c.post('/api/ats/job', json={'core':{'title':'Should not exist'},'extra':{'age_min':'40','age_max':'20'}})
    assert invalid.status_code == 422, invalid.text
    assert not any(j['title']=='Should not exist' for j in c.get('/api/jobs').json())
    for kind, ident in [('client',cid),('job',jid),('candidate',candidate_id)]:
        upload=c.post('/api/documents/upload', data={'entity_type':kind,'entity_id':ident,'category':'Other'},files={'file':('ats-test.txt',b'ATS test attachment','text/plain')})
        assert upload.status_code == 200, upload.text
    assert c.get('/api/ats/users').status_code == 200
    linked = c.post(f'/api/jobs/{jid}/candidates', json={'candidate_id':candidate_id})
    assert linked.status_code == 200, linked.text
    interview = c.post('/api/interviews', json={'job_candidate_id':linked.json()['id'],'scheduled_at':'2026-10-01T10:30','status':'Scheduled'})
    assert interview.status_code == 200, interview.text
    jd = BytesIO()
    with ZipFile(jd, 'w', ZIP_DEFLATED) as archive:
        archive.writestr('[Content_Types].xml','<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>')
        archive.writestr('_rels/.rels','<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
        archive.writestr('word/document.xml','<?xml version="1.0"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>TEST JOB DESCRIPTION — Python Developer. Skills: Python, FastAPI, PostgreSQL. Experience: 3 to 5 years. Location: Pune. Synthetic test data only.</w:t></w:r></w:p></w:body></w:document>')
    upload = c.post('/api/documents/upload',data={'entity_type':'job','entity_id':jid,'category':'Job Description'},files={'file':('test-job-description.docx',jd.getvalue(),'application/vnd.openxmlformats-officedocument.wordprocessingml.document')})
    assert upload.status_code == 200, upload.text
    document_id = upload.json()['document_id']
    assert c.get(f'/api/documents/{document_id}/download').content == jd.getvalue()
    assert 'FastAPI' in c.get(f'/api/documents/{document_id}/text').json()['text']
    assert c.post('/api/ats/job',json={'core':{'title':'Invalid TAT'},'extra':{'tat_unit':'Days'}}).status_code == 422
    for unit in ('Hours','Days'):
        updated=c.post('/api/ats/job',json={'record_id':jid,'core':{'title':'ATS Test Job'},'extra':{'tat':'3','tat_unit':unit}})
        assert updated.status_code == 200, updated.text
        assert c.get(f'/api/ats/job/{jid}').json()['data']['tat'] == '3'
    extras = {
        'client':(cid,{'locations_handled':'Pune, Mumbai','onboarding_date':'2026-10-01','submission_format':'Client Template','agreement_start':'2026-10-01','agreement_end':'2027-10-01','agreement_status':'Signed','primary_name':'Primary QA','primary_designation':'Manager','primary_email':'primary@example.test','primary_phone':'0000000000','escalation_name':'Escalation QA','escalation_designation':'Director','escalation_email':'escalation@example.test','escalation_phone':'0000000001'}),
        'job':(jid,{'requirement_owner':'Test Owner','co_recruiters':'Test Recruiter','sub_locations':'Pune East','age_min':'18','age_max':'60','jd_url':'https://example.test/jd','recruitment_requirement':'Both','cvs_required':'5','interview_date':'2026-10-02','interview_time':'11:30','interview_mode':'Online','interview_location':'Test room','meeting_link':'https://example.test/meeting','interviewer_name':'QA interviewer','interviewer_designation':'Manager','interview_round':'Technical','received_date':'2026-10-01','tat':'4','tat_unit':'Hours','requirement_type':'Backfill'}),
        'candidate':(candidate_id,{'co_recruiters':'Test Recruiter','gender':'Prefer not to say','dob':'2000-01-01','highest_qualification':'M.Sc.','resume_url':'https://example.test/cv'})
    }
    for kind,(ident,payload) in extras.items():
        response=c.post(f'/api/ats/{kind}',json={'record_id':ident,'core':{},'extra':payload})
        assert response.status_code == 200, response.text
        assert c.get(f'/api/ats/{kind}/{ident}').json()['data'] == payload
    for category in ('Agreement','Submission Template','Other'):
        for number in range(2):
            body=f'Synthetic {category} {number}'.encode()
            uploaded=c.post('/api/documents/upload',data={'entity_type':'client','entity_id':cid,'category':category},files={'file':(f'{category}-{number}.txt',body,'text/plain')})
            assert uploaded.status_code == 200, uploaded.text
            assert c.get('/api/documents/'+str(uploaded.json()['document_id'])+'/download').content == body
    assert c.post('/api/ats/client',json={'record_id':cid,'extra':{'agreement_end':'2025-01-01'}}).status_code == 422
print('PASS: ATS client, job, candidate persistence, edits, validation, authentication and attachments')
