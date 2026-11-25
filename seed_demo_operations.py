"""Seed a small linked demo dataset for RecruitIQ operations.
Safe to run repeatedly: skips if demo marker already exists.
"""
from datetime import datetime, timedelta, date
from pathlib import Path
import sys
BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE))
from app.main import SessionLocal, Candidate, Client, Job, JobCandidate, Interview, Offer, Contract, Placement, Task, Communication, Employment, CandidateSkill, CandidateEducation

def main():
    db=SessionLocal()
    try:
        already_seeded=bool(db.query(Communication).filter(Communication.subject.like('DEMO:%')).first())
        clients=db.query(Client).order_by(Client.id).limit(5).all()
        candidates=db.query(Candidate).order_by(Candidate.id).limit(10).all()
        jobs=db.query(Job).order_by(Job.id).limit(10).all()
        # If the main 100-record demo data was imported, link to it. Otherwise create a compact sample set.
        if not clients:
            for i in range(1,6):
                clients.append(Client(name=f'DEMO Client {i}',industry=['IT Services','BFSI','Retail','Manufacturing','Healthcare'][i-1],city='Delhi NCR',account_manager='Demo Manager',status='Active'))
            db.add_all(clients); db.flush()
        if not candidates:
            for i in range(1,11):
                candidates.append(Candidate(candidate_code=f'DEMO-OPS-{i:03d}',first_name=['Aarav','Vivaan','Aditya','Riya','Ananya','Kabir','Ishita','Arjun','Meera','Rahul'][i-1],last_name='Demo',phone=f'98{70000000+i:08d}'[-10:],email=f'demo{i}@example.com',city='Delhi NCR',state='Uttar Pradesh',current_company='Previous Employer' if i%2 else '',designation='Software Engineer' if i%2 else 'Business Analyst',total_experience=float(2+i%8),relevant_experience=float(1+i%6),current_ctc=6+i,expected_ctc=8+i,notice_period=15+i%45,employment_type='Permanent',availability='Available' if i%3 else 'Not Working',source='Demo',recruiter='Demo Recruiter',status='Active',resource_status='Available'))
            db.add_all(candidates); db.flush()
        if not jobs:
            for i in range(1,11):
                jobs.append(Job(job_code=f'DEMO-JOB-{i:03d}',client_id=clients[(i-1)%len(clients)].id,title=['Senior Python Developer','Java Developer','QA Automation Engineer','HR Executive','Finance Analyst'][((i-1)%5)],department='Technology',location='Delhi NCR',work_mode='Hybrid',min_experience=2,max_experience=8,required_skills='Python, SQL, API',openings=2,open_date=date.today()-timedelta(days=i),target_closure=date.today()+timedelta(days=15+i),employment_type='Permanent',recruiter='Demo Recruiter',priority='High' if i%3==0 else 'Medium',status='Open',description='Demo requirement for product walkthrough.'))
            db.add_all(jobs); db.flush()
        # Link candidates to jobs
        links=[]
        for i,c in enumerate(candidates):
            j=jobs[i%len(jobs)]
            if not db.query(JobCandidate).filter_by(job_id=j.id,candidate_id=c.id).first():
                links.append(JobCandidate(job_id=j.id,candidate_id=c.id,stage=['Sourced','Submitted','Interview','Selected'][i%4],shortlisted=i%3==0,client_response=['Pending','Interview Scheduled','Positive','Feedback Pending'][i%4]))
        db.add_all(links);db.flush()
        # Employment history: multiple employers per candidate for profile walkthroughs.
        for i,c in enumerate(candidates):
            if not db.query(Employment).filter_by(candidate_id=c.id).first():
                db.add(Employment(candidate_id=c.id,company=f'DEMO Previous Employer {i+1}',designation='Senior Associate',start_date=date.today()-timedelta(days=1600),end_date=date.today()-timedelta(days=900),employment_type='Permanent',location=c.city or 'Delhi NCR',ctc=7+i,reason_leaving='Career progression'))
                db.add(Employment(candidate_id=c.id,company=f'DEMO Recent Employer {i+1}',designation=c.designation or 'Specialist',start_date=date.today()-timedelta(days=899),end_date=date.today()-timedelta(days=120),employment_type='Permanent',location=c.city or 'Delhi NCR',ctc=10+i,reason_leaving='Role transition'))
        db.flush()
        # Skills and academic qualifications are core candidate data and are seeded for walkthroughs.
        skill_sets=[['Python','SQL','REST API'],['Java','Spring Boot','SQL'],['Selenium','Python','API Testing'],['Recruitment','Excel','HR Operations'],['Financial Analysis','Excel','SQL'],['React','JavaScript','TypeScript'],['AWS','Python','Docker'],['Power BI','SQL','Excel'],['SAP','MM','Procurement'],['Project Management','Jira','Agile']]
        degrees=[('B.Tech','Computer Science','Demo Institute'),('BCA','Information Technology','Demo University'),('B.Tech','Electronics','Demo College'),('MBA','Human Resources','Demo Business School'),('B.Com','Finance','Demo College')]
        for i,c in enumerate(candidates):
            if not db.query(CandidateSkill).filter_by(candidate_id=c.id).first():
                db.add_all([CandidateSkill(candidate_id=c.id,skill=x,years=round(1+(i%5)*0.5,1),skill_type='Primary' if n==0 else 'Secondary') for n,x in enumerate(skill_sets[i%len(skill_sets)])])
            if not db.query(CandidateEducation).filter_by(candidate_id=c.id).first():
                d,sp,inst=degrees[i%len(degrees)]
                db.add(CandidateEducation(candidate_id=c.id,degree=d,specialization=sp,institution=inst,year=str(2014+(i%8))))
        db.flush()
        jcs=db.query(JobCandidate).order_by(JobCandidate.id).limit(10).all()
        # Interviews: multiple rounds per candidate/job relationship.
        round_names=['Screening','Technical Round','Manager Round','Client Round','Final Round']
        for i,jc in enumerate(jcs):
            existing_rounds={x.round for x in db.query(Interview).filter_by(job_candidate_id=jc.id).all()}
            for ridx,rname in enumerate(round_names[:3]):
                if rname not in existing_rounds:
                    db.add(Interview(job_candidate_id=jc.id,scheduled_at=datetime.now()+timedelta(days=(i%7)+ridx+1,hours=10),round=rname,interviewer=f'Demo Interviewer {ridx+1}',mode='Online',meeting_link='https://meet.example.com/demo',score=75+ridx*7,client_feedback=f'Demo client feedback - {rname}',candidate_feedback=f'Demo candidate feedback - {rname}',notes='Demo multi-round history',status='Completed' if ridx<2 else 'Scheduled',feedback='Demo feedback recorded.'))
        db.flush()
        # Offers
        for i,jc in enumerate(jcs[:6]):
            if not db.query(Offer).filter_by(job_candidate_id=jc.id).first():
                db.add(Offer(job_candidate_id=jc.id,offer_date=date.today()-timedelta(days=i),salary=900000+i*50000,joining_date=date.today()+timedelta(days=10+i),status=['Pending','Accepted','Declined'][i%3],notes='DEMO offer'))
        db.flush()
        # Contracts
        for i,c in enumerate(candidates[:6]):
            if not db.query(Contract).filter_by(candidate_id=c.id).first():
                db.add(Contract(candidate_id=c.id,client_id=clients[i%len(clients)].id,job_id=jobs[i%len(jobs)].id,start_date=date.today()-timedelta(days=60+i*10),end_date=date.today()+timedelta(days=[5,15,30,45,60,90][i]),billing_rate=120000+i*5000,salary=80000+i*3000,notice_period=30,renewal_status=['Not Started','Discussing','Renewal Confirmed'][i%3],renewal_date=date.today()+timedelta(days=15),status='Active',notes='DEMO contract lifecycle'))
        db.flush()
        # Placements
        for i,c in enumerate(candidates[6:10]):
            if not db.query(Placement).filter_by(candidate_id=c.id).first():
                db.add(Placement(candidate_id=c.id,client_id=clients[i%len(clients)].id,job_id=jobs[(i+6)%len(jobs)].id,joining_date=date.today()-timedelta(days=30+i),salary=900000+i*50000,billing_amount=110000+i*5000,recruitment_fee=120000+i*10000,invoice_number=f'DEMO-INV-{i+1:03d}',invoice_date=date.today()-timedelta(days=25),payment_due_date=date.today()+timedelta(days=5+i),payment_status=['Pending','Paid','Overdue'][i%3],guarantee_end=date.today()+timedelta(days=60+i*15),replacement_status='Active'))
        db.flush()
        # Tasks
        task_titles=['Follow up with candidate','Request client interview feedback','Confirm joining date','Renew contract discussion','Send shortlisted profiles','Collect KYC documents','Invoice payment follow-up','Guarantee expiry review','Candidate availability check','Client requirement follow-up','Schedule technical round','Verify offer acceptance','Update candidate profile','Review bench resources','Close overdue feedback']
        for i,title in enumerate(task_titles):
            if not db.query(Task).filter(Task.title==f'DEMO: {title}').first():
                db.add(Task(title=f'DEMO: {title}',description='Sample task for RecruitIQ demonstration.',due_at=datetime.now()+timedelta(days=i-3,hours=11),priority=['Low','Medium','High','Urgent'][i%4],status='Completed' if i%5==0 else 'Pending',entity_type=['candidate','client','job'][i%3],entity_id=[candidates[i%len(candidates)].id,clients[i%len(clients)].id,jobs[i%len(jobs)].id][i%3]))
        # Communications
        channels=['Email','Call','WhatsApp','Telegram','Meeting','Note']
        for i in range(20):
            if not db.query(Communication).filter(Communication.subject==f'DEMO: Communication {i+1}').first():
                db.add(Communication(candidate_id=candidates[i%len(candidates)].id,client_id=clients[i%len(clients)].id if i%2==0 else None,job_id=jobs[i%len(jobs)].id if i%3==0 else None,channel=channels[i%len(channels)],direction='outbound' if i%4 else 'inbound',recipient=f'demo-contact-{i+1}@example.com',subject=f'DEMO: Communication {i+1}',message='Sample communication history created for RecruitIQ demonstration.',status='Logged',created_at=datetime.now()-timedelta(days=i)))
        db.commit(); print('Demo operations seeded successfully.')
    finally: db.close()
if __name__=='__main__': main()
