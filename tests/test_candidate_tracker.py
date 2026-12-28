"""Candidate Tracker and one-record-per-candidate checks; reuses the disposable ATS fixture."""
from io import BytesIO

import test_ats_inputs as fixture
from fastapi.testclient import TestClient
from openpyxl import load_workbook

from app.main import app
from app.tracker import CATEGORY, STATUSES

assert len(STATUSES) == 39 and STATUSES[0] == 'Candidate Sourced' and STATUSES[-1] == 'Candidate on Hold'
assert set(CATEGORY.values()) == {'Positive', 'Negative', 'Pending / In-Progress'}

with TestClient(app) as c:
    for url in ('/api/tracker/rows', '/api/tracker/export.xlsx', '/api/tracker/candidates/1/cv'):
        assert c.get(url).status_code == 401, url
    assert c.post('/api/auth/login', json={'username': 'admin', 'password': 'TestOnly!234'}).status_code == 200
    job = lambda title: c.post('/api/ats/job', json={'core': {'title': title, 'client_id': fixture.cid}}).json()['id']
    first, second = job('Tracker Job A'), job('Tracker Job B')

    # One record per candidate, whichever way they are uploaded.
    made = c.post('/api/candidates', json={'first_name': 'Asha', 'email': 'asha@example.test', 'phone': '+91 98765 43210', 'city': 'Pune'}).json()
    assert made['existing'] is False
    again = c.post('/api/candidates', json={'first_name': 'Other', 'phone': '09876543210', 'designation': 'Analyst'}).json()
    assert again['id'] == made['id'] and again['existing'] and again['first_name'] == 'Asha' and again['designation'] == 'Analyst'
    ats = c.post('/api/ats/candidate', json={'core': {'first_name': 'Again', 'email': 'ASHA@example.test', 'state': 'MH'}, 'extra': {}}).json()
    assert ats['id'] == made['id'] and ats['existing'], ats
    csv = b'Name,Email,Phone,City\nAsha K,asha@example.test,,\nNew Person,new@example.test,9000011111,Delhi\n'
    imported = c.post('/api/import/candidates', files={'file': ('people.csv', csv, 'text/csv')}).json()
    assert (imported['created'], imported['updated'], imported['errors']) == (1, 1, 0), imported
    kept = c.get(f"/api/candidates/{made['id']}").json()
    assert kept['city'] == 'Pune' and kept['phone'] == '+91 98765 43210' and kept['state'] == 'MH', kept
    cid = made['id']

    rows = lambda **params: c.get('/api/tracker/rows', params=params).json()
    mine = lambda: [r for r in rows() if r['candidate_id'] == cid]
    # Uploaded but not submitted: listed once, with no job. Open jobs never appear on their own.
    assert len(mine()) == 1 and mine()[0]['job_candidate_id'] is None
    assert not any(r['job_id'] in (first, second) for r in rows())

    one = c.post('/api/tracker/submissions', json={'candidate_id': cid, 'job_id': first, 'hr_name': 'Meera HR', 'remarks': 'first contact'})
    assert one.status_code == 200, one.text
    two = c.post('/api/tracker/submissions', json={'candidate_id': cid, 'job_id': second, 'location': 'Mumbai'})
    assert two.status_code == 200, two.text
    one, two = one.json()['id'], two.json()['id']
    assert c.post('/api/tracker/submissions', json={'candidate_id': cid, 'job_id': first}).status_code == 409
    assert {(r['job_id'], r['location'], r['status']) for r in mine()} == {(first, 'Pune', 'Candidate Sourced'), (second, 'Mumbai', 'Candidate Sourced')}

    # Each submission has its own status and history.
    assert c.put(f'/api/tracker/submissions/{one}', json={'status': 'CV Shortlisted', 'remarks': 'good fit'}).status_code == 200
    state = {r['job_candidate_id']: r for r in mine()}
    assert state[one]['status'] == 'CV Shortlisted' and state[one]['category'] == 'Positive' and state[one]['hr_name'] == 'Meera HR'
    assert state[two]['status'] == 'Candidate Sourced'
    assert c.put(f'/api/tracker/submissions/{one}', json={'status': 'Made up'}).status_code == 422
    assert c.put(f'/api/tracker/submissions/{one}', json={'remarks': 'called again'}).status_code == 200
    assert c.put(f'/api/tracker/submissions/{one}', json={'hr_name': 'New HR'}).status_code == 200

    # Bulk: same job only, and all-or-nothing.
    other = next(r for r in rows() if r['email'] == 'new@example.test')['candidate_id']
    peer = c.post('/api/tracker/submissions', json={'candidate_id': other, 'job_id': first}).json()['id']
    assert next(r for r in rows() if r['job_candidate_id'] == peer)['hr_name'] == 'New HR'
    assert c.post('/api/tracker/bulk-status', json={'ids': [one, two], 'status': 'Selected'}).status_code == 422
    assert c.post('/api/tracker/bulk-status', json={'ids': [one, 999999], 'status': 'Selected'}).status_code == 404
    done = c.post('/api/tracker/bulk-status', json={'ids': [one, peer], 'status': 'Interview Scheduled', 'remarks': 'batch'})
    assert done.status_code == 200 and done.json()['updated'] == 2
    assert [r['status'] for r in mine() if r['job_candidate_id'] == two] == ['Candidate Sourced']

    # Older screens write through the same history, with legacy values translated.
    assert c.put(f'/api/job-candidates/{two}', json={'candidate_id': cid, 'stage': 'Submitted'}).status_code == 200

    history = c.get(f'/api/tracker/candidates/{cid}/history').json()
    assert history["candidate"]["name"] == "Asha K" and len(history["submissions"]) == 2  # imports update by design
    by_job = {s['job_id']: s for s in history['submissions']}
    assert [(e['old'], e['new'], e['remarks']) for e in by_job[first]['history']] == [
        ('', 'Candidate Sourced', 'first contact'), ('Candidate Sourced', 'CV Shortlisted', 'good fit'),
        ('CV Shortlisted', 'CV Shortlisted', 'called again'), ('CV Shortlisted', 'Interview Scheduled', 'batch')]
    assert [e['new'] for e in by_job[second]['history']] == ['Candidate Sourced', 'CV Shared to HR']
    assert all(e['by'] == 'admin' and e['at'] for s in history['submissions'] for e in s['history'])

    # Search, date range, summary and Excel.
    assert {r['job_candidate_id'] for r in rows(q='asha mumbai')} == {two}
    assert rows(from_date='2999-01-01') == [] and rows(to_date='2000-01-01') == []
    summary = c.get('/api/tracker/summary').json()
    assert sum(summary['categories'].values()) == sum(s['count'] for s in summary['statuses'])
    assert c.put(f'/api/tracker/submissions/{one}', json={'location': '=1+1'}).status_code == 200
    book = load_workbook(BytesIO(c.get('/api/tracker/export.xlsx', params={'job_id': first}).content))
    sheet = list(book.active.iter_rows())
    assert [x.value for x in sheet[0][:7]] == ['Candidate Name', 'Client', 'Job', 'Location', 'Submission Status', 'CV File', 'HR Name']
    assert len(sheet) == 3 and {r[2].value for r in sheet[1:]} == {'Tracker Job A'}
    assert any(r[3].value == '=1+1' and r[3].data_type == 's' for r in sheet[1:])

    only = c.get('/api/tracker/export.xlsx', params={'status': 'Interview Scheduled', 'client': 'ATS Test Client'})
    assert load_workbook(BytesIO(only.content)).active.max_row == 3
    assert load_workbook(BytesIO(c.get('/api/tracker/export.xlsx', params={'category': 'Negative'}).content)).active.max_row == 1

    # CV viewing.
    assert c.get(f'/api/tracker/candidates/{cid}/cv').status_code == 404
    assert c.post(f'/api/candidates/{cid}/documents', data={'category': 'Resume'}, files={'file': ('cv.txt', b'My CV', 'text/plain')}).status_code == 200
    shown = c.get(f'/api/tracker/candidates/{cid}/cv')
    assert shown.content == b'My CV' and shown.headers['content-disposition'].startswith('inline')
    assert mine()[0]['cv'] == 'cv.txt'

    # Candidate search: keyword covers skills and does not match everyone.
    assert c.post(f'/api/candidates/{cid}/skills', json={'skill': 'Snowflake'}).status_code == 200
    assert [x['id'] for x in c.get('/api/candidates', params={'keyword': 'snowflake'}).json()] == [cid]

    # Exporting ticked candidates gives those only; an unreadable list gives nobody.
    for ids, expected in ((str(cid), 1), ('junk', 0)):
        picked = c.get('/api/export/candidates.xlsx', params={'candidate_ids': ids})
        assert load_workbook(BytesIO(picked.content))['Candidates'].max_row == expected + 1, ids

    # HR / requirement owner and several recruiters per job.
    owned = c.post('/api/ats/job', json={'core': {'title': 'Owned Job', 'client_id': fixture.cid, 'recruiter': 'Primary Rec'},
                                         'extra': {'requirement_owner': 'Ritu HR', 'co_recruiters': 'Second Rec\nThird Rec'}}).json()['id']
    person = c.post('/api/candidates', json={'first_name': 'Owner', 'email': 'owner@example.test'}).json()['id']
    link = c.post('/api/tracker/submissions', json={'candidate_id': person, 'job_id': owned}).json()['id']
    row = next(r for r in rows() if r['job_candidate_id'] == link)
    assert row['hr_name'] == 'Ritu HR' and row['job_recruiters'] == 'Primary Rec, Second Rec, Third Rec', row
    assert link in {r['job_candidate_id'] for r in rows(q='third rec')}
    choices = c.get('/api/tracker/choices').json()
    assert 'Ritu HR' in choices['clients'][str(choices['jobs'][str(owned)])] and 'Pune' in choices['locations']
    assert c.put(f'/api/tracker/submissions/{link}', json={'hr_name': 'Other HR'}).status_code == 200
    assert next(r for r in rows() if r['job_candidate_id'] == link)['hr_name'] == 'Other HR'
    listed = next(j for j in c.get('/api/jobs').json() if j['id'] == owned)
    assert listed['recruiter'] == 'Primary Rec' and listed['recruiters'] == ['Primary Rec', 'Second Rec', 'Third Rec']
    assert {r['recruiter']: r['jobs'] for r in c.get('/api/reports/recruiter').json()}['Second Rec'] == 1
    assert 'Primary Rec, Second Rec, Third Rec' in c.get('/api/export/jobs.csv').text
    # Saving the job again without these inputs keeps them.
    assert c.post('/api/ats/job', json={'record_id': owned, 'core': {}, 'extra': {}}).status_code == 200
    assert c.get(f'/api/ats/job/{owned}').json()['data']['requirement_owner'] == 'Ritu HR'

    # Scheduling from the tracker books the interview and moves the status; booking the same round again moves it.
    booking = {'ids': [link], 'scheduled_at': '2027-01-05T11:30', 'round': 'HR', 'mode': 'Online', 'interviewer': 'Meera'}
    assert c.post('/api/tracker/schedule', json=booking).json() == {'ok': True, 'scheduled': 1, 'rescheduled': 0}
    assert next(r for r in rows() if r['job_candidate_id'] == link)['status'] == 'Interview Scheduled'
    moved = c.post('/api/tracker/schedule', json={**booking, 'scheduled_at': '2027-01-06T15:00'}).json()
    assert moved['rescheduled'] == 1
    booked = [i for i in c.get('/api/interviews').json() if i['job_candidate_id'] == link]
    assert len(booked) == 1 and booked[0]['scheduled_at'].startswith('2027-01-06T15:00') and booked[0]['status'] == 'Rescheduled'
    assert next(r for r in rows() if r['job_candidate_id'] == link)['status'] == 'Interview Rescheduled'
    other = next(r['job_candidate_id'] for r in rows() if r['job_candidate_id'] and r['job_id'] != owned)
    assert c.post('/api/tracker/schedule', json={**booking, 'ids': [link, other]}).status_code == 422
    for bad in ({'scheduled_at': 'soon'}, {'meeting_link': 'javascript:alert(1)'}):
        assert c.post('/api/tracker/schedule', json={**booking, **bad}).status_code == 422, bad

    assert listed['hr_owner'] == 'Ritu HR' and 'HR Owner' in c.get('/api/export/jobs.csv').text
    # A candidate can have several recruiters too.
    shared = c.post('/api/ats/candidate', json={'core': {'first_name': 'Shared', 'email': 'shared@example.test', 'recruiter': 'Primary Rec'},
                                             'extra': {'co_recruiters': 'Fourth Rec'}}).json()['id']
    assert next(r for r in rows(q='fourth rec') if r['candidate_id'] == shared)['candidate_recruiters'] == 'Primary Rec, Fourth Rec'
    assert {r['recruiter']: r['candidates'] for r in c.get('/api/reports/recruiter').json()}['Fourth Rec'] == 1
    assert 'Primary Rec, Fourth Rec' in c.get('/api/export/candidates.csv').text

    for person in (next(x for x in c.get('/api/candidates').json() if x['id'] == shared), c.get(f'/api/candidates/{shared}').json(),
                   c.get(f'/api/tracker/candidates/{shared}/history').json()['candidate']):
        assert person['recruiters'] == ['Primary Rec', 'Fourth Rec'], person

    # A negative outcome ends that opportunity only.
    assert c.put(f'/api/tracker/submissions/{one}', json={'status': 'Interview Rejected'}).status_code == 200
    work = c.get(f'/api/recruitment/candidates/{cid}/work').json()
    assert [o['job_id'] for o in work['active_opportunities']] == [second]
print('PASS: tracker rows, per-job status and history, bulk update, search, Excel, CV view and single candidate records')
