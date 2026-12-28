"""Candidate Tracker: one row per candidate/job submission, with its own status and history."""
import html
import io
import re
from datetime import date, datetime
from pathlib import Path

from fastapi import Depends, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, StreamingResponse
from openpyxl import Workbook
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from pydantic import BaseModel, Field
from sqlalchemy import Column, DateTime, Integer, String, Text, delete, event, inspect, insert, select

POSITIVE, NEGATIVE, PENDING = 'Positive', 'Negative', 'Pending / In-Progress'
_P, _N, _W = POSITIVE, NEGATIVE, PENDING
STATUS_GROUPS = [
    ('CV Submission & Screening', [
        ('Candidate Sourced', _W), ('CV Shared to HR', _W), ('CV Received by HR', _W), ('CV Seen by HR', _W),
        ('CV Rejected by HR', _N), ('CV Shared with Line Manager', _W), ('CV Shortlisted', _P), ('CV Rejected by LM', _N)]),
    ('Interview Process', [
        ('Interview Scheduled', _W), ('Interview Rescheduled', _W), ('Manager Not Available', _W), ('Going for Interview', _W),
        ('Not Going for Interview', _N), ('Candidate Not Responding', _N), ('Candidate Not Interested', _N),
        ('Reached for Interview', _W), ('Interview Done', _W), ('Shortlisted for Next Round', _P), ('Interview Rejected', _N)]),
    ('Test / Assessment', [
        ('Test Link Shared', _W), ('Test Pending', _W), ('Test Completed', _W), ('Test Cleared', _P), ('Test Not Cleared', _N)]),
    ('Selection & Documentation', [
        ('Selected', _P), ('Documents Required', _W), ('Documents Submitted', _P), ('Documents Not Submitted', _W)]),
    ('Offer & Joining', [
        ('Offer Released', _P), ('Offer Negotiation', _W), ('Revised Offer Shared', _W), ('Offer Accepted', _P),
        ('Offer Not Accepted', _N), ('Joined', _P), ('Not Joined', _N), ('Offer Cancelled by Client', _N)]),
    ('Position / Job Control', [('Position Filled', _N), ('Job on Hold', _W), ('Candidate on Hold', _W)]),
]
CATEGORY = {status: category for _, items in STATUS_GROUPS for status, category in items}
STATUSES = list(CATEGORY)
# Submissions in these states are over, so they no longer count as an open opportunity.
TERMINAL = {s for s, c in CATEGORY.items() if c == NEGATIVE and s != 'Candidate Not Responding'} | {'Joined'}
# Older code paths still write these two values.
LEGACY = {None: 'Candidate Sourced', '': 'Candidate Sourced', 'Sourced': 'Candidate Sourced', 'Submitted': 'CV Shared to HR'}


def _digits(phone):
    d = re.sub(r'\D', '', str(phone or ''))[-10:]
    return d if len(d) >= 7 and len(set(d)) > 1 else ''


def existing_candidate(db, Candidate, email, phone):
    """The candidate already holding this email or phone number, if any."""
    email, phone = str(email or '').strip().lower(), _digits(phone)
    email = email if '@' in email else ''
    if not email and not phone:
        return None
    # shortcut: linear scan of contact columns; add normalised indexed columns past ~100k candidates.
    by_phone = found = None
    everyone = db.query(Candidate.id, Candidate.email, Candidate.phone).order_by(Candidate.id)
    # Duplicates are checked against every candidate, including ones this user may not see.
    for cid, other_email, other_phone in everyone.execution_options(skip_access=True):
        if email and str(other_email or '').strip().lower() == email:
            found = cid
            break
        if phone and not by_phone and _digits(other_phone) == phone:
            by_phone = cid
    found = found or by_phone
    if not found:
        return None
    candidate = db.get(Candidate, found)
    if not candidate:
        raise HTTPException(409, 'This candidate already exists. Ask the administrator for access.')
    return candidate


def fill_blanks(record, values):
    """Add new information to an existing record without overwriting anything."""
    for key, value in values.items():
        if value not in (None, '') and getattr(record, key, None) in (None, ''):
            setattr(record, key, value)


