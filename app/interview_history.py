"""Read the existing interview audit trail without exposing unrelated audit data."""
import json

from fastapi import Depends, HTTPException, Request


def install(n):
    app, db_dep = n['app'], n['db']
    Interview, JobCandidate = n['Interview'], n['JobCandidate']
    AuditLog, Job, Client = n['AuditLog'], n['Job'], n['Client']

    def authorize(request, db, candidate=False):
        user = n['session_user'](request, db)
        if not user or not user.active:
            raise HTTPException(401, 'Sign in required')
        permissions = n['user_permissions'](db, user)
        if 'interviews.view' not in permissions or (candidate and 'candidates.view' not in permissions):
            raise HTTPException(403, 'Permission denied')
        return permissions

    def history(db, interviews, permissions):
        if not interviews:
            return []
        interviews = {i.id: i for i in interviews}
        rows = db.query(AuditLog).filter(
            AuditLog.entity_type == 'Interview',
            AuditLog.entity_id.in_(interviews),
        ).order_by(AuditLog.created_at.asc(), AuditLog.id.asc()).all()
        events, previous, recorded = [], {}, {}
        for row in rows:
            try:
                details = json.loads(row.details or '{}')
                snapshot = recorded.setdefault(row.entity_id, {})
                if row.action == 'create':
                    snapshot.update(details.get('after', {}))
                elif row.action == 'update':
                    for field, value in details.get('changes', {}).items():
                        if isinstance(value, dict) and 'new' in value:
                            snapshot[field] = value['new']
                change = details.get('changes', {}).get('status')
                if row.action == 'create':
                    old, new = '', details.get('after', {}).get('status')
                elif row.action == 'update' and isinstance(change, dict):
                    old = change.get('old')
                    new = change.get('new')
                    # Legacy audits include unchanged fields with a null old
                    # value. Do not present these as additional status changes.
                    if old is None:
                        old = previous.get(row.entity_id, '')
                else:
                    continue
                if not new or new == old:
                    continue
            except (ValueError, TypeError, AttributeError):
                continue
            previous[row.entity_id] = new
            interview = interviews[row.entity_id]
            link_id = snapshot.get('job_candidate_id', interview.job_candidate_id)
            link = db.get(JobCandidate, link_id) if link_id else None
            job = db.get(Job, link.job_id) if link else None
            company = db.get(Client, job.client_id) if job and job.client_id else None
            joining_date, joining_source = '', ''
            if link and new in {'Joined', 'Joining', 'Not Joined', 'Offer', 'Selected'}:
                if 'placements.view' in permissions:
                    placement = db.query(n['Placement']).filter_by(
                        candidate_id=link.candidate_id, job_id=link.job_id,
                    ).filter(n['Placement'].joining_date.isnot(None)).order_by(n['Placement'].id.desc()).first()
                    if placement:
                        joining_date, joining_source = str(placement.joining_date), 'Placement'
                if not joining_date and 'offers.view' in permissions:
                    offer = db.query(n['Offer']).filter_by(job_candidate_id=link.id).filter(
                        n['Offer'].joining_date.isnot(None),
                        n['Offer'].status.notin_(['Declined', 'Withdrawn']),
                    ).order_by(n['Offer'].id.desc()).first()
                    if offer:
                        joining_date, joining_source = str(offer.joining_date), 'Offer (planned)'
            events.append({
                'id': row.id, 'interview_id': interview.id,
                'candidate_id': link.candidate_id if link else None,
                'job_id': job.id if job else None, 'job': job.title if job else '',
                'company': company.name if company else '', 'round': snapshot.get('round', interview.round) or '',
                'scheduled_at': snapshot.get('scheduled_at') or '',
                'joining_date': joining_date, 'joining_date_source': joining_source,
                'changed_at': row.created_at.isoformat() if row.created_at else '',
                'changed_by': row.username or 'system',
                'previous_status': old or '', 'status': new, 'action': row.action,
            })
        return events

    @app.get('/api/interviews/{iid}/status-history')
    def interview_status_history(iid: int, request: Request, db=Depends(db_dep)):
        permissions = authorize(request, db)
        interview = db.get(Interview, iid)
        if not interview:
            raise HTTPException(404, 'Interview not found')
        # Summary contains all rounds for this candidate and requirement.
        rounds = db.query(Interview).filter_by(job_candidate_id=interview.job_candidate_id).all()
        return history(db, rounds, permissions)

    @app.get('/api/candidates/{cid}/interview-status-history')
    def candidate_interview_status_history(cid: int, request: Request, db=Depends(db_dep)):
        permissions = authorize(request, db, candidate=True)
        if not db.get(n['Candidate'], cid):
            raise HTTPException(404, 'Candidate not found')
        interviews = db.query(Interview).join(JobCandidate).filter(JobCandidate.candidate_id == cid).all()
        return history(db, interviews, permissions)
