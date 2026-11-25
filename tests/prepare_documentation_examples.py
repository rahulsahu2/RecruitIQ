"""Prepare fictional upload examples for the isolated documentation server only."""
import csv
from io import BytesIO
from pathlib import Path
import tempfile
import httpx
from docx import Document

root = Path(tempfile.mkdtemp(prefix='recruitiq_guide_inputs_'))
with httpx.Client(base_url='http://127.0.0.1:8018', timeout=20) as client:
    login = client.post('/api/auth/login', json={'username':'admin','password':'TestOnly!234'})
    login.raise_for_status()
    candidate = client.post('/api/ats/candidate',json={'core':{'first_name':'Alex','last_name':'Example','email':'alex@example.test','city':'Pune','total_experience':3,'availability':'Available','employment_type':'Permanent','status':'Active'}})
    candidate.raise_for_status()
    cid = candidate.json()['id']
    client.post(f'/api/candidates/{cid}/skills',json={'skill':'Python','years':3,'skill_type':'Primary'}).raise_for_status()

doc = Document()
for line in ['Neha Example','neha@example.test','Phone 0000000002','Pune',
             'PROFILE','Python Developer with 3 years of experience',
             'SKILLS','Python, SQL, FastAPI, Docker',
             'EDUCATION','B.Tech in Computer Science','Example Institute 2022',
             'WORK EXPERIENCE','Example Software','Python Developer 2023 - Present']:
    doc.add_paragraph(line)
doc.save(root/'fictional-resume.docx')
with (root/'candidate-import.csv').open('w',newline='',encoding='utf-8') as stream:
    writer=csv.writer(stream)
    writer.writerow(['first_name','last_name','email','phone','city','total_experience','status'])
    writer.writerow(['Priya','Example','priya@example.test','0000000000','Pune','4','Active'])
    writer.writerow(['Isha','Example','isha@example.test','0000000003','Pune','2','Active'])
with (root/'candidate-invalid.csv').open('w',newline='',encoding='utf-8') as stream:
    writer=csv.writer(stream)
    writer.writerow(['first_name','email','total_experience'])
    writer.writerow(['Bad Example','bad@example.test','not a number'])
print(root.as_posix())
