"""Assigned-only access: administrator, assigned recruiter, unassigned recruiter and view-only."""
from io import BytesIO

import test_ats_inputs as fixture
from fastapi.testclient import TestClient
from openpyxl import load_workbook

from app.main import app

PASSWORD = 'TestOnly!234'


def signed_in(username):
    client = TestClient(app)
    reply = client.post('/api/auth/login', json={'username': username, 'password': PASSWORD})
    assert reply.status_code == 200, reply.text
    if reply.json()['must_change_password']:  # new accounts set their own password first
        changed = client.post('/api/auth/change-password', json={'current_password': PASSWORD, 'new_password': PASSWORD + 'x'})
        assert changed.status_code == 200, changed.text
    return client


with TestClient(app) as boot:
    admin = signed_in('admin')
    ids = {}
    for name, full in (('ravi', 'Ravi Kumar'), ('sana', 'Sana Ali')):
        made = admin.post('/api/admin/users', json={'username': name, 'password': PASSWORD, 'role': 'recruiter', 'full_name': full})
        assert made.status_code == 200, made.text
    ids = {u['username']: u['id'] for u in admin.get('/api/access/users').json()}
    ravi, sana = signed_in('ravi'), signed_in('sana')

    job = admin.post('/api/ats/job', json={'core': {'title': 'Branch Manager', 'client_id': fixture.cid}}).json()['id']
    other_job = admin.post('/api/ats/job', json={'core': {'title': 'Secret Role', 'client_id': fixture.cid}}).json()['id']
    person = admin.post('/api/candidates', json={'first_name': 'Hidden', 'email': 'hidden@example.test', 'phone': '9811111111'}).json()['id']
    cv = admin.post(f'/api/candidates/{person}/documents', files={'file': ('cv.txt', b'experience', 'text/plain')}, data={'category': 'Resume'})
    assert cv.status_code == 200, cv.text
    document = admin.get(f'/api/candidates/{person}').json()['documents'][0]['id']

    def sees(client, kind):
        reply = client.get(f"/api/{kind}")
        assert reply.status_code == 200, reply.text
        return {row["id"] for row in reply.json()}

    def rows(client):
        return {(r['candidate_id'], r['job_id']) for r in client.get('/api/tracker/rows').json()}

    def assign(kind, record, user, level):
        reply = admin.post('/api/access/assign', json={'kind': kind, 'ids': [record], 'user_ids': [ids[user]], 'level': level})
        assert reply.status_code == 200, reply.text

    # Nothing is visible until assigned.
    for client in (ravi, sana):
        assert job not in sees(client, 'jobs') and person not in sees(client, 'candidates')
        assert client.get(f'/api/jobs/{job}').status_code == 404
        assert client.get(f'/api/candidates/{person}').status_code == 404
        assert client.get(f'/api/tracker/candidates/{person}/history').status_code == 404
        assert client.get(f'/api/documents/{document}/download').status_code == 404
        assert client.get(f'/api/tracker/candidates/{person}/cv').status_code == 404
        assert not rows(client)
        assert client.get('/api/dashboard').json()['candidates'] == 0
        assert client.put(f'/api/candidates/{person}', json={'first_name': 'Taken'}).status_code in (403, 404)

    # A hidden duplicate is refused without details.
    duplicate = ravi.post('/api/candidates', json={'first_name': 'Copy', 'phone': '9811111111'})
    assert duplicate.status_code == 409 and 'already exists' in duplicate.text and 'Hidden' not in duplicate.text, duplicate.text
    assert ravi.post('/api/ats/candidate', json={'core': {'first_name': 'Copy', 'email': 'hidden@example.test'}, 'extra': {}}).status_code == 409

    # Only the administrator assigns.
    body = {'kind': 'job', 'ids': [job], 'user_ids': [ids['ravi']], 'level': 'work'}
    assert ravi.post('/api/access/assign', json=body).status_code == 403
    assert ravi.get('/api/access/users').status_code == 403
    assign('job', job, 'ravi', 'work')
    assert job in sees(ravi, 'jobs') and other_job not in sees(ravi, 'jobs') and job not in sees(sana, 'jobs')
    assert 'Ravi Kumar' in ravi.get('/api/jobs').text
    assert ravi.put(f'/api/jobs/{job}', json={'title': 'Branch Manager II', 'client_id': fixture.cid, 'recruiter': 'Ravi Kumar'}).status_code == 200
    moved = ravi.put(f'/api/jobs/{job}', json={'title': 'Branch Manager II', 'client_id': fixture.cid, 'recruiter': 'Sana Ali'})
    assert moved.status_code == 403, moved.text

    # Submitting to an assigned job shows that candidate, without rights over the profile.
    own = ravi.post('/api/candidates', json={'first_name': 'Mine', 'email': 'mine@example.test'})
    assert own.status_code == 200, own.text
    own = own.json()['id']
    assert own in sees(ravi, 'candidates') and own not in sees(sana, 'candidates')
    link = ravi.post('/api/tracker/submissions', json={'candidate_id': own, 'job_id': job})
    assert link.status_code == 200, link.text
    link = link.json()['id']
    admin_link = admin.post('/api/tracker/submissions', json={'candidate_id': person, 'job_id': job}).json()['id']
    assert person in sees(ravi, 'candidates')
    assert ravi.get(f'/api/documents/{document}/download').status_code == 200
    assert ravi.put(f'/api/tracker/submissions/{admin_link}', json={'status': 'CV Shortlisted'}).status_code == 200
    assert ravi.put(f'/api/candidates/{person}', json={'first_name': 'Taken'}).status_code == 403
    assert ravi.delete(f'/api/documents/{document}').status_code == 403
    note = ravi.post('/api/recruitment/followups', json={'candidate_id': person, 'next_action': 'Call', 'due_date': '2030-01-01'})
    assert note.status_code == 200, note.text

    # Candidate history never shows submissions to jobs the user cannot see.
    admin.post('/api/tracker/submissions', json={'candidate_id': person, 'job_id': other_job})
    assert 'Secret Role' not in ravi.get(f'/api/tracker/candidates/{person}/history').text
    assert 'Secret Role' not in ravi.get(f'/api/candidates/{person}/360').text

    # View only: visible, no changes, no downloads of spreadsheets.
    assign('job', job, 'sana', 'view')
    assert job in sees(sana, 'jobs') and {(person, job), (own, job)} <= rows(sana)
    assert sana.get(f'/api/documents/{document}/download').status_code == 200
    assert sana.put(f'/api/tracker/submissions/{link}', json={'status': 'Selected'}).status_code == 403
    assert sana.post('/api/tracker/bulk-status', json={'ids': [link], 'status': 'Selected'}).status_code == 403
    assert sana.post('/api/tracker/submissions', json={'candidate_id': own, 'job_id': other_job}).status_code in (403, 422)
    assert sana.put(f'/api/jobs/{job}', json={'title': 'Renamed', 'client_id': fixture.cid}).status_code == 403
    assert sana.delete(f'/api/employment-history/999999').status_code in (403, 404)

    def exported(client, url):
        book = load_workbook(BytesIO(client.get(url).content))
        return ' '.join(str(cell.value) for sheet in book for row in sheet.iter_rows() for cell in row)

    assert 'Mine' not in exported(sana, '/api/tracker/export.xlsx')
    assert 'mine@example.test' not in exported(sana, '/api/export/candidates.xlsx')
    assert 'mine@example.test' in exported(ravi, '/api/export/candidates.xlsx')

    # View all, including records added later; still no changes.
    assert admin.post('/api/access/view-all', json={'user_id': ids['sana'], 'enabled': True}).status_code == 200
    assert {job, other_job} <= sees(sana, 'jobs') and person in sees(sana, 'candidates')
    assert sana.put(f'/api/jobs/{other_job}', json={'title': 'Renamed', 'client_id': fixture.cid}).status_code == 403
    assert admin.post('/api/access/view-all', json={'user_id': ids['sana'], 'enabled': False}).status_code == 200
    assert other_job not in sees(sana, 'jobs')

    # Assigning the candidate gives the profile; removing takes it away.
    assign('candidate', person, 'ravi', 'work')
    assert ravi.put(f'/api/candidates/{person}', json={'first_name': 'Hidden', 'email': 'hidden@example.test', 'phone': '9811111111',
                                                      'recruiter': 'Ravi Kumar'}).status_code == 200
    assert person in ravi.get('/api/access/me').json()['candidates']
    assign('job', job, 'ravi', 'none')
    assign('candidate', person, 'ravi', 'none')
    assert job not in sees(ravi, 'jobs') and person not in sees(ravi, 'candidates') and own in sees(ravi, 'candidates')

    # Choosing the recruiter on the job form assigns it too.
    assert admin.post('/api/ats/job', json={'record_id': other_job, 'core': {'recruiter': 'sana'}, 'extra': {}}).status_code == 200
    assert other_job in sees(sana, 'jobs')

print('PASS: assigned-only access checks')
