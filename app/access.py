"""Who can see and change which job or candidate.

Administrators and managers: everything. Anyone else sees only what they created, what they are named on as
recruiter, what an administrator shared with them view only, and the candidates submitted to those jobs.
The rule is applied to every ORM query and checked on every save, so screens do not each need their own filter.
"""
import json
import re
from contextvars import ContextVar

from fastapi import Depends, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy import Column, Integer, String, UniqueConstraint, and_, delete, event, false, insert, inspect, or_, select
from sqlalchemy.orm import Session, with_loader_criteria

FULL_ROLES = {'admin', 'superadmin', 'manager'}
# Restricted user of the current request; None means no filtering (administrators, scheduler, startup).
_scope: ContextVar[dict | None] = ContextVar('recruitiq_access', default=None)
# Downloads and outgoing copies: view-only records are left out.
_TAKES_COPY = re.compile(r'/export|\.xlsx$|\.csv$|submission-pack|anonymized-resume|client-profile')


def install(n):
    Base, app, db_dep, engine = n['Base'], n['app'], n['db'], n['engine']
    Candidate, Job, JobCandidate, User = n['Candidate'], n['Job'], n['JobCandidate'], n['User']

    class RecordAccess(Base):
        __tablename__ = 'record_access'
        __table_args__ = (UniqueConstraint('entity_type', 'entity_id', 'user_id', name='uq_record_access'),)
        id = Column(Integer, primary_key=True)
        entity_type = Column(String(20), nullable=False)  # 'job', 'candidate' or 'all'
        entity_id = Column(Integer, nullable=False)
        user_id = Column(Integer, nullable=False, index=True)
        level = Column(String(10), nullable=False, default='work')  # 'work' or 'view'
        name = Column(String(160), default='')  # recruiter name on the record that gave 'work'

    first_run = not inspect(engine).has_table('record_access')
    RecordAccess.__table__.create(engine, checkfirst=True)
    rec = RecordAccess.__table__
    models = {mapper.class_.__name__: mapper.class_ for mapper in Base.registry.mappers}
    ATSInput = models['ATSInput']

    # ---- which ids a user holds (table aliases keep subqueries from correlating with the outer query) ----
    def held(kind, model, uid, levels):
        table = model.__table__.alias()
        granted = select(rec.c.entity_id).where(rec.c.entity_type == kind, rec.c.user_id == uid, rec.c.level.in_(levels))
        return select(table.c.id).where(or_(table.c.created_by_user_id == uid, table.c.id.in_(granted)))

    def linked_candidates(uid, levels):
        link = JobCandidate.__table__.alias()
        return select(link.c.candidate_id).where(link.c.job_id.in_(held('job', Job, uid, levels)))

    def criteria(scope):
        uid = scope['uid']
        levels = ['work'] if scope['export'] else ['work', 'view']
        jobs = held('job', Job, uid, levels)
        own = held('candidate', Candidate, uid, levels)
        linked = linked_candidates(uid, levels)
        links = JobCandidate.__table__.alias()
        link_ids = select(links.c.id).where(links.c.job_id.in_(jobs))

        def candidate(column):
            return or_(column.in_(own), column.in_(linked))

        out = []
        for name, model in models.items():
            columns = model.__table__.c.keys()
            if name == 'Candidate':
                rule = or_(model.created_by_user_id == uid, candidate(model.id))
            elif name == 'Job':
                rule = or_(model.created_by_user_id == uid, model.id.in_(jobs))
            elif name == 'JobCandidate':
                rule = model.job_id.in_(jobs)
            elif name == 'Document':
                interview = models['Interview'].__table__.alias()
                rule = or_(candidate(model.candidate_id), and_(model.candidate_id.is_(None), or_(
                    model.entity_type.in_(['client', 'company']),
                    and_(model.entity_type == 'job', model.entity_id.in_(jobs)),
                    and_(model.entity_type == 'interview', model.entity_id.in_(
                        select(interview.c.id).where(interview.c.job_candidate_id.in_(link_ids)))))))
            elif name in ('Activity', 'Communication', 'TelegramMessageLog', 'AlertLog') and 'candidate_id' in columns:
                loose = model.candidate_id.is_(None)
                if 'job_id' in columns:
                    loose = and_(loose, model.job_id.is_(None))
                rule = or_(loose, candidate(model.candidate_id))
                if 'job_id' in columns:
                    rule = or_(rule, model.job_id.in_(jobs))
            elif name in ('ImportBatch', 'ScheduledExport') and 'created_by_user_id' in columns:
                rule = model.created_by_user_id == uid
            elif 'job_id' in columns and name in ('TrackerHistory', 'JobCandidateSelection', 'SubmissionLog', 'SubmissionItem'):
                rule = model.job_id.in_(jobs)
            elif 'job_candidate_id' in columns:
                rule = model.job_candidate_id.in_(link_ids)
            elif 'candidate_id' in columns:
                rule = candidate(model.candidate_id)
            else:
                continue
            out.append(with_loader_criteria(model, rule, include_aliases=True))
        return out

    @event.listens_for(Session, 'do_orm_execute')
    def limit_reads(state):
        scope = _scope.get()
        if scope is None or state.execution_options.get('skip_access') or state.is_column_load or state.is_relationship_load:
            return
        if scope['view_all'] and not scope['export']:
            return
        if state.is_select or state.is_update or state.is_delete:
            state.statement = state.statement.options(*criteria(scope))

    # ---- writing ----
    def has(connection, query):
        return connection.execute(query.limit(1)).first() is not None

    def works_on(connection, kind, record_id, uid):
        if not record_id:
            return False
        model = Job if kind == 'job' else Candidate
        ids = held(kind, model, uid, ['work']).subquery()
        return has(connection, select(ids.c.id).where(ids.c.id == record_id))

    def works_on_submitted(connection, candidate_id, uid):
        ids = linked_candidates(uid, ['work']).subquery()
        return has(connection, select(ids.c.candidate_id).where(ids.c.candidate_id == candidate_id))

    def deny(message='You have view-only access. Ask the administrator to assign this to you.'):
        raise HTTPException(403, message)

    def recruiters_changed(obj):
        if isinstance(obj, ATSInput):
            history = inspect(obj).attrs.payload.history
            if obj.entity_type not in ('job', 'candidate') or not history.has_changes() or not history.deleted:
                return False
            old, new = (json.loads(x or '{}').get('co_recruiters') or '' for x in (history.deleted[0], obj.payload))
        else:
            history = inspect(obj).attrs.recruiter.history
            if not history.has_changes():
                return False
            old, new = (history.deleted[0] if history.deleted else ''), obj.recruiter
        return str(old or '').strip() != str(new or '').strip()

    event.listen(Job.recruiter, 'set', lambda *args: None, active_history=True)
    event.listen(Candidate.recruiter, 'set', lambda *args: None, active_history=True)
    event.listen(ATSInput.payload, 'set', lambda *args: None, active_history=True)

    def check(connection, uid, obj, is_new):
        name = obj.__class__.__name__
        if not is_new and isinstance(obj, (Job, Candidate, ATSInput)) and recruiters_changed(obj):
            deny('Only the administrator can change who a job or candidate is assigned to.')
        if isinstance(obj, (Job, Candidate)):
            if not is_new and not works_on(connection, 'job' if isinstance(obj, Job) else 'candidate', obj.id, uid):
                deny()
        elif isinstance(obj, ATSInput):
            if obj.entity_type in ('job', 'candidate') and not works_on(connection, obj.entity_type, obj.entity_id, uid):
                deny()
        elif name == 'RecordAccess':
            deny('Only the administrator can assign jobs and candidates.')
        elif name in ('Communication', 'TelegramMessageLog', 'AlertLog', 'Task', 'AuditLog'):
            return
        elif name == 'Document' and not obj.candidate_id:
            if obj.entity_type == 'job' and not works_on(connection, 'job', obj.entity_id, uid):
                deny()
        elif getattr(obj, 'job_candidate_id', None):
            link = JobCandidate.__table__
            job_id = connection.execute(select(link.c.job_id).where(link.c.id == obj.job_candidate_id)).scalar()
            if not works_on(connection, 'job', job_id, uid):
                deny()
        elif name in ('JobCandidate', 'JobCandidateSelection', 'SubmissionLog', 'SubmissionItem'):
            if not works_on(connection, 'job', obj.job_id, uid):
                deny()
        elif getattr(obj, 'candidate_id', None):
            if works_on(connection, 'candidate', obj.candidate_id, uid) or works_on(connection, 'job', getattr(obj, 'job_id', None), uid):
                return
            # Follow-ups and notes belong to the recruiting work, not to the candidate's profile.
            if name == 'Activity' and works_on_submitted(connection, obj.candidate_id, uid):
                return
            deny()

    @event.listens_for(Session, 'before_flush')
    def limit_writes(session, context, instances):
        scope = _scope.get()
        if scope is None:
            return
        connection = session.connection()
        for obj in session.new:
            check(connection, scope['uid'], obj, True)
        for obj in list(session.dirty) + list(session.deleted):
            if obj in session.deleted or session.is_modified(obj, include_collections=False):
                check(connection, scope['uid'], obj, False)

    # ---- the recruiter names on a record are its assignment; keep user ids in step with them ----
    def people(connection):
        users = connection.execute(select(User.__table__.c.id, User.__table__.c.username, User.__table__.c.full_name)
                                   .where(User.__table__.c.active == True)).all()  # noqa: E712
        full = [str(u.full_name or '').strip().lower() for u in users]
        lookup = {}
        for u, name in zip(users, full):
            if name and full.count(name) == 1:
                lookup[name] = u.id
        lookup.update({u.username.lower(): u.id for u in users})
        return lookup

    def names_on(connection, kind, record_id):
        table = (Job if kind == 'job' else Candidate).__table__
        primary = connection.execute(select(table.c.recruiter).where(table.c.id == record_id)).scalar()
        extra = ATSInput.__table__
        payload = connection.execute(select(extra.c.payload).where(
            extra.c.entity_type == kind, extra.c.entity_id == record_id)).scalar()
        names = [primary or ''] + str(json.loads(payload or '{}').get('co_recruiters') or '').split('\n')
        return list(dict.fromkeys(x.strip() for x in names if x.strip()))

    def sync(connection, kind, record_id, lookup):
        here = and_(rec.c.entity_type == kind, rec.c.entity_id == record_id)
        rows = connection.execute(select(rec.c.id, rec.c.user_id, rec.c.level, rec.c.name).where(here)).all()
        names = names_on(connection, kind, record_id)
        wanted = {x.lower() for x in names}
        for row in rows:
            if row.level == 'work' and row.name.lower() not in wanted:
                connection.execute(delete(rec).where(rec.c.id == row.id))
        kept = {row.name.lower() for row in rows if row.level == 'work' and row.name.lower() in wanted}
        for name in names:
            uid = lookup.get(name.lower())
            if uid and name.lower() not in kept:
                connection.execute(delete(rec).where(here, rec.c.user_id == uid))
                connection.execute(insert(rec).values(entity_type=kind, entity_id=record_id, user_id=uid, level='work', name=name))

    @event.listens_for(Session, 'after_flush')
    def follow_recruiters(session, context):
        if _scope.get() is not None:
            return
        touched = set()
        for obj in list(session.new) + list(session.dirty):
            if isinstance(obj, (Job, Candidate)):
                touched.add(('job' if isinstance(obj, Job) else 'candidate', obj.id))
            elif isinstance(obj, ATSInput) and obj.entity_type in ('job', 'candidate'):
                touched.add((obj.entity_type, obj.entity_id))
        if touched:
            connection = session.connection()
            lookup = people(connection)
            for kind, record_id in touched:
                sync(connection, kind, record_id, lookup)

    if first_run:  # recruiters already named on existing records keep their work
        with engine.begin() as connection:
            lookup = people(connection)
            for kind, model in (('job', Job), ('candidate', Candidate)):
                for (record_id,) in connection.execute(select(model.__table__.c.id)).all():
                    sync(connection, kind, record_id, lookup)

    # ---- request entry ----
    def enter(session, user, path, method):
        """Set the limits for this request. Returns a refusal for a change the user may not make."""
        _scope.set(None)
        if not user or user.role in FULL_ROLES:
            return None
        connection = session.connection()
        view_all = has(connection, select(rec.c.id).where(rec.c.entity_type == 'all', rec.c.user_id == user.id))
        _scope.set({'uid': user.id, 'view_all': view_all, 'export': bool(_TAKES_COPY.search(path))})
        # Stop changes before an endpoint writes a file or sends mail.
        found = re.match(r'/api/(jobs|candidates)/(\d+)(/.*)?$', path)
        if method == 'GET' or not found:
            return None
        kind, record_id, rest = found.group(1)[:-1], int(found.group(2)), found.group(3) or ''
        if works_on(connection, kind, record_id, user.id):
            return None
        if rest == '/activities' and works_on_submitted(connection, record_id, user.id):
            return None
        return JSONResponse({'detail': 'You can only change jobs and candidates assigned to you.'}, status_code=403)

    n['enter_access'] = enter

    # ---- administrator screens ----
    def signed_in(request, db, full=False):
        user = n['session_user'](request, db)
        if not user or not user.active:
            raise HTTPException(401, 'Sign in required')
        if full and user.role not in FULL_ROLES:
            raise HTTPException(403, 'Only the administrator can assign jobs and candidates.')
        return user

    @app.get('/api/access/me')
    def mine(request: Request, db=Depends(db_dep)):
        user = signed_in(request, db)
        connection = db.connection()
        out = {'full': user.role in FULL_ROLES}
        for kind, model in (('job', Job), ('candidate', Candidate)):
            out[kind + 's'] = [row[0] for row in connection.execute(held(kind, model, user.id, ['work']))]
        return out

    @app.get('/api/access/users')
    def assignable(request: Request, db=Depends(db_dep)):
        signed_in(request, db, full=True)
        view_all = {r.user_id for r in db.query(RecordAccess).filter_by(entity_type='all')}
        return [{'id': u.id, 'name': u.full_name or u.username, 'username': u.username, 'role': u.role,
                 'view_all': u.id in view_all}
                for u in db.query(User).filter_by(active=True).order_by(User.full_name) if u.role not in FULL_ROLES]

    class Assign(BaseModel):
        kind: str = Field(pattern='^(job|candidate)$')
        ids: list[int] = Field(min_length=1, max_length=500)
        user_ids: list[int] = Field(min_length=1, max_length=50)
        level: str = Field(pattern='^(work|view|none)$')

    @app.post('/api/access/assign')
    def assign(x: Assign, request: Request, db=Depends(db_dep)):
        signed_in(request, db, full=True)
        model = Job if x.kind == 'job' else Candidate
        records = db.query(model).filter(model.id.in_(set(x.ids))).all()
        users = db.query(User).filter(User.id.in_(set(x.user_ids)), User.active == True).all()  # noqa: E712
        if len(records) != len(set(x.ids)) or len(users) != len(set(x.user_ids)):
            raise HTTPException(404, 'Some selected records or users no longer exist; refresh and try again')
        connection = db.connection()
        lookup = people(connection)
        for record in records:
            names = names_on(connection, x.kind, record.id)
            for user in users:
                # Take this user off the record, then put them back the way that was asked.
                names = [name for name in names if lookup.get(name.lower()) != user.id]
                if x.level == 'work':
                    full = str(user.full_name or '').strip()
                    names.append(full if lookup.get(full.lower()) == user.id else user.username)
            record.recruiter = names[0] if names else ''
            extra = db.query(ATSInput).filter_by(entity_type=x.kind, entity_id=record.id).first()
            if not extra:
                extra = ATSInput(entity_type=x.kind, entity_id=record.id, payload='{}')
                db.add(extra)
            extra.payload = json.dumps({**json.loads(extra.payload or '{}'), 'co_recruiters': '\n'.join(names[1:])})
            db.flush()
            connection = db.connection()
            sync(connection, x.kind, record.id, lookup)
            for user in users:
                here = and_(rec.c.entity_type == x.kind, rec.c.entity_id == record.id, rec.c.user_id == user.id)
                if x.level != 'work':
                    connection.execute(delete(rec).where(here))
                if x.level == 'view':
                    connection.execute(insert(rec).values(entity_type=x.kind, entity_id=record.id, user_id=user.id,
                                                          level='view', name=''))
        n['audit'](db, 'access_' + x.level, x.kind.title(), records[0].id, json.dumps(x.model_dump()))
        db.commit()
        return {'ok': True, 'updated': len(records)}

    class ViewAll(BaseModel):
        user_id: int
        enabled: bool

    @app.post('/api/access/view-all')
    def view_everything(x: ViewAll, request: Request, db=Depends(db_dep)):
        signed_in(request, db, full=True)
        if not db.get(User, x.user_id):
            raise HTTPException(404, 'User not found')
        db.query(RecordAccess).filter_by(entity_type='all', user_id=x.user_id).delete()
        if x.enabled:
            db.add(RecordAccess(entity_type='all', entity_id=0, user_id=x.user_id, level='view'))
        n['audit'](db, 'access_view_all', 'User', x.user_id, json.dumps(x.model_dump()))
        db.commit()
        return {'ok': True}