def install(n):
    Base, app, db_dep = n['Base'], n['app'], n['db']
    Candidate, Job, Client, JobCandidate = n['Candidate'], n['Job'], n['Client'], n['JobCandidate']
    Document, Interview, Offer, Placement = n['Document'], n['Interview'], n['Offer'], n['Placement']

    class TrackerEntry(Base):
        __tablename__ = 'tracker_entries'
        job_candidate_id = Column(Integer, primary_key=True, autoincrement=False)
        location = Column(String(160), default='')
        hr_name = Column(String(160), default='')

    class TrackerHistory(Base):
        __tablename__ = 'tracker_status_history'
        id = Column(Integer, primary_key=True)
        job_candidate_id = Column(Integer, index=True)
        candidate_id = Column(Integer, index=True)
        job_id = Column(Integer)
        job_label = Column(String(240), default='')
        client_name = Column(String(180), default='')
        old_status = Column(String(60), default='')
        new_status = Column(String(60), default='')
        remarks = Column(Text, default='')
        changed_by = Column(String(100), default='')
        changed_at = Column(DateTime, default=datetime.utcnow)

    for model in (TrackerEntry, TrackerHistory):
        model.__table__.create(n['engine'], checkfirst=True)

    # ---- every status change is recorded, whichever screen or import made it ----
    def log(connection, link, old):
        job = connection.execute(select(Job.job_code, Job.title, Client.name).select_from(Job.__table__.outerjoin(
            Client.__table__, Client.id == Job.client_id)).where(Job.id == link.job_id)).first()
        connection.execute(insert(TrackerHistory).values(
            job_candidate_id=link.id, candidate_id=link.candidate_id, job_id=link.job_id,
            job_label=f'{job[0]} — {job[1]}' if job else '', client_name=(job[2] if job else '') or '',
            old_status=old or '', new_status=link.stage, remarks=getattr(link, '_remarks', ''),
            changed_by=n['actor_info']().get('username') or 'system', changed_at=datetime.utcnow()))
        link._remarks = ''

    @event.listens_for(JobCandidate, 'before_insert')
    def before_insert(mapper, connection, link):
        link.stage = LEGACY.get(link.stage, link.stage)
        if link.submitted_by in (None, '', 'web'):
            link.submitted_by = n['actor_info']().get('username') or link.submitted_by or ''

    @event.listens_for(JobCandidate, 'after_insert')
    def after_insert(mapper, connection, link):
        # SQLite can reuse the id of a deleted link; drop its leftover details.
        connection.execute(delete(TrackerEntry).where(TrackerEntry.job_candidate_id == link.id))
        log(connection, link, '')

    event.listen(JobCandidate.stage, 'set', lambda *args: None, active_history=True)

    @event.listens_for(JobCandidate, 'before_update')
    def before_update(mapper, connection, link):
        history = inspect(link).attrs.stage.history
        if not history.has_changes():
            return
        old = history.deleted[0] if history.deleted else ''
        link.stage = LEGACY.get(link.stage, link.stage)
        if link.stage != old:
            log(connection, link, old)

    @event.listens_for(Candidate, 'after_delete')
    def forget(mapper, connection, candidate):
        connection.execute(delete(TrackerHistory).where(TrackerHistory.candidate_id == candidate.id))

    # ---- reading ----
    def authorize(request, db, *needed):
        user = n['session_user'](request, db)
        if not user or not user.active:
            raise HTTPException(401, 'Sign in required')
        permissions = n['user_permissions'](db, user)
        missing = [p for p in needed if p not in permissions]
        if missing:
            raise HTTPException(403, 'Permission denied: ' + ', '.join(missing))
        return user

    def full_name(c):
        return f'{c.first_name or ""} {c.last_name or ""}'.strip()

    def tracker_rows(db):
        """One row per submission, plus one for each candidate not yet put against a job."""
        candidates = {c.id: c for c in db.query(Candidate).all()}
        jobs = {j.id: j for j in db.query(Job).all()}
        clients = {c.id: c.name for c in db.query(Client).all()}
        entries = {e.job_candidate_id: e for e in db.query(TrackerEntry).all()}
        resumes = {d.candidate_id: d for d in db.query(Document).filter(Document.category == 'Resume').order_by(Document.version, Document.id)}
        links = db.query(JobCandidate).all()
        latest = {(h.candidate_id, h.job_id): h.remarks for h in db.query(TrackerHistory).order_by(TrackerHistory.id) if h.remarks}
        unlinked = set(candidates) - {link.candidate_id for link in links}
        extras = n['job_extras'](db)
        own = n['job_extras'](db, 'candidate')
        rows = []
        for link, cid in [(x, x.candidate_id) for x in links] + [(None, cid) for cid in unlinked]:
            c = candidates.get(cid)
            job = jobs.get(link.job_id) if link else None
            if not c or (link and not job):
                continue
            entry = entries.get(link.id) if link else None
            resume = resumes.get(cid)
            added = (link.submitted_at if link else c.created_at)
            rows.append({
                'job_candidate_id': link.id if link else None, 'candidate_id': cid, 'candidate': full_name(c),
                'candidate_code': c.candidate_code or '', 'job_id': job.id if job else None,
                'job': job.title if job else '', 'job_code': job.job_code if job else '',
                'client': clients.get(job.client_id, '') if job else '',
                'location': (entry.location if entry else '') or c.city or '',
                'status': link.stage if link else '', 'category': CATEGORY.get(link.stage, PENDING) if link else '',
                'hr_name': (entry.hr_name if entry else '') or (extras.get(job.id, {}).get('requirement_owner', '') if job else ''),
                'candidate_recruiters': ', '.join(n['job_team'](c, own)),
                'job_recruiters': ', '.join(n['job_team'](job, extras)) if job else '',
                'submitted_on': added.date().isoformat() if added else '',
                'recruiter': (link.submitted_by if link else c.recruiter) or '',
                'remarks': latest.get((cid, link.job_id), '') if link else '',
                'cv': resume.filename if resume else '', 'phone': c.phone or '', 'email': c.email or '',
                'experience': c.total_experience, 'current_company': c.current_company or '',
                'designation': c.designation or '', 'current_ctc': c.current_ctc, 'expected_ctc': c.expected_ctc,
                'notice_period': c.notice_period,
            })
        return sorted(rows, key=lambda r: (r['candidate'].lower(), r['job'].lower()))

    def matches(row, q, job_id, start, end):
        if job_id and row['job_id'] != job_id:
            return False
        if start and row['submitted_on'] < start.isoformat():
            return False
        if end and row['submitted_on'] > end.isoformat():
            return False
        text = ' '.join(str(v) for v in row.values() if v is not None).lower()
        return all(word in text for word in q.lower().split())

    @app.get('/api/tracker/statuses')
    def statuses(request: Request, db=Depends(db_dep)):
        authorize(request, db)
        return [{'group': group, 'statuses': [{'name': s, 'category': c} for s, c in items]} for group, items in STATUS_GROUPS]

    @app.get('/api/tracker/rows')
    def rows(request: Request, q: str = '', job_id: int | None = None, from_date: date | None = None,
             to_date: date | None = None, db=Depends(db_dep)):
        authorize(request, db, 'candidates.view', 'jobs.view')
        return [r for r in tracker_rows(db) if matches(r, q, job_id, from_date, to_date)]

    @app.get('/api/tracker/summary')
    def summary(request: Request, db=Depends(db_dep)):
        authorize(request, db, 'jobs.view')
        counts = {s: 0 for s in STATUSES}
        for (stage,) in db.query(JobCandidate.stage):
            counts[stage] = counts.get(stage, 0) + 1
        categories = {c: 0 for c in (POSITIVE, NEGATIVE, PENDING)}
        for stage, count in counts.items():
            categories[CATEGORY.get(stage, PENDING)] += count
        return {'categories': categories, 'statuses': [
            {'status': s, 'category': CATEGORY.get(s, PENDING), 'count': c} for s, c in counts.items() if c]}

    @app.get('/api/tracker/choices')
    def choices(request: Request, db=Depends(db_dep)):
        """Values for the Location and HR Name dropdowns. HR names are grouped by client."""
        authorize(request, db, 'candidates.view', 'jobs.view')
        jobs = {j.id: j for j in db.query(Job).all()}
        extras = n['job_extras'](db)
        people = {}
        add = lambda client_id, name: (name or '').strip() and people.setdefault(client_id, set()).add(name.strip())
        for contact in db.query(n['ClientContact']).all():
            add(contact.client_id, contact.name)
        for job in jobs.values():
            add(job.client_id, extras.get(job.id, {}).get('requirement_owner'))
        locations = {j.location for j in jobs.values()} | {city for (city,) in db.query(Candidate.city)}
        for entry, job_id in db.query(TrackerEntry, JobCandidate.job_id).join(
                JobCandidate, JobCandidate.id == TrackerEntry.job_candidate_id):
            locations.add(entry.location)
            if job_id in jobs:
                add(jobs[job_id].client_id, entry.hr_name)
        return {'locations': sorted({x.strip() for x in locations if x and x.strip()}, key=str.lower),
                'jobs': {job_id: j.client_id for job_id, j in jobs.items()},
                'clients': {client_id: sorted(names, key=str.lower) for client_id, names in people.items()}}

    # ---- writing ----
    class Details(BaseModel):
        status: str | None = None
        remarks: str = Field(default='', max_length=5000)
        location: str | None = Field(default=None, max_length=160)
        hr_name: str | None = Field(default=None, max_length=160)

    class NewSubmission(Details):
        candidate_id: int
        job_id: int

    class Bulk(BaseModel):
        ids: list[int] = Field(min_length=1, max_length=500)
        status: str
        remarks: str = Field(default='', max_length=5000)

    class Schedule(BaseModel):
        ids: list[int] = Field(min_length=1, max_length=500)
        scheduled_at: datetime
        round: str = Field(default='Interview', max_length=80)
        mode: str = Field(default='Online', max_length=80)
        interviewer: str = Field(default='', max_length=160)
        location: str = Field(default='', max_length=200)
        meeting_link: str = Field(default='', max_length=500)
        remarks: str = Field(default='', max_length=5000)

    def check_status(status):
        if status not in CATEGORY:
            raise HTTPException(422, f'Unknown submission status: {status}')

    def apply(db, link, x):
        entry = db.get(TrackerEntry, link.id)
        if not entry:
            entry = TrackerEntry(job_candidate_id=link.id)
            db.add(entry)
        sent = x.model_fields_set
        for key in ('location', 'hr_name'):
            if key in sent:
                setattr(entry, key, (getattr(x, key) or '').strip())
        if x.status and x.status != link.stage:
            link._remarks = x.remarks.strip()
            link.stage = x.status
        elif x.remarks.strip():
            link._remarks = x.remarks.strip()
            log(db.connection(), link, link.stage)

    @app.post('/api/tracker/submissions')
    def add_submission(x: NewSubmission, request: Request, db=Depends(db_dep)):
        authorize(request, db, 'jobs.submit')
        if not db.get(Job, x.job_id) or not db.get(Candidate, x.candidate_id):
            raise HTTPException(422, 'Choose a valid candidate and job')
        if n['candidate_work_closed'](db, x.candidate_id):
            raise HTTPException(409, 'Reopen recruitment work before linking another job')
        if db.query(JobCandidate).filter_by(job_id=x.job_id, candidate_id=x.candidate_id).first():
            raise HTTPException(409, 'This candidate is already in the tracker for that job')
        status = x.status or 'Candidate Sourced'
        check_status(status)
        link = JobCandidate(job_id=x.job_id, candidate_id=x.candidate_id, stage=status)
        link._remarks = x.remarks.strip()
        db.add(link)
        db.flush()
        # A job with an HR owner needs nothing stored: the row shows the owner until someone picks another.
        if not (x.hr_name or '').strip() and not n['job_extras'](db).get(x.job_id, {}).get('requirement_owner'):
            previous = db.query(TrackerEntry.hr_name).join(
                JobCandidate, JobCandidate.id == TrackerEntry.job_candidate_id).filter(
                JobCandidate.job_id == x.job_id, TrackerEntry.hr_name != '').order_by(JobCandidate.id.desc()).first()
            x.hr_name = previous[0] if previous else ''
        x.status, x.remarks = None, ''
        apply(db, link, x)
        db.commit()
        return {'ok': True, 'id': link.id}

    @app.put('/api/tracker/submissions/{jcid}')
    def update_submission(jcid: int, x: Details, request: Request, db=Depends(db_dep)):
        authorize(request, db, 'jobs.edit')
        link = db.get(JobCandidate, jcid)
        if not link:
            raise HTTPException(404, 'Submission not found')
        if x.status:
            check_status(x.status)
        apply(db, link, x)
        db.commit()
        return {'ok': True}

    @app.post('/api/tracker/bulk-status')
    def bulk_status(x: Bulk, request: Request, db=Depends(db_dep)):
        authorize(request, db, 'jobs.edit')
        check_status(x.status)
        ids = set(x.ids)
        links = db.query(JobCandidate).filter(JobCandidate.id.in_(ids)).all()
        if len(links) != len(ids):
            raise HTTPException(404, 'Some selected submissions no longer exist; refresh the tracker')
        if len({link.job_id for link in links}) != 1:
            raise HTTPException(422, 'Bulk update works only on candidates submitted against the same job')
        for link in links:
            apply(db, link, Details(status=x.status, remarks=x.remarks))
        db.commit()
        return {'ok': True, 'updated': len(links)}

    @app.post('/api/tracker/schedule')
    def schedule(x: Schedule, request: Request, db=Depends(db_dep)):
        """Book the interview and move the tracker status, for one or several candidates of one job."""
        authorize(request, db, 'jobs.edit', 'interviews.create')
        if x.meeting_link and not x.meeting_link.startswith(('https://', 'http://')):
            raise HTTPException(422, 'Meeting link must start with https:// or http://')
        ids = set(x.ids)
        links = db.query(JobCandidate).filter(JobCandidate.id.in_(ids)).all()
        if len(links) != len(ids):
            raise HTTPException(404, 'Some selected submissions no longer exist; refresh the tracker')
        if len({link.job_id for link in links}) != 1:
            raise HTTPException(422, 'Bulk scheduling works only on candidates submitted against the same job')
        if any(n['candidate_work_closed'](db, link.candidate_id) for link in links):
            raise HTTPException(409, 'Reopen recruitment work before scheduling another interview')
        details = {k: getattr(x, k).strip() for k in ('mode', 'interviewer', 'location', 'meeting_link')}
        round_name, rescheduled = x.round.strip() or 'Interview', 0
        for link in links:
            # The same round still waiting to happen is moved, not booked twice.
            booked = db.query(Interview).filter(
                Interview.job_candidate_id == link.id, Interview.round == round_name,
                Interview.status.in_(['Scheduled', 'Confirmed', 'Rescheduled'])).order_by(Interview.id.desc()).first()
            if booked:
                rescheduled += 1
                booked.status = 'Rescheduled'
            else:
                booked = Interview(job_candidate_id=link.id, round=round_name, status='Scheduled')
                db.add(booked)
            booked.scheduled_at = x.scheduled_at.replace(tzinfo=None)
            for key, value in details.items():
                setattr(booked, key, value)
            status = 'Interview Rescheduled' if booked.status == 'Rescheduled' else 'Interview Scheduled'
            note = f'{round_name} on {booked.scheduled_at:%d-%m-%Y %H:%M}'
            apply(db, link, Details(status=status, remarks=f'{note}. {x.remarks.strip()}' if x.remarks.strip() else note))
        db.commit()
        return {'ok': True, 'scheduled': len(links) - rescheduled, 'rescheduled': rescheduled}

    # ---- history, CV, Excel ----
    @app.get('/api/tracker/candidates/{cid}/history')
    def history(cid: int, request: Request, db=Depends(db_dep)):
        authorize(request, db, 'candidates.view', 'jobs.view')
        c = db.get(Candidate, cid)
        if not c:
            raise HTTPException(404, 'Candidate not found')
        events = db.query(TrackerHistory).filter_by(candidate_id=cid).order_by(TrackerHistory.changed_at, TrackerHistory.id).all()
        submissions = {}
        for row in (r for r in tracker_rows(db) if r['candidate_id'] == cid and r['job_candidate_id']):
            link_id = row['job_candidate_id']
            submissions[row['job_id']] = {
                **row, 'history': [],
                'interviews': [{'round': i.round or '', 'scheduled_at': i.scheduled_at.isoformat() if i.scheduled_at else '',
                                'status': i.status or '', 'interviewer': i.interviewer or '', 'feedback': i.feedback or ''}
                               for i in db.query(Interview).filter_by(job_candidate_id=link_id).order_by(Interview.scheduled_at)],
                'offers': [{'status': o.status or '', 'joining_date': str(o.joining_date or '')}
                           for o in db.query(Offer).filter_by(job_candidate_id=link_id)],
                'placements': [{'joining_date': str(p.joining_date or ''), 'status': p.replacement_status or ''}
                               for p in db.query(Placement).filter_by(candidate_id=cid, job_id=row['job_id'])]}
        for e in events:
            key = e.job_id if e.job_id in submissions else (e.job_id, e.job_label)
            if key not in submissions:  # the job or link was removed; its history remains
                submissions[key] = {'job': e.job_label, 'job_code': '', 'client': e.client_name, 'status': e.new_status,
                                    'removed': True, 'history': [], 'interviews': [], 'offers': [], 'placements': []}
            submissions[key]['history'].append({
                'old': e.old_status, 'new': e.new_status, 'remarks': e.remarks or '', 'by': e.changed_by,
                'at': e.changed_at.isoformat() + 'Z'})
        resume = db.query(Document).filter_by(candidate_id=cid, category='Resume').first()
        return {'candidate': {**n['serialize_candidate'](c), 'has_cv': bool(resume),
                              'recruiters': n['job_team'](c, n['job_extras'](db, 'candidate'))}, 'submissions': list(submissions.values())}

    @app.get('/api/tracker/candidates/{cid}/cv')
    def view_cv(cid: int, request: Request, db=Depends(db_dep)):
        authorize(request, db, 'documents.view')
        doc = db.query(Document).filter_by(candidate_id=cid, category='Resume').order_by(
            Document.version.desc(), Document.id.desc()).first()
        path = Path(doc.storage_path) if doc and doc.storage_path else None
        if not path or not path.is_file():
            raise HTTPException(404, 'No CV file is available for this candidate')
        inline = {'.pdf': 'application/pdf', '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.txt': 'text/plain'}
        media = inline.get(Path(doc.filename).suffix.lower())
        if media:
            return FileResponse(path, media_type=media, filename=doc.filename, content_disposition_type='inline',
                                headers={'X-Content-Type-Options': 'nosniff'})
        text = n['extract_text'](path) or 'A preview is not available for this file type.'
        return HTMLResponse(
            f'<!doctype html><meta charset="utf-8"><title>{html.escape(doc.filename)}</title>'
            f'<body style="font:15px system-ui;max-width:850px;margin:24px auto;padding:0 16px"><h2>{html.escape(doc.filename)}</h2>'
            f'<p><a href="/api/documents/{doc.id}/download">Download original</a></p>'
            f'<pre style="white-space:pre-wrap">{html.escape(text)}</pre>')

    columns = [('Candidate Name', 'candidate'), ('Client', 'client'), ('Job', 'job'), ('Location', 'location'),
               ('Submission Status', 'status'), ('CV File', 'cv'), ('HR Name', 'hr_name'), ('Status Category', 'category'),
               ('Job Code', 'job_code'), ('Candidate Code', 'candidate_code'), ('Phone', 'phone'), ('Email', 'email'),
               ('Experience (Years)', 'experience'), ('Current Company', 'current_company'), ('Designation', 'designation'),
               ('Current CTC', 'current_ctc'), ('Expected CTC', 'expected_ctc'), ('Notice Period (Days)', 'notice_period'),
               ('Submitted On', 'submitted_on'),
               ('Recruiter', 'recruiter'), ('Job Recruiters', 'job_recruiters'), ('Candidate Recruiters', 'candidate_recruiters'), ('Latest Remarks', 'remarks')]

    @app.get('/api/tracker/export.xlsx')
    def export(request: Request, q: str = '', job_id: int | None = None, from_date: date | None = None,
               to_date: date | None = None, client: str = '', status: str = '', category: str = '', db=Depends(db_dep)):
        authorize(request, db, 'candidates.view', 'candidates.export', 'jobs.view')
        book = Workbook()
        sheet = book.active
        sheet.title = 'Candidate Tracker'
        sheet.append([title for title, _ in columns])
        for row in tracker_rows(db):
            exact = (('client', client), ('status', status), ('category', category))
            if not matches(row, q, job_id, from_date, to_date) or any(v and row[k] != v for k, v in exact):
                continue
            sheet.append([None] * len(columns))
            for cell, (_, key) in zip(sheet[sheet.max_row], columns):
                value = row[key]
                if isinstance(value, str):
                    cell.value = ILLEGAL_CHARACTERS_RE.sub('', value)
                    cell.data_type = 's'  # never let imported text run as a formula
                else:
                    cell.value = value
        for index, column in enumerate(sheet.columns):
            sheet.column_dimensions[column[0].column_letter].width = 24 if index < 7 else 18
        sheet.freeze_panes = 'B2'
        output = io.BytesIO()
        book.save(output)
        output.seek(0)
        job = db.get(Job, job_id) if job_id else None
        name = re.sub(r'[^A-Za-z0-9_-]+', '_', job.job_code if job else 'all_jobs')
        return StreamingResponse(output, media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                                 headers={'Content-Disposition': f'attachment; filename="candidate_tracker_{name}.xlsx"'})
