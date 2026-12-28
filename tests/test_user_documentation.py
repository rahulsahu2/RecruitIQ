"""Documentation is generic and must never include live records or credentials."""
import runpy
import re
from io import BytesIO
from zipfile import ZipFile
from pathlib import Path
from html.parser import HTMLParser

root = Path(__file__).resolve().parents[1]
fixture = runpy.run_path(str(Path(__file__).with_name('test_ats_inputs.py')))
from fastapi.testclient import TestClient


class Structure(HTMLParser):
    def __init__(self):
        super().__init__(); self.ids=[]; self.links=[]; self.sections=0; self.images=[]
    def handle_starttag(self, tag, attrs):
        attr=dict(attrs)
        if attr.get('id'):self.ids.append(attr['id'])
        if tag=='a' and attr.get('href','').startswith('#'):self.links.append(attr['href'][1:])
        if tag=='section':self.sections+=1
        if tag=='img' and attr.get('src'):self.images.append(attr)


with TestClient(fixture['app']) as c:
    html=c.get('/user-guide/view')
    assert html.status_code==200 and 'text/html' in html.headers['content-type']
    assert html.headers['content-disposition']=='inline'
    md=c.get('/user-guide')
    assert md.status_code==200 and 'attachment' in md.headers['content-disposition']
    assert md.text.replace('\r\n','\n')==(root/'USER_GUIDE.md').read_text(encoding='utf-8')  # Windows checkouts use CRLF
    structure=Structure();structure.feed(html.text)
    assert structure.sections==30
    assert len(structure.images)==102
    assert all(image.get('alt') and image.get('src','').startswith('data:image/jpeg;base64,') for image in structure.images)
    assert all(int(image['width'])>0 and int(image['height'])>0 for image in structure.images)
    assert len(structure.ids)==len(set(structure.ids)), 'Duplicate anchors'
    assert set(structure.links)<=set(structure.ids), 'Broken guide anchor'
    for heading in re.findall(r'^## (.+?)\r?$',md.text,re.M):
        assert heading.replace('&','&amp;') in html.text, heading
    for term in ['Scheduled interview date/time','Joining date','Mark done','Reopen recruitment work','Do Not Submit','Not Joined','Offer (planned)','Contract &amp; Documentation']:
        assert term in html.text,term
    assert len(md.text.split())>13000
    assert [int(re.search(r'^Figure (\d+) ',image['alt'])[1]) for image in structure.images]==list(range(1,103))
    for term in ['New candidate core inputs','Edit an existing candidate','Add and edit skills step by step','Add and edit academic qualifications','Add and edit employment history','Post a new requirement','Create the client in the five form sections','Candidate duplicate matching and overwrite risk','Other entity import relationships','Entry and edit screenshot coverage index','post-extraction review screenshot is not included']:
        assert term in md.text, term
    expected_shots={'candidate-new-top','candidate-new-operational','candidate-edit-top','candidate-edit-operational','skill-add','skill-edit','academic-add','academic-edit','employment-add','employment-edit','profile-document-upload','client-new-top','client-new-agreement','client-edit-top','client-edit-agreement','client-edit-operational','job-new-top','job-edit-top','job-edit-defaults','job-edit-matching','matching-actions','job-pipeline','interview-new','interview-edit','interview-feedback','offer-new','offer-edit','contract-new','contract-edit','placement-new','placement-edit','task-new','task-edit','followup-new','communication-new','communication-edit','document-edit','document-entity-upload','import-preview','import-history','workflow-new','workflow-edit','scheduled-export-new','scheduled-export-edit','message-template-new','message-template-edit','email-template-new','email-template-edit','telegram-recipient-new','telegram-recipient-edit','user-new','user-edit','role-new','role-permissions','role-permissions-lower','account-password','backup-restore'}
    references=re.findall(r'\]\(static/guide-images/([a-z-]+)\.jpg\)',md.text)
    assert expected_shots<=set(references), 'Missing input or edit screenshot'
    assert len(references)==len(set(references))
    assert 'admin@123' not in html.text and 'dkagrawal90@' not in html.text
    assert '<script src="http' not in html.text and '<iframe' not in html.text
    archive=c.get('/user-guide/package')
    assert archive.status_code==200 and 'application/zip' in archive.headers['content-type']
    with ZipFile(BytesIO(archive.content)) as package:
        names=package.namelist()
        assert len(names)==104
        assert package.read('USER_GUIDE.md').decode().replace('\r\n','\n')==md.text.replace('\r\n','\n')
        assert package.read('RecruitIQ_Complete_User_Guide.html').decode().replace('\r\n','\n')==html.text.replace('\r\n','\n')
        assert all(name in {'USER_GUIDE.md','RecruitIQ_Complete_User_Guide.html'} or re.fullmatch(r'static/guide-images/[a-z-]+\.jpg',name) for name in names)
        assert all(package.read(name).startswith(b'\xff\xd8\xff') for name in names if name.endswith('.jpg'))
    release=(root/'static'/'release.js').read_text(encoding='utf-8')
    assert 'Open Complete Illustrated Guide' in release and 'href="/user-guide/view"' in release
    assert 'Download Full Word Manual' not in release
    assert 'release.js?v=' in (root/'templates'/'index.html').read_text(encoding='utf-8')
print('PASS: All 30 sections, 102 embedded screenshots, input/edit coverage, offline ZIP, anchors, downloads, privacy and in-app links')
