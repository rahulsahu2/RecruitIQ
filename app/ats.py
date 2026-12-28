"""Additive ATS inputs; existing matching columns retain their meaning."""
import json
from datetime import date, datetime
from fastapi import HTTPException, Request, Depends
from pydantic import BaseModel, Field
from sqlalchemy import Column, Integer, String, Text, UniqueConstraint
from .tracker import existing_candidate


def install(n):
    Base, app, db_dep = n['Base'], n['app'], n['db']

    class ATSInput(Base):
        __tablename__ = 'ats_inputs'
        __table_args__ = (UniqueConstraint('entity_type', 'entity_id'),)
        id = Column(Integer, primary_key=True)
        entity_type = Column(String(20), nullable=False)
        entity_id = Column(Integer, nullable=False)
        payload = Column(Text, default='{}')

    ATSInput.__table__.create(n['engine'], checkfirst=True)
    fields = {
        'client': 'locations_handled onboarding_date submission_format agreement_start agreement_end agreement_status primary_name primary_designation primary_email primary_phone escalation_name escalation_designation escalation_email escalation_phone',
        'job': 'requirement_owner co_recruiters sub_locations age_min age_max jd_url recruitment_requirement cvs_required interview_date interview_time interview_mode interview_location meeting_link interviewer_name interviewer_designation interview_round received_date tat tat_unit requirement_type',
        'candidate': 'co_recruiters gender dob highest_qualification resume_url',
    }
    models = {'client': n['Client'], 'job': n['Job'], 'candidate': n['Candidate']}

    def job_extras(db, kind='job'):
        return {r.entity_id: json.loads(r.payload or '{}') for r in db.query(ATSInput).filter_by(entity_type=kind)}

    def job_team(job, extras):
        """Primary recruiter first, then the additional ones. Works for a job or a candidate."""
        names = [job.recruiter or ''] + str(extras.get(job.id, {}).get('co_recruiters') or '').split('\n')
        return list(dict.fromkeys(x.strip() for x in names if x.strip()))

    n['job_extras'], n['job_team'] = job_extras, job_team

    def authorize(request, db, kind, action):
        if kind not in models: raise HTTPException(404, 'Unknown record type')
        user = n['session_user'](request, db)
        if not user: raise HTTPException(401, 'Sign in required')
        if f'{kind}s.{action}' not in n['user_permissions'](db, user):
            raise HTTPException(403, 'Permission denied')
        return user

    def validate(kind, data):
        result = {k: str(data.get(k) or '').strip() for k in fields[kind].split()}
        if any(len(v) > 5000 for v in result.values()): raise HTTPException(422, 'Field is too long')
        for k, v in result.items():
            if v and (k.endswith('_date') or k in ('dob', 'agreement_start', 'agreement_end')):
                try: date.fromisoformat(v)
                except ValueError: raise HTTPException(422, f'Invalid date: {k}')
            if v and k in ('age_min', 'age_max', 'cvs_required', 'tat'):
                try:
                    if int(v) < 0: raise ValueError()
                except ValueError: raise HTTPException(422, f'{k} must be a non-negative whole number')
            if v and (k.endswith('_url') or k == 'meeting_link') and not v.startswith(('https://', 'http://')):
                raise HTTPException(422, f'{k} must start with https:// or http://')
        for lo, hi in [('agreement_start', 'agreement_end'), ('age_min', 'age_max')]:
            if result.get(lo) and result.get(hi):
                a, b = result[lo], result[hi]
                if lo == 'age_min': a, b = int(a), int(b)
                if a > b: raise HTTPException(422, f'{lo} must not exceed {hi}')
        if result.get('dob') and result['dob'] > date.today().isoformat(): raise HTTPException(422, 'DOB cannot be in the future')
        if result.get('interview_time'):
            try: datetime.strptime(result['interview_time'], '%H:%M')
            except ValueError: raise HTTPException(422, 'Invalid interview time')
        if kind == 'job' and (result.get('tat') or result.get('tat_unit')):
            if not result.get('tat') or result.get('tat_unit') not in ('Hours', 'Days'):
                raise HTTPException(422, 'TAT needs both a number and Hours or Days')
        return result

    @app.get('/api/ats/users')
    def users(request: Request, db=Depends(db_dep)):
        if not n['session_user'](request, db): raise HTTPException(401, 'Sign in required')
        return [{'id': u.id, 'username': u.username, 'name': u.full_name or u.username} for u in db.query(n['User']).filter_by(active=True).all()]

    @app.get('/api/ats/{kind}/{record_id}')
    def read(kind: str, record_id: int, request: Request, db=Depends(db_dep)):
        authorize(request, db, kind, 'view')
        obj = db.get(models[kind], record_id)
        if not obj: raise HTTPException(404, 'Record not found')
        row = db.query(ATSInput).filter_by(entity_type=kind, entity_id=record_id).first()
        data = json.loads(row.payload) if row else {}
        if kind == 'client':
            for prefix, category in [('primary', 'Primary SPOC'), ('escalation', 'Escalation')]:
                contact = db.query(n['ClientContact']).filter_by(client_id=record_id, contact_type=category).first()
                if contact:
                    for key in ['name','designation','email','phone']: data[prefix+'_'+key] = getattr(contact,key) or ''
        creator_id = getattr(obj, 'created_by_user_id', None)
        creator = n['user_labels'](db, [creator_id]).get(creator_id, 'Unknown')
        return {'data': data, 'code': getattr(obj, 'candidate_code', None) or getattr(obj, 'job_code', None) or f'CLIENT-{record_id:06d}', 'created_at': str(getattr(obj, 'created_at', '') or ''), 'created_by': creator}

    class Save(BaseModel):
        record_id: int | None = None
        core: dict = Field(default_factory=dict)
        extra: dict = Field(default_factory=dict)

    @app.post('/api/ats/{kind}')
    def save(kind: str, x: Save, request: Request, db=Depends(db_dep)):
        authorize(request, db, kind, 'edit' if x.record_id else 'create')
        obj = db.get(models[kind], x.record_id) if x.record_id else None
        if x.record_id and not obj: raise HTTPException(404, 'Record not found')
        found = None
        if kind == 'candidate' and not x.record_id:
            found = obj = existing_candidate(db, n['Candidate'], x.core.get('email'), x.core.get('phone'))
            if found:  # same person uploaded again: only fill what is still empty
                x.record_id = found.id
                saved = db.query(ATSInput).filter_by(entity_type=kind, entity_id=found.id).first()
                saved = json.loads(saved.payload) if saved else {}
                x.core = {k: v for k, v in x.core.items() if v not in ('', None) and getattr(found, k, None) in ('', None)}
                x.extra = {k: v for k, v in x.extra.items() if v and not saved.get(k)}
        row = db.query(ATSInput).filter_by(entity_type=kind, entity_id=x.record_id).first() if obj else None
        before = json.loads(row.payload) if row else {}
        data = validate(kind, {**before, **x.extra})
        schema = n[{'client':'ClientIn','job':'JobIn','candidate':'CandidateIn'}[kind]]
        existing = {}
        if obj:
            for key in schema.model_fields:
                if hasattr(obj, key):
                    value = getattr(obj, key)
                    if value is None: continue
                    existing[key] = value.isoformat() if isinstance(value, (date, datetime)) else value
        try: core = schema.model_validate({**existing, **x.core})
        except Exception as exc: raise HTTPException(422, str(exc))
        values = n['candidate_values'](core) if kind == 'candidate' else n['job_values'](core) if kind == 'job' else core.model_dump()
        if kind == 'job' and values.get('client_id') and not db.get(n['Client'], values['client_id']): raise HTTPException(422, 'Client not found')
        if obj:
            for key,value in values.items(): setattr(obj,key,value)
        else:
            if kind == 'candidate': values['candidate_code'] = n['candidate_code'](db)
            if kind == 'job': values['job_code'] = n['job_code'](db)
            obj = models[kind](**values); db.add(obj); db.flush()
        row = db.query(ATSInput).filter_by(entity_type=kind, entity_id=obj.id).first()
        before = json.loads(row.payload) if row else {}
        if not row: row = ATSInput(entity_type=kind, entity_id=obj.id); db.add(row)
        row.payload = json.dumps(data)
        if kind == 'client':
            for prefix, category in [('primary','Primary SPOC'),('escalation','Escalation')]:
                contact = db.query(n['ClientContact']).filter_by(client_id=obj.id, contact_type=category).first()
                if data[prefix+'_name'] or contact:
                    if not contact: contact = n['ClientContact'](client_id=obj.id, contact_type=category); db.add(contact)
                    for key in ['name','designation','email','phone']: setattr(contact,key,data[prefix+'_'+key])
        n['audit'](db, 'ats_update', models[kind].__name__, obj.id, json.dumps({'before':before,'after':data}))
        db.commit()
        return {'id':obj.id, 'ok':True, 'existing':bool(found), 'code':getattr(obj,'candidate_code',None)}
