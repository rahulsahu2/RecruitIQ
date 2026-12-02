"""Explicit follow-up resolution and candidate-level work closure, without deleting history."""
import json
from datetime import date, datetime
from typing import Literal

from fastapi import Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import Boolean, Column, Date, DateTime, ForeignKey, Integer, String, Text

from .tracker import TERMINAL


def install(n):
    Base, app, db_dep = n['Base'], n['app'], n['db']
    Candidate, Activity = n['Candidate'], n['Activity']
    JobCandidate, Interview, Job = n['JobCandidate'], n['Interview'], n['Job']
    pending_interviews = {'Scheduled', 'Confirmed', 'Rescheduled', 'Feedback Pending', 'On Hold'}
    terminal_stages = {'Rejected', 'Withdrawn', 'Cancelled', 'Joined', 'Closed', 'Not Joined'} | TERMINAL

    class FollowupResolution(Base):
        __tablename__ = 'followup_resolutions'
        activity_id = Column(Integer, ForeignKey('activities.id', ondelete='CASCADE'), primary_key=True)
        due_date = Column(Date)
        status = Column(String(20), default='Pending', nullable=False)
        note = Column(Text, default='')
        resolved_at = Column(DateTime)
        resolved_by = Column(String(160), default='')

    class RecruitmentWork(Base):
        __tablename__ = 'recruitment_work'
        candidate_id = Column(Integer, ForeignKey('candidates.id', ondelete='CASCADE'), primary_key=True)
        status = Column(String(20), default='Open', nullable=False)
        outcome = Column(String(30), default='')
        note = Column(Text, default='')
        previous_status = Column(String(60), default='Active')
        completed_at = Column(DateTime)
        completed_by = Column(String(160), default='')

    class StatusColourPreference(Base):
        __tablename__ = 'status_colour_preferences'
        user_id = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'), primary_key=True)
        enabled = Column(Boolean, default=False, nullable=False)

    for table in (FollowupResolution, RecruitmentWork, StatusColourPreference):
        table.__table__.create(n['engine'], checkfirst=True)

    def authorize(request, db, permission=None):
        user = n['session_user'](request, db)
        if not user or not user.active:
            raise HTTPException(401, 'Sign in required')
        if permission and permission not in n['user_permissions'](db, user):
            raise HTTPException(403, 'Permission denied')
        return user

    def candidate(db, cid):
        row = db.get(Candidate, cid)
        if not row:
            raise HTTPException(404, 'Candidate not found')
        return row

    def work_closed(db, cid):
        work = db.get(RecruitmentWork, cid)
        return bool(work and work.status == 'Completed')

    n['candidate_work_closed'] = work_closed

    def cleanup(db, cid):
        activity_ids = db.query(Activity.id).filter_by(candidate_id=cid)
        db.query(FollowupResolution).filter(FollowupResolution.activity_id.in_(activity_ids)).delete(synchronize_session=False)
        db.query(RecruitmentWork).filter_by(candidate_id=cid).delete(synchronize_session=False)

    n['cleanup_recruitment_work'] = cleanup

    def work_dict(work):
        return {'status': work.status if work else 'Open', 'outcome': work.outcome if work else '',
                'note': work.note if work else '', 'completed_at': str(work.completed_at or '') if work else '',
                'completed_by': work.completed_by if work else ''}

    def open_opportunities(db, cid):
        out = []
        for link in db.query(JobCandidate).filter_by(candidate_id=cid).all():
            job = db.get(Job, link.job_id)
            latest = db.query(Interview).filter_by(job_candidate_id=link.id).order_by(Interview.scheduled_at.desc(), Interview.id.desc()).first()
            if job and job.status not in {'Closed', 'Cancelled'} and link.stage not in terminal_stages:
                if not latest or latest.status not in {'Rejected', 'Withdrawn', 'Not Joined'}:
                    out.append({'job_id': job.id, 'job': job.title, 'stage': link.stage})
        return out

    def pending_for(db, cid):
        return db.query(Interview).join(JobCandidate, Interview.job_candidate_id == JobCandidate.id).filter(
            JobCandidate.candidate_id == cid, Interview.status.in_(pending_interviews)).all()

    def resolution_dict(activity, resolution, db):
        c = db.get(Candidate, activity.candidate_id)
        return {'id': activity.id, 'candidate_id': activity.candidate_id,
                'candidate': f'{c.first_name or ""} {c.last_name or ""}'.strip() if c else '',
                'next_action': activity.next_action or '', 'date': str(activity.next_action_date or (resolution.due_date if resolution else '') or ''),
                'recruiter': activity.recruiter or '', 'notes': activity.notes or '',
                'status': resolution.status if resolution else 'Pending',
                'completion_note': resolution.note if resolution else '',
                'resolved_at': str(resolution.resolved_at or '') if resolution else '',
                'resolved_by': resolution.resolved_by if resolution else ''}

    def resolve(db, activity, status, note, username):
        row = db.get(FollowupResolution, activity.id)
        if not row:
            row = FollowupResolution(activity_id=activity.id, due_date=activity.next_action_date)
            db.add(row)
        if activity.next_action_date:
            row.due_date = activity.next_action_date
        row.status, row.note = status, note
        if status == 'Pending':
            activity.next_action_date = row.due_date
            row.resolved_at, row.resolved_by = None, ''
        else:
            # Existing counts, reminders and automations only query non-null due dates.
            # Keep the original date in resolution history, not in the active queue.
            activity.next_action_date = None
            row.resolved_at, row.resolved_by = datetime.utcnow(), username
        return row

    @app.get('/api/recruitment/followups')
    def followups(request: Request, status: str = 'Pending', candidate_id: int | None = None, db=Depends(db_dep)):
        authorize(request, db, 'tasks.view')
        if status not in {'Pending', 'Completed', 'Cancelled', 'All'}:
            raise HTTPException(422, 'Invalid follow-up status')
        query = db.query(Activity).outerjoin(FollowupResolution, FollowupResolution.activity_id == Activity.id).filter(
            (Activity.next_action_date.isnot(None)) | (FollowupResolution.activity_id.isnot(None)))
        if candidate_id is not None:
            query = query.filter(Activity.candidate_id == candidate_id)
        resolutions = {r.activity_id: r for r in db.query(FollowupResolution).all()}
        rows = [resolution_dict(a, resolutions.get(a.id), db) for a in query.all()]
        return sorted([r for r in rows if status == 'All' or r['status'] == status], key=lambda r: (r['date'], r['id']))

    class FollowupChange(BaseModel):
        status: Literal['Pending', 'Completed', 'Cancelled']
        note: str = Field(default='', max_length=5000)
        due_date: date | None = None

    @app.put('/api/recruitment/followups/{aid}')
    def change_followup(aid: int, x: FollowupChange, request: Request, db=Depends(db_dep)):
        user = authorize(request, db, 'candidates.edit')
        a = db.get(Activity, aid)
        if not a or not (a.next_action_date or db.get(FollowupResolution, aid)):
            raise HTTPException(404, 'Follow-up not found')
        if x.status == 'Pending' and work_closed(db, a.candidate_id):
            raise HTTPException(409, 'Reopen recruitment work before reopening this follow-up')
        before = resolution_dict(a, db.get(FollowupResolution, aid), db)
        if x.due_date is not None:
            if x.status != 'Pending':
                raise HTTPException(422, 'Only a pending follow-up can be rescheduled')
            a.next_action_date = x.due_date
        row = resolve(db, a, x.status, x.note, user.username)
        n['audit'](db, 'followup_' + x.status.lower(), 'Candidate', a.candidate_id,
                   json.dumps({'activity_id': aid, 'before': before, 'after': resolution_dict(a, row, db)}))
        return {'ok': True, 'id': aid}

    class NewFollowup(BaseModel):
        candidate_id: int
        next_action: str = Field(min_length=1, max_length=160)
        due_date: date
        notes: str = Field(default='', max_length=5000)
        recruiter: str = Field(default='', max_length=100)

    @app.post('/api/recruitment/followups')
    def add_followup(x: NewFollowup, request: Request, db=Depends(db_dep)):
        user = authorize(request, db, 'candidates.edit')
        candidate(db, x.candidate_id)
        if work_closed(db, x.candidate_id):
            raise HTTPException(409, 'Reopen recruitment work before adding a follow-up')
        if not x.next_action.strip():
            raise HTTPException(422, 'Enter a next action')
        row = Activity(candidate_id=x.candidate_id, activity_type='Follow-up', next_action=x.next_action.strip(),
                       next_action_date=x.due_date, notes=x.notes, recruiter=x.recruiter or user.username)
        db.add(row)
        db.flush()
        n['audit'](db, 'followup_created', 'Candidate', x.candidate_id, json.dumps({'activity_id': row.id, 'due_date': str(x.due_date)}))
        return {'ok': True, 'id': row.id}

    @app.get('/api/recruitment/candidates/{cid}/work')
    def read_work(cid: int, request: Request, db=Depends(db_dep)):
        authorize(request, db, 'candidates.view')
        candidate(db, cid)
        return {**work_dict(db.get(RecruitmentWork, cid)), 'active_opportunities': open_opportunities(db, cid),
                'pending_interviews': len(pending_for(db, cid)),
                'pending_followups': db.query(Activity).filter(Activity.candidate_id == cid, Activity.next_action_date.isnot(None)).count()}

    class WorkChange(BaseModel):
        status: Literal['Open', 'Completed']
        outcome: Literal['', 'Joined', 'Rejected', 'Withdrawn', 'Other'] = ''
        note: str = Field(default='', max_length=5000)
        clear_followups: bool = False

    @app.put('/api/recruitment/candidates/{cid}/work')
    def change_work(cid: int, x: WorkChange, request: Request, db=Depends(db_dep)):
        user = authorize(request, db, 'candidates.edit')
        c = candidate(db, cid)
        work = db.get(RecruitmentWork, cid)
        before = work_dict(work)
        if x.status == 'Completed':
            if not x.outcome:
                raise HTTPException(422, 'Choose the final outcome')
            if x.outcome in {'Other', 'Withdrawn'} and not x.note.strip():
                raise HTTPException(422, 'Enter a closure reason')
            if pending_for(db, cid):
                raise HTTPException(409, 'Record or cancel pending interviews before marking recruitment work done')
            if x.outcome == 'Rejected' and open_opportunities(db, cid):
                raise HTTPException(409, 'Other organizations still have active opportunities. Record their outcomes first')
        if not work:
            work = RecruitmentWork(candidate_id=cid, previous_status=c.status or 'Active')
            db.add(work)
        if x.status == 'Completed':
            if work.status != 'Completed':
                work.previous_status = c.status or 'Active'
            work.status, work.outcome, work.note = x.status, x.outcome, x.note
            work.completed_at, work.completed_by = datetime.utcnow(), user.username
            if x.outcome in {'Joined', 'Rejected'}:
                c.status = x.outcome
            if x.clear_followups:
                for a in db.query(Activity).filter(Activity.candidate_id == cid, Activity.next_action_date.isnot(None)).all():
                    resolve(db, a, 'Cancelled', 'Recruitment work completed: ' + x.outcome, user.username)
        else:
            if work.status == 'Completed' and c.status == work.outcome:
                c.status = work.previous_status
            work.status, work.outcome, work.note = 'Open', '', x.note
            work.completed_at, work.completed_by = None, ''
        n['audit'](db, 'recruitment_work_' + x.status.lower(), 'Candidate', cid,
                   json.dumps({'before': before, 'after': work_dict(work), 'clear_followups': x.clear_followups}))
        return {'ok': True, **work_dict(work)}

    @app.get('/api/recruitment/status-colours')
    def preference(request: Request, db=Depends(db_dep)):
        user = authorize(request, db)
        row = db.get(StatusColourPreference, user.id)
        return {'enabled': bool(row and row.enabled)}

    class ColourChange(BaseModel):
        enabled: bool

    @app.put('/api/recruitment/status-colours')
    def save_preference(x: ColourChange, request: Request, db=Depends(db_dep)):
        user = authorize(request, db)
        row = db.get(StatusColourPreference, user.id)
        if not row:
            row = StatusColourPreference(user_id=user.id)
            db.add(row)
        row.enabled = x.enabled
        db.commit()
        return {'enabled': row.enabled}

    @app.get('/api/recruitment/candidate-states')
    def candidate_states(request: Request, db=Depends(db_dep)):
        authorize(request, db, 'candidates.view')
        works = {r.candidate_id: r for r in db.query(RecruitmentWork).all()}
        interview_candidates = {cid for (cid,) in db.query(JobCandidate.candidate_id).join(
            Interview, Interview.job_candidate_id == JobCandidate.id).filter(Interview.status.in_(pending_interviews)).distinct().all()}
        out = []
        for c in db.query(Candidate).all():
            work = works.get(c.id)
            closed = bool(work and work.status == 'Completed')
            if (closed and work.outcome == 'Joined') or (not closed and c.status == 'Joined'):
                colour, label = 'joined', 'Joined'
            elif closed:
                colour, label = ('rejected' if work.outcome == 'Rejected' else 'closed'), 'Work done — ' + work.outcome
            elif c.id in interview_candidates:
                colour, label = 'interview', 'Interview lined up / awaiting feedback'
            elif c.status in {'Rejected', 'Archived', 'Not Interested', 'Do Not Contact'}:
                colour, label = 'rejected', c.status
            elif c.status in {'Selected', 'Offer', 'Submitted', 'Interested'}:
                colour, label = 'active', c.status
            else:
                colour, label = 'new', 'No interview assigned'
            out.append({'candidate_id': c.id, 'candidate_code': c.candidate_code, 'status': c.status,
                        'work_status': 'Completed' if closed else 'Open', 'outcome': work.outcome if work else '',
                        'colour': colour, 'label': label})
        return out

    # A closed case is not a new potential match. Keep existing links visible as history.
    original_matching = n['compute_matching_candidates']

    def matching(db, job, *args, **kwargs):
        closed = {r.candidate_id for r in db.query(RecruitmentWork).filter_by(status='Completed').all()}
        linked = {cid for (cid,) in db.query(JobCandidate.candidate_id).filter_by(job_id=job.id).all()}
        return [r for r in original_matching(db, job, *args, **kwargs) if r['id'] not in closed or r['id'] in linked]

    n['compute_matching_candidates'] = matching
