import os, io, csv, json, shutil, hashlib, zipfile, secrets, smtplib, threading, time, re
from contextvars import ContextVar
from email.message import EmailMessage
from datetime import datetime, date, timedelta
from pathlib import Path
from typing import Optional

import pandas as pd
import httpx
from fastapi import FastAPI, Request, UploadFile, File, Form, Depends, HTTPException, Query
from fastapi.responses import HTMLResponse, FileResponse, StreamingResponse, RedirectResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, field_validator
from pydantic_settings import BaseSettings
from sqlalchemy import create_engine, Column, Integer, String, Text, Date, DateTime, ForeignKey, Float, Boolean, UniqueConstraint, func, or_, and_, event, inspect as sa_inspect, text
from sqlalchemy.orm import declarative_base, sessionmaker, Session, relationship
from itsdangerous import URLSafeSerializer

BASE = Path(__file__).resolve().parent.parent

class Settings(BaseSettings):
    app_name: str='RecruitIQ'; host:str='0.0.0.0'; port:int=8000
    database_url:str=f"sqlite:///{(BASE/'data'/'recruitiq.db').as_posix()}"
    secret_key:str='change-this-secret'; document_root:str=str(BASE/'data'/'documents'); backup_root:str=str(BASE/'data'/'backups')
    company_name:str='Your Recruitment Firm'; timezone:str='Asia/Kolkata'
    telegram_enabled:bool=False; telegram_bot_token:str=''; telegram_chat_id:str=''
    allow_default_admin_login: bool=True
    # Set ADMIN_RECOVERY_PASSWORD in Render only when recovery is needed.
    # It works once, until the administrator chooses a new password.
    admin_recovery_password: str=''
    smtp_enabled:bool=False; smtp_host:str=''; smtp_port:int=587; smtp_username:str=''; smtp_password:str=''; smtp_from_email:str=''; smtp_use_tls:bool=True; smtp_use_ssl:bool=False
    class Config: env_file='.env'; extra='ignore'
settings=Settings(); Path(settings.document_root).mkdir(parents=True,exist_ok=True); Path(settings.backup_root).mkdir(parents=True,exist_ok=True)
database_url = settings.database_url
# Render supplies a standard PostgreSQL URL.  Select the psycopg v3 driver
# explicitly because this project installs ``psycopg[binary]``, not psycopg2.
if database_url.startswith('postgres://'):
    database_url = 'postgresql+psycopg://' + database_url[len('postgres://'):]
elif database_url.startswith('postgresql://'):
    database_url = 'postgresql+psycopg://' + database_url[len('postgresql://'):]
connect_args={'check_same_thread':False} if database_url.startswith('sqlite') else {}
engine=create_engine(database_url,connect_args=connect_args,pool_pre_ping=True)
SessionLocal=sessionmaker(bind=engine,autoflush=False,autocommit=False); Base=declarative_base()

class User(Base):
    __tablename__='users'; id=Column(Integer,primary_key=True); username=Column(String(80),unique=True,index=True); password_hash=Column(String(255)); role=Column(String(30),default='recruiter'); active=Column(Boolean,default=True); full_name=Column(String(160),default=''); email=Column(String(160),default=''); must_change_password=Column(Boolean,default=False); last_login=Column(DateTime); two_factor_enabled=Column(Boolean,default=False); totp_secret=Column(String(64),default=''); created_at=Column(DateTime,default=datetime.utcnow)
class CommonOption(Base):
    __tablename__='common_options'; id=Column(Integer,primary_key=True); category=Column(String(80),index=True); value=Column(String(160),index=True); active=Column(Boolean,default=True); sort_order=Column(Integer,default=0); created_at=Column(DateTime,default=datetime.utcnow)
class Candidate(Base):
    __tablename__='candidates'
    id=Column(Integer,primary_key=True); candidate_code=Column(String(40),unique=True,index=True); first_name=Column(String(100)); last_name=Column(String(100)); phone=Column(String(50),index=True); email=Column(String(160),index=True); city=Column(String(100)); state=Column(String(100)); country=Column(String(100),default='India'); address=Column(Text); current_company=Column(String(180)); designation=Column(String(180)); total_experience=Column(Float); relevant_experience=Column(Float); current_ctc=Column(Float); expected_ctc=Column(Float); notice_period=Column(Integer); joining_date=Column(Date); employment_type=Column(String(60)); contract_start=Column(Date); contract_end=Column(Date,index=True); availability=Column(String(60)); linkedin=Column(String(500)); github=Column(String(500)); source=Column(String(100)); recruiter=Column(String(100)); status=Column(String(60),default='Active',index=True); tags=Column(Text); remarks=Column(Text); consent_status=Column(String(80)); do_not_contact=Column(Boolean,default=False); last_verified=Column(Date); preferred_location=Column(String(240),default=''); work_mode=Column(String(50),default=''); consent_date=Column(Date); consent_source=Column(String(160),default=''); do_not_contact_reason=Column(String(500),default=''); retention_date=Column(Date); exit_date=Column(Date); exit_reason=Column(String(500),default=''); resource_status=Column(String(80),default='Available'); photo_path=Column(String(1000),default=''); created_at=Column(DateTime,default=datetime.utcnow); updated_at=Column(DateTime,default=datetime.utcnow,onupdate=datetime.utcnow)
    documents=relationship('Document',back_populates='candidate',cascade='all, delete-orphan')
class Employment(Base):
    __tablename__='employment_history'; id=Column(Integer,primary_key=True); candidate_id=Column(Integer,ForeignKey('candidates.id',ondelete='CASCADE'),index=True); company=Column(String(180)); designation=Column(String(180)); start_date=Column(Date); end_date=Column(Date); employment_type=Column(String(60)); location=Column(String(160)); ctc=Column(Float); reason_leaving=Column(String(500))
class Client(Base):
    __tablename__='clients'; id=Column(Integer,primary_key=True); name=Column(String(180),unique=True,index=True); industry=Column(String(120)); website=Column(String(500)); address=Column(Text); city=Column(String(100)); state=Column(String(100)); country=Column(String(100),default='India'); account_manager=Column(String(120)); payment_terms=Column(String(120)); status=Column(String(50),default='Active'); remarks=Column(Text); created_at=Column(DateTime,default=datetime.utcnow)
class ClientContact(Base):
    __tablename__='client_contacts'; id=Column(Integer,primary_key=True); client_id=Column(Integer,ForeignKey('clients.id',ondelete='CASCADE'),index=True); name=Column(String(160)); designation=Column(String(120)); email=Column(String(160)); phone=Column(String(50)); contact_type=Column(String(80)); notes=Column(Text)
class Job(Base):
    __tablename__='jobs'; id=Column(Integer,primary_key=True); job_code=Column(String(40),unique=True,index=True); client_id=Column(Integer,ForeignKey('clients.id')); title=Column(String(180)); department=Column(String(100)); location=Column(String(160)); work_mode=Column(String(50)); min_experience=Column(Float); max_experience=Column(Float); required_skills=Column(Text); preferred_skills=Column(Text); min_ctc=Column(Float); max_ctc=Column(Float); openings=Column(Integer,default=1); open_date=Column(Date); target_closure=Column(Date); employment_type=Column(String(60)); contract_duration=Column(String(80)); notice_requirement=Column(Integer); recruiter=Column(String(100)); priority=Column(String(30),default='Medium'); status=Column(String(50),default='Open'); description=Column(Text); remarks=Column(Text); sla_submission_hours=Column(Integer,default=24); sla_feedback_hours=Column(Integer,default=24); branch_id=Column(Integer); department_id=Column(Integer); created_at=Column(DateTime,default=datetime.utcnow)
class JobCandidate(Base):
    __tablename__='job_candidates'; id=Column(Integer,primary_key=True); job_id=Column(Integer,ForeignKey('jobs.id',ondelete='CASCADE')); candidate_id=Column(Integer,ForeignKey('candidates.id',ondelete='CASCADE'),index=True); stage=Column(String(60),default='Sourced'); submitted_at=Column(DateTime,default=datetime.utcnow); feedback=Column(Text); rejection_reason=Column(String(500)); flag=Column(String(100),default=''); shortlisted=Column(Boolean,default=False); do_not_submit=Column(Boolean,default=False); submitted_by=Column(String(100),default=''); client_response=Column(String(120),default='')
class JobCandidateSelection(Base):
    __tablename__='job_candidate_selections';
    __table_args__=(UniqueConstraint('job_id','candidate_id',name='uq_job_candidate_selection'),)
    id=Column(Integer,primary_key=True); job_id=Column(Integer,ForeignKey('jobs.id',ondelete='CASCADE'),index=True); candidate_id=Column(Integer,ForeignKey('candidates.id',ondelete='CASCADE'),index=True); flag=Column(String(100),default=''); shortlisted=Column(Boolean,default=False); do_not_submit=Column(Boolean,default=False); notes=Column(Text,default=''); updated_at=Column(DateTime,default=datetime.utcnow,onupdate=datetime.utcnow); created_at=Column(DateTime,default=datetime.utcnow)
class SubmissionLog(Base):
    __tablename__='submission_logs'; id=Column(Integer,primary_key=True); job_id=Column(Integer,ForeignKey('jobs.id',ondelete='CASCADE'),index=True); recipient_to=Column(Text); recipient_cc=Column(Text); subject=Column(String(500)); body=Column(Text); status=Column(String(50),default='Sent'); error=Column(Text); created_by=Column(String(100),default='web'); sent_at=Column(DateTime); created_at=Column(DateTime,default=datetime.utcnow)
class SubmissionItem(Base):
    __tablename__='submission_items'; id=Column(Integer,primary_key=True); submission_id=Column(Integer,ForeignKey('submission_logs.id',ondelete='CASCADE'),index=True); job_id=Column(Integer,ForeignKey('jobs.id',ondelete='CASCADE'),index=True); candidate_id=Column(Integer,ForeignKey('candidates.id',ondelete='CASCADE'),index=True); created_at=Column(DateTime,default=datetime.utcnow)
class Interview(Base):
    __tablename__='interviews'; id=Column(Integer,primary_key=True); job_candidate_id=Column(Integer,ForeignKey('job_candidates.id',ondelete='CASCADE')); scheduled_at=Column(DateTime); round=Column(String(100)); interviewer=Column(String(160)); meeting_link=Column(String(500)); mode=Column(String(60),default='Online'); location=Column(String(240),default=''); score=Column(Float); client_feedback=Column(Text,default=''); candidate_feedback=Column(Text,default=''); notes=Column(Text,default=''); status=Column(String(60),default='Scheduled'); feedback=Column(Text); feedback_at=Column(DateTime)
class Offer(Base):
    __tablename__='offers'; id=Column(Integer,primary_key=True); job_candidate_id=Column(Integer,ForeignKey('job_candidates.id',ondelete='CASCADE')); offer_date=Column(Date); salary=Column(Float); joining_date=Column(Date); status=Column(String(60),default='Pending'); decline_reason=Column(String(500)); notes=Column(Text)
class Contract(Base):
    __tablename__='contracts'; id=Column(Integer,primary_key=True); candidate_id=Column(Integer,ForeignKey('candidates.id',ondelete='CASCADE'),index=True); client_id=Column(Integer,ForeignKey('clients.id')); job_id=Column(Integer,ForeignKey('jobs.id')); start_date=Column(Date); end_date=Column(Date,index=True); billing_rate=Column(Float); salary=Column(Float); notice_period=Column(Integer); renewal_status=Column(String(60),default='Not Started'); renewal_date=Column(Date); status=Column(String(50),default='Active'); notes=Column(Text); exit_date=Column(Date); exit_reason=Column(String(500),default=''); bench_status=Column(String(80),default='Not Bench'); resource_status=Column(String(80),default='Active')
class ContractHistory(Base):
    __tablename__='contract_history'; id=Column(Integer,primary_key=True); contract_id=Column(Integer,ForeignKey('contracts.id',ondelete='CASCADE'),index=True); event_date=Column(DateTime,default=datetime.utcnow); event_type=Column(String(80)); notes=Column(Text,default=''); old_status=Column(String(60),default=''); new_status=Column(String(60),default=''); created_by_user_id=Column(Integer)
class Placement(Base):
    __tablename__='placements'; id=Column(Integer,primary_key=True); candidate_id=Column(Integer,ForeignKey('candidates.id',ondelete='CASCADE')); client_id=Column(Integer,ForeignKey('clients.id')); job_id=Column(Integer,ForeignKey('jobs.id')); joining_date=Column(Date); salary=Column(Float); billing_amount=Column(Float); recruitment_fee=Column(Float); invoice_number=Column(String(100)); invoice_date=Column(Date); payment_due_date=Column(Date); payment_status=Column(String(50),default='Pending'); guarantee_end=Column(Date); replacement_status=Column(String(60),default='Not Applicable'); remarks=Column(Text)
class Activity(Base):
    __tablename__='activities'; id=Column(Integer,primary_key=True); candidate_id=Column(Integer,ForeignKey('candidates.id',ondelete='CASCADE'),index=True); job_id=Column(Integer,ForeignKey('jobs.id')); activity_type=Column(String(80)); notes=Column(Text); next_action=Column(String(160)); next_action_date=Column(Date,index=True); recruiter=Column(String(100)); assigned_user_id=Column(Integer,ForeignKey('users.id'),index=True); status=Column(String(40),default='Pending',index=True); completed_at=Column(DateTime); created_at=Column(DateTime,default=datetime.utcnow)
class Document(Base):
    __tablename__='documents'; id=Column(Integer,primary_key=True); candidate_id=Column(Integer,ForeignKey('candidates.id',ondelete='CASCADE'),index=True); entity_type=Column(String(40),default='candidate'); entity_id=Column(Integer); filename=Column(String(500)); category=Column(String(100),default='Other'); version=Column(Integer,default=1); mime_type=Column(String(160)); size=Column(Integer); sha256=Column(String(64),index=True); storage_path=Column(String(1000)); expiry_date=Column(Date,index=True); verified=Column(Boolean,default=False); uploaded_by=Column(String(100)); created_at=Column(DateTime,default=datetime.utcnow); candidate=relationship('Candidate',back_populates='documents')
class AlertLog(Base):
    __tablename__='alert_logs'; id=Column(Integer,primary_key=True); alert_key=Column(String(255),unique=True,index=True); alert_type=Column(String(80)); message=Column(Text); channel=Column(String(50)); sent_at=Column(DateTime,default=datetime.utcnow); status=Column(String(40))
class AuditLog(Base):
    __tablename__='audit_logs'; id=Column(Integer,primary_key=True); user_id=Column(Integer); username=Column(String(100)); action=Column(String(120)); entity_type=Column(String(80)); entity_id=Column(Integer); details=Column(Text); ip_address=Column(String(80)); created_at=Column(DateTime,default=datetime.utcnow)
class Role(Base):
    __tablename__='roles'; id=Column(Integer,primary_key=True); name=Column(String(60),unique=True,index=True); display_name=Column(String(120)); description=Column(Text,default=''); is_system=Column(Boolean,default=True); created_at=Column(DateTime,default=datetime.utcnow)
class Permission(Base):
    __tablename__='permissions'; id=Column(Integer,primary_key=True); code=Column(String(100),unique=True,index=True); label=Column(String(160)); category=Column(String(80),index=True); created_at=Column(DateTime,default=datetime.utcnow)
class RolePermission(Base):
    __tablename__='role_permissions'; id=Column(Integer,primary_key=True); role_id=Column(Integer,ForeignKey('roles.id',ondelete='CASCADE'),index=True); permission_id=Column(Integer,ForeignKey('permissions.id',ondelete='CASCADE'),index=True); created_at=Column(DateTime,default=datetime.utcnow); __table_args__=(UniqueConstraint('role_id','permission_id',name='uq_role_permission'),)

class TelegramRecipient(Base):
    __tablename__='telegram_recipients'
    id=Column(Integer,primary_key=True)
    name=Column(String(160),nullable=False,index=True)
    recipient_type=Column(String(30),default='private',index=True)  # private/group/channel
    chat_id=Column(String(80),nullable=False,index=True)
    username=Column(String(160),default='')
    phone_number=Column(String(50),default='')
    title=Column(String(200),default='')
    notes=Column(Text,default='')
    active=Column(Boolean,default=True,index=True)
    created_at=Column(DateTime,default=datetime.utcnow)
    updated_at=Column(DateTime,default=datetime.utcnow,onupdate=datetime.utcnow)

class TelegramMessageLog(Base):
    __tablename__='telegram_message_logs'
    id=Column(Integer,primary_key=True)
    recipient_id=Column(Integer,ForeignKey('telegram_recipients.id',ondelete='SET NULL'),nullable=True,index=True)
    chat_id=Column(String(80),nullable=False,index=True)
    recipient_name=Column(String(160),default='')
    recipient_type=Column(String(30),default='private')
    message=Column(Text,nullable=False)
    status=Column(String(40),default='sent',index=True)
    telegram_message_id=Column(Integer,nullable=True)
    error=Column(Text,default='')
    sent_at=Column(DateTime)
    created_at=Column(DateTime,default=datetime.utcnow)

class CompanyProfile(Base):
    __tablename__='company_profile'
    id=Column(Integer,primary_key=True)
    legal_name=Column(String(240),default='')
    display_name=Column(String(240),default='')
    logo_path=Column(String(1000),default='')
    address=Column(Text,default='')
    city=Column(String(120),default='')
    state=Column(String(120),default='')
    country=Column(String(120),default='India')
    pin=Column(String(30),default='')
    phone=Column(String(60),default='')
    email=Column(String(180),default='')
    website=Column(String(500),default='')
    gst_number=Column(String(100),default='')
    pan_number=Column(String(100),default='')
    registration_number=Column(String(120),default='')
    currency=Column(String(20),default='INR')
    timezone=Column(String(80),default='Asia/Kolkata')
    date_format=Column(String(40),default='DD-MM-YYYY')
    financial_year=Column(String(40),default='2026-27')
    primary_contact_name=Column(String(160),default='')
    primary_contact_email=Column(String(180),default='')
    primary_contact_phone=Column(String(60),default='')
    email_signature=Column(Text,default='')
    telegram_signature=Column(Text,default='')
    footer_text=Column(Text,default='')
    brand_color=Column(String(20),default='#2563eb')
    secondary_color=Column(String(20),default='#0f172a')
    created_at=Column(DateTime,default=datetime.utcnow)
    updated_at=Column(DateTime,default=datetime.utcnow,onupdate=datetime.utcnow)

class Branch(Base):
    __tablename__='branches'
    id=Column(Integer,primary_key=True)
    name=Column(String(160),unique=True,index=True)
    code=Column(String(50),unique=True,index=True)
    address=Column(Text,default='')
    city=Column(String(120),default='')
    state=Column(String(120),default='')
    country=Column(String(120),default='India')
    active=Column(Boolean,default=True)
    created_at=Column(DateTime,default=datetime.utcnow)

class Department(Base):
    __tablename__='departments'
    id=Column(Integer,primary_key=True)
    name=Column(String(160),unique=True,index=True)
    code=Column(String(50),unique=True,index=True)
    active=Column(Boolean,default=True)
    created_at=Column(DateTime,default=datetime.utcnow)

class Team(Base):
    __tablename__='teams'
    id=Column(Integer,primary_key=True)
    name=Column(String(160),unique=True,index=True)
    department_id=Column(Integer,ForeignKey('departments.id'))
    branch_id=Column(Integer,ForeignKey('branches.id'))
    manager_user_id=Column(Integer,ForeignKey('users.id'))
    active=Column(Boolean,default=True)
    created_at=Column(DateTime,default=datetime.utcnow)

class Task(Base):
    __tablename__='tasks'
    id=Column(Integer,primary_key=True)
    title=Column(String(240),nullable=False,index=True)
    description=Column(Text,default='')
    due_at=Column(DateTime,index=True)
    priority=Column(String(30),default='Medium',index=True)
    status=Column(String(40),default='Pending',index=True)
    assigned_user_id=Column(Integer,ForeignKey('users.id'),index=True)
    entity_type=Column(String(80),default='')
    entity_id=Column(Integer)
    completed_at=Column(DateTime)
    created_at=Column(DateTime,default=datetime.utcnow)
    updated_at=Column(DateTime,default=datetime.utcnow,onupdate=datetime.utcnow)

class Communication(Base):
    __tablename__='communications'
    id=Column(Integer,primary_key=True)
    candidate_id=Column(Integer,ForeignKey('candidates.id',ondelete='SET NULL'),index=True)
    client_id=Column(Integer,ForeignKey('clients.id',ondelete='SET NULL'),index=True)
    job_id=Column(Integer,ForeignKey('jobs.id',ondelete='SET NULL'),index=True)
    channel=Column(String(40),index=True)
    direction=Column(String(20),default='outbound')
    recipient=Column(String(240),default='')
    subject=Column(String(500),default='')
    message=Column(Text,default='')
    status=Column(String(40),default='Logged')
    created_at=Column(DateTime,default=datetime.utcnow)

class EmailTemplate(Base):
    __tablename__='email_templates'
    id=Column(Integer,primary_key=True)
    name=Column(String(160),unique=True,index=True)
    subject=Column(String(500),default='')
    body=Column(Text,default='')
    active=Column(Boolean,default=True)
    created_at=Column(DateTime,default=datetime.utcnow)
    updated_at=Column(DateTime,default=datetime.utcnow,onupdate=datetime.utcnow)

class SavedSearch(Base):
    __tablename__='saved_searches'
    id=Column(Integer,primary_key=True)
    name=Column(String(160),index=True)
    entity=Column(String(80),default='candidates')
    filters=Column(Text,default='{}')
    owner_user_id=Column(Integer,ForeignKey('users.id'))
    shared=Column(Boolean,default=False)
    created_at=Column(DateTime,default=datetime.utcnow)

class WorkflowRule(Base):
    __tablename__='workflow_rules'
    id=Column(Integer,primary_key=True)
    name=Column(String(180),index=True)
    event_type=Column(String(120),index=True)
    condition_value=Column(String(240),default='')
    action_type=Column(String(80),default='create_task')
    action_config=Column(Text,default='{}')
    active=Column(Boolean,default=True)
    created_at=Column(DateTime,default=datetime.utcnow)
    updated_at=Column(DateTime,default=datetime.utcnow,onupdate=datetime.utcnow)

class CandidateSkill(Base):
    __tablename__='candidate_skills'
    id=Column(Integer,primary_key=True)
    candidate_id=Column(Integer,ForeignKey('candidates.id',ondelete='CASCADE'),index=True)
    skill=Column(String(160),index=True)
    years=Column(Float)
    skill_type=Column(String(60),default='Primary')
    created_at=Column(DateTime,default=datetime.utcnow)

class CandidateEducation(Base):
    __tablename__='candidate_education'
    id=Column(Integer,primary_key=True)
    candidate_id=Column(Integer,ForeignKey('candidates.id',ondelete='CASCADE'),index=True)
    degree=Column(String(160),default='')
    specialization=Column(String(180),default='')
    institution=Column(String(240),default='')
    year=Column(String(30),default='')
    qualification_type=Column(String(60),default='Academic')
    created_at=Column(DateTime,default=datetime.utcnow)

class ScheduledExport(Base):
    __tablename__='scheduled_exports'
    id=Column(Integer,primary_key=True)
    name=Column(String(180),index=True)
    entity=Column(String(80),default='candidates')
    filter_json=Column(Text,default='{}')
    frequency=Column(String(40),default='daily')
    hour=Column(Integer,default=9)
    minute=Column(Integer,default=0)
    destination_type=Column(String(40),default='local')
    destination=Column(String(500),default='')
    active=Column(Boolean,default=True)
    last_run=Column(DateTime)
    created_at=Column(DateTime,default=datetime.utcnow)
    updated_at=Column(DateTime,default=datetime.utcnow,onupdate=datetime.utcnow)

# ===================== Enterprise v11 additions =====================
class ImportBatch(Base):
    __tablename__='import_batches'
    id=Column(Integer,primary_key=True)
    batch_code=Column(String(60),unique=True,index=True)
    entity=Column(String(80),default='Candidate')
    filename=Column(String(500),default='')
    status=Column(String(40),default='Completed')
    rows_total=Column(Integer,default=0)
    created_count=Column(Integer,default=0)
    updated_count=Column(Integer,default=0)
    error_count=Column(Integer,default=0)
    rollback_available=Column(Boolean,default=True)
    created_at=Column(DateTime,default=datetime.utcnow)

class ImportRow(Base):
    __tablename__='import_rows'
    id=Column(Integer,primary_key=True)
    batch_id=Column(Integer,ForeignKey('import_batches.id',ondelete='CASCADE'),index=True)
    entity_type=Column(String(80),default='Candidate')
    entity_id=Column(Integer,index=True)
    action=Column(String(30))
    before_json=Column(Text,default='')
    after_json=Column(Text,default='')
    source_row=Column(Integer)
    created_at=Column(DateTime,default=datetime.utcnow)

# ---- Record provenance metadata -------------------------------------------------
# Keep created/updated-by metadata on all business records without duplicating
# relationship definitions in every model. Existing databases are upgraded below.
TRACKED_MODELS = [User, CommonOption, Candidate, Employment, Client, ClientContact, Job,
                  JobCandidate, JobCandidateSelection, SubmissionLog, SubmissionItem,
                  Interview, Offer, Contract, Placement, Activity, Document, TelegramRecipient, TelegramMessageLog, CompanyProfile, Branch, Department, Team, Task, Communication, EmailTemplate, SavedSearch, WorkflowRule, CandidateSkill, CandidateEducation, ScheduledExport, ImportBatch]
for _model in TRACKED_MODELS:
    if not hasattr(_model, 'created_by_user_id'):
        setattr(_model, 'created_by_user_id', Column(Integer, ForeignKey('users.id'), nullable=True, index=True))
    if not hasattr(_model, 'updated_by_user_id'):
        setattr(_model, 'updated_by_user_id', Column(Integer, ForeignKey('users.id'), nullable=True, index=True))
    if not hasattr(_model, 'updated_at'):
        setattr(_model, 'updated_at', Column(DateTime, nullable=True))

SESSION_COOKIE='recruitiq_session'
session_serializer=URLSafeSerializer(settings.secret_key, salt='recruitiq-session')
_actor_ctx: ContextVar[dict] = ContextVar('recruitiq_actor', default={'id':None,'username':'system','ip':''})

PERMISSIONS = [
    ('dashboard.view','View Dashboard','Dashboard'),
    ('candidates.view','View Candidates','Candidates'),('candidates.create','Create Candidates','Candidates'),('candidates.edit','Edit Candidates','Candidates'),('candidates.delete','Delete Candidates','Candidates'),('candidates.import','Import Candidates','Candidates'),('candidates.export','Export Candidates','Candidates'),
    ('documents.view','View Documents','Documents'),('documents.download','Download Documents','Documents'),('documents.upload','Upload Documents','Documents'),('documents.edit','Edit Documents','Documents'),('documents.delete','Delete Documents','Documents'),
    ('clients.view','View Clients','Clients'),('clients.create','Create Clients','Clients'),('clients.edit','Edit Clients','Clients'),('clients.delete','Delete Clients','Clients'),
    ('jobs.view','View Jobs','Jobs'),('jobs.create','Create Jobs','Jobs'),('jobs.edit','Edit Jobs','Jobs'),('jobs.delete','Delete Jobs','Jobs'),('jobs.match','Find Suitable Candidates','Jobs'),('jobs.submit','Submit Candidates','Jobs'),('jobs.export','Export Job Data','Jobs'),
    ('interviews.view','View Interviews','Interviews'),('interviews.create','Create Interviews','Interviews'),('interviews.edit','Edit Interviews','Interviews'),('interviews.delete','Delete Interviews','Interviews'),
    ('offers.view','View Offers','Offers'),('offers.create','Create Offers','Offers'),('offers.edit','Edit Offers','Offers'),('offers.delete','Delete Offers','Offers'),
    ('contracts.view','View Contracts','Contracts'),('contracts.create','Create Contracts','Contracts'),('contracts.edit','Edit Contracts','Contracts'),('contracts.delete','Delete Contracts','Contracts'),
    ('placements.view','View Placements','Placements'),('placements.create','Create Placements','Placements'),('placements.edit','Edit Placements','Placements'),('placements.delete','Delete Placements','Placements'),
    ('alerts.view','View Alerts','Alerts'),('alerts.manage','Run/Manage Alerts','Alerts'),('communications.send','Send Emails / Communications','Communications'),('telegram.view','View Telegram','Communications'),('telegram.manage','Manage Telegram Recipients','Communications'),
    ('audit.view','View Audit Log','Administration'),('reports.view','View Reports','Administration'),('settings.view','View Settings','Administration'),('settings.edit','Edit Settings','Administration'),('master_data.view','View Master Data','Administration'),('master_data.manage','Manage Master Data','Administration'),('users.manage','Manage Users','Administration'),('roles.manage','Manage Roles & Permissions','Administration'),('backups.manage','Backup / Restore','Administration'),('system.view','View System Health','Administration'),('company.manage','Manage Company Profile','Administration'),('org.manage','Manage Branches / Departments / Teams','Administration'),('tasks.view','View Tasks','Operations'),('tasks.manage','Manage Tasks','Operations'),('communications.view','View Communications','Communications'),('workflow.view','View Automation','Administration'),('workflow.manage','Manage Automation','Administration'),('saved_searches.manage','Manage Saved Searches','Candidates'),('templates.manage','Manage Email Templates','Communications'),('data.restore','Restore Backup','Administration'),('imports.rollback','Rollback Imports','Administration'),('scheduled_exports.manage','Manage Scheduled Exports','Administration'),('two_factor.manage','Manage Two-Factor Authentication','Administration'),('company.branding','Manage Company Branding','Administration')
]
PERM_CODES={x[0] for x in PERMISSIONS}
ROLE_DEFAULTS={
    'superadmin':PERM_CODES,
    'admin':PERM_CODES,
    'manager':{x for x in PERM_CODES if not x.startswith(('users.','roles.','settings.edit','master_data.manage','backups.','imports.rollback','two_factor.manage'))},
    'recruiter':{'dashboard.view','tasks.view','tasks.manage','communications.view','saved_searches.manage','candidates.view','candidates.create','candidates.edit','candidates.import','candidates.export','documents.view','documents.download','documents.upload','clients.view','jobs.view','jobs.create','jobs.edit','jobs.match','jobs.submit','jobs.export','interviews.view','interviews.create','interviews.edit','offers.view','offers.create','contracts.view','contracts.create','contracts.edit','placements.view','placements.create','alerts.view','communications.send','telegram.view','telegram.manage','master_data.view'},
    'coordinator':{'dashboard.view','tasks.view','tasks.manage','communications.view','candidates.view','candidates.edit','documents.view','documents.download','documents.upload','clients.view','jobs.view','jobs.match','interviews.view','interviews.create','interviews.edit','offers.view','contracts.view','placements.view','alerts.view','master_data.view'},
    'finance':{'dashboard.view','tasks.view','communications.view','clients.view','jobs.view','offers.view','contracts.view','contracts.edit','placements.view','placements.create','placements.edit','reports.view','documents.view','documents.download','master_data.view'},
    'viewer':{'dashboard.view','tasks.view','communications.view','candidates.view','documents.view','documents.download','clients.view','jobs.view','interviews.view','offers.view','contracts.view','placements.view','alerts.view','reports.view','telegram.view','master_data.view','system.view'}
}
ROLE_INFO={'superadmin':('Super Administrator','Full system access'), 'admin':('Administrator','Full operational access; user and permission administration'), 'manager':('Manager','Recruitment management and reporting'), 'recruiter':('Recruiter','Candidate sourcing and recruitment operations'), 'coordinator':('Coordinator','Interview and recruitment coordination'), 'finance':('Finance','Placements, contracts and financial tracking'), 'viewer':('Viewer','Read-only access')}
SENSITIVE_AUDIT_FIELDS={'password_hash','telegram_bot_token','smtp_password','last_login'}

def _safe_value(v):
    if v is None or isinstance(v,(str,int,float,bool)): return v
    if isinstance(v,(datetime,date)): return v.isoformat()
    return str(v)

def _snapshot(obj):
    out={}
    try:
        for col in sa_inspect(obj).mapper.columns:
            name=col.key
            if name in SENSITIVE_AUDIT_FIELDS or name in {'id','created_by_user_id','updated_by_user_id','updated_at','created_at'}: continue
            try: out[name]=_safe_value(getattr(obj,name))
            except Exception: pass
    except Exception: pass
    return out

def actor_info(): return _actor_ctx.get()

def _audit_enqueue(session, obj, action, before=None):
    if session.info.get('suppress_audit'): return
    actor=actor_info(); after=_snapshot(obj) if action!='delete' else None
    details={'changes':{}}
    if action=='create': details={'after':after}
    elif action=='delete': details={'before':before or _snapshot(obj)}
    else:
        old=before or {}; new=after or {}
        changes={k:{'old':old.get(k),'new':new.get(k)} for k in set(old)|set(new) if old.get(k)!=new.get(k)}
        details={'changes':changes}
        if not changes: return
    session.info.setdefault('pending_audits',[]).append({'obj':obj,'action':action,'details':json.dumps(details,default=str,ensure_ascii=False),'user_id':actor.get('id'),'username':actor.get('username') or 'system','ip':actor.get('ip','')})

@event.listens_for(Session, 'before_flush')
def _provenance_before_flush(session, flush_context, instances):
    actor=actor_info();
    # Stamp creator/editor on all business records.
    for obj in list(session.new):
        if isinstance(obj, (AuditLog, RolePermission)) or obj.__class__ not in TRACKED_MODELS: continue
        now=datetime.utcnow()
        if hasattr(obj,'created_at') and getattr(obj,'created_at',None) is None: obj.created_at=now
        if hasattr(obj,'updated_at') : obj.updated_at=now
        if hasattr(obj,'created_by_user_id') and getattr(obj,'created_by_user_id',None) is None: obj.created_by_user_id=actor.get('id')
        if hasattr(obj,'updated_by_user_id'): obj.updated_by_user_id=actor.get('id')
        _audit_enqueue(session,obj,'create')
    for obj in list(session.dirty):
        if isinstance(obj,(AuditLog,RolePermission)) or obj.__class__ not in TRACKED_MODELS: continue
        insp=sa_inspect(obj); changed=False
        before={}
        for attr in insp.mapper.column_attrs:
            name=attr.key
            if name in SENSITIVE_AUDIT_FIELDS or name in {'id','created_by_user_id','updated_by_user_id','updated_at'}: continue
            try:
                hist=insp.attrs[name].history
                if hist.has_changes():
                    changed=True; before[name]=_safe_value(hist.deleted[0] if hist.deleted else getattr(obj,name))
            except Exception: pass
        if changed:
            if hasattr(obj,'updated_by_user_id'): obj.updated_by_user_id=actor.get('id')
            if hasattr(obj,'updated_at'): obj.updated_at=datetime.utcnow()
            _audit_enqueue(session,obj,'update',before)
    for obj in list(session.deleted):
        if isinstance(obj,(AuditLog,RolePermission)) or obj.__class__ not in TRACKED_MODELS: continue
        _audit_enqueue(session,obj,'delete')

@event.listens_for(Session, 'after_flush_postexec')
def _provenance_after_flush(session, flush_context):
    pending=session.info.pop('pending_audits',[])
    if not pending: return
    for e in pending:
        obj=e['obj'];
        session.add(AuditLog(user_id=e['user_id'],username=e['username'],action=e['action'],entity_type=obj.__class__.__name__,entity_id=getattr(obj,'id',None),details=e['details'],ip_address=e['ip']))

class MessageTemplate(Base):
    __tablename__='message_templates'
    id=Column(Integer,primary_key=True)
    channel=Column(String(20),index=True,default='telegram')
    name=Column(String(160),index=True)
    subject=Column(String(500),default='')
    body=Column(Text,default='')
    active=Column(Boolean,default=True)
    created_at=Column(DateTime,default=datetime.utcnow)
    updated_at=Column(DateTime,default=datetime.utcnow,onupdate=datetime.utcnow)

Base.metadata.create_all(engine)

def migrate_existing_db():
    """Cross-dialect additive migration for existing RecruitIQ databases."""
    from sqlalchemy import inspect, text
    insp=inspect(engine); tables=set(insp.get_table_names())
    # Define columns required by the v10 provenance/auth layer.
    additions={
        'users':{'full_name':'VARCHAR(160) DEFAULT \'\'','email':'VARCHAR(160) DEFAULT \'\'','must_change_password':'BOOLEAN DEFAULT 0','last_login':'DATETIME'},
        'candidate_education':{'qualification_type':'VARCHAR(60) DEFAULT \'Academic\''},
        'audit_logs':{'user_id':'INTEGER','ip_address':'VARCHAR(80)'},
        'candidates':{'photo_path':'VARCHAR(1000)'},
        'interviews':{'mode':"VARCHAR(60) DEFAULT 'Online'",'location':"VARCHAR(240) DEFAULT ''",'score':'FLOAT','client_feedback':'TEXT','candidate_feedback':'TEXT','notes':'TEXT'},
        'activities':{'assigned_user_id':'INTEGER','status':"VARCHAR(40) DEFAULT 'Pending'",'completed_at':'TIMESTAMP'},
    }
    for table in tables & set(x for x in additions):
        existing={c['name'] for c in insp.get_columns(table)}
        with engine.begin() as conn:
            for name,typ in additions[table].items():
                if name not in existing: conn.execute(text(f'ALTER TABLE {table} ADD COLUMN {name} {typ}'))
    for model in TRACKED_MODELS:
        table=model.__tablename__
        if table not in tables: continue
        existing={c['name'] for c in insp.get_columns(table)}
        with engine.begin() as conn:
            for name,typ in {'created_by_user_id':'INTEGER','updated_by_user_id':'INTEGER','updated_at':'TIMESTAMP'}.items():
                if name not in existing: conn.execute(text(f'ALTER TABLE {table} ADD COLUMN {name} {typ}'))

migrate_existing_db()

def db():
    s=SessionLocal()
    try: yield s
    finally: s.close()
def hash_password(password:str)->str:
    password=password or ''
    salt=secrets.token_bytes(16)
    digest=hashlib.pbkdf2_hmac('sha256',password.encode('utf-8'),salt,210000)
    return 'pbkdf2_sha256$210000$'+salt.hex()+'$'+digest.hex()
def verify_password(password:str,stored:str)->bool:
    if not stored:return False
    if not stored.startswith('pbkdf2_sha256$'):
        return secrets.compare_digest(password,stored)
    try:
        _,iters,salt_hex,digest_hex=stored.split('$',3)
        digest=hashlib.pbkdf2_hmac('sha256',password.encode('utf-8'),bytes.fromhex(salt_hex),int(iters))
        return secrets.compare_digest(digest.hex(),digest_hex)
    except Exception:return False
def make_session_token(user):return session_serializer.dumps({'uid':user.id,'exp':int(datetime.utcnow().timestamp())+8*3600})
def session_user(request,db):
    token=request.cookies.get(SESSION_COOKIE)
    if not token:return None
    try:
        data=session_serializer.loads(token)
        if int(data.get('exp',0))<int(datetime.utcnow().timestamp()):return None
        return db.get(User,int(data['uid']))
    except Exception:return None
def user_permissions(db,user):
    if not user:return set()
    if user.role in {'admin','superadmin'}:return set(PERM_CODES)
    role=db.query(Role).filter_by(name=user.role).first()
    if not role:return set(ROLE_DEFAULTS.get(user.role,set()))
    return {p.code for p in db.query(Permission).join(RolePermission,RolePermission.permission_id==Permission.id).filter(RolePermission.role_id==role.id).all()}
def can(db,user,permission):return bool(user and user.active and permission in user_permissions(db,user))

def permission_for(path,method):
    if path in {'/api/auth/login','/api/auth/me','/health'}: return None
    if path=='/api/auth/logout': return None
    if path.startswith('/api/admin/roles'): return 'roles.manage'
    if path.startswith('/api/admin/users/') and '/2fa/' in path: return 'two_factor.manage'
    if path.startswith('/api/admin/users'): return 'users.manage'
    if path=='/api/admin/permissions': return 'roles.manage'
    if path=='/api/options': return 'master_data.manage' if method!='GET' else 'master_data.view'
    if path.startswith('/api/options/'): return 'master_data.manage'
    if path=='/api/dashboard' or path.startswith('/api/dashboard/'): return 'dashboard.view'
    if path=='/api/audit' or path.startswith('/api/audit/'): return 'audit.view'
    if path.startswith('/api/settings/telegram/test'): return 'alerts.manage'
    if path=='/api/company-profile' or path.startswith('/api/company-profile/'): return 'company.manage' if method!='GET' else 'settings.view'
    if path.startswith('/api/org/'): return 'org.manage' if method!='GET' else 'settings.view'
    if path.startswith('/api/tasks'): return 'tasks.manage' if method in {'POST','PUT','DELETE'} else 'tasks.view'
    if path.startswith('/api/communications'): return 'communications.send' if method in {'POST','PUT','DELETE'} else 'communications.view'
    if path.startswith('/api/email-templates'): return 'templates.manage' if method in {'POST','PUT','DELETE'} else 'communications.view'
    if path.startswith('/api/message-templates'): return 'templates.manage' if method in {'POST','PUT','DELETE'} else 'communications.view'
    if path.startswith('/api/saved-searches'): return 'saved_searches.manage'
    if path.startswith('/api/import-batches') and 'rollback' in path: return 'imports.rollback'
    if path.startswith('/api/scheduled-exports'): return 'scheduled_exports.manage'
    if path.startswith('/api/candidates/') and (path.endswith('/skills') or path.endswith('/photo')): return 'candidates.edit'
    if path.startswith('/api/candidate-skills/'): return 'candidates.edit'
    if path.startswith('/api/employment-history/'): return 'candidates.edit'
    if path.startswith('/api/candidates/') and path.endswith('/education'): return 'candidates.edit'
    if path.startswith('/api/candidate-education/'): return 'candidates.edit'
    if path.startswith('/api/workflow-rules'): return 'workflow.manage' if method in {'POST','PUT','DELETE'} else 'workflow.view'
    if path.startswith('/api/workflows/run'): return 'workflow.manage'
    if path.startswith('/api/reports'): return 'reports.view'
    if path.startswith('/api/system/health'): return 'system.view'
    if path.startswith('/api/backup/restore'): return 'data.restore'
    if path.startswith('/api/settings/telegram') or path.startswith('/api/settings/email'): return 'settings.edit'
    if path.startswith('/api/telegram/recipients'): return 'telegram.manage' if method in {'POST','PUT','DELETE'} else 'telegram.view'
    if path.startswith('/api/telegram/sync') or path.startswith('/api/telegram/send'): return 'telegram.manage' if method!='GET' else 'telegram.view'
    if path.startswith('/api/telegram/messages') or path.startswith('/api/telegram/recipient/'): return 'telegram.view'
    if path=='/api/settings': return 'settings.view'
    if path.startswith('/api/backup'): return 'backups.manage'
    if path.startswith('/api/export/candidates'): return 'candidates.export'
    if path.startswith('/api/export/jobs'): return 'jobs.export'
    if path.startswith('/api/export/clients'): return 'clients.view'
    if path.startswith('/api/export/interviews'): return 'interviews.view'
    if path.startswith('/api/export/offers'): return 'offers.view'
    if path.startswith('/api/export/contracts'): return 'contracts.view'
    if path.startswith('/api/export/placements'): return 'placements.view'
    if path.startswith('/api/import/candidates'): return 'candidates.import'
    if path.startswith('/api/import/clients'): return 'clients.create'
    if path.startswith('/api/import/jobs'): return 'jobs.create'
    if path.startswith('/api/import/interviews'): return 'interviews.create'
    if path.startswith('/api/import/contracts'): return 'contracts.create'
    if path.startswith('/api/import/placements'): return 'placements.create'
    if path.startswith('/api/templates/'): return 'settings.view'
    if path=='/api/documents/upload': return 'documents.upload'
    if path.startswith('/api/candidates/') and path.endswith('/documents'): return 'documents.upload' if method!='GET' else 'documents.view'
    if path.startswith('/api/candidates/') and path.endswith('/activities'): return 'candidates.edit'
    if path.startswith('/api/candidates/'):
        return {'GET':'candidates.view','POST':'candidates.create','PUT':'candidates.edit','DELETE':'candidates.delete'}.get(method,'candidates.view')
    if path=='/api/candidates': return {'GET':'candidates.view','POST':'candidates.create'}.get(method,'candidates.view')
    if path.startswith('/api/documents/') and path.endswith('/download'): return 'documents.download'
    if path.startswith('/api/documents'): return {'GET':'documents.view','POST':'documents.upload','PUT':'documents.edit','DELETE':'documents.delete'}.get(method,'documents.view')
    if path.startswith('/api/clients/') and path.endswith('/contacts'): return 'clients.edit'
    if path.startswith('/api/clients/'):
        return {'GET':'clients.view','PUT':'clients.edit','DELETE':'clients.delete'}.get(method,'clients.view')
    if path=='/api/clients': return {'GET':'clients.view','POST':'clients.create'}.get(method,'clients.view')
    if path.startswith('/api/jobs/') and '/matching-candidates' in path: return 'jobs.match'
    if path.startswith('/api/jobs/') and path.endswith('/submissions/email'): return 'jobs.submit'
    if path.startswith('/api/jobs/') and path.endswith('/submission-pack'): return 'jobs.export'
    if path.startswith('/api/jobs/') and path.endswith('/submissions'): return 'jobs.view'
    if path.startswith('/api/jobs/') and path.endswith('/candidate-selection'): return 'jobs.submit'
    if path.startswith('/api/jobs/') and path.endswith('/candidates'): return 'jobs.submit' if method=='POST' else 'jobs.view'
    if path.startswith('/api/job-candidates/'): return 'jobs.edit'
    if path.startswith('/api/jobs/'):
        return {'GET':'jobs.view','PUT':'jobs.edit','DELETE':'jobs.delete'}.get(method,'jobs.view')
    if path=='/api/jobs': return {'GET':'jobs.view','POST':'jobs.create'}.get(method,'jobs.view')
    for prefix,perm_view,perm_create,perm_edit,perm_delete in [
        ('/api/interviews','interviews.view','interviews.create','interviews.edit','interviews.delete'),
        ('/api/offers','offers.view','offers.create','offers.edit','offers.delete'),
        ('/api/contracts','contracts.view','contracts.create','contracts.edit','contracts.delete'),
        ('/api/placements','placements.view','placements.create','placements.edit','placements.delete')]:
        if path==prefix:return {'GET':perm_view,'POST':perm_create,'PUT':perm_edit,'DELETE':perm_delete}.get(method,perm_view)
        if path.startswith(prefix+'/'):return {'GET':perm_view,'POST':perm_create,'PUT':perm_edit,'DELETE':perm_delete}.get(method,perm_view)
    if path.startswith('/api/alerts/run'):return 'alerts.manage'
    if path.startswith('/api/alerts'):return 'alerts.view'
    return None

def parse_date(v):
    """Parse Excel/CSV dates safely. Numeric Excel serials must use the Excel epoch;
    otherwise pandas interprets them as nanoseconds from 1970, producing 1970-01-01.
    """
    if v is None or (isinstance(v, float) and pd.isna(v)) or str(v).strip() == '':
        return None
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        try:
            n=float(v)
            if 1 <= n <= 2958465:
                return (pd.Timestamp('1899-12-30') + pd.to_timedelta(n, unit='D')).date()
        except Exception:
            pass
    try:
        text=str(v).strip()
        if len(text)>=10 and text[4]=='-' and text[7]=='-':
            x=pd.to_datetime(text, dayfirst=False, errors='coerce')
        else:
            x=pd.to_datetime(text, dayfirst=True, errors='coerce')
        return None if pd.isna(x) else x.date()
    except Exception:
        return None

def parse_dt(v):
    if v is None or (isinstance(v, float) and pd.isna(v)) or str(v).strip() == '':
        return None
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        try:
            n=float(v)
            if 1 <= n <= 2958465:
                return (pd.Timestamp('1899-12-30') + pd.to_timedelta(n, unit='D')).to_pydatetime()
        except Exception:
            pass
    try:
        text=str(v).strip()
        if len(text)>=10 and text[4]=='-' and text[7]=='-':
            x=pd.to_datetime(text, dayfirst=False, errors='coerce')
        else:
            x=pd.to_datetime(text, dayfirst=True, errors='coerce')
        return None if pd.isna(x) else x.to_pydatetime()
    except Exception:
        return None
def num(v):
    if v is None or (isinstance(v,float) and pd.isna(v)):return None
    try:return float(str(v).replace(',','').replace('₹','').replace('LPA','').strip())
    except:return None
def candidate_code(s):return f"CAND-{(s.query(func.max(Candidate.id)).execution_options(skip_access=True).scalar() or 0)+1:06d}"
def job_code(s):return f"JOB-{(s.query(func.max(Job.id)).execution_options(skip_access=True).scalar() or 0)+1:06d}"
def audit(s,action,entity,eid,details=''):
    a=actor_info();s.add(AuditLog(user_id=a.get('id'),username=a.get('username') or 'system',action=action,entity_type=entity,entity_id=eid,details=details,ip_address=a.get('ip','')));s.commit()
def seed_options(s):
    s.info['suppress_audit']=True
    defaults={'employment_type':['Permanent','Contract','Contract-to-Hire','Freelance','Internship','Part-time','Temporary'],'availability':['Immediate','Available','Not Working','Notice Period','30 Days','60 Days','90 Days','Not Looking','Joined'],'candidate_status':['Active','Screening','Interested','Submitted','Interview','Selected','Offer','Joined','Not Interested','Rejected','Archived','Do Not Contact'],'source':['Naukri','LinkedIn','Referral','Website','Walk-in','Database','Agency','Other'],'work_mode':['On-site','Hybrid','Remote'],'priority':['Low','Medium','High','Urgent'],'document_category':['Resume','Identity','Education','Experience','Employment','Contract','Offer','Joining','Salary','Background Verification','Certification','Passport','Visa','Work Permit','Other'],'job_status':['Open','On Hold','Closed','Cancelled'],'job_stage':['Sourced','Screening','Interested','Submitted','Client Shortlist','Interview','Selected','Offer','Joining','Rejected','Withdrawn'],'interview_status':['Scheduled','Confirmed','Completed','Rescheduled','Cancelled','No Show','Feedback Pending','Selected','Rejected'],'offer_status':['Pending','Accepted','Declined','Withdrawn'],'payment_status':['Pending','Part Paid','Paid','Overdue'],'candidate_flag':['Priority','Hot Candidate','Ready to Submit','Contacted','Resume Verified','Needs Verification','Follow-up','Do Not Submit']}
    for cat,vals in defaults.items():
        for i,v in enumerate(vals):
            if not s.query(CommonOption).filter_by(category=cat,value=v).first():s.add(CommonOption(category=cat,value=v,sort_order=i))
    s.commit()

def extract_text(path):
    # Fast text extraction first; OCR is a fallback for image/scanned documents.
    try:
        suffix=path.suffix.lower()
        if suffix=='.pdf':
            from pypdf import PdfReader
            text='\n'.join((pg.extract_text() or '') for pg in PdfReader(str(path)).pages).strip()
            if text:
                return text[:100000]
            # Scanned PDF fallback using PyMuPDF + Tesseract, capped to 20 pages.
            try:
                import fitz, pytesseract
                doc=fitz.open(str(path));parts=[]
                for page in doc[:20]:
                    pix=page.get_pixmap(matrix=fitz.Matrix(1.6,1.6),alpha=False)
                    from PIL import Image
                    image=Image.frombytes('RGB',[pix.width,pix.height],pix.samples)
                    parts.append(pytesseract.image_to_string(image))
                return '\n'.join(parts).strip()[:100000]
            except Exception:
                return ''
        if suffix=='.docx':
            from docx import Document as D
            return '\n'.join(p.text for p in D(str(path)).paragraphs)[:100000]
        if suffix in {'.txt','.csv'}:return path.read_text(errors='ignore')[:100000]
        if suffix in {'.png','.jpg','.jpeg','.webp','.bmp','.tiff','.tif'}:
            try:
                import pytesseract
                from PIL import Image
                return pytesseract.image_to_string(Image.open(path)).strip()[:100000]
            except Exception:return ''
    except Exception:
        return ''
    return ''
def user_labels(db,ids):
    ids=[i for i in set(ids) if i]
    return {u.id:(u.full_name or u.username) for u in db.query(User).filter(User.id.in_(ids)).all()} if ids else {}
def serialize_candidate(c,user_map=None):
    user_map=user_map or {}
    return {'id':c.id,'candidate_code':c.candidate_code,'first_name':c.first_name or '','last_name':c.last_name or '','name':f'{c.first_name or ""} {c.last_name or ""}'.strip(),'phone':c.phone or '','email':c.email or '','city':c.city or '','state':c.state or '','country':c.country or '','address':c.address or '','preferred_location':getattr(c,'preferred_location','') or '','work_mode':getattr(c,'work_mode','') or '','company':c.current_company or '','designation':c.designation or '','experience':c.total_experience,'relevant_experience':c.relevant_experience,'current_ctc':c.current_ctc,'expected_ctc':c.expected_ctc,'notice_period':c.notice_period,'joining_date':str(c.joining_date or ''),'contract_start':str(c.contract_start or ''),'contract_end':str(c.contract_end or ''),'employment_type':c.employment_type or '','availability':c.availability or '','linkedin':c.linkedin or '','github':c.github or '','source':c.source or '','recruiter':c.recruiter or '','status':c.status or '','tags':c.tags or '','remarks':c.remarks or '','consent_status':c.consent_status or '','consent_date':str(getattr(c,'consent_date','') or ''),'consent_source':getattr(c,'consent_source','') or '','do_not_contact':bool(c.do_not_contact),'do_not_contact_reason':getattr(c,'do_not_contact_reason','') or '','retention_date':str(getattr(c,'retention_date','') or ''),'exit_date':str(getattr(c,'exit_date','') or ''),'exit_reason':getattr(c,'exit_reason','') or '','resource_status':getattr(c,'resource_status','') or '','photo_path':getattr(c,'photo_path','') or '','photo_url':('/api/candidates/'+str(c.id)+'/photo') if getattr(c,'photo_path','') else '','last_verified':str(c.last_verified or ''),'created_at':c.created_at.isoformat() if c.created_at else '','updated_at':c.updated_at.isoformat() if c.updated_at else '','created_by':user_map.get(getattr(c,'created_by_user_id',None),''),'updated_by':user_map.get(getattr(c,'updated_by_user_id',None),'')}
def candidate_profile_summary(db,cid):
    if not cid:return {'skills':'','education':''}
    skills=[x.skill for x in db.query(CandidateSkill).filter_by(candidate_id=cid).order_by(CandidateSkill.skill_type, CandidateSkill.skill).all()]
    edu=[x.degree for x in db.query(CandidateEducation).filter_by(candidate_id=cid).order_by(CandidateEducation.year.desc()).all()]
    return {'skills':', '.join(skills),'education':', '.join(edu)}

def candidate_query(s,p):
    q=s.query(Candidate)
    if p.get('candidate_ids'):  # ticked rows only; anything unreadable matches nobody, never everybody
        q=q.filter(Candidate.id.in_([int(x) for x in str(p['candidate_ids']).split(',') if x.strip().isdigit()]))
    if p.get('q'):
        like=f"%{p['q']}%"; q=q.filter(or_(Candidate.first_name.ilike(like),Candidate.last_name.ilike(like),Candidate.phone.ilike(like),Candidate.email.ilike(like),Candidate.current_company.ilike(like),Candidate.designation.ilike(like),Candidate.city.ilike(like),Candidate.state.ilike(like),Candidate.tags.ilike(like)))
    for word in str(p.get('keyword') or '').split():  # each word must match profile, skills or education
        like=f"%{word}%"; q=q.filter(or_(Candidate.tags.ilike(like),Candidate.remarks.ilike(like),Candidate.designation.ilike(like),Candidate.current_company.ilike(like),
            Candidate.id.in_(s.query(CandidateSkill.candidate_id).filter(CandidateSkill.skill.ilike(like))),
            Candidate.id.in_(s.query(CandidateEducation.candidate_id).filter(or_(CandidateEducation.degree.ilike(like),CandidateEducation.specialization.ilike(like))))))
    for field in ['status','employment_type','availability','source','recruiter','city','state','current_company']:
        if p.get(field):q=q.filter(getattr(Candidate,field)==p[field])
    if p.get('experience_min') is not None:q=q.filter(Candidate.total_experience>=p['experience_min'])
    if p.get('experience_max') is not None:q=q.filter(Candidate.total_experience<=p['experience_max'])
    if p.get('notice_max') is not None:q=q.filter(Candidate.notice_period<=p['notice_max'])
    if p.get('ctc_min') is not None:q=q.filter(Candidate.current_ctc>=p['ctc_min'])
    if p.get('ctc_max') is not None:q=q.filter(Candidate.current_ctc<=p['ctc_max'])
    if p.get('contract_before'):q=q.filter(Candidate.contract_end<=parse_date(p['contract_before']))
    if p.get('contract_after'):q=q.filter(Candidate.contract_end>=parse_date(p['contract_after']))
    if p.get('followup_due'):q=q.filter(Candidate.id.in_([x[0] for x in s.query(Activity.candidate_id).filter(Activity.next_action_date<=date.today(),Activity.next_action_date.isnot(None)).distinct().all()] or [-1]))
    return q.order_by(Candidate.updated_at.desc())

app=FastAPI(title=settings.app_name); app.mount('/static',StaticFiles(directory=str(BASE/'static')),name='static'); templates=Jinja2Templates(directory=str(BASE/'templates'))
@app.middleware('http')
async def auth_permission_middleware(request:Request,call_next):
    path=request.url.path; method=request.method.upper()
    if path.startswith('/static/') or path=='/': return await call_next(request)
    if path.startswith('/api/'):
        with SessionLocal() as s:
            user=session_user(request,s)
            if path not in {'/api/auth/login','/api/auth/me','/api/auth/logout'} and not user:
                return JSONResponse({'detail':'Authentication required'},status_code=401)
            if user and not user.active and path not in {'/api/auth/logout'}:
                return JSONResponse({'detail':'User is inactive'},status_code=403)
            if user and user.must_change_password and path not in {'/api/auth/me','/api/auth/logout','/api/auth/change-password'}:
                return JSONResponse({'detail':'Password change required before continuing','code':'PASSWORD_CHANGE_REQUIRED'},status_code=428)
            perm=permission_for(path,method)
            if perm and not can(s,user,perm):
                return JSONResponse({'detail':f'Permission denied: {perm}'},status_code=403)
            token=_actor_ctx.set({'id':user.id if user else None,'username':user.username if user else 'system','ip':request.client.host if request.client else ''})
            request.state.user=user
            try:return enter_access(s,user,path,method) or await call_next(request)
            finally:_actor_ctx.reset(token)
    return await call_next(request)

_scheduler_stop=threading.Event();_scheduler_thread=None
def _scheduler_should_run(r,now):
    if not r.active:return False
    if now.hour!=int(r.hour or 0) or now.minute!=int(r.minute or 0):return False
    last=r.last_run
    if not last:return True
    if r.frequency=='daily':return last.date()!=now.date()
    if r.frequency=='weekly':return (now.date()-last.date()).days>=7
    return last.date()!=now.date()
def scheduler_loop():
    while not _scheduler_stop.is_set():
        try:
            now=datetime.now()
            with SessionLocal() as s:
                for r in s.query(ScheduledExport).filter(ScheduledExport.active==True).all():
                    if _scheduler_should_run(r,now):
                        try:run_scheduled_export_job(r,s)
                        except Exception as e: audit(s,'scheduled_export_error','ScheduledExport',r.id,json.dumps({'error':str(e)}))
                # Automated workflow evaluation is intentionally hourly to avoid duplicate notifications.
                if now.minute==0: 
                    try:run_workflow_rules(s)
                    except Exception as e: audit(s,'workflow_scheduler_error','Workflow',0,json.dumps({'error':str(e)}))
        except Exception:
            pass
        _scheduler_stop.wait(60)

@app.on_event('startup')
def _migrate_bundled_sqlite_to_postgres():
    """One-time bootstrap for the cloud test environment.
    Copies the bundled demo SQLite database into an empty PostgreSQL database.
    Enabled only when RECRUITIQ_MIGRATE_BUNDLED_SQLITE is true.
    """
    if settings.database_url.startswith('sqlite:'):
        return
    if os.getenv('RECRUITIQ_MIGRATE_BUNDLED_SQLITE','0').lower() not in {'1','true','yes'}:
        return
    source_path = BASE / 'data' / 'recruitiq.db'
    if not source_path.exists():
        return
    with SessionLocal() as target_session:
        # Do not overwrite an existing cloud database.
        if target_session.query(User).count() or target_session.query(Candidate).count() or target_session.query(Client).count():
            return
    source_engine = create_engine(f"sqlite:///{source_path.as_posix()}", connect_args={'check_same_thread':False})
    try:
        with source_engine.connect() as source_conn, engine.begin() as target_conn:
            for table in Base.metadata.sorted_tables:
                rows = source_conn.execute(table.select()).mappings().all()
                if not rows:
                    continue
                # Insert in dependency order, preserving primary keys so all relationships remain intact.
                target_conn.execute(table.insert(), [dict(r) for r in rows])
            # Reset PostgreSQL identity sequences after preserving SQLite IDs.
            for table in Base.metadata.sorted_tables:
                if 'id' not in table.c:
                    continue
                try:
                    target_conn.execute(text(
                        "SELECT setval(pg_get_serial_sequence(:table_name, 'id'), COALESCE(MAX(id), 1), MAX(id) IS NOT NULL) FROM " + table.name
                    ), {'table_name': table.name})
                except Exception:
                    pass
    except Exception as exc:
        # The demo database is optional.  A damaged or incomplete bundled copy
        # must never prevent the cloud application from starting with a clean
        # PostgreSQL database.
        print(f'Bundled SQLite migration skipped: {exc}')
    finally:
        source_engine.dispose()

@app.on_event('startup')
def startup():
    s=SessionLocal()
    seed_options(s)
    # Seed permissions and roles.
    for code,label,category in PERMISSIONS:
        if not s.query(Permission).filter_by(code=code).first(): s.add(Permission(code=code,label=label,category=category))
    s.commit()
    for name,(display,desc) in ROLE_INFO.items():
        role=s.query(Role).filter_by(name=name).first()
        if not role:
            role=Role(name=name,display_name=display,description=desc,is_system=True);s.add(role);s.commit()
        wanted=ROLE_DEFAULTS.get(name,set())
        existing={p.code for p in s.query(Permission).join(RolePermission,RolePermission.permission_id==Permission.id).filter(RolePermission.role_id==role.id).all()}
        for code in wanted-existing:
            p=s.query(Permission).filter_by(code=code).first();s.add(RolePermission(role_id=role.id,permission_id=p.id))
        s.commit()
    # Ensure singleton company profile exists.
    company_profile_row(s) if 'company_profile_row' in globals() else None
    admin=s.query(User).filter_by(username='admin').first()
    if not admin:
        admin=User(username='admin',password_hash=hash_password('admin'),role='admin',full_name='System Administrator',must_change_password=True,active=True);s.add(admin);s.commit()
    elif not admin.password_hash.startswith('pbkdf2_sha256$'):
        admin.password_hash=hash_password(admin.password_hash or 'admin');admin.must_change_password=False;s.commit()
    s.close()
    global _scheduler_thread
    if os.getenv('RECRUITIQ_DISABLE_SCHEDULER','0').lower() not in {'1','true','yes'} and (_scheduler_thread is None or not _scheduler_thread.is_alive()):
        _scheduler_thread=threading.Thread(target=scheduler_loop,name='RecruitIQScheduler',daemon=True);_scheduler_thread.start()
@app.get('/',response_class=HTMLResponse)
def home(request:Request):
    with SessionLocal() as s:
        c=company_profile_row(s)
        return templates.TemplateResponse('index.html',{'request':request,'company':c.display_name or c.legal_name or settings.company_name,'logo_path':c.logo_path or ''})

@app.get('/user-guide')
def user_guide():
    """Download the maintained operating guide without exposing application data."""
    return FileResponse(BASE/'USER_GUIDE.md',filename='RecruitIQ_User_Guide.md',media_type='text/markdown')

@app.get('/user-guide/view')
def user_guide_view():
    """Generic operating documentation contains no live records or credentials."""
    return FileResponse(BASE/'static'/'user-guide.html',media_type='text/html',headers={'Content-Disposition':'inline','Cache-Control':'no-cache'})

@app.get('/user-guide/package')
def user_guide_package():
    return FileResponse(BASE/'static'/'guide-package.zip',filename='RecruitIQ_Complete_Guide.zip',media_type='application/zip')

@app.get('/user-manual')
def user_manual():
    """Download the plain-language Word manual for RecruitIQ users."""
    return FileResponse(
        BASE / 'RecruitIQ_Beginner_User_Manual.docx',
        filename='RecruitIQ_Beginner_User_Manual.docx',
        media_type='application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    )

@app.get('/company-logo')
def company_logo():
    with SessionLocal() as s:
        c=company_profile_row(s)
        if not c.logo_path: raise HTTPException(404,'Company logo not configured')
        p=Path(c.logo_path)
        if p.is_file(): return FileResponse(p)
    raise HTTPException(404,'Company logo not configured')
@app.get('/health')
def health():return {'status':'ok','database':settings.database_url.split(':',1)[0]}

class LoginIn(BaseModel): username:str; password:str; otp:str=''

def _totp_required(u):
    return bool(getattr(u,'two_factor_enabled',False) and getattr(u,'totp_secret',''))

def _totp_secret():
    import base64
    return base64.b32encode(secrets.token_bytes(10)).decode('ascii').rstrip('=')

def _totp_code(secret, for_time=None):
    import base64, hmac, struct
    if for_time is None: for_time=time.time()
    padded=secret.upper()+'='*((8-len(secret)%8)%8)
    key=base64.b32decode(padded)
    counter=int(for_time//30)
    digest=hmac.new(key,struct.pack('>Q',counter),hashlib.sha1).digest()
    offset=digest[-1] & 0x0f
    value=(struct.unpack('>I',digest[offset:offset+4])[0] & 0x7fffffff) % 1000000
    return f'{value:06d}'

def _verify_totp(secret, code):
    if not secret or not code: return False
    code=str(code).strip();now=time.time()
    return any(secrets.compare_digest(_totp_code(secret,now+d),code) for d in (-30,0,30))
@app.post('/api/auth/login')
def login(x:LoginIn,request:Request,db:Session=Depends(db)):
    u=db.query(User).filter(User.username==x.username.strip()).first()
    valid = bool(u and u.active and verify_password(x.password,u.password_hash))
    # Initial installation supports the documented bootstrap credential only while
    # the administrator must choose their first password.
    if (not valid and u and u.username == 'admin' and u.active and u.must_change_password
        and settings.allow_default_admin_login and x.password == 'admin'):
        valid = True
    # Secure recovery: set ADMIN_RECOVERY_PASSWORD privately in Render only when
    # access must be restored. A successful recovery forces a password change.
    if (not valid and u and u.username == 'admin' and u.active
        and settings.admin_recovery_password
        and secrets.compare_digest(x.password, settings.admin_recovery_password)):
        u.password_hash=hash_password(x.password)
        u.must_change_password=True
        db.commit()
        valid = True
    if not valid: raise HTTPException(401,'Invalid username or password')
    if _totp_required(u) and not _verify_totp(u.totp_secret, x.otp):
        raise HTTPException(428,'Two-factor authentication code required')
    u.last_login=datetime.utcnow();db.commit()
    resp=JSONResponse({'ok':True,'must_change_password':bool(u.must_change_password),'two_factor_required':False,'user':{'id':u.id,'username':u.username,'full_name':u.full_name or u.username,'role':u.role,'permissions':sorted(user_permissions(db,u)),'two_factor_enabled':bool(getattr(u,'two_factor_enabled',False))}})
    resp.set_cookie(SESSION_COOKIE,make_session_token(u),httponly=True,samesite='lax',max_age=8*3600)
    return resp
@app.get('/api/auth/bootstrap-status')
def bootstrap_status(db:Session=Depends(db)):
    u=db.query(User).filter(User.username=='admin').first()
    return {'admin_exists': bool(u), 'requires_password_change': bool(u and u.must_change_password), 'default_login_enabled': settings.allow_default_admin_login,'two_factor_enabled':bool(getattr(u,'two_factor_enabled',False))}

@app.post('/api/auth/logout')
def logout():
    resp=JSONResponse({'ok':True});resp.delete_cookie(SESSION_COOKIE);return resp
@app.get('/api/auth/me')
def me(request:Request,db:Session=Depends(db)):
    u=session_user(request,db)
    if not u: raise HTTPException(401,'Authentication required')
    return {'id':u.id,'username':u.username,'full_name':u.full_name or u.username,'email':u.email or '','role':u.role,'active':u.active,'must_change_password':bool(u.must_change_password),'last_login':u.last_login.isoformat() if u.last_login else '', 'permissions':sorted(user_permissions(db,u))}
class ChangePasswordIn(BaseModel):current_password:str;new_password:str
@app.post('/api/auth/change-password')
def change_password(x:ChangePasswordIn,request:Request,db:Session=Depends(db)):
    u=session_user(request,db)
    if not u: raise HTTPException(401,'Authentication required')
    if not verify_password(x.current_password,u.password_hash): raise HTTPException(400,'Current password is incorrect')
    if len(x.new_password)<8: raise HTTPException(400,'New password must be at least 8 characters')
    u.password_hash=hash_password(x.new_password);u.must_change_password=False;db.commit();return {'ok':True}

class TwoFactorIn(BaseModel):enabled:bool=True;code:str='';secret:str='';setup_only:bool=False
@app.get('/api/auth/2fa/status')
def two_factor_status(request:Request,db:Session=Depends(db)):
    u=session_user(request,db)
    if not u: raise HTTPException(401,'Authentication required')
    return {'enabled':bool(getattr(u,'two_factor_enabled',False)),'has_secret':bool(getattr(u,'totp_secret',''))}
@app.post('/api/auth/2fa/setup')
def two_factor_setup(request:Request,db:Session=Depends(db)):
    u=session_user(request,db)
    if not u: raise HTTPException(401,'Authentication required')
    secret=_totp_secret();u.totp_secret=secret;u.two_factor_enabled=False;db.commit()
    import urllib.parse
    uri='otpauth://totp/'+urllib.parse.quote('RecruitIQ:'+ (u.email or u.username))+'?secret='+urllib.parse.quote(secret)+'&issuer=RecruitIQ'
    return {'ok':True,'secret':secret,'otpauth_uri':uri}
@app.post('/api/auth/2fa/enable')
def two_factor_enable(x:TwoFactorIn,request:Request,db:Session=Depends(db)):
    u=session_user(request,db)
    if not u: raise HTTPException(401,'Authentication required')
    secret=x.secret or getattr(u,'totp_secret','')
    if not secret or not _verify_totp(secret,x.code): raise HTTPException(400,'Invalid authenticator code')
    u.totp_secret=secret;u.two_factor_enabled=True;db.commit();audit(db,'two_factor_enabled','User',u.id,json.dumps({'enabled':True}));return {'ok':True}
@app.post('/api/auth/2fa/disable')
def two_factor_disable(request:Request,db:Session=Depends(db)):
    u=session_user(request,db)
    if not u: raise HTTPException(401,'Authentication required')
    u.two_factor_enabled=False;u.totp_secret='';db.commit();audit(db,'two_factor_disabled','User',u.id,json.dumps({'enabled':False}));return {'ok':True}

@app.post('/api/admin/users/{uid}/2fa/setup')
def admin_two_factor_setup(uid:int,request:Request,db:Session=Depends(db)):
    u=db.get(User,uid)
    if not u: raise HTTPException(404,'User not found')
    secret=_totp_secret();u.totp_secret=secret;u.two_factor_enabled=False;db.commit()
    import urllib.parse
    uri='otpauth://totp/'+urllib.parse.quote('RecruitIQ:'+ (u.email or u.username))+'?secret='+urllib.parse.quote(secret)+'&issuer=RecruitIQ'
    return {'ok':True,'secret':secret,'otpauth_uri':uri}
@app.post('/api/admin/users/{uid}/2fa/enable')
def admin_two_factor_enable(uid:int,x:TwoFactorIn,db:Session=Depends(db)):
    u=db.get(User,uid)
    if not u: raise HTTPException(404,'User not found')
    secret=x.secret or getattr(u,'totp_secret','')
    if not secret or not _verify_totp(secret,x.code): raise HTTPException(400,'Invalid authenticator code')
    u.totp_secret=secret;u.two_factor_enabled=True;db.commit();audit(db,'two_factor_enabled','User',u.id,json.dumps({'enabled':True,'managed_by':actor_info().get('username')}));return {'ok':True}
@app.post('/api/admin/users/{uid}/2fa/disable')
def admin_two_factor_disable(uid:int,db:Session=Depends(db)):
    u=db.get(User,uid)
    if not u: raise HTTPException(404,'User not found')
    u.two_factor_enabled=False;u.totp_secret='';db.commit();audit(db,'two_factor_disabled','User',u.id,json.dumps({'enabled':False,'managed_by':actor_info().get('username')}));return {'ok':True}

class AdminUserIn(BaseModel):username:str;password:Optional[str]=None;role:str='recruiter';active:bool=True;full_name:str='';email:str=''
@app.get('/api/admin/users')
def admin_users(db:Session=Depends(db)):
    return [{'id':u.id,'username':u.username,'full_name':u.full_name or '','email':u.email or '','role':u.role,'active':bool(u.active),'must_change_password':bool(u.must_change_password),'last_login':u.last_login.isoformat() if u.last_login else '', 'two_factor_enabled':bool(getattr(u,'two_factor_enabled',False)), 'created_at':u.created_at.isoformat() if u.created_at else '', 'created_by_user_id':getattr(u,'created_by_user_id',None),'updated_by_user_id':getattr(u,'updated_by_user_id',None)} for u in db.query(User).order_by(User.username).all()]
@app.post('/api/admin/users')
def admin_create_user(x:AdminUserIn,db:Session=Depends(db)):
    if db.query(User).filter_by(username=x.username.strip()).first(): raise HTTPException(400,'Username already exists')
    if not x.password or len(x.password)<8: raise HTTPException(400,'Password must be at least 8 characters')
    if not db.query(Role).filter_by(name=x.role).first(): raise HTTPException(400,'Invalid role')
    u=User(username=x.username.strip(),password_hash=hash_password(x.password),role=x.role,active=x.active,full_name=x.full_name.strip(),email=x.email.strip(),must_change_password=True);db.add(u);db.commit();return {'ok':True,'id':u.id}
@app.put('/api/admin/users/{uid}')
def admin_update_user(uid:int,x:AdminUserIn,request:Request,db:Session=Depends(db)):
    u=db.get(User,uid)
    if not u: raise HTTPException(404,'User not found')
    actor_user=session_user(request,db)
    if actor_user and actor_user.id==uid and (not x.active or x.role not in {'admin','superadmin'}): raise HTTPException(400,'You cannot remove administrator access or deactivate your own account')
    if u.username!='admin' and x.username.strip()!=u.username and db.query(User).filter(User.username==x.username.strip(),User.id!=uid).first(): raise HTTPException(400,'Username already exists')
    if not db.query(Role).filter_by(name=x.role).first(): raise HTTPException(400,'Invalid role')
    u.username=x.username.strip();u.role=x.role;u.active=x.active;u.full_name=x.full_name.strip();u.email=x.email.strip()
    if x.password:
        if len(x.password)<8: raise HTTPException(400,'Password must be at least 8 characters')
        u.password_hash=hash_password(x.password);u.must_change_password=True
    db.commit();return {'ok':True}
@app.delete('/api/admin/users/{uid}')
def admin_deactivate_user(uid:int,request:Request,db:Session=Depends(db)):
    u=db.get(User,uid)
    if not u: raise HTTPException(404,'User not found')
    me_u=session_user(request,db)
    if me_u and me_u.id==uid: raise HTTPException(400,'You cannot deactivate your own account')
    if u.role in {'admin','superadmin'}:
        active_admins=db.query(User).filter(User.active==True,User.role.in_(['admin','superadmin'])).count()
        if active_admins<=1: raise HTTPException(400,'At least one active administrator must remain')
    u.active=False;db.commit();return {'ok':True}
@app.get('/api/admin/permissions')
def admin_permissions(db:Session=Depends(db)):
    return [{'code':p.code,'label':p.label,'category':p.category} for p in db.query(Permission).order_by(Permission.category,Permission.label).all()]
@app.get('/api/admin/roles')
def admin_roles(db:Session=Depends(db)):
    out=[]
    for r in db.query(Role).order_by(Role.name).all():
        perms=sorted({p.code for p in db.query(Permission).join(RolePermission,RolePermission.permission_id==Permission.id).filter(RolePermission.role_id==r.id).all()})
        out.append({'id':r.id,'name':r.name,'display_name':r.display_name,'description':r.description or '','is_system':bool(r.is_system),'permissions':perms})
    return out
class RoleIn(BaseModel):name:str;display_name:str;description:str='';permissions:list[str]=[]
@app.post('/api/admin/roles')
def admin_create_role(x:RoleIn,db:Session=Depends(db)):
    name=x.name.strip().lower().replace(' ','_')
    if not name or db.query(Role).filter_by(name=name).first(): raise HTTPException(400,'Role already exists')
    r=Role(name=name,display_name=x.display_name.strip() or name.title(),description=x.description.strip(),is_system=False);db.add(r);db.commit()
    for code in set(x.permissions):
        p=db.query(Permission).filter_by(code=code).first()
        if p: db.add(RolePermission(role_id=r.id,permission_id=p.id))
    db.commit();audit(db,'admin_create','Role',r.id,json.dumps({'name':r.name,'display_name':r.display_name,'permissions':sorted(set(x.permissions))}));return {'ok':True,'id':r.id,'name':r.name}
@app.put('/api/admin/roles/{role_name}/permissions')
def admin_update_role_permissions(role_name:str,x:RoleIn,db:Session=Depends(db)):
    r=db.query(Role).filter_by(name=role_name).first()
    if not r: raise HTTPException(404,'Role not found')
    db.query(RolePermission).filter_by(role_id=r.id).delete(synchronize_session=False)
    for code in set(x.permissions):
        p=db.query(Permission).filter_by(code=code).first()
        if p:db.add(RolePermission(role_id=r.id,permission_id=p.id))
    db.commit();audit(db,'permission_update','Role',r.id,json.dumps({'role':r.name,'permissions':sorted(set(x.permissions))}));return {'ok':True,'permissions':x.permissions}


@app.get('/api/options')
def options(db:Session=Depends(db)):
    return {cat:[x.value for x in db.query(CommonOption).filter_by(category=cat,active=True).order_by(CommonOption.sort_order,CommonOption.value).all()] for cat in ['employment_type','availability','candidate_status','source','work_mode','priority','document_category','job_status','job_stage','interview_status','offer_status','payment_status','candidate_flag']}
class OptionIn(BaseModel):value:str
@app.post('/api/options/{category}')
def add_option(category:str,x:OptionIn,db:Session=Depends(db)):
    v=x.value.strip()
    if not v:raise HTTPException(400,'Value required')
    old=db.query(CommonOption).filter_by(category=category,value=v).first()
    if old:return {'ok':True,'value':old.value,'existing':True}
    db.add(CommonOption(category=category,value=v,sort_order=999));db.commit();return {'ok':True,'value':v}

@app.get('/api/dashboard')
def dashboard(db:Session=Depends(db)):
    t=date.today();d30=t+timedelta(days=30);d90=t+timedelta(days=90)
    return {'candidates':db.query(Candidate).count(),'active_candidates':db.query(Candidate).filter(Candidate.status!='Archived').count(),'jobs':db.query(Job).filter(Job.status=='Open').count(),'clients':db.query(Client).count(),'documents':db.query(Document).count(),'interviews':db.query(Interview).filter(Interview.scheduled_at>=datetime.now()).count(),'offers':db.query(Offer).filter(Offer.status=='Pending').count(),'placements':db.query(Placement).count(),'contracts_30':db.query(Candidate).filter(Candidate.contract_end.between(t,d30)).count(),'contracts_90':db.query(Candidate).filter(Candidate.contract_end.between(t,d90)).count(),'followups':db.query(Activity).filter(Activity.next_action_date<=t,Activity.next_action_date.isnot(None)).count(),'tasks_open':db.query(Task).filter(Task.status=='Pending').count(),'active_contracts':db.query(Contract).filter(Contract.status=='Active').count(),'requirements_30':db.query(Job).filter(Job.status=='Open',Job.target_closure.isnot(None),Job.target_closure<=d30).count(),'revenue':db.query(func.coalesce(func.sum(Placement.recruitment_fee),0)).scalar() or 0}
@app.get('/api/dashboard/contracts')
def dash_contracts(db:Session=Depends(db)):return [serialize_candidate(c) for c in db.query(Candidate).filter(Candidate.contract_end.between(date.today(),date.today()+timedelta(days=30))).order_by(Candidate.contract_end).all()]
@app.get('/api/dashboard/followups')
def dash_followups(db:Session=Depends(db)):
    out=[]
    for a in db.query(Activity).filter(Activity.next_action_date<=date.today(),Activity.next_action_date.isnot(None)).order_by(Activity.next_action_date).all():
        c=db.get(Candidate,a.candidate_id)
        out.append({'id':a.id,'candidate_id':a.candidate_id,'candidate':serialize_candidate(c)['name'] if c else '','next_action':a.next_action or '','date':str(a.next_action_date),'recruiter':a.recruiter or '','notes':a.notes or ''})
    return out

class CandidateIn(BaseModel):
    first_name: str
    last_name: str = ''
    phone: str = ''
    email: str = ''
    city: str = ''
    state: str = ''
    country: str = 'India'
    address: str = ''
    current_company: str = ''
    designation: str = ''
    total_experience: Optional[float] = None
    relevant_experience: Optional[float] = None
    current_ctc: Optional[float] = None
    expected_ctc: Optional[float] = None
    notice_period: Optional[int] = None
    joining_date: Optional[str] = None
    employment_type: str = 'Permanent'
    contract_start: Optional[str] = None
    contract_end: Optional[str] = None
    availability: str = 'Available'
    linkedin: str = ''
    github: str = ''
    source: str = 'Other'
    recruiter: str = ''
    status: str = 'Active'
    tags: str = ''
    remarks: str = ''
    consent_status: str = ''
    do_not_contact: bool = False
    last_verified: Optional[str] = None
    preferred_location: str = ''
    work_mode: str = ''
    consent_date: Optional[str] = None
    consent_source: str = ''
    do_not_contact_reason: str = ''
    retention_date: Optional[str] = None
    exit_date: Optional[str] = None
    exit_reason: str = ''
    resource_status: str = 'Available'

    @field_validator('total_experience', 'relevant_experience', 'current_ctc', 'expected_ctc', 'notice_period', mode='before')
    @classmethod
    def blank_numeric_to_none(cls, v):
        if v is None or (isinstance(v, str) and not v.strip()):
            return None
        return v

DATE_FIELDS={'joining_date','contract_start','contract_end','last_verified','consent_date','retention_date','exit_date'}
def candidate_values(x):return {k:(parse_date(v) if k in DATE_FIELDS else v) for k,v in x.model_dump().items()}
@app.get('/api/candidates')
def candidates(q:str='',keyword:str='',status:str='',employment_type:str='',availability:str='',source:str='',recruiter:str='',city:str='',state:str='',current_company:str='',experience_min:Optional[float]=None,experience_max:Optional[float]=None,notice_max:Optional[int]=None,ctc_min:Optional[float]=None,ctc_max:Optional[float]=None,contract_before:str='',contract_after:str='',followup_due:bool=False,limit:int=5000,db:Session=Depends(db)):
    p=locals();rows=candidate_query(db,p).limit(min(limit,10000)).all();um=user_labels(db,[getattr(c,'created_by_user_id',None) for c in rows]+[getattr(c,'updated_by_user_id',None) for c in rows]);own=job_extras(db,'candidate');return [{**serialize_candidate(c,um),'recruiters':job_team(c,own)} for c in rows]
@app.get('/api/candidates/{cid}')
def get_candidate(cid:int,db:Session=Depends(db)):
    c=db.get(Candidate,cid)
    if not c:raise HTTPException(404,'Candidate not found')
    um=user_labels(db,[getattr(c,'created_by_user_id',None),getattr(c,'updated_by_user_id',None)]);d=serialize_candidate(c,um);d['recruiters']=job_team(c,job_extras(db,'candidate'));d['documents']=[{'id':x.id,'filename':x.filename,'category':x.category,'version':x.version,'expiry_date':str(x.expiry_date or ''),'size':x.size,'verified':x.verified,'created_at':x.created_at.isoformat()} for x in db.query(Document).filter_by(candidate_id=cid).order_by(Document.category,Document.version.desc()).all()]
    d['employment']=[{'id':x.id,'company':x.company,'designation':x.designation,'start_date':str(x.start_date or ''),'end_date':str(x.end_date or ''),'location':x.location or '','ctc':x.ctc,'employment_type':x.employment_type or '','reason_leaving':x.reason_leaving or ''} for x in db.query(Employment).filter_by(candidate_id=cid).order_by(Employment.start_date.desc()).all()]
    activity_rows=db.query(Activity).filter_by(candidate_id=cid).order_by(Activity.created_at.desc()).limit(100).all()
    activity_users=user_labels(db,[getattr(x,'created_by_user_id',None) for x in activity_rows]+[getattr(x,'assigned_user_id',None) for x in activity_rows])
    d['activities']=[{'id':x.id,'type':x.activity_type,'notes':x.notes or '','next_action':x.next_action or '','date':str(x.next_action_date or ''),'recruiter':x.recruiter or '','assigned_user_id':getattr(x,'assigned_user_id',None),'assigned_to':activity_users.get(getattr(x,'assigned_user_id',None),''),'created_by':activity_users.get(getattr(x,'created_by_user_id',None),''),'status':getattr(x,'status','Pending') or 'Pending','created_at':x.created_at.isoformat()} for x in activity_rows]
    d['skills']=[{'id':x.id,'skill':x.skill or '','years':x.years,'skill_type':x.skill_type or 'Primary'} for x in db.query(CandidateSkill).filter_by(candidate_id=cid).order_by(CandidateSkill.skill_type, CandidateSkill.skill).all()]
    d['education']=[{'id':x.id,'degree':x.degree or '','specialization':x.specialization or '','institution':x.institution or '','year':x.year or '','qualification_type':x.qualification_type or 'Academic'} for x in db.query(CandidateEducation).filter_by(candidate_id=cid).order_by(CandidateEducation.year.desc()).all()]
    d['jobs']=[]
    for jc in db.query(JobCandidate).filter_by(candidate_id=cid).all():
        j=db.get(Job,jc.job_id);d['jobs'].append({'id':jc.id,'job_id':jc.job_id,'job_code':j.job_code if j else '','title':j.title if j else '','stage':jc.stage,'feedback':jc.feedback or '','submitted_at':jc.submitted_at.isoformat()})
    d['eligible_jobs']=[]
    for job in db.query(Job).filter(Job.status=='Open').all():
        matches=compute_matching_candidates(db,job,include_linked=True,limit=10000,use_job_defaults=True,enforce_criteria=False)
        match=next((x for x in matches if x['id']==cid),None)
        if not match: continue
        jc=next((x for x in db.query(JobCandidate).filter_by(job_id=job.id,candidate_id=cid).all()),None)
        client=db.get(Client,job.client_id) if job.client_id else None
        d['eligible_jobs'].append({'job_id':job.id,'job_code':job.job_code,'job':job.title,'client':client.name if client else '',
                                   'match_score':match['match_score'],'matched_skills':match['matched_skills'],'unmatched_skills':match['unmatched_skills'],
                                   'stage':jc.stage if jc else 'Potential match — not submitted','submitted_at':jc.submitted_at.isoformat() if jc and jc.submitted_at else '',
                                   'job_candidate_id':jc.id if jc else None})
    d['eligible_jobs'].sort(key=lambda x:(-x['match_score'],x['job'].lower()))
    return d
class CandidateBulkDeleteIn(BaseModel):
    candidate_ids:list[int]
    current_password:str

@app.post('/api/candidates/bulk-delete')
def bulk_delete_candidates(x:CandidateBulkDeleteIn,request:Request,db:Session=Depends(db)):
    user=session_user(request,db)
    if not user: raise HTTPException(401,'Authentication required')
    if user.role not in {'admin','superadmin'}: raise HTTPException(403,'Only administrators can delete multiple candidates')
    if not verify_password(x.current_password,user.password_hash): raise HTTPException(400,'Current password is incorrect')
    candidate_ids=list(dict.fromkeys(int(cid) for cid in x.candidate_ids if int(cid)>0))
    if not candidate_ids: raise HTTPException(400,'Select at least one candidate')
    if len(candidate_ids)>100: raise HTTPException(400,'Delete up to 100 candidates at a time')
    deleted=[]
    for cid in candidate_ids:
        candidate=db.get(Candidate,cid)
        if not candidate: continue
        result=delete_candidate(cid,db)
        deleted.append(result['deleted'])
    return {'ok':True,'deleted':deleted,'count':len(deleted)}

@app.post('/api/candidates/resume-preview')
async def preview_candidate_resume(file:UploadFile=File(...),db:Session=Depends(db)):
    """Read PDF/DOCX resumes and provide suggestions that must be reviewed before saving."""
    safe=Path(file.filename or 'resume').name
    ext=Path(safe).suffix.lower()
    if ext not in {'.pdf','.docx'}: raise HTTPException(400,'Upload a PDF or DOCX resume')
    raw=await file.read()
    if len(raw)>15*1024*1024: raise HTTPException(400,'Resume must be 15 MB or smaller')
    folder=Path(settings.document_root)/'.resume_previews'; folder.mkdir(parents=True,exist_ok=True)
    temp=folder/(secrets.token_hex(12)+ext); temp.write_bytes(raw)
    try: text=extract_text(temp)
    finally: temp.unlink(missing_ok=True)
    if not text or not text.strip(): raise HTTPException(400,'Could not read text from this resume')
    text=re.sub(r'\r\n?', '\n', text)

    # PDFs made from visual templates can return text as P y t h o n. Preserve word gaps
    # while joining only the isolated-character sequences.
    def repair_spaced_line(line):
        guarded=re.sub(r'\s{2,}', ' § ', line)
        previous=None
        while guarded!=previous:
            previous=guarded
            guarded=re.sub(r'(?<![A-Za-z0-9])(?:[A-Za-z0-9]\s+){2,}[A-Za-z0-9](?![A-Za-z0-9])',lambda m:re.sub(r'\s+','',m.group(0)),guarded)
        return re.sub(r'\s*§\s*',' ',guarded)
    text='\n'.join(repair_spaced_line(line) for line in text.splitlines())
    text=re.sub(r'\s*([@.])\s*',r'\1',text)
    lines=[re.sub(r'\s+', ' ', x).strip(' •|') for x in text.splitlines() if x.strip()]

    def first_value(labels):
        pattern=r'(?im)^(?:'+ '|'.join(re.escape(x) for x in labels) + r')\s*[:\-–]\s*([^\n|]{2,100})'
        found=re.search(pattern,text)
        return found.group(1).strip(' .,-:') if found else ''

    email_match=re.search(r'[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}',text)
    email=email_match.group(0) if email_match else ''
    phone=''
    for candidate in re.findall(r'(?<!\w)(?:\+?\d{1,3}[\s.\-]?)?(?:\(?\d{2,5}\)?[\s.\-]?)?\d(?:[\s.\-]?\d){7,13}(?!\w)',text):
        digits=re.sub(r'\D','',candidate)
        if 8<=len(digits)<=15: phone=candidate.strip(); break

    exp_patterns=[
        r'(?:total\s+)?experience\s*(?:of|:|\-|–)?\s*(\d+(?:\.\d+)?)\s*(?:\+\s*)?(?:years?|yrs?)',
        r'(\d+(?:\.\d+)?)\s*(?:\+\s*)?(?:years?|yrs?)\s+(?:of\s+)?experience'
    ]
    experience=None
    for pattern in exp_patterns:
        found=re.search(pattern,text,re.I)
        if found: experience=float(found.group(1)); break

    ignored={'resume','curriculum vitae','cv','professional summary','profile summary','contact','personal details','skills','skill','experience','education','work experience','career objective'}
    name=''
    for line in lines[:18]:
        compact=re.sub(r"[^A-Za-z .\-']",'',line).strip()
        words=compact.split(); lower=compact.lower()
        if (2<=len(words)<=4 and 3<=len(compact)<=60 and lower not in ignored and
            not any(token in lower for token in ['@','phone','mobile','email','linkedin','address','experience','developer','engineer','manager','analyst','consultant','resume','curriculum'])):
            name=compact.title() if compact.isupper() else compact
            break
    parts=name.split(maxsplit=1)

    # Only add recognised skills automatically. Resume layout order is unreliable, so do
    # not turn arbitrary text from a "Skills" heading into matching skills.
    known=['Python','FastAPI','Django','Flask','PostgreSQL','MySQL','MongoDB','Oracle','SQL Server','SQL','Excel','Power BI','Tableau','Java','JavaScript','TypeScript','React','Angular','Vue.js','Node.js','Docker','Kubernetes','AWS','Azure','GCP','Git','Linux','HTML','CSS','Selenium','C#','.NET','PHP','Salesforce','SAP','Recruitment','HR','Figma','Jira','Agile','Scrum','Machine Learning','Data Analysis','ETL','Spark','Hadoop','Terraform','Ansible','Jenkins','CI/CD','REST API','Microservices','Android','iOS','WordPress','Tally','AutoCAD','MATLAB','Communication','Report Preparation','Numerical Analysis','Numeracy','Problem Solving','A/B Testing','Meta Ads','Meta Ads Manager','Campaign Management','Targeting','Performance Reporting','Trading','Risk Management','Equities','Derivatives','NISM Series 8']
    skills=[x for x in known if re.search(r'(?<!\w)'+re.escape(x)+r'(?!\w)',text,re.I)]

    city=first_value(['current location','location','city','present location'])
    if not city:
        city_match=re.search(r"(?im)^\s*([A-Za-z][A-Za-z .\'-]{1,48})\s*,\s*([A-Za-z][A-Za-z .\'-]{1,48})\s*$",text)
        if city_match: city=city_match.group(1).strip()
    company=first_value(['current company','current employer','employer','organization','company'])
    designation=first_value(['current designation','designation','current role','job title','role'])
    if not designation:
        # Templates may put the first role after, or on the same line as, the Experience heading.
        for index,line in enumerate(lines[:40]):
            if line.lower().startswith('experience'):
                role=re.sub(r'(?i)^experience\s*[:\-–]?\s*','',line).strip()
                if not role and index+1<len(lines): role=lines[index+1].strip()
                if re.fullmatch(r"[A-Za-z0-9 .'/&()\-]{3,80}",role) and len(role.split())<=8:
                    designation=role; break

    wanted=[s for row in db.query(Job.required_skills,Job.preferred_skills) for value in row for s in re.split(r'[,;\n]',value or '')]
    domain=keywords(text,wanted)
    skills=domain+[x for x in skills if x.lower() not in {d.lower() for d in domain}]
    now_company,now_role=current_job(lines,text)
    company=company or now_company; designation=now_role if now_role and not first_value(['current designation','designation','current role']) else designation

    # Identify clear education entries separately; they must never be stored as skills.
    education=[]
    degree_patterns=[
        (r'\b(?:b\.?\s*tech|bachelor\s+of\s+technology)\b','B.Tech'),
        (r'\b(?:b\.?\s*e\.?|bachelor\s+of\s+engineering)\b','B.E.'),
        (r'\b(?:b\.?\s*sc\.?|bachelor\s+of\s+science)\b','B.Sc.'),
        (r'\b(?:m\.?\s*sc\.?|master\s+of\s+science)\b','M.Sc.'),
        (r'\b(?:b\.?\s*c\.?\s*a\.?)\b','BCA'),
        (r'\b(?:m\.?\s*c\.?\s*a\.?)\b','MCA'),
        (r'\b(?:m\.?\s*tech|master\s+of\s+technology)\b','M.Tech'),
        (r'\b(?:m\.?\s*b\.?\s*a\.?|master\s+of\s+business)\b','MBA'),
        (r'\b(?:b\.?\s*com\.?|bachelor\s+of\s+commerce)\b','B.Com'),
        (r'\b(?:m\.?\s*com\.?|master\s+of\s+commerce)\b','M.Com'),
        (r'\b(?:12th|class\s*12|higher\s+secondary)\b','Class 12'),
        (r'\b(?:10th|class\s*10|secondary\s+school)\b','Class 10'),
        (r'\bdiploma\b','Diploma')
    ]
    seen_degrees=set()
    for index,line in enumerate(lines):
        for pattern,degree in degree_patterns:
            if re.search(pattern,line,re.I) and degree not in seen_degrees:
                nearby=' '.join(lines[max(0,index-1):min(len(lines),index+3)])
                year_match=re.search(r'\b(?:19|20)\d{2}\b',nearby)
                specialization=''
                spec_match=re.search(r'\b(?:with|in|of)\s+([A-Za-z][A-Za-z &,-]{2,60})',line,re.I)
                if spec_match: specialization=spec_match.group(1).strip(' .,-')
                institution=''
                for candidate in lines[max(0,index-3):min(len(lines),index+5)]:
                    if re.search(r'\b(?:university|college|school|institute|ignou|iit|nit)\b',candidate,re.I):
                        institution=candidate.strip(); break
                education.append({'degree':degree,'specialization':specialization,'institution':institution,'year':year_match.group(0) if year_match else ''})
                seen_degrees.add(degree)
    if not any(x['degree']=='Class 12' for x in education):
        for index,line in enumerate(lines):
            if re.search(r'\b12\b.*\bscience\b',line,re.I):
                year_match=re.search(r'\b(?:19|20)\d{2}\b',' '.join(lines[max(0,index-1):min(len(lines),index+3)]))
                education.append({'degree':'Class 12','specialization':'Science','institution':'','year':year_match.group(0) if year_match else ''})
                break

    return {'filename':safe,'text_preview':text[:3000],'suggested':{
        'first_name':parts[0] if parts else '','last_name':parts[1] if len(parts)>1 else '',
        'email':email,'phone':phone,'total_experience':experience,'skills':skills,
        'city':city,'current_company':company,'designation':designation,'education':education
    }}

@app.post('/api/candidates')
def create_candidate(x:CandidateIn,db:Session=Depends(db)):
    c=existing_candidate(db,Candidate,x.email,x.phone);found=bool(c)
    if found:fill_blanks(c,{k:v for k,v in candidate_values(x).items() if k in x.model_fields_set})
    else:c=Candidate(candidate_code=candidate_code(db),**candidate_values(x));db.add(c)
    db.commit();db.refresh(c);um=user_labels(db,[getattr(c,'created_by_user_id',None),getattr(c,'updated_by_user_id',None)]);return {**serialize_candidate(c,um),'existing':found}
@app.put('/api/candidates/{cid}')
def update_candidate(cid:int,x:CandidateIn,db:Session=Depends(db)):
    c=db.get(Candidate,cid)
    if not c:raise HTTPException(404,'Candidate not found')
    for k,v in candidate_values(x).items():setattr(c,k,v)
    c.updated_at=datetime.utcnow();db.commit();um=user_labels(db,[getattr(c,'created_by_user_id',None),getattr(c,'updated_by_user_id',None)]);return serialize_candidate(c,um)
@app.delete('/api/candidates/{cid}')
def delete_candidate(cid:int,db:Session=Depends(db)):
    c=db.get(Candidate,cid)
    if not c: raise HTTPException(404,'Candidate not found')
    code=c.candidate_code
    try:
        # Explicit cleanup supports databases created before every FK cascade was added.
        jc_ids=[row[0] for row in db.query(JobCandidate.id).filter(JobCandidate.candidate_id==cid).all()]
        if jc_ids:
            db.query(Interview).filter(Interview.job_candidate_id.in_(jc_ids)).delete(synchronize_session=False)
            db.query(Offer).filter(Offer.job_candidate_id.in_(jc_ids)).delete(synchronize_session=False)
        db.query(JobCandidateSelection).filter(JobCandidateSelection.candidate_id==cid).delete(synchronize_session=False)
        db.query(JobCandidate).filter(JobCandidate.candidate_id==cid).delete(synchronize_session=False)
        db.query(SubmissionItem).filter(SubmissionItem.candidate_id==cid).delete(synchronize_session=False)
        if globals().get('cleanup_recruitment_work'): cleanup_recruitment_work(db,cid)
        db.query(Activity).filter(Activity.candidate_id==cid).delete(synchronize_session=False)
        db.query(Employment).filter(Employment.candidate_id==cid).delete(synchronize_session=False)
        db.query(Document).filter(or_(Document.candidate_id==cid,and_(Document.entity_type=='candidate',Document.entity_id==cid))).delete(synchronize_session=False)
        db.query(Contract).filter(Contract.candidate_id==cid).delete(synchronize_session=False)
        db.query(Placement).filter(Placement.candidate_id==cid).delete(synchronize_session=False)
        db.query(CandidateSkill).filter(CandidateSkill.candidate_id==cid).delete(synchronize_session=False)
        db.query(CandidateEducation).filter(CandidateEducation.candidate_id==cid).delete(synchronize_session=False)
        db.query(Communication).filter(Communication.candidate_id==cid).delete(synchronize_session=False)
        db.query(Task).filter(Task.entity_type.ilike('candidate'),Task.entity_id==cid).delete(synchronize_session=False)
        folder=Path(settings.document_root)/'Candidates'/code
        if folder.exists(): shutil.rmtree(folder,ignore_errors=True)
        db.delete(c)
        db.commit()
        return {'ok':True,'deleted':code}
    except Exception as exc:
        db.rollback()
        raise HTTPException(409,'Candidate could not be deleted because linked data is still protected: '+str(exc))


class ActivityIn(BaseModel):activity_type:str='Call';notes:str='';next_action:str='';next_action_date:Optional[str]=None;recruiter:str='';assigned_user_id:Optional[int]=None
@app.post('/api/candidates/{cid}/activities')
def add_activity(cid:int,x:ActivityIn,db:Session=Depends(db)):
    if not db.get(Candidate,cid):raise HTTPException(404,'Candidate not found')
    if x.next_action_date and globals().get('candidate_work_closed') and candidate_work_closed(db,cid):
        raise HTTPException(409,'Reopen recruitment work before adding a follow-up')
    if x.assigned_user_id and not db.get(User,x.assigned_user_id):raise HTTPException(422,'Assigned user was not found')
    a=Activity(candidate_id=cid,activity_type=x.activity_type,notes=x.notes,next_action=x.next_action,next_action_date=parse_date(x.next_action_date),recruiter=x.recruiter,assigned_user_id=x.assigned_user_id or actor_info().get('id'),status='Pending');db.add(a);db.commit();return {'ok':True,'id':a.id}

@app.post('/api/candidates/{cid}/documents')
async def upload_document(cid:int,file:UploadFile=File(...),category:str=Form('Other'),expiry_date:str=Form(''),db:Session=Depends(db)):
    c=db.get(Candidate,cid)
    if not c:raise HTTPException(404,'Candidate not found')
    safe=Path(file.filename or 'document').name;raw=await file.read();sha=hashlib.sha256(raw).hexdigest()
    old=db.query(Document).filter_by(candidate_id=cid,sha256=sha).first()
    if old:return {'duplicate':True,'document_id':old.id}
    folder=Path(settings.document_root)/'Candidates'/c.candidate_code/category.replace('/','_');folder.mkdir(parents=True,exist_ok=True)
    ver=(db.query(func.max(Document.version)).filter_by(candidate_id=cid,category=category).scalar() or 0)+1;dest=folder/f'v{ver}_{safe}';dest.write_bytes(raw)
    d=Document(candidate_id=cid,filename=safe,category=category,version=ver,mime_type=file.content_type or '',size=len(raw),sha256=sha,storage_path=str(dest),expiry_date=parse_date(expiry_date),uploaded_by=actor_info().get('username') or 'system');db.add(d)
    if category.lower()=='resume':
        txt=extract_text(dest)
        # keep parsed text in a private file so search can be expanded later without bloating the candidate row
        (folder/f'v{ver}_{safe}.txt').write_text(txt,encoding='utf-8')
    db.commit();return {'ok':True,'document_id':d.id,'version':ver}

@app.post('/api/documents/upload')
async def upload_generic_document(entity_type:str=Form('candidate'),entity_id:int=Form(...),file:UploadFile=File(...),category:str=Form('Other'),expiry_date:str=Form(''),db:Session=Depends(db)):
    entity_type=entity_type.strip().lower()
    allowed={'candidate':'Candidates','client':'Clients','job':'Jobs','interview':'Interviews','offer':'Offers','contract':'Contracts','placement':'Placements','company':'Company'}
    if entity_type not in allowed: raise HTTPException(400,'Unsupported entity type')
    entity_map={'candidate':Candidate,'client':Client,'job':Job,'interview':Interview,'offer':Offer,'contract':Contract,'placement':Placement,'company':CompanyProfile}
    model=entity_map[entity_type];entity=db.get(model,entity_id)
    if not entity: raise HTTPException(404,f'{entity_type.title()} not found')
    if entity_type=='candidate': key=getattr(entity,'candidate_code',f'ID-{entity_id}')
    elif entity_type=='job': key=getattr(entity,'job_code',f'ID-{entity_id}')
    elif entity_type=='client': key=getattr(entity,'name',f'ID-{entity_id}')
    else: key=f'{entity_type.title()}-{entity_id}'
    safe=Path(file.filename or 'document').name;raw=await file.read();sha=hashlib.sha256(raw).hexdigest()
    old=db.query(Document).filter_by(entity_type=entity_type,entity_id=entity_id,sha256=sha).first()
    if old:return {'duplicate':True,'document_id':old.id}
    folder=Path(settings.document_root)/allowed[entity_type]/str(key).replace('/','_')/category.replace('/','_');folder.mkdir(parents=True,exist_ok=True)
    ver=(db.query(func.max(Document.version)).filter_by(entity_type=entity_type,entity_id=entity_id,category=category).scalar() or 0)+1
    dest=folder/f'v{ver}_{safe}';dest.write_bytes(raw)
    d=Document(candidate_id=entity_id if entity_type=='candidate' else None,entity_type=entity_type,entity_id=entity_id,filename=safe,category=category,version=ver,mime_type=file.content_type or '',size=len(raw),sha256=sha,storage_path=str(dest),expiry_date=parse_date(expiry_date),uploaded_by=actor_info().get('username') or 'system')
    db.add(d);db.commit()
    txt=extract_text(dest)
    if txt: dest.with_suffix(dest.suffix+'.txt').write_text(txt,encoding='utf-8')
    return {'ok':True,'document_id':d.id,'version':ver,'entity_type':entity_type,'entity_id':entity_id}

@app.get('/api/documents/{did}/text')
def document_text(did:int,db:Session=Depends(db)):
    d=db.get(Document,did)
    if not d or not Path(d.storage_path).exists(): raise HTTPException(404,'Document not found')
    return {'id':d.id,'filename':d.filename,'text':extract_text(Path(d.storage_path))[:50000]}

class DocumentUpdateIn(BaseModel):expiry_date:Optional[str]=None;verified:Optional[bool]=None;category:Optional[str]=None
@app.put('/api/documents/{did}')
def update_document(did:int,x:DocumentUpdateIn,db:Session=Depends(db)):
    d=db.get(Document,did)
    if not d: raise HTTPException(404,'Document not found')
    if x.expiry_date is not None: d.expiry_date=parse_date(x.expiry_date)
    if x.verified is not None: d.verified=bool(x.verified)
    if x.category is not None and x.category.strip(): d.category=x.category.strip()
    db.commit();return {'ok':True}

@app.get('/api/documents')
def documents(q:str='',category:str='',candidate_id:Optional[int]=None,db:Session=Depends(db)):
    query=db.query(Document)
    if q:
        like=f'%{q}%';query=query.filter(Document.filename.ilike(like))
    if category:query=query.filter(Document.category==category)
    if candidate_id:query=query.filter(Document.candidate_id==candidate_id)
    out=[]
    for d in query.order_by(Document.created_at.desc()).limit(5000).all():
        c=db.get(Candidate,d.candidate_id) if d.candidate_id else None
        entity_name=f'{c.first_name} {c.last_name}'.strip() if c else (f'{d.entity_type}:{d.entity_id}' if d.entity_id else '')
        out.append({'id':d.id,'filename':d.filename,'category':d.category,'version':d.version,'expiry_date':str(d.expiry_date or ''),'size':d.size,'verified':d.verified,'candidate_id':d.candidate_id,'entity_type':getattr(d,'entity_type','candidate') or 'candidate','entity_id':getattr(d,'entity_id',None),'candidate':entity_name,'uploaded_by':getattr(d,'uploaded_by','') or '','created_at':d.created_at.isoformat() if d.created_at else '','created_by':user_labels(db,[getattr(d,'created_by_user_id',None)]).get(getattr(d,'created_by_user_id',None),''),'updated_by':user_labels(db,[getattr(d,'updated_by_user_id',None)]).get(getattr(d,'updated_by_user_id',None),'')})
    return out
@app.get('/api/documents/{did}/download')
def download_document(did:int,db:Session=Depends(db)):
    d=db.get(Document,did)
    if not d or not Path(d.storage_path).exists():raise HTTPException(404,'Document not found')
    # Download access is itself auditable without exposing file contents.
    audit(db,'document_download','Document',d.id,json.dumps({'filename':d.filename,'entity_type':d.entity_type,'entity_id':d.entity_id}))
    return FileResponse(d.storage_path,filename=d.filename,media_type=d.mime_type or 'application/octet-stream')
@app.delete('/api/documents/{did}')
def delete_document(did:int,db:Session=Depends(db)):
    d=db.get(Document,did)
    if not d:raise HTTPException(404,'Document not found')
    p=Path(d.storage_path);db.delete(d);db.commit();p.unlink(missing_ok=True);return {'ok':True}

class EmploymentIn(BaseModel):company:str;designation:str='';start_date:Optional[str]=None;end_date:Optional[str]=None;employment_type:str='';location:str='';ctc:Optional[float]=None;reason_leaving:str=''
@app.get('/api/candidates/{cid}/employment-history')
def get_employment_history(cid:int,db:Session=Depends(db)):
    if not db.get(Candidate,cid): raise HTTPException(404,'Candidate not found')
    return [{'id':e.id,'candidate_id':e.candidate_id,'company':e.company or '','designation':e.designation or '','start_date':str(e.start_date or ''),'end_date':str(e.end_date or ''),'employment_type':e.employment_type or '','location':e.location or '','ctc':e.ctc,'reason_leaving':e.reason_leaving or ''} for e in db.query(Employment).filter_by(candidate_id=cid).order_by(Employment.start_date.desc()).all()]
@app.post('/api/candidates/{cid}/employment-history')
def create_employment(cid:int,x:EmploymentIn,db:Session=Depends(db)):
    if not db.get(Candidate,cid): raise HTTPException(404,'Candidate not found')
    d=x.model_dump();d['candidate_id']=cid;d['start_date']=parse_date(x.start_date);d['end_date']=parse_date(x.end_date);e=Employment(**d);db.add(e);db.commit();return {'ok':True,'id':e.id}
@app.put('/api/employment-history/{eid}')
def update_employment(eid:int,x:EmploymentIn,db:Session=Depends(db)):
    e=db.get(Employment,eid)
    if not e: raise HTTPException(404,'Employment record not found')
    d=x.model_dump();d['start_date']=parse_date(x.start_date);d['end_date']=parse_date(x.end_date)
    for k,v in d.items():setattr(e,k,v)
    db.commit();return {'ok':True}
@app.delete('/api/employment-history/{eid}')
def delete_employment(eid:int,db:Session=Depends(db)):
    e=db.get(Employment,eid)
    if not e: raise HTTPException(404,'Employment record not found')
    db.delete(e);db.commit();return {'ok':True}

class ClientIn(BaseModel):name:str;industry:str='';website:str='';address:str='';city:str='';state:str='';country:str='India';account_manager:str='';payment_terms:str='';status:str='Active';remarks:str=''
@app.get('/api/clients')
def clients(q:str='',db:Session=Depends(db)):
    query=db.query(Client)
    if q:query=query.filter(Client.name.ilike(f'%{q}%'))
    rows=query.order_by(Client.name).all();um=user_labels(db,[getattr(c,'created_by_user_id',None) for c in rows]+[getattr(c,'updated_by_user_id',None) for c in rows]);return [{'id':c.id,'name':c.name,'industry':c.industry or '','website':c.website or '','address':c.address or '','city':c.city or '','state':c.state or '','country':c.country or '','account_manager':c.account_manager or '','payment_terms':c.payment_terms or '','status':c.status,'contacts':db.query(ClientContact).filter_by(client_id=c.id).count(),'jobs':db.query(Job).filter_by(client_id=c.id).count(),'remarks':c.remarks or '','created_at':c.created_at.isoformat() if c.created_at else '','updated_at':c.updated_at.isoformat() if getattr(c,'updated_at',None) else '','created_by':um.get(getattr(c,'created_by_user_id',None),''),'updated_by':um.get(getattr(c,'updated_by_user_id',None),'')} for c in rows]
@app.post('/api/clients')
def create_client(x:ClientIn,db:Session=Depends(db)):
    c=Client(**x.model_dump());db.add(c);db.commit();db.refresh(c);return {'id':c.id,'name':c.name}
@app.put('/api/clients/{cid}')
def update_client(cid:int,x:ClientIn,db:Session=Depends(db)):
    c=db.get(Client,cid)
    if not c:raise HTTPException(404,'Client not found')
    for k,v in x.model_dump().items():setattr(c,k,v)
    db.commit();return {'ok':True}
@app.delete('/api/clients/{cid}')
def delete_client(cid:int,db:Session=Depends(db)):
    c=db.get(Client,cid)
    if not c:raise HTTPException(404,'Client not found')
    job_ids=[row[0] for row in db.query(Job.id).filter(Job.client_id==cid).all()]
    if job_ids:
        jc_ids=[row[0] for row in db.query(JobCandidate.id).filter(JobCandidate.job_id.in_(job_ids)).all()]
        if jc_ids:
            db.query(Interview).filter(Interview.job_candidate_id.in_(jc_ids)).delete(synchronize_session=False)
            db.query(Offer).filter(Offer.job_candidate_id.in_(jc_ids)).delete(synchronize_session=False)
        for m in [JobCandidateSelection,JobCandidate,Activity,Contract,Placement,SubmissionItem,SubmissionLog]:
            if hasattr(m,'job_id'): db.query(m).filter(m.job_id.in_(job_ids)).delete(synchronize_session=False)
        # Contract/placement are additionally linked to client directly.
        db.query(Contract).filter(Contract.client_id==cid).delete(synchronize_session=False)
        db.query(Placement).filter(Placement.client_id==cid).delete(synchronize_session=False)
        db.query(Job).filter(Job.id.in_(job_ids)).delete(synchronize_session=False)
    db.query(ClientContact).filter(ClientContact.client_id==cid).delete(synchronize_session=False)
    db.query(Document).filter(Document.entity_type=='client',Document.entity_id==cid).delete(synchronize_session=False)
    db.delete(c);db.commit();return {'ok':True}
class ContactIn(BaseModel):name:str;designation:str='';email:str='';phone:str='';contact_type:str='HR';notes:str=''
@app.post('/api/clients/{cid}/contacts')
def add_contact(cid:int,x:ContactIn,db:Session=Depends(db)):
    if not db.get(Client,cid):raise HTTPException(404,'Client not found')
    c=ClientContact(client_id=cid,**x.model_dump());db.add(c);db.commit();return {'ok':True,'id':c.id}

class JobIn(BaseModel):client_id:Optional[int]=None;title:str;department:str='';location:str='';work_mode:str='Hybrid';min_experience:Optional[float]=None;max_experience:Optional[float]=None;required_skills:str='';preferred_skills:str='';min_ctc:Optional[float]=None;max_ctc:Optional[float]=None;openings:int=1;open_date:Optional[str]=None;target_closure:Optional[str]=None;employment_type:str='Permanent';contract_duration:str='';notice_requirement:Optional[int]=None;recruiter:str='';priority:str='Medium';status:str='Open';description:str='';remarks:str='';sla_submission_hours:Optional[int]=24;sla_feedback_hours:Optional[int]=24;branch_id:Optional[int]=None;department_id:Optional[int]=None
def job_values(x):
    d=x.model_dump();d['open_date']=parse_date(d['open_date']);d['target_closure']=parse_date(d['target_closure']);return d
@app.get('/api/jobs')
def jobs(status:str='',q:str='',db:Session=Depends(db)):
    query=db.query(Job)
    if status:query=query.filter(Job.status==status)
    if q:query=query.filter(or_(Job.title.ilike(f'%{q}%'),Job.job_code.ilike(f'%{q}%')))
    rows=query.order_by(Job.created_at.desc()).all();um=user_labels(db,[getattr(j,'created_by_user_id',None) for j in rows]+[getattr(j,'updated_by_user_id',None) for j in rows]);extras=job_extras(db);return [{'id':j.id,'job_code':j.job_code,'client_id':j.client_id,'client':db.get(Client,j.client_id).name if db.get(Client,j.client_id) else '','title':j.title,'location':j.location or '','work_mode':j.work_mode or '','min_experience':j.min_experience,'max_experience':j.max_experience,'openings':j.openings,'target_closure':str(j.target_closure or ''),'employment_type':j.employment_type or '','recruiter':j.recruiter or '','recruiters':job_team(j,extras),'hr_owner':extras.get(j.id,{}).get('requirement_owner',''),'priority':j.priority,'status':j.status,'required_skills':j.required_skills or '','created_at':j.created_at.isoformat() if j.created_at else '','updated_at':j.updated_at.isoformat() if getattr(j,'updated_at',None) else '','created_by':um.get(getattr(j,'created_by_user_id',None),''),'updated_by':um.get(getattr(j,'updated_by_user_id',None),'')} for j in rows]
@app.post('/api/jobs')
def create_job(x:JobIn,db:Session=Depends(db)):
    if x.client_id is not None and not db.get(Client,x.client_id):raise HTTPException(400,'Invalid client')
    j=Job(job_code=job_code(db),**job_values(x));db.add(j);db.commit();db.refresh(j);return {'id':j.id,'job_code':j.job_code}
@app.put('/api/jobs/{jid}')
def update_job(jid:int,x:JobIn,db:Session=Depends(db)):
    j=db.get(Job,jid)
    if not j:raise HTTPException(404,'Job not found')
    for k,v in job_values(x).items():setattr(j,k,v)
    db.commit();return {'ok':True}
@app.delete('/api/jobs/{jid}')
def delete_job(jid:int,db:Session=Depends(db)):
    j=db.get(Job,jid)
    if not j:raise HTTPException(404,'Job not found')
    jc_ids=[row[0] for row in db.query(JobCandidate.id).filter(JobCandidate.job_id==jid).all()]
    if jc_ids:
        db.query(Interview).filter(Interview.job_candidate_id.in_(jc_ids)).delete(synchronize_session=False)
        db.query(Offer).filter(Offer.job_candidate_id.in_(jc_ids)).delete(synchronize_session=False)
    for m,field in [(JobCandidateSelection,'job_id'),(JobCandidate,'job_id'),(Activity,'job_id'),(Contract,'job_id'),(Placement,'job_id'),(SubmissionItem,'job_id'),(SubmissionLog,'job_id')]:
        db.query(m).filter(getattr(m,field)==jid).delete(synchronize_session=False)
    db.query(Document).filter(Document.entity_type=='job',Document.entity_id==jid).delete(synchronize_session=False)
    db.query(Task).filter(Task.entity_type=='job',Task.entity_id==jid).delete(synchronize_session=False)
    db.query(Communication).filter(Communication.job_id==jid).delete(synchronize_session=False)
    db.delete(j);db.commit();return {'ok':True}

class JobCandidateIn(BaseModel):
    candidate_id:int;stage:str='Sourced';feedback:str='';rejection_reason:str='';flag:str='';shortlisted:bool=False;do_not_submit:bool=False;submitted_by:str='';client_response:str=''
class SelectionIn(BaseModel):
    candidate_id:int;flag:str='';shortlisted:bool=False;do_not_submit:bool=False;notes:str=''
class SubmissionEmailIn(BaseModel):
    contact_ids:list[int]=[];to_emails:list[str]=[];cc_emails:list[str]=[];candidate_ids:list[int]=[];subject:str;body:str;attach_resumes:bool=True

def _selection_map(db:Session,jid:int):
    return {x.candidate_id:x for x in db.query(JobCandidateSelection).filter_by(job_id=jid).all()}
def _linked_map(db:Session,jid:int):
    return {x.candidate_id:x for x in db.query(JobCandidate).filter_by(job_id=jid).all()}

@app.get('/api/jobs/{jid}')
def get_job(jid:int,db:Session=Depends(db)):
    j=db.get(Job,jid)
    if not j: raise HTTPException(404,'Job not found')
    client=db.get(Client,j.client_id) if j.client_id else None
    return {'id':j.id,'job_code':j.job_code,'client_id':j.client_id,'client':client.name if client else '','title':j.title,'department':j.department or '','location':j.location or '','work_mode':j.work_mode or '', 'min_experience':j.min_experience,'max_experience':j.max_experience,'required_skills':j.required_skills or '','preferred_skills':j.preferred_skills or '','min_ctc':j.min_ctc,'max_ctc':j.max_ctc,'openings':j.openings,'open_date':str(j.open_date or ''),'target_closure':str(j.target_closure or ''),'employment_type':j.employment_type or '','contract_duration':j.contract_duration or '','notice_requirement':j.notice_requirement,'recruiter':j.recruiter or '','priority':j.priority,'status':j.status,'description':j.description or '','remarks':j.remarks or '','sla_submission_hours':j.sla_submission_hours,'sla_feedback_hours':j.sla_feedback_hours,'branch_id':j.branch_id,'department_id':j.department_id,'created_by':user_labels(db,[getattr(j,'created_by_user_id',None)]).get(getattr(j,'created_by_user_id',None),'system'),'updated_by':user_labels(db,[getattr(j,'updated_by_user_id',None)]).get(getattr(j,'updated_by_user_id',None),'system'),'updated_at':j.updated_at.isoformat() if getattr(j,'updated_at',None) else ''}

@app.get('/api/clients/{cid}/contacts')
def client_contacts(cid:int,db:Session=Depends(db)):
    if not db.get(Client,cid): raise HTTPException(404,'Client not found')
    return [{'id':c.id,'name':c.name or '','designation':c.designation or '','email':c.email or '','phone':c.phone or '','contact_type':c.contact_type or '','notes':c.notes or ''} for c in db.query(ClientContact).filter_by(client_id=cid).order_by(ClientContact.name).all()]

@app.get('/api/jobs/{jid}/submissions')
def job_submissions(jid:int,db:Session=Depends(db)):
    if not db.get(Job,jid): raise HTTPException(404,'Job not found')
    logs=[]
    for x in db.query(SubmissionLog).filter_by(job_id=jid).order_by(SubmissionLog.created_at.desc()).limit(100).all():
        items=[]
        for it in db.query(SubmissionItem).filter_by(submission_id=x.id).all():
            c=db.get(Candidate,it.candidate_id);items.append({'candidate_id':it.candidate_id,'candidate':serialize_candidate(c)['name'] if c else ''})
        logs.append({'id':x.id,'to':x.recipient_to or '','cc':x.recipient_cc or '','subject':x.subject,'status':x.status,'error':x.error or '','sent_at':x.sent_at.isoformat() if x.sent_at else '','created_at':x.created_at.isoformat(),'candidates':items})
    return logs

@app.post('/api/jobs/{jid}/candidate-selection')
def save_candidate_selection(jid:int,x:SelectionIn,db:Session=Depends(db)):
    if not db.get(Job,jid) or not db.get(Candidate,x.candidate_id): raise HTTPException(400,'Invalid job/candidate')
    m=db.query(JobCandidateSelection).filter_by(job_id=jid,candidate_id=x.candidate_id).first()
    if not m:
        m=JobCandidateSelection(job_id=jid,candidate_id=x.candidate_id);db.add(m)
    m.flag=x.flag.strip();m.shortlisted=bool(x.shortlisted);m.do_not_submit=bool(x.do_not_submit);m.notes=x.notes or '';m.updated_at=datetime.utcnow()
    jc=db.query(JobCandidate).filter_by(job_id=jid,candidate_id=x.candidate_id).first()
    if jc:
        jc.flag=m.flag;jc.shortlisted=m.shortlisted;jc.do_not_submit=m.do_not_submit
    db.commit()
    return {'ok':True,'candidate_id':x.candidate_id,'flag':m.flag,'shortlisted':m.shortlisted,'do_not_submit':m.do_not_submit}

@app.post('/api/jobs/{jid}/candidates')
def add_job_candidate(jid:int,x:JobCandidateIn,db:Session=Depends(db)):
    if not db.get(Job,jid) or not db.get(Candidate,x.candidate_id):raise HTTPException(400,'Invalid job/candidate')
    if globals().get('candidate_work_closed') and candidate_work_closed(db,x.candidate_id):
        raise HTTPException(409,'Reopen recruitment work before linking another job')
    if db.query(JobCandidate).filter_by(job_id=jid,candidate_id=x.candidate_id).first():raise HTTPException(409,'Candidate already linked')
    m=db.query(JobCandidateSelection).filter_by(job_id=jid,candidate_id=x.candidate_id).first()
    jc=JobCandidate(job_id=jid,**x.model_dump())
    if m:
        jc.flag=m.flag;jc.shortlisted=m.shortlisted;jc.do_not_submit=m.do_not_submit
    db.add(jc);db.commit();return {'ok':True,'id':jc.id}

def compute_matching_candidates(db:Session,j:Job,q='',location='',employment_type='',availability='',status='',experience_min=None,experience_max=None,notice_max=None,ctc_max=None,include_linked=False,limit=500,use_job_defaults=True,enforce_criteria=True):
    linked=_linked_map(db,j.id); selections=_selection_map(db,j.id)
    linked_ids=set(linked)
    qy=db.query(Candidate)
    loc=(location or (j.location if use_job_defaults else '') or '').strip();et=employment_type or '';av=availability or '';st=status or ''
    emin=experience_min if experience_min is not None else (j.min_experience if use_job_defaults else None);emax=experience_max if experience_max is not None else (j.max_experience if use_job_defaults else None);nmax=notice_max if notice_max is not None else (j.notice_requirement if use_job_defaults else None);cmax=ctc_max if ctc_max is not None else (j.max_ctc if use_job_defaults else None)
    if st: qy=qy.filter(Candidate.status==st)
    else: qy=qy.filter(Candidate.status.notin_(['Archived','Rejected','Do Not Contact']))
    if et: qy=qy.filter(Candidate.employment_type==et)
    if av: qy=qy.filter(Candidate.availability==av)
    if loc and enforce_criteria:
        like=f'%{loc}%'; qy=qy.filter(or_(Candidate.city.ilike(like),Candidate.state.ilike(like),Candidate.address.ilike(like),Candidate.preferred_location.ilike(like)))
    if enforce_criteria and emin is not None: qy=qy.filter(or_(Candidate.total_experience.is_(None),Candidate.total_experience>=emin))
    if enforce_criteria and emax is not None: qy=qy.filter(or_(Candidate.total_experience.is_(None),Candidate.total_experience<=emax))
    if enforce_criteria and nmax is not None: qy=qy.filter(or_(Candidate.notice_period.is_(None),Candidate.notice_period<=nmax))
    if enforce_criteria and cmax is not None: qy=qy.filter(or_(Candidate.current_ctc.is_(None),Candidate.current_ctc<=cmax))
    if q:
        like=f'%{q}%'; qy=qy.filter(or_(Candidate.first_name.ilike(like),Candidate.last_name.ilike(like),Candidate.phone.ilike(like),Candidate.email.ilike(like),Candidate.current_company.ilike(like),Candidate.designation.ilike(like),Candidate.tags.ilike(like),Candidate.remarks.ilike(like)))
    if not include_linked and linked_ids: qy=qy.filter(~Candidate.id.in_(linked_ids))
    candidates=qy.order_by(Candidate.updated_at.desc()).limit(min(max(limit*3,100),3000)).all()
    required=[x.strip().lower() for x in (j.required_skills or '').replace(';',',').split(',') if x.strip()]
    preferred=[x.strip().lower() for x in (j.preferred_skills or '').replace(';',',').split(',') if x.strip()]
    out=[]
    for c in candidates:
        hay=' '.join([c.tags or '',c.designation or '',c.current_company or '',c.remarks or '']+[x.skill for x in db.query(CandidateSkill).filter_by(candidate_id=c.id).all()]).lower()
        try:
            docs=db.query(Document).filter_by(candidate_id=c.id,category='Resume').order_by(Document.version.desc()).limit(1).all()
            if docs:
                tp=Path(docs[0].storage_path).with_suffix(Path(docs[0].storage_path).suffix+'.txt')
                if tp.exists(): hay += ' '+tp.read_text(encoding='utf-8',errors='ignore').lower()[:100000]
        except Exception: pass
        req_hits=[x for x in required if x in hay];pref_hits=[x for x in preferred if x in hay]
        if not enforce_criteria and required and not req_hits and c.id not in linked_ids: continue
        score=55*len(req_hits)/len(required) if required else 55
        score += 10*len(pref_hits)/len(preferred) if preferred else 10
        if emin is not None and c.total_experience is not None: score += 15
        elif emin is None and emax is None: score += 15
        if loc and ((c.city and loc.lower() in c.city.lower()) or (c.state and loc.lower() in c.state.lower())): score += 10
        elif not loc: score += 10
        if nmax is not None and c.notice_period is not None and c.notice_period<=nmax: score += 10
        elif nmax is None: score += 10
        if cmax is not None and c.current_ctc is not None and c.current_ctc<=cmax: score += 10
        elif cmax is None: score += 10
        score=min(100,round(score,1));reasons=[]
        unmatched=[x for x in required if x not in req_hits]
        if req_hits: reasons.append('Skills: '+', '.join(req_hits))
        if required and not req_hits: reasons.append('Required skills not found in profile/resume')
        if loc: reasons.append('Location: '+(c.city or c.state or 'not specified'))
        if emin is not None or emax is not None: reasons.append(f'Experience: {c.total_experience if c.total_experience is not None else "not specified"}')
        if nmax is not None: reasons.append(f'Notice: {c.notice_period if c.notice_period is not None else "not specified"}')
        m=selections.get(c.id);jc=linked.get(c.id);flag=(jc.flag if jc else None) or (m.flag if m else '')
        shortlisted=bool((jc.shortlisted if jc else False) or (m.shortlisted if m else False));dn=bool((jc.do_not_submit if jc else False) or (m.do_not_submit if m else False))
        out.append({**serialize_candidate(c),'match_score':score,'matched_skills':req_hits,'preferred_skills':pref_hits,'unmatched_skills':unmatched,'match_reason':' • '.join(reasons),'already_linked':c.id in linked_ids,'flag':flag,'shortlisted':shortlisted,'do_not_submit':dn,'pipeline_stage':jc.stage if jc else '','client_response':jc.client_response if jc else ''})
    out.sort(key=lambda x:(x['match_score'],x.get('updated_at','')),reverse=True)
    return out[:limit]

@app.get('/api/jobs/{jid}/matching-candidates')
def matching_candidates(jid:int,q:str='',location:str='',employment_type:str='',availability:str='',status:str='',experience_min:Optional[float]=None,experience_max:Optional[float]=None,notice_max:Optional[int]=None,ctc_max:Optional[float]=None,include_linked:bool=False,manual:bool=False,partial:bool=True,limit:int=500,db:Session=Depends(db)):
    j=db.get(Job,jid)
    if not j: raise HTTPException(404,'Job not found')
    return compute_matching_candidates(db,j,q,location,employment_type,availability,status,experience_min,experience_max,notice_max,ctc_max,include_linked,limit,True,not partial)

@app.get('/api/jobs/{jid}/matching-candidates.xlsx')
def export_job_matches_xlsx(jid:int, q:str='',location:str='',employment_type:str='',availability:str='',status:str='',experience_min:Optional[float]=None,experience_max:Optional[float]=None,notice_max:Optional[int]=None,ctc_max:Optional[float]=None,include_linked:bool=True,candidate_ids:str='',view:str='all',db:Session=Depends(db)):
    j=db.get(Job,jid)
    if not j: raise HTTPException(404,'Job not found')
    rows=compute_matching_candidates(db,j,q,location,employment_type,availability,status,experience_min,experience_max,notice_max,ctc_max,include_linked,2000)
    ids={int(x) for x in candidate_ids.split(',') if x.strip().isdigit()}
    if ids: rows=[r for r in rows if r['id'] in ids]
    if view=='flagged': rows=[r for r in rows if r.get('flag')]
    elif view=='shortlisted': rows=[r for r in rows if r.get('shortlisted')]
    df=pd.DataFrame([{'Candidate Code':r['candidate_code'],'Candidate Name':r['name'],'Experience':r['experience'],'Relevant Experience':r['relevant_experience'],'Location':r['city'],'Current Company':r['company'],'Designation':r['designation'],'Notice Days':r['notice_period'],'Current CTC LPA':r['current_ctc'],'Expected CTC LPA':r['expected_ctc'],'Availability':r['availability'],'Match %':r['match_score'],'Matched Skills':', '.join(r['matched_skills']),'Flag':r['flag'],'Shortlisted':'Yes' if r['shortlisted'] else 'No','Do Not Submit':'Yes' if r['do_not_submit'] else 'No','Pipeline Stage':r['pipeline_stage'],'Client Response':r['client_response'],'Match Reason':r['match_reason']} for r in rows])
    bio=io.BytesIO()
    with pd.ExcelWriter(bio,engine='openpyxl') as writer:
        df.to_excel(writer,index=False,sheet_name='Suitable Candidates');pd.DataFrame([{'Job':j.title,'Job Code':j.job_code,'Client':db.get(Client,j.client_id).name if j.client_id else '','Generated':datetime.now().isoformat(),'Records':len(df)}]).to_excel(writer,index=False,sheet_name='Summary')
    bio.seek(0);return StreamingResponse(bio,media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',headers={'Content-Disposition':f'attachment; filename={j.job_code}_Suitable_Candidates.xlsx'})

@app.get('/api/jobs/{jid}/matching-candidates.csv')
def export_job_matches_csv(jid:int, q:str='',location:str='',employment_type:str='',availability:str='',status:str='',experience_min:Optional[float]=None,experience_max:Optional[float]=None,notice_max:Optional[int]=None,ctc_max:Optional[float]=None,include_linked:bool=True,candidate_ids:str='',view:str='all',db:Session=Depends(db)):
    j=db.get(Job,jid)
    if not j: raise HTTPException(404,'Job not found')
    rows=compute_matching_candidates(db,j,q,location,employment_type,availability,status,experience_min,experience_max,notice_max,ctc_max,include_linked,2000)
    ids={int(x) for x in candidate_ids.split(',') if x.strip().isdigit()}
    if ids: rows=[r for r in rows if r['id'] in ids]
    if view=='flagged': rows=[r for r in rows if r.get('flag')]
    elif view=='shortlisted': rows=[r for r in rows if r.get('shortlisted')]
    df=pd.DataFrame([{'Candidate Code':r['candidate_code'],'Candidate Name':r['name'],'Experience':r['experience'],'Location':r['city'],'Company':r['company'],'Designation':r['designation'],'Notice Days':r['notice_period'],'Current CTC LPA':r['current_ctc'],'Match %':r['match_score'],'Matched Skills':', '.join(r['matched_skills']),'Flag':r['flag'],'Shortlisted':'Yes' if r['shortlisted'] else 'No','Do Not Submit':'Yes' if r['do_not_submit'] else 'No','Pipeline Stage':r['pipeline_stage'],'Client Response':r['client_response']} for r in rows])
    bio=io.StringIO();df.to_csv(bio,index=False);return StreamingResponse(iter([bio.getvalue()]),media_type='text/csv',headers={'Content-Disposition':f'attachment; filename={j.job_code}_Suitable_Candidates.csv'})

@app.post('/api/jobs/{jid}/submission-pack')
def submission_pack(jid:int, x:dict, db:Session=Depends(db)):
    j=db.get(Job,jid)
    if not j: raise HTTPException(404,'Job not found')
    ids=[int(v) for v in (x.get('candidate_ids') or [])]
    candidates=[db.get(Candidate,i) for i in ids];candidates=[c for c in candidates if c and not c.do_not_contact]
    if not candidates: raise HTTPException(400,'No valid candidates selected')
    tmp=io.BytesIO()
    with zipfile.ZipFile(tmp,'w',zipfile.ZIP_DEFLATED) as z:
        summary=pd.DataFrame([{'Candidate Code':c.candidate_code,'Candidate Name':f'{c.first_name or ""} {c.last_name or ""}'.strip(),'Experience':c.total_experience,'Relevant Experience':c.relevant_experience,'Location':c.city or '','Current Company':c.current_company or '','Designation':c.designation or '','Notice Days':c.notice_period,'Availability':c.availability or ''} for c in candidates])
        bio=io.BytesIO();summary.to_excel(bio,index=False);z.writestr('Candidate_Summary.xlsx',bio.getvalue())
        for c in candidates:
            d=db.query(Document).filter_by(candidate_id=c.id,category='Resume').order_by(Document.version.desc()).first()
            if d and Path(d.storage_path).exists():z.write(d.storage_path,f'Resumes/{c.candidate_code}_{Path(d.filename).name}')
    tmp.seek(0);return StreamingResponse(tmp,media_type='application/zip',headers={'Content-Disposition':f'attachment; filename={j.job_code}_Submission_Pack.zip'})

@app.post('/api/jobs/{jid}/submissions/email')
def send_job_submission_email(jid:int,x:SubmissionEmailIn,db:Session=Depends(db)):
    j=db.get(Job,jid)
    if not j: raise HTTPException(404,'Job not found')
    emails=[]
    for cid in x.contact_ids:
        c=db.get(ClientContact,cid)
        if c and c.client_id==j.client_id and c.email: emails.append(c.email.strip())
    emails += [e.strip() for e in x.to_emails if e.strip()]
    cc=[e.strip() for e in x.cc_emails if e.strip()]
    emails=list(dict.fromkeys(emails));cc=list(dict.fromkeys(cc))
    if not emails: raise HTTPException(400,'Select at least one job user/contact with an email address')
    candidates=[]
    blocked=[]
    for cid in x.candidate_ids:
        c=db.get(Candidate,cid)
        if not c: continue
        m=db.query(JobCandidateSelection).filter_by(job_id=jid,candidate_id=cid).first();jc=db.query(JobCandidate).filter_by(job_id=jid,candidate_id=cid).first()
        if c.do_not_contact or (m and m.do_not_submit) or (jc and jc.do_not_submit) or (globals().get('candidate_work_closed') and candidate_work_closed(db,cid)): blocked.append(c)
        else: candidates.append(c)
    if not candidates: raise HTTPException(400,'No submit-ready candidates selected')
    body_lines=[x.body.strip(),'\nCandidate Summary:\n']
    html=[f'<p>{esc_html(x.body).replace(chr(10),"<br>")}</p><hr><table border="1" cellpadding="6" cellspacing="0" style="border-collapse:collapse"><tr><th>Candidate</th><th>Experience</th><th>Location</th><th>Designation</th><th>Notice</th><th>Availability</th></tr>']
    for c in candidates:
        name=f'{c.first_name or ""} {c.last_name or ""}'.strip();body_lines.append(f'- {name}: {c.total_experience or "-"} yrs | {c.city or "-"} | {c.designation or "-"} | Notice {c.notice_period if c.notice_period is not None else "-"} days')
        html.append(f'<tr><td>{esc_html(name)}</td><td>{c.total_experience if c.total_experience is not None else "-"}</td><td>{esc_html(c.city or "-")}</td><td>{esc_html(c.designation or "-")}</td><td>{c.notice_period if c.notice_period is not None else "-"}</td><td>{esc_html(c.availability or "-")}</td></tr>')
    html.append('</table>')
    cp=company_profile_row(db)
    signature=(cp.email_signature or '').strip()
    footer=(cp.footer_text or '').strip()
    display_name=(cp.display_name or cp.legal_name or settings.company_name or 'RecruitIQ').strip()
    if signature:
        body_lines.extend(['', signature])
        html.append('<hr><div>'+esc_html(signature).replace(chr(10),'<br>')+'</div>')
    elif display_name:
        body_lines.extend(['', display_name])
        html.append('<hr><div>'+esc_html(display_name)+'</div>')
    if footer:
        body_lines.extend(['', footer])
        html.append('<div>'+esc_html(footer).replace(chr(10),'<br>')+'</div>')
    html_body=''.join(html)
    msg=EmailMessage();msg['Subject']=x.subject;msg['From']=settings.smtp_from_email or settings.smtp_username;msg['To']=', '.join(emails)
    if cc: msg['Cc']=', '.join(cc)
    msg.set_content('\n'.join(body_lines));msg.add_alternative(html_body,'html')
    attachments=[]
    if x.attach_resumes:
        for c in candidates:
            d=db.query(Document).filter_by(candidate_id=c.id,category='Resume').order_by(Document.version.desc()).first()
            if d and Path(d.storage_path).exists():
                data=Path(d.storage_path).read_bytes();mime=(d.mime_type or 'application/octet-stream').split('/');msg.add_attachment(data,maintype=mime[0],subtype=mime[1] if len(mime)>1 else 'octet-stream',filename=f'{c.candidate_code}_{d.filename}');attachments.append(d.filename)
    log=SubmissionLog(job_id=jid,recipient_to=', '.join(emails),recipient_cc=', '.join(cc),subject=x.subject,body=x.body,status='Pending',created_by='web');db.add(log);db.flush()
    for c in candidates: db.add(SubmissionItem(submission_id=log.id,job_id=jid,candidate_id=c.id))
    db.commit()
    try:
        if not settings.smtp_enabled or not settings.smtp_host or not settings.smtp_from_email:
            raise RuntimeError('SMTP email is not configured. Configure SMTP in Settings before sending.')
        if settings.smtp_use_ssl:
            with smtplib.SMTP_SSL(settings.smtp_host,settings.smtp_port,timeout=20) as smtp:
                if settings.smtp_username: smtp.login(settings.smtp_username,settings.smtp_password)
                smtp.send_message(msg)
        else:
            with smtplib.SMTP(settings.smtp_host,settings.smtp_port,timeout=20) as smtp:
                smtp.ehlo()
                if settings.smtp_use_tls: smtp.starttls();smtp.ehlo()
                if settings.smtp_username: smtp.login(settings.smtp_username,settings.smtp_password)
                smtp.send_message(msg)
        log.status='Sent';log.sent_at=datetime.utcnow();db.commit()
        for c in candidates:
            jc=db.query(JobCandidate).filter_by(job_id=jid,candidate_id=c.id).first()
            if not jc: jc=JobCandidate(job_id=jid,candidate_id=c.id,stage='Submitted');db.add(jc)
            jc.stage='Submitted';jc.submitted_at=datetime.utcnow();jc.submitted_by='web';
            due_at=(datetime.utcnow()+timedelta(hours=(j.sla_feedback_hours or 24))).date()
            db.add(Activity(candidate_id=c.id,job_id=jid,activity_type='Client Submission',notes=f'Submitted for {j.title}',next_action='Client feedback',next_action_date=due_at,recruiter=j.recruiter or ''))
        db.commit();return {'ok':True,'submission_id':log.id,'sent_to':emails,'cc':cc,'candidates_sent':len(candidates),'blocked':[f'{c.first_name or ""} {c.last_name or ""}'.strip() for c in blocked],'attachments':attachments}
    except Exception as e:
        log.status='Failed';log.error=str(e);db.commit();raise HTTPException(400,str(e))

def esc_html(v):
    import html
    return html.escape(str(v or ''))

@app.get('/api/jobs/{jid}/candidates')
def job_candidates(jid:int,db:Session=Depends(db)):
    out=[]
    for jc in db.query(JobCandidate).filter_by(job_id=jid).all():
        c=db.get(Candidate,jc.candidate_id);out.append({'id':jc.id,'candidate_id':jc.candidate_id,'candidate':serialize_candidate(c)['name'] if c else '','stage':jc.stage,'feedback':jc.feedback or '','submitted_at':jc.submitted_at.isoformat(),'flag':jc.flag or '','shortlisted':bool(jc.shortlisted),'do_not_submit':bool(jc.do_not_submit),'client_response':jc.client_response or ''})
    return out
@app.get('/api/candidate-tracker')
def candidate_tracker(q:str='',db:Session=Depends(db)):
    """Tracked pipeline entries plus potential skill matches across open requirements."""
    links={(x.job_id,x.candidate_id):x for x in db.query(JobCandidate).all()}
    selections={(x.job_id,x.candidate_id):x for x in db.query(JobCandidateSelection).all()}
    rows=[]
    for job in db.query(Job).filter(Job.status=='Open').all():
        matches=compute_matching_candidates(db,job,include_linked=True,limit=10000,use_job_defaults=True,enforce_criteria=False)
        for match in matches:
            jid,cid=job.id,match['id']; candidate=db.get(Candidate,cid)
            link=links.get((jid,cid)); selection=selections.get((jid,cid))
            if not (link or selection or match['match_score']>0): continue
            client=db.get(Client,job.client_id) if job.client_id else None
            interviews=db.query(Interview).filter_by(job_candidate_id=link.id).order_by(Interview.scheduled_at.desc()).all() if link else []
            upcoming=next((x for x in interviews if x.status in {'Scheduled','Rescheduled','Feedback Pending'}),None)
            row={'candidate_id':cid,'candidate':serialize_candidate(candidate)['name'],'candidate_code':candidate.candidate_code,
                 'job_id':jid,'job_code':job.job_code,'job':job.title,'client':client.name if client else '',
                 'eligible':not bool((selection or link) and getattr(selection or link,'do_not_submit',False)) and not (globals().get('candidate_work_closed') and candidate_work_closed(db,cid)),
                 'flag':getattr(selection or link,'flag','') or '', 'shortlisted':bool(getattr(selection or link,'shortlisted',False)),
                 'stage':link.stage if link else 'Potential match — not submitted',
                 'submitted_at':link.submitted_at.isoformat() if link and link.submitted_at else '',
                 'interview_status':upcoming.status if upcoming else '','interview_at':upcoming.scheduled_at.isoformat() if upcoming and upcoming.scheduled_at else '',
                 'interview_id':upcoming.id if upcoming else None,'job_candidate_id':link.id if link else None,'match_score':match['match_score'],
                 'matched_skills':match['matched_skills'],'unmatched_skills':match['unmatched_skills'],
                 'match_reason':match['match_reason'],'potential':not bool(link)}
            searchable=' '.join(str(row.get(k,'')).lower() for k in ('candidate','candidate_code','job','job_code','client','stage','flag','matched_skills','unmatched_skills'))
            if not q or q.lower() in searchable: rows.append(row)
    return sorted(rows,key=lambda x:(x['candidate'].lower(),-x['match_score'],x['job'].lower()))

@app.put('/api/job-candidates/{jcid}')
def update_job_candidate(jcid:int,x:JobCandidateIn,db:Session=Depends(db)):
    jc=db.get(JobCandidate,jcid)
    if not jc:raise HTTPException(404,'Link not found')
    for k,v in x.model_dump().items():setattr(jc,k,v)
    db.commit();return {'ok':True}

class InterviewIn(BaseModel):job_candidate_id:int;scheduled_at:str;round:str='Interview';interviewer:str='';meeting_link:str='';mode:str='Online';location:str='';score:Optional[float]=None;client_feedback:str='';candidate_feedback:str='';notes:str='';status:str='Scheduled';feedback:str='' 
@app.get('/api/interviews')
def interviews(db:Session=Depends(db)):
    out=[]
    for i in db.query(Interview).order_by(Interview.scheduled_at.desc()).limit(2000).all():
        jc=db.get(JobCandidate,i.job_candidate_id);c=db.get(Candidate,jc.candidate_id) if jc else None;j=db.get(Job,jc.job_id) if jc else None;cl=db.get(Client,j.client_id) if j and j.client_id else None
        out.append({'id':i.id,'job_candidate_id':i.job_candidate_id,'candidate_id':c.id if c else None,'candidate':serialize_candidate(c)['name'] if c else '','job_id':j.id if j else None,'job':j.title if j else '','job_code':j.job_code if j else '','client_id':cl.id if cl else None,'company':cl.name if cl else '','scheduled_at':i.scheduled_at.isoformat() if i.scheduled_at else '','round':i.round or '','interviewer':i.interviewer or '','meeting_link':i.meeting_link or '','mode':getattr(i,'mode','Online') or '','location':getattr(i,'location','') or '','score':getattr(i,'score',None),'client_feedback':getattr(i,'client_feedback','') or '','candidate_feedback':getattr(i,'candidate_feedback','') or '','notes':getattr(i,'notes','') or '','status':i.status,'feedback':i.feedback or ''})
    return out
@app.post('/api/interviews')
def create_interview(x:InterviewIn,db:Session=Depends(db)):
    if not db.get(JobCandidate,x.job_candidate_id):raise HTTPException(400,'Invalid job candidate')
    if globals().get('candidate_work_closed') and candidate_work_closed(db,db.get(JobCandidate,x.job_candidate_id).candidate_id):
        raise HTTPException(409,'Reopen recruitment work before scheduling another interview')
    i=Interview(job_candidate_id=x.job_candidate_id,scheduled_at=parse_dt(x.scheduled_at),round=x.round,interviewer=x.interviewer,meeting_link=x.meeting_link,mode=x.mode,location=x.location,score=x.score,client_feedback=x.client_feedback,candidate_feedback=x.candidate_feedback,notes=x.notes,status=x.status,feedback=x.feedback);db.add(i);db.commit();return {'ok':True,'id':i.id}
@app.put('/api/interviews/{iid}')
def update_interview(iid:int,x:InterviewIn,db:Session=Depends(db)):
    i=db.get(Interview,iid)
    if not i:raise HTTPException(404,'Interview not found')
    for k,v in x.model_dump().items():setattr(i,k,parse_dt(v) if k=='scheduled_at' else v)
    if x.feedback:i.feedback_at=datetime.utcnow()
    db.commit();return {'ok':True}
@app.delete('/api/interviews/{iid}')
def delete_interview(iid:int,db:Session=Depends(db)):
    i=db.get(Interview,iid)
    if not i:raise HTTPException(404,'Interview not found')
    db.delete(i);db.commit();return {'ok':True}
@app.get('/api/interviews/{iid}/summary')
def interview_summary(iid:int,db:Session=Depends(db)):
    i=db.get(Interview,iid)
    if not i:raise HTTPException(404,'Interview not found')
    jc=db.get(JobCandidate,i.job_candidate_id);c=db.get(Candidate,jc.candidate_id) if jc else None;j=db.get(Job,jc.job_id) if jc else None;cl=db.get(Client,j.client_id) if j and j.client_id else None
    rounds=[]
    if jc:
        for x in db.query(Interview).filter(Interview.job_candidate_id==jc.id).order_by(Interview.scheduled_at.asc()).all():
            rounds.append({'id':x.id,'scheduled_at':x.scheduled_at.isoformat() if x.scheduled_at else '','round':x.round or '','interviewer':x.interviewer or '','status':x.status or '','score':x.score,'feedback':x.feedback or '','client_feedback':getattr(x,'client_feedback','') or '','candidate_feedback':getattr(x,'candidate_feedback','') or '','notes':getattr(x,'notes','') or ''})
    return {'candidate_id':c.id if c else None,'candidate':serialize_candidate(c)['name'] if c else '','candidate_email':c.email if c else '','job_id':j.id if j else None,'job':j.title if j else '','company':cl.name if cl else '','rounds':rounds}
@app.post('/api/interviews/{iid}/summary/email')
def email_interview_summary(iid:int,x:dict,db:Session=Depends(db)):
    summary=interview_summary(iid,db); recipients=[e.strip() for e in (x.get('to') or '').replace(';',',').split(',') if e.strip()]
    if not recipients: raise HTTPException(400,'Enter at least one recipient email')
    if not settings.smtp_enabled or not settings.smtp_host or not settings.smtp_from_email: raise HTTPException(400,'SMTP is not configured')
    display=(company_profile_row(db).display_name or settings.company_name or 'RecruitIQ').strip()
    subject=x.get('subject') or f"Interview Summary - {summary['candidate']} - {summary['job']}"
    lines=[f"Candidate: {summary['candidate']}",f"Client: {summary['company'] or '-'}",f"Job: {summary['job'] or '-'}",'', 'Interview History:']
    for r in summary['rounds']:
        lines.append(f"{r['scheduled_at']} | {r['round']} | {r['interviewer']} | {r['status']} | Score: {r['score'] if r['score'] is not None else '-'}")
        if r['feedback']: lines.append(f"Feedback: {r['feedback']}")
        if r['client_feedback']: lines.append(f"Client Feedback: {r['client_feedback']}")
        if r['candidate_feedback']: lines.append(f"Candidate Feedback: {r['candidate_feedback']}")
    body=x.get('body') or '\n'.join(lines)+f"\n\nRegards,\n{display}"
    msg=EmailMessage();msg['Subject']=subject;msg['From']=settings.smtp_from_email or settings.smtp_username;msg['To']=', '.join(recipients);msg.set_content(body)
    try:
        if settings.smtp_use_ssl:
            with smtplib.SMTP_SSL(settings.smtp_host,settings.smtp_port,timeout=20) as smtp:
                if settings.smtp_username:smtp.login(settings.smtp_username,settings.smtp_password)
                smtp.send_message(msg)
        else:
            with smtplib.SMTP(settings.smtp_host,settings.smtp_port,timeout=20) as smtp:
                smtp.ehlo();
                if settings.smtp_use_tls:smtp.starttls();smtp.ehlo()
                if settings.smtp_username:smtp.login(settings.smtp_username,settings.smtp_password)
                smtp.send_message(msg)
    except Exception as e: raise HTTPException(502,f'Email send failed: {e}')
    return {'ok':True,'sent_to':recipients}

class OfferIn(BaseModel):job_candidate_id:int;offer_date:Optional[str]=None;salary:Optional[float]=None;joining_date:Optional[str]=None;status:str='Pending';decline_reason:str='';notes:str=''
@app.get('/api/offers')
def offers(db:Session=Depends(db)):
    out=[]
    for o in db.query(Offer).order_by(Offer.offer_date.desc()).all():
        jc=db.get(JobCandidate,o.job_candidate_id);c=db.get(Candidate,jc.candidate_id) if jc else None;j=db.get(Job,jc.job_id) if jc else None;cl=db.get(Client,j.client_id) if j and j.client_id else None
        out.append({'id':o.id,'candidate_id':c.id if c else None,'candidate':serialize_candidate(c)['name'] if c else '','job_id':j.id if j else None,'job':j.title if j else '','client_id':cl.id if cl else None,'company':cl.name if cl else '','offer_date':str(o.offer_date or ''),'salary':o.salary,'joining_date':str(o.joining_date or ''),'status':o.status,'decline_reason':o.decline_reason or '','skills':candidate_profile_summary(db,c.id if c else None)['skills'],'education':candidate_profile_summary(db,c.id if c else None)['education']})
    return out
@app.post('/api/offers')
def create_offer(x:OfferIn,db:Session=Depends(db)):
    o=Offer(job_candidate_id=x.job_candidate_id,offer_date=parse_date(x.offer_date),salary=x.salary,joining_date=parse_date(x.joining_date),status=x.status,decline_reason=x.decline_reason,notes=x.notes);db.add(o);db.commit();return {'ok':True,'id':o.id}

class ContractIn(BaseModel):candidate_id:int;client_id:Optional[int]=None;job_id:Optional[int]=None;start_date:Optional[str]=None;end_date:Optional[str]=None;billing_rate:Optional[float]=None;salary:Optional[float]=None;notice_period:Optional[int]=None;renewal_status:str='Not Started';renewal_date:Optional[str]=None;status:str='Active';notes:str='';exit_date:Optional[str]=None;exit_reason:str='';bench_status:str='Not Bench';resource_status:str='Active'
def contract_values(x):
    d=x.model_dump()
    for k in ['start_date','end_date','renewal_date','exit_date']:d[k]=parse_date(d[k])
    return d
@app.get('/api/contracts')
def contracts(status:str='',db:Session=Depends(db)):
    query=db.query(Contract)
    if status:query=query.filter(Contract.status==status)
    out=[]
    for x in query.order_by(Contract.end_date).all():
        c=db.get(Candidate,x.candidate_id);cl=db.get(Client,x.client_id) if x.client_id else None;j=db.get(Job,x.job_id) if x.job_id else None;out.append({'id':x.id,'candidate_id':x.candidate_id,'candidate':serialize_candidate(c)['name'] if c else '','client_id':x.client_id,'client':cl.name if cl else '','job_id':x.job_id,'job':j.title if j else '','start_date':str(x.start_date or ''),'end_date':str(x.end_date or ''),'billing_rate':x.billing_rate,'salary':x.salary,'monthly_profit':(x.billing_rate or 0)-(x.salary or 0),'renewal_status':x.renewal_status,'renewal_date':str(x.renewal_date or ''),'status':x.status,'skills':candidate_profile_summary(db,c.id if c else None)['skills'],'education':candidate_profile_summary(db,c.id if c else None)['education']})
    return out
@app.post('/api/contracts')
def create_contract(x:ContractIn,db:Session=Depends(db)):
    if not db.get(Candidate,x.candidate_id):raise HTTPException(400,'Invalid candidate')
    c=Contract(**contract_values(x));db.add(c);db.flush();db.add(ContractHistory(contract_id=c.id,event_type='Created',notes='Contract created',new_status=c.status));db.commit();return {'ok':True,'id':c.id}
@app.put('/api/contracts/{cid}')
def update_contract(cid:int,x:ContractIn,db:Session=Depends(db)):
    c=db.get(Contract,cid)
    if not c:raise HTTPException(404,'Contract not found')
    old_status=c.status
    for k,v in contract_values(x).items():setattr(c,k,v)
    db.add(ContractHistory(contract_id=c.id,event_type='Updated',notes='Contract details updated',old_status=old_status,new_status=c.status))
    db.commit();return {'ok':True}

@app.delete('/api/contracts/{cid}')
def delete_contract(cid:int,db:Session=Depends(db)):
    c=db.get(Contract,cid)
    if not c: raise HTTPException(404,'Contract not found')
    db.query(ContractHistory).filter_by(contract_id=cid).delete(synchronize_session=False)
    db.delete(c);db.commit();return {'ok':True}

class PlacementIn(BaseModel):candidate_id:int;client_id:Optional[int]=None;job_id:Optional[int]=None;joining_date:Optional[str]=None;salary:Optional[float]=None;billing_amount:Optional[float]=None;recruitment_fee:Optional[float]=None;invoice_number:str='';invoice_date:Optional[str]=None;payment_due_date:Optional[str]=None;payment_status:str='Pending';guarantee_end:Optional[str]=None;replacement_status:str='Not Applicable';remarks:str=''
def placement_values(x):
    d=x.model_dump()
    for k in ['joining_date','invoice_date','payment_due_date','guarantee_end']:d[k]=parse_date(d[k])
    return d
@app.get('/api/placements')
def placements(db:Session=Depends(db)):
    out=[]
    for p in db.query(Placement).order_by(Placement.joining_date.desc()).all():
        c=db.get(Candidate,p.candidate_id);cl=db.get(Client,p.client_id) if p.client_id else None;j=db.get(Job,p.job_id) if p.job_id else None;out.append({'id':p.id,'candidate_id':p.candidate_id,'candidate':serialize_candidate(c)['name'] if c else '','client_id':p.client_id,'client':cl.name if cl else '','job_id':p.job_id,'job':j.title if j else '','joining_date':str(p.joining_date or ''),'salary':p.salary,'billing_amount':p.billing_amount,'recruitment_fee':p.recruitment_fee,'invoice_number':p.invoice_number or '','payment_status':p.payment_status,'guarantee_end':str(p.guarantee_end or ''),'replacement_status':p.replacement_status,'skills':candidate_profile_summary(db,c.id if c else None)['skills'],'education':candidate_profile_summary(db,c.id if c else None)['education']})
    return out
@app.post('/api/placements')
def create_placement(x:PlacementIn,db:Session=Depends(db)):
    p=Placement(**placement_values(x));db.add(p);db.commit();return {'ok':True,'id':p.id}

@app.post('/api/candidates/{cid}/photo')
async def upload_candidate_photo(cid:int,file:UploadFile=File(...),db:Session=Depends(db)):
    c=db.get(Candidate,cid)
    if not c: raise HTTPException(404,'Candidate not found')
    ext=Path(file.filename or '').suffix.lower()
    if ext not in {'.png','.jpg','.jpeg','.webp'}: raise HTTPException(400,'Profile picture must be PNG, JPG, JPEG or WEBP')
    data=await file.read()
    if len(data)>5*1024*1024: raise HTTPException(400,'Profile picture must be <= 5 MB')
    root=Path(settings.document_root)/'profile_pictures';root.mkdir(parents=True,exist_ok=True)
    target=root/f'candidate_{cid}{ext}';target.write_bytes(data);c.photo_path=str(target);db.commit();return {'ok':True,'photo_url':f'/api/candidates/{cid}/photo'}
@app.get('/api/candidates/{cid}/photo')
def candidate_photo(cid:int,db:Session=Depends(db)):
    c=db.get(Candidate,cid)
    if not c or not c.photo_path or not Path(c.photo_path).exists(): raise HTTPException(404,'Profile picture not found')
    return FileResponse(c.photo_path)

@app.get('/api/candidates/{cid}/360')
def candidate_360(cid:int,db:Session=Depends(db)):
    c=db.get(Candidate,cid)
    if not c: raise HTTPException(404,'Candidate not found')
    jobs=[]
    for jc in db.query(JobCandidate).filter_by(candidate_id=cid).all():
        j=db.get(Job,jc.job_id);cl=db.get(Client,j.client_id) if j and j.client_id else None
        jobs.append({'job_id':jc.job_id,'job_code':j.job_code if j else '','job':j.title if j else '','client_id':j.client_id if j else None,'client':cl.name if cl else '','stage':jc.stage,'client_response':jc.client_response or ''})
    offers=[]
    for o in db.query(Offer).join(JobCandidate).filter(JobCandidate.candidate_id==cid).all():
        jc=db.get(JobCandidate,o.job_candidate_id);j=db.get(Job,jc.job_id) if jc else None;cl=db.get(Client,j.client_id) if j and j.client_id else None
        offers.append({'id':o.id,'job_id':j.id if j else None,'job':j.title if j else '','client_id':cl.id if cl else None,'client':cl.name if cl else '','offer_date':str(o.offer_date or ''),'salary':o.salary,'joining_date':str(o.joining_date or ''),'status':o.status})
    contracts=[]
    for x in db.query(Contract).filter_by(candidate_id=cid).all():
        cl=db.get(Client,x.client_id) if x.client_id else None;j=db.get(Job,x.job_id) if x.job_id else None
        contracts.append({'id':x.id,'client_id':x.client_id,'client':cl.name if cl else '','job_id':x.job_id,'job':j.title if j else '','start_date':str(x.start_date or ''),'end_date':str(x.end_date or ''),'monthly_profit':(x.billing_rate or 0)-(x.salary or 0),'status':x.status,'renewal_status':x.renewal_status})
    placements=[]
    for pp in db.query(Placement).filter_by(candidate_id=cid).all():
        cl=db.get(Client,pp.client_id) if pp.client_id else None;j=db.get(Job,pp.job_id) if pp.job_id else None
        placements.append({'id':pp.id,'client_id':pp.client_id,'client':cl.name if cl else '','job_id':pp.job_id,'job':j.title if j else '','invoice_number':pp.invoice_number or '','payment_status':pp.payment_status,'recruitment_fee':pp.recruitment_fee,'guarantee_end':str(pp.guarantee_end or '')})
    return {'jobs':jobs,'interviews':candidate_interview_history(cid,db),'offers':offers,'contracts':contracts,'placements':placements}

@app.get('/api/candidates/{cid}/interview-history')
def candidate_interview_history(cid:int,db:Session=Depends(db)):
    out=[]
    q=db.query(Interview).join(JobCandidate,Interview.job_candidate_id==JobCandidate.id).filter(JobCandidate.candidate_id==cid).order_by(Interview.scheduled_at.desc()).all()
    for i in q:
        jc=db.get(JobCandidate,i.job_candidate_id); j=db.get(Job,jc.job_id) if jc else None
        out.append({'id':i.id,'job_candidate_id':i.job_candidate_id,'job_id':j.id if j else None,'job':j.title if j else '','job_code':j.job_code if j else '','company':cl.name if (j and j.client_id and (cl:=db.get(Client,j.client_id))) else '','scheduled_at':i.scheduled_at.isoformat() if i.scheduled_at else '','round':i.round or '','interviewer':i.interviewer or '','status':i.status or '','score':getattr(i,'score',None),'skills':candidate_profile_summary(db,cid)['skills'],'education':candidate_profile_summary(db,cid)['education'],'feedback':i.feedback or '','meeting_link':i.meeting_link or ''})
    return out

@app.get('/api/offers/{oid}')
def get_offer(oid:int,db:Session=Depends(db)):
    o=db.get(Offer,oid)
    if not o: raise HTTPException(404,'Offer not found')
    jc=db.get(JobCandidate,o.job_candidate_id); c=db.get(Candidate,jc.candidate_id) if jc else None; j=db.get(Job,jc.job_id) if jc else None; cl=db.get(Client,j.client_id) if j and j.client_id else None
    return {'id':o.id,'job_candidate_id':o.job_candidate_id,'candidate_id':c.id if c else None,'candidate':serialize_candidate(c)['name'] if c else '','job_id':j.id if j else None,'job':j.title if j else '','job_code':j.job_code if j else '','client_id':cl.id if cl else None,'company':cl.name if cl else '','offer_date':str(o.offer_date or ''),'salary':o.salary,'joining_date':str(o.joining_date or ''),'status':o.status,'decline_reason':o.decline_reason or '','skills':candidate_profile_summary(db,c.id if c else None)['skills'],'education':candidate_profile_summary(db,c.id if c else None)['education'],'notes':o.notes or ''}
@app.put('/api/offers/{oid}')
def update_offer(oid:int,x:OfferIn,db:Session=Depends(db)):
    o=db.get(Offer,oid)
    if not o: raise HTTPException(404,'Offer not found')
    for k,v in x.model_dump().items(): setattr(o,k,parse_date(v) if k in {'offer_date','joining_date'} else v)
    db.commit(); return {'ok':True}

@app.delete('/api/offers/{oid}')
def delete_offer(oid:int,db:Session=Depends(db)):
    o=db.get(Offer,oid)
    if not o: raise HTTPException(404,'Offer not found')
    db.delete(o);db.commit();return {'ok':True}

@app.get('/api/contracts/{cid}')
def get_contract(cid:int,db:Session=Depends(db)):
    x=db.get(Contract,cid)
    if not x: raise HTTPException(404,'Contract not found')
    c=db.get(Candidate,x.candidate_id); cl=db.get(Client,x.client_id) if x.client_id else None; j=db.get(Job,x.job_id) if x.job_id else None
    monthly_profit=(x.billing_rate or 0)-(x.salary or 0); days=((x.end_date-x.start_date).days+1) if x.start_date and x.end_date else None
    history=db.query(ContractHistory).filter_by(contract_id=x.id).order_by(ContractHistory.event_date.desc()).all()
    return {'id':x.id,'candidate_id':x.candidate_id,'candidate':serialize_candidate(c)['name'] if c else '','client_id':x.client_id,'client':cl.name if cl else '','job_id':x.job_id,'job':j.title if j else '','job_code':j.job_code if j else '','start_date':str(x.start_date or ''),'end_date':str(x.end_date or ''),'billing_rate':x.billing_rate,'salary':x.salary,'monthly_profit':monthly_profit,'annual_profit':monthly_profit*12,'contract_days':days,'notice_period':x.notice_period,'renewal_status':x.renewal_status,'renewal_date':str(x.renewal_date or ''),'status':x.status,'notes':x.notes or '','exit_date':str(x.exit_date or ''),'exit_reason':x.exit_reason or '','bench_status':x.bench_status,'resource_status':x.resource_status,'history':[{'id':h.id,'event_date':h.event_date.isoformat() if h.event_date else '','event_type':h.event_type,'notes':h.notes or '','old_status':h.old_status or '','new_status':h.new_status or ''} for h in history]}
@app.get('/api/contracts/{cid}/profit')
def contract_profit(cid:int,db:Session=Depends(db)):
    x=get_contract(cid,db);return {'contract_id':cid,'candidate':x['candidate'],'client':x['client'],'job':x['job'],'billing_rate':x['billing_rate'] or 0,'salary':x['salary'] or 0,'monthly_profit':x['monthly_profit'],'annual_profit':x['annual_profit'],'contract_days':x['contract_days']}

@app.get('/api/placements/{pid}')
def get_placement(pid:int,db:Session=Depends(db)):
    p=db.get(Placement,pid)
    if not p: raise HTTPException(404,'Placement not found')
    c=db.get(Candidate,p.candidate_id);cl=db.get(Client,p.client_id) if p.client_id else None;j=db.get(Job,p.job_id) if p.job_id else None
    return {'id':p.id,'candidate_id':p.candidate_id,'candidate':serialize_candidate(c)['name'] if c else '','client_id':p.client_id,'client':cl.name if cl else '','job_id':p.job_id,'job':j.title if j else '','job_code':j.job_code if j else '','joining_date':str(p.joining_date or ''),'salary':p.salary,'billing_amount':p.billing_amount,'recruitment_fee':p.recruitment_fee,'estimated_profit':p.recruitment_fee or 0,'invoice_number':p.invoice_number or '','invoice_date':str(p.invoice_date or ''),'payment_due_date':str(p.payment_due_date or ''),'payment_status':p.payment_status,'guarantee_end':str(p.guarantee_end or ''),'replacement_status':p.replacement_status,'remarks':p.remarks or ''}
@app.put('/api/placements/{pid}')
def update_placement(pid:int,x:PlacementIn,db:Session=Depends(db)):
    p=db.get(Placement,pid)
    if not p: raise HTTPException(404,'Placement not found')
    for k,v in placement_values(x).items(): setattr(p,k,v)
    db.commit(); return {'ok':True}

@app.delete('/api/placements/{pid}')
def delete_placement(pid:int,db:Session=Depends(db)):
    p=db.get(Placement,pid)
    if not p: raise HTTPException(404,'Placement not found')
    db.delete(p);db.commit();return {'ok':True}

def db_job_to_dict(j,db):
    cl=db.get(Client,j.client_id) if j.client_id else None
    return {'id':j.id,'job_code':j.job_code,'client_id':j.client_id,'client':cl.name if cl else '','title':j.title,'location':j.location or '','status':j.status,'priority':j.priority,'openings':j.openings,'target_closure':str(j.target_closure or ''),'required_skills':j.required_skills or ''}

@app.get('/api/clients/{cid}/360')
def client_360(cid:int,db:Session=Depends(db)):
    cl=db.get(Client,cid)
    if not cl: raise HTTPException(404,'Client not found')
    jobs=[db_job_to_dict(j,db) for j in db.query(Job).filter_by(client_id=cid).order_by(Job.created_at.desc()).all()]
    contracts=[]
    for x in db.query(Contract).filter_by(client_id=cid).order_by(Contract.end_date).all():
        c=db.get(Candidate,x.candidate_id);contracts.append({'id':x.id,'candidate_id':x.candidate_id,'candidate':serialize_candidate(c)['name'] if c else '','job_id':x.job_id,'start_date':str(x.start_date or ''),'end_date':str(x.end_date or ''),'billing_rate':x.billing_rate,'salary':x.salary,'monthly_profit':(x.billing_rate or 0)-(x.salary or 0),'renewal_status':x.renewal_status,'status':x.status})
    placements=[]
    for pp in db.query(Placement).filter_by(client_id=cid).order_by(Placement.joining_date.desc()).all():
        c=db.get(Candidate,pp.candidate_id);jj=db.get(Job,pp.job_id) if pp.job_id else None;placements.append({'id':pp.id,'candidate_id':pp.candidate_id,'candidate':serialize_candidate(c)['name'] if c else '','job_id':pp.job_id,'job':jj.title if jj else '','joining_date':str(pp.joining_date or ''),'recruitment_fee':pp.recruitment_fee,'invoice_number':pp.invoice_number or '','invoice_date':str(pp.invoice_date or ''),'payment_due_date':str(pp.payment_due_date or ''),'billing_amount':pp.billing_amount,'recruitment_fee':pp.recruitment_fee,'payment_status':pp.payment_status,'guarantee_end':str(pp.guarantee_end or '')})
    comms=get_communications(client_id=cid,db=db)
    return {'client':{'id':cl.id,'name':cl.name},'jobs':jobs,'contracts':contracts,'placements':placements,'communications':comms}

@app.get('/api/jobs/{jid}/360')
def job_360(jid:int,db:Session=Depends(db)):
    j=db.get(Job,jid)
    if not j: raise HTTPException(404,'Job not found')
    candidates=[]
    for jc in db.query(JobCandidate).filter_by(job_id=jid).all():
        c=db.get(Candidate,jc.candidate_id);candidates.append({'id':jc.id,'candidate_id':jc.candidate_id,'candidate':serialize_candidate(c)['name'] if c else '','stage':jc.stage,'client_response':jc.client_response or ''})
    interviews=[]
    for i in db.query(Interview).join(JobCandidate).filter(JobCandidate.job_id==jid).order_by(Interview.scheduled_at.desc()).all():
        jc=db.get(JobCandidate,i.job_candidate_id);c=db.get(Candidate,jc.candidate_id) if jc else None;interviews.append({'id':i.id,'candidate_id':c.id if c else None,'candidate':serialize_candidate(c)['name'] if c else '','scheduled_at':i.scheduled_at.isoformat() if i.scheduled_at else '','round':i.round,'status':i.status})
    offers=[]
    for o in db.query(Offer).join(JobCandidate).filter(JobCandidate.job_id==jid).all():
        jc=db.get(JobCandidate,o.job_candidate_id);c=db.get(Candidate,jc.candidate_id) if jc else None;cl=db.get(Client,j.client_id) if j.client_id else None;offers.append({'id':o.id,'candidate_id':c.id if c else None,'candidate':serialize_candidate(c)['name'] if c else '','company':cl.name if cl else '','status':o.status,'salary':o.salary,'joining_date':str(o.joining_date or '')})
    contracts=[]
    for x in db.query(Contract).filter_by(job_id=jid).all():
        c=db.get(Candidate,x.candidate_id);contracts.append({'id':x.id,'candidate_id':x.candidate_id,'candidate':serialize_candidate(c)['name'] if c else '','client_id':x.client_id,'start_date':str(x.start_date or ''),'end_date':str(x.end_date or ''),'monthly_profit':(x.billing_rate or 0)-(x.salary or 0),'status':x.status})
    placements=[]
    for x in db.query(Placement).filter_by(job_id=jid).all():
        c=db.get(Candidate,x.candidate_id);placements.append({'id':x.id,'candidate_id':x.candidate_id,'candidate':serialize_candidate(c)['name'] if c else '','client_id':x.client_id,'invoice_number':x.invoice_number or '','payment_status':x.payment_status,'recruitment_fee':x.recruitment_fee})
    return {'job':db_job_to_dict(j,db)|{'description':j.description or ''},'candidates':candidates,'interviews':interviews,'offers':offers,'contracts':contracts,'placements':placements}

# Alerts / Telegram
async def telegram_send(message:str):
    if not settings.telegram_enabled or not settings.telegram_bot_token or not settings.telegram_chat_id:return False,'Telegram not configured'
    url=f'https://api.telegram.org/bot{settings.telegram_bot_token}/sendMessage'
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            r=await client.post(url,json={'chat_id':settings.telegram_chat_id,'text':message});return r.is_success,r.text
    except Exception as e:return False,str(e)
def send_telegram_sync(message,s,key,typ):
    if s.query(AlertLog).filter_by(alert_key=key).first():return False,'already sent'
    import asyncio;ok,detail=asyncio.run(telegram_send(message));s.add(AlertLog(alert_key=key,alert_type=typ,message=message,channel='telegram',status='sent' if ok else 'failed'));s.commit();return ok,detail
@app.get('/api/alerts')
def alert_list(db:Session=Depends(db)):
    t=date.today();d30=t+timedelta(days=30);d90=t+timedelta(days=90)
    rows=[]
    for c in db.query(Candidate).filter(Candidate.contract_end.between(t,d90)).all():rows.append({'type':'Contract Expiry','date':str(c.contract_end),'candidate_id':c.id,'candidate':serialize_candidate(c)['name'],'days':(c.contract_end-t).days})
    for d in db.query(Document).filter(Document.expiry_date.between(t,d90)).all():rows.append({'type':'Document Expiry','date':str(d.expiry_date),'candidate_id':d.candidate_id,'candidate':serialize_candidate(db.get(Candidate,d.candidate_id))['name'] if db.get(Candidate,d.candidate_id) else '','days':(d.expiry_date-t).days,'document':d.filename})
    for a in db.query(Activity).filter(Activity.next_action_date<=d90,Activity.next_action_date.isnot(None)).all():rows.append({'type':'Follow-up','date':str(a.next_action_date),'candidate_id':a.candidate_id,'candidate':serialize_candidate(db.get(Candidate,a.candidate_id))['name'] if db.get(Candidate,a.candidate_id) else '','days':(a.next_action_date-t).days,'action':a.next_action})
    for p in db.query(Placement).filter(Placement.guarantee_end.between(t,d90)).all():rows.append({'type':'Guarantee Expiry','date':str(p.guarantee_end),'candidate_id':p.candidate_id,'candidate':serialize_candidate(db.get(Candidate,p.candidate_id))['name'] if db.get(Candidate,p.candidate_id) else '','days':(p.guarantee_end-t).days})
    return sorted(rows,key=lambda x:(x['days'],x['type']))
@app.post('/api/alerts/run')
def run_alerts(db:Session=Depends(db)):
    t=date.today();sent=0; milestones={90,60,45,30,15,7,3,1,0}
    for c in db.query(Candidate).filter(Candidate.contract_end.isnot(None),Candidate.contract_end>=t).all():
        days=(c.contract_end-t).days
        if days in milestones:
            msg=f'🔔 RecruitIQ Contract Expiry\nCandidate: {c.first_name} {c.last_name}\nCompany: {c.current_company or "-"}\nExpiry: {c.contract_end}\nRemaining: {days} days\nRecruiter: {c.recruiter or "-"}';ok,_=send_telegram_sync(msg,db,f'contract:{c.id}:{c.contract_end}:{days}','contract');sent+=int(ok)
    for a in db.query(Activity).filter(Activity.next_action_date<=t,Activity.next_action_date.isnot(None)).all():
        c=db.get(Candidate,a.candidate_id)
        if c:
            msg=f'📞 RecruitIQ Follow-up Due\nCandidate: {c.first_name} {c.last_name}\nAction: {a.next_action or "-"}\nDue: {a.next_action_date}\nRecruiter: {a.recruiter or c.recruiter or "-"}';ok,_=send_telegram_sync(msg,db,f'followup:{a.id}:{a.next_action_date}','followup');sent+=int(ok)
    return {'sent':sent}

# Import/export
EXPORT_FIELDS=['candidate_code','name','phone','email','city','state','country','company','designation','experience','relevant_experience','current_ctc','expected_ctc','notice_period','joining_date','contract_start','contract_end','employment_type','availability','source','recruiter','status','tags','remarks','consent_status','consent_date','consent_source','do_not_contact','do_not_contact_reason','retention_date','exit_date','exit_reason','resource_status','preferred_location','work_mode','last_verified','created_at','created_by','updated_at','updated_by']
ALIASES={'candidate_id':['candidate id','candidate code','candidate_id'],'first_name':['first name','firstname'],'last_name':['last name','lastname'],'name':['name','candidate name','full name'],'phone':['phone','mobile','mobile no','mobile number'],'email':['email','email id'],'city':['city','location'],'state':['state'],'country':['country'],'current_company':['current company','company'],'designation':['designation','current designation'],'total_experience':['total experience','experience','total exp'],'relevant_experience':['relevant experience'],'current_ctc':['current ctc','ctc'],'expected_ctc':['expected ctc'],'notice_period':['notice period','notice'],'joining_date':['joining date'],'contract_start':['contract start date','contract start'],'contract_end':['contract end date','contract end'],'employment_type':['employment type'],'availability':['availability'],'source':['source'],'recruiter':['recruiter'],'status':['status'],'tags':['tags'],'remarks':['remarks'],'consent_status':['consent status'],'last_verified':['last verified'],'linkedin':['linkedin url','linkedin'],'github':['github url','github'],'address':['address'],'preferred_location':['preferred location'],'work_mode':['work mode'],'consent_date':['consent date'],'consent_source':['consent source'],'do_not_contact':['do not contact'],'do_not_contact_reason':['do not contact reason'],'retention_date':['retention date'],'exit_date':['exit date'],'exit_reason':['exit reason'],'resource_status':['resource status']}
def detect_mapping(cols):
    low={str(c).strip().lower():c for c in cols};m={}
    for target,als in ALIASES.items():
        for a in als:
            if a in low:m[target]=low[a];break
    return m
def export_df(s,p):
    found=candidate_query(s,p).limit(100000).all();own=job_extras(s,'candidate')
    df=pd.DataFrame([serialize_candidate(c) for c in found],columns=EXPORT_FIELDS)
    df['all_recruiters']=[', '.join(job_team(c,own)) for c in found]
    return df
@app.get('/api/export/candidates.xlsx')
def export_xlsx(q:str='',keyword:str='',status:str='',employment_type:str='',availability:str='',source:str='',recruiter:str='',city:str='',state:str='',current_company:str='',experience_min:Optional[float]=None,experience_max:Optional[float]=None,notice_max:Optional[int]=None,ctc_min:Optional[float]=None,ctc_max:Optional[float]=None,contract_before:str='',contract_after:str='',followup_due:bool=False,candidate_ids:str='',db:Session=Depends(db)):
    p=locals();df=export_df(db,p);bio=io.BytesIO()
    with pd.ExcelWriter(bio,engine='openpyxl') as w:
        df.to_excel(w,index=False,sheet_name='Candidates');pd.DataFrame([{'Generated':datetime.now().isoformat(),'Records':len(df),'Filters':json.dumps({k:v for k,v in p.items() if k!='db' and v not in ('',None,False)})}]).to_excel(w,index=False,sheet_name='Summary')
    bio.seek(0);return StreamingResponse(bio,media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',headers={'Content-Disposition':'attachment; filename=RecruitIQ_Candidates_Filtered.xlsx'})
@app.get('/api/export/candidates.csv')
def export_csv(q:str='',keyword:str='',status:str='',employment_type:str='',availability:str='',source:str='',recruiter:str='',city:str='',state:str='',current_company:str='',experience_min:Optional[float]=None,experience_max:Optional[float]=None,notice_max:Optional[int]=None,ctc_min:Optional[float]=None,ctc_max:Optional[float]=None,contract_before:str='',contract_after:str='',followup_due:bool=False,candidate_ids:str='',db:Session=Depends(db)):
    df=export_df(db,locals());bio=io.StringIO();df.to_csv(bio,index=False);return StreamingResponse(iter([bio.getvalue()]),media_type='text/csv',headers={'Content-Disposition':'attachment; filename=RecruitIQ_Candidates_Filtered.csv'})
@app.post('/api/import/candidates/preview')
async def import_preview(file:UploadFile=File(...)):
    raw=await file.read();name=(file.filename or '').lower()
    try:df=pd.read_csv(io.BytesIO(raw)) if name.endswith('.csv') else pd.read_excel(io.BytesIO(raw))
    except Exception as e:raise HTTPException(400,f'Could not read file: {e}')
    return {'rows':len(df),'columns':list(df.columns),'mapping':detect_mapping(list(df.columns)),'sample':df.head(10).fillna('').to_dict(orient='records')}
@app.post('/api/import/candidates')
async def import_candidates(file:UploadFile=File(...),db:Session=Depends(db)):
    raw=await file.read();original_name=file.filename or 'import';name=original_name.lower()
    try:df=pd.read_csv(io.BytesIO(raw)) if name.endswith('.csv') else pd.read_excel(io.BytesIO(raw))
    except Exception as e:raise HTTPException(400,f'Could not read file: {e}')
    mp=detect_mapping(df.columns);created=updated=errors=0;error_rows=[]
    batch=ImportBatch(batch_code=f'IMP-{datetime.now().strftime("%Y%m%d-%H%M%S")}-{secrets.token_hex(3).upper()}',entity='Candidate',filename=original_name,status='Processing',rows_total=len(df),rollback_available=True);db.add(batch);db.flush()
    DATE_IMPORT={'joining_date':'joining_date','contract_start':'contract_start','contract_end':'contract_end','last_verified':'last_verified','consent_date':'consent_date','retention_date':'retention_date','exit_date':'exit_date'}
    for idx,row in df.iterrows():
        try:
            def val(k,default=''):
                col=mp.get(k);v=row[col] if col in row.index else default;return '' if pd.isna(v) else v
            full=str(val('name')).strip();first=str(val('first_name')).strip();last=str(val('last_name')).strip()
            if not first and full:
                parts=full.split();first=parts[0];last=' '.join(parts[1:])
            if not first:raise ValueError('Missing candidate name')
            phone=str(val('phone')).strip();email=str(val('email')).strip()
            source_code=str(val('candidate_id')).strip()
            c=None
            if source_code:
                c=db.query(Candidate).filter(Candidate.candidate_code==source_code).first()
            if not c:c=existing_candidate(db,Candidate,email,phone)
            vals={'first_name':first,'last_name':last,'phone':phone,'email':email,'city':str(val('city')),'state':str(val('state')),'country':str(val('country','India')),'current_company':str(val('current_company')),'designation':str(val('designation')),'total_experience':num(val('total_experience')),'relevant_experience':num(val('relevant_experience')),'current_ctc':num(val('current_ctc')),'expected_ctc':num(val('expected_ctc')),'notice_period':int(num(val('notice_period'))) if num(val('notice_period')) is not None else None,'joining_date':parse_date(val('joining_date')),'contract_start':parse_date(val('contract_start')),'contract_end':parse_date(val('contract_end')),'employment_type':str(val('employment_type','Permanent')),'availability':str(val('availability','Available')),'source':str(val('source','Other')),'recruiter':str(val('recruiter')),'status':str(val('status','Active')),'tags':str(val('tags')),'remarks':str(val('remarks')),'consent_status':str(val('consent_status')),'linkedin':str(val('linkedin')),'github':str(val('github')),'last_verified':parse_date(val('last_verified')),'preferred_location':str(val('preferred_location')),'work_mode':str(val('work_mode')),'consent_date':parse_date(val('consent_date')),'consent_source':str(val('consent_source')),'do_not_contact_reason':str(val('do_not_contact_reason')),'retention_date':parse_date(val('retention_date')),'exit_date':parse_date(val('exit_date')),'exit_reason':str(val('exit_reason')),'resource_status':str(val('resource_status','Available'))}
            if c:
                before=_snapshot(c)
                for k,v in vals.items():
                    if v not in (None,''):setattr(c,k,v)
                db.flush();after=_snapshot(c);db.add(ImportRow(batch_id=batch.id,entity_type='Candidate',entity_id=c.id,action='update',before_json=json.dumps(before,default=str),after_json=json.dumps(after,default=str),source_row=idx+2));updated+=1
            else:
                code=source_code or candidate_code(db)
                if db.query(Candidate).filter(Candidate.candidate_code==code).first():
                    code=candidate_code(db)
                c=Candidate(candidate_code=code,**vals);db.add(c);db.flush();after=_snapshot(c);db.add(ImportRow(batch_id=batch.id,entity_type='Candidate',entity_id=c.id,action='create',before_json='',after_json=json.dumps(after,default=str),source_row=idx+2));created+=1
            if (created+updated)%250==0:db.commit()
        except Exception as e:
            errors+=1;error_rows.append({'row':idx+2,'error':str(e)})
    batch.status='Completed';batch.created_count=created;batch.updated_count=updated;batch.error_count=errors;batch.rollback_available=True;db.commit()
    return {'batch_id':batch.id,'batch_code':batch.batch_code,'created':created,'updated':updated,'errors':errors,'error_rows':error_rows[:1000]}

@app.get('/api/import-batches')
def import_batches(limit:int=100,db:Session=Depends(db)):
    return [{'id':x.id,'batch_code':x.batch_code,'entity':x.entity,'filename':x.filename,'status':x.status,'rows_total':x.rows_total,'created':x.created_count,'updated':x.updated_count,'errors':x.error_count,'rollback_available':bool(x.rollback_available),'created_at':x.created_at.isoformat() if x.created_at else ''} for x in db.query(ImportBatch).order_by(ImportBatch.created_at.desc()).limit(min(limit,500)).all()]

@app.post('/api/import-batches/{batch_id}/rollback')
def rollback_import(batch_id:int,db:Session=Depends(db)):
    batch=db.get(ImportBatch,batch_id)
    if not batch: raise HTTPException(404,'Import batch not found')
    if not batch.rollback_available: raise HTTPException(400,'This import batch is already rolled back or unavailable')
    rows=db.query(ImportRow).filter_by(batch_id=batch_id).order_by(ImportRow.id.desc()).all();restored=deleted=0
    type_map={'Candidate':Candidate,'Client':Client,'Job':Job,'Interview':Interview,'Contract':Contract,'Placement':Placement}
    for r in rows:
        model=type_map.get(r.entity_type) or type_map.get(str(batch.entity).title().rstrip('s'))
        if not model: continue
        obj=db.get(model,r.entity_id)
        if r.action=='create':
            if obj: db.delete(obj);deleted+=1
        elif r.action=='update' and obj:
            before=json.loads(r.before_json or '{}')
            for k,v in before.items():
                if not hasattr(obj,k):continue
                setattr(obj,k,parse_date(v) if k in DATE_FIELDS else v)
            restored+=1
    batch.rollback_available=False;batch.status='Rolled Back';db.commit();audit(db,'import_rollback','ImportBatch',batch.id,json.dumps({'batch_code':batch.batch_code,'restored':restored,'deleted':deleted}));return {'ok':True,'batch_code':batch.batch_code,'restored':restored,'deleted':deleted}

def template_xlsx(kind):
    fields={'candidates':['Candidate ID','First Name','Last Name','Phone','Email','City','State','Country','Address','Preferred Location','Work Mode','Current Company','Designation','Total Experience','Relevant Experience','Current CTC','Expected CTC','Notice Period','Joining Date','Employment Type','Contract Start Date','Contract End Date','Availability','Source','Recruiter','Status','Tags','Remarks','Consent Status','Consent Date','Consent Source','Do Not Contact','Do Not Contact Reason','Retention Date','Exit Date','Exit Reason','Resource Status','Last Verified','LinkedIn URL','GitHub URL'],'jobs':['Job ID','Client','Job Title','Department','Location','Work Mode','Min Experience','Max Experience','Required Skills','Preferred Skills','Min CTC','Max CTC','Openings','Open Date','Target Closure Date','Employment Type','Contract Duration','Notice Requirement','Recruiter','Priority','Status','Description','Remarks'],'clients':['Client ID','Client Name','Industry','Website','Address','City','State','Country','Account Manager','Payment Terms','Status','Remarks'],'contracts':['Candidate ID','Candidate Name','Client','Job ID','Start Date','End Date','Billing Rate','Salary','Notice Period','Renewal Status','Renewal Date','Status','Notes'],'placements':['Candidate ID','Candidate Name','Client','Job ID','Joining Date','Salary','Billing Amount','Recruitment Fee','Invoice Number','Invoice Date','Payment Due Date','Payment Status','Guarantee End Date','Replacement Status','Remarks'],'interviews':['Job Candidate ID','Scheduled At','Round','Interviewer','Meeting Link','Status','Feedback']}
    data={f:[''] for f in fields[kind]};df=pd.DataFrame(data);sample=df.copy();sample.iloc[0]=['EXAMPLE' if i==0 else '' for i in range(len(df.columns))];bio=io.BytesIO()
    with pd.ExcelWriter(bio,engine='openpyxl') as w:
        df.to_excel(w,index=False,sheet_name='Template');sample.to_excel(w,index=False,sheet_name='Example')
    bio.seek(0);return bio
@app.get('/api/templates/{kind}.xlsx')
def template(kind:str):
    if kind not in {'candidates','jobs','clients','contracts','placements','interviews'}:raise HTTPException(404,'Unknown template')
    return StreamingResponse(template_xlsx(kind),media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',headers={'Content-Disposition':f'attachment; filename=RecruitIQ_{kind.title()}_Template.xlsx'})


EXPORT_ENTITY_MAP={'candidates':'Candidate','clients':'Client','jobs':'Job','interviews':'Interview','contracts':'Contract','placements':'Placement'}
@app.get('/api/export/{entity}.xlsx')
def export_entity_xlsx(entity:str,request:Request,db:Session=Depends(db)):
    entity=entity.lower()
    if entity not in EXPORT_ENTITY_MAP: raise HTTPException(404,'Unsupported export entity')
    # candidates support the existing rich filter params; other entities export the full dataset with optional q.
    filters={k:v for k,v in request.query_params.items() if v not in {'','None','null'}}
    df=_export_dataframe(entity,db,filters if entity=='candidates' else {})
    return _write_export(df,'xlsx',f'RecruitIQ_{entity}_Export_{datetime.now().strftime("%Y%m%d_%H%M%S")}')

@app.get('/api/export/{entity}.csv')
def export_entity_csv(entity:str,request:Request,db:Session=Depends(db)):
    entity=entity.lower()
    if entity not in EXPORT_ENTITY_MAP: raise HTTPException(404,'Unsupported export entity')
    filters={k:v for k,v in request.query_params.items() if v not in {'','None','null'}}
    df=_export_dataframe(entity,db,filters if entity=='candidates' else {})
    return _write_export(df,'csv',f'RecruitIQ_{entity}_Export_{datetime.now().strftime("%Y%m%d_%H%M%S")}')

IMPORT_DEFINITIONS={
 'clients': {'name':'Client Name','required':['Client Name']},
 'jobs': {'name':'Job Title','required':['Job Title']},
 'interviews': {'name':'Scheduled At','required':['Scheduled At']},
 'contracts': {'name':'Candidate ID','required':['Candidate ID']},
 'placements': {'name':'Candidate ID','required':['Candidate ID']},
}
def _read_upload_dataframe(raw,filename):
    name=(filename or '').lower()
    return pd.read_csv(io.BytesIO(raw)) if name.endswith('.csv') else pd.read_excel(io.BytesIO(raw))
def _v(row,aliases,default=''):
    for a in aliases:
        if a in row.index:
            v=row[a]
            return '' if pd.isna(v) else v
    return default
def _candidate_lookup(db,raw_id='',name=''):
    c=None
    if str(raw_id).strip():
        try:c=db.get(Candidate,int(float(str(raw_id))))
        except:pass
        if not c:c=db.query(Candidate).filter(Candidate.candidate_code==str(raw_id).strip()).first()
    if not c and name:
        parts=str(name).strip().split();q=db.query(Candidate).filter(Candidate.first_name.ilike(parts[0]))
        c=q.first()
    return c

def _import_entity_rows(entity,df,batch,db):
    created=updated=errors=0;error_rows=[]
    for idx,row in df.iterrows():
        try:
            obj=None;before={};after={}
            if entity=='clients':
                name=str(_v(row,['Company Name','Client Name','name'])).strip()
                if not name: raise ValueError('Missing Client Name')
                obj=db.query(Client).filter(Client.name==name).first()
                vals={'name':name,'industry':str(_v(row,['Industry','industry'])),'website':str(_v(row,['Website','website'])),'address':str(_v(row,['Address','address'])),'city':str(_v(row,['City','city'])),'state':str(_v(row,['State','state'])),'country':str(_v(row,['Country','country'],'India')),'account_manager':str(_v(row,['Account Manager','account_manager'])),'payment_terms':str(_v(row,['Payment Terms','payment_terms'])),'status':str(_v(row,['Status','status'],'Active')),'remarks':str(_v(row,['Remarks','remarks']))}
                if obj: before=_snapshot(obj); [setattr(obj,k,v) for k,v in vals.items()]; updated+=1; action='update'
                else: obj=Client(**vals);db.add(obj);created+=1;action='create'
            elif entity=='jobs':
                title=str(_v(row,['Job Title','Title','title'])).strip()
                if not title: raise ValueError('Missing Job Title')
                cname=str(_v(row,['Client','Client Name'])).strip();cl=db.query(Client).filter(Client.name==cname).first() if cname else None
                vals={'job_code':job_code(db),'client_id':cl.id if cl else None,'title':title,'department':str(_v(row,['Department','department'])),'location':str(_v(row,['Location','location'])),'work_mode':str(_v(row,['Work Mode','work_mode'],'Hybrid')),'min_experience':num(_v(row,['Min Experience','min_experience'])),'max_experience':num(_v(row,['Max Experience','max_experience'])),'required_skills':str(_v(row,['Required Skills','required_skills'])),'preferred_skills':str(_v(row,['Preferred Skills','preferred_skills'])),'min_ctc':num(_v(row,['Min CTC','min_ctc'])),'max_ctc':num(_v(row,['Max CTC','max_ctc'])),'openings':int(num(_v(row,['Openings','openings'],'1')) or 1),'open_date':parse_date(_v(row,['Open Date','open_date'])),'target_closure':parse_date(_v(row,['Target Closure Date','target_closure'])),'employment_type':str(_v(row,['Employment Type','employment_type'],'Permanent')),'contract_duration':str(_v(row,['Contract Duration','contract_duration'])),'notice_requirement':int(num(_v(row,['Notice Requirement','notice_requirement']))) if num(_v(row,['Notice Requirement','notice_requirement'])) is not None else None,'recruiter':str(_v(row,['Recruiter','recruiter'])),'priority':str(_v(row,['Priority','priority'],'Medium')),'status':str(_v(row,['Status','status'],'Open')),'description':str(_v(row,['Description','description'])),'remarks':str(_v(row,['Remarks','remarks'])),'sla_submission_hours':int(num(_v(row,['SLA Submission Hours','sla_submission_hours'],'24')) or 24),'sla_feedback_hours':int(num(_v(row,['SLA Feedback Hours','sla_feedback_hours'],'24')) or 24)}
                obj=None
                jid=str(_v(row,['Job ID','job_code'])).strip()
                if jid: obj=db.query(Job).filter(Job.job_code==jid).first()
                if obj: before=_snapshot(obj); vals.pop('job_code',None); [setattr(obj,k,v) for k,v in vals.items()]; updated+=1; action='update'
                else:
                    vals['job_code']=jid or job_code(db)
                    if db.query(Job).filter(Job.job_code==vals['job_code']).first(): vals['job_code']=job_code(db)
                    obj=Job(**vals);db.add(obj);created+=1;action='create'
            elif entity=='interviews':
                raw_jcid=_v(row,['Job Candidate ID','job_candidate_id'])
                jcid=int(num(raw_jcid) or 0)
                jc=db.get(JobCandidate,jcid) if jcid else None
                if not jc:
                    cand_key=_v(row,['Candidate ID','candidate_id'])
                    job_key=_v(row,['Job ID','job_code'])
                    cand=_candidate_lookup(db,cand_key,str(_v(row,['Candidate Name','candidate_name'])))
                    job_code_value=str(job_key).strip()
                    job=db.query(Job).filter(Job.job_code==job_code_value).first() if job_code_value else None
                    if cand and job:
                        jc=db.query(JobCandidate).filter(JobCandidate.candidate_id==cand.id,JobCandidate.job_id==job.id).first()
                        if not jc:
                            jc=JobCandidate(candidate_id=cand.id,job_id=job.id,stage='Sourced',submitted_by=actor_info().get('username') or 'import')
                            db.add(jc);db.flush()
                if not jc: raise ValueError('Job Candidate not found. Provide a valid Job Candidate ID or Candidate ID + Job ID.')
                vals={'job_candidate_id':jc.id,'scheduled_at':parse_dt(_v(row,['Scheduled At','scheduled_at'])),'round':str(_v(row,['Round','round'],'Interview')),'interviewer':str(_v(row,['Interviewer','interviewer'])),'meeting_link':str(_v(row,['Meeting Link','meeting_link'])),'status':str(_v(row,['Status','status'],'Scheduled')),'feedback':str(_v(row,['Feedback','feedback']))}
                obj=Interview();[setattr(obj,k,v) for k,v in vals.items()];db.add(obj);created+=1;action='create'
            elif entity=='contracts':
                c=_candidate_lookup(db,_v(row,['Candidate ID','candidate_id']),str(_v(row,['Candidate Name','candidate_name'])))
                if not c: raise ValueError('Candidate not found')
                clname=str(_v(row,['Client','Client Name']));cl=db.query(Client).filter(Client.name==clname).first() if clname else None
                vals={'candidate_id':c.id,'client_id':cl.id if cl else None,'job_id':(db.query(Job).filter(Job.job_code==str(_v(row,['Job ID','job_code'])).strip()).first().id if str(_v(row,['Job ID','job_code'])).strip() and db.query(Job).filter(Job.job_code==str(_v(row,['Job ID','job_code'])).strip()).first() else None),'start_date':parse_date(_v(row,['Start Date','start_date'])),'end_date':parse_date(_v(row,['End Date','end_date'])),'billing_rate':num(_v(row,['Billing Rate','billing_rate'])),'salary':num(_v(row,['Salary','salary'])),'notice_period':int(num(_v(row,['Notice Period','notice_period']))) if num(_v(row,['Notice Period','notice_period'])) is not None else None,'renewal_status':str(_v(row,['Renewal Status','renewal_status'],'Not Started')),'renewal_date':parse_date(_v(row,['Renewal Date','renewal_date'])),'status':str(_v(row,['Status','status'],'Active')),'notes':str(_v(row,['Notes','notes'])),'exit_date':parse_date(_v(row,['Exit Date','exit_date'])),'exit_reason':str(_v(row,['Exit Reason','exit_reason'])),'bench_status':str(_v(row,['Bench Status','bench_status'],'Not Bench')),'resource_status':str(_v(row,['Resource Status','resource_status'],'Active'))}
                obj=Contract(**vals);db.add(obj);created+=1;action='create'
            elif entity=='placements':
                c=_candidate_lookup(db,_v(row,['Candidate ID','candidate_id']),str(_v(row,['Candidate Name','candidate_name'])))
                if not c: raise ValueError('Candidate not found')
                clname=str(_v(row,['Client','Client Name']));cl=db.query(Client).filter(Client.name==clname).first() if clname else None
                vals={'candidate_id':c.id,'client_id':cl.id if cl else None,'job_id':(db.query(Job).filter(Job.job_code==str(_v(row,['Job ID','job_code'])).strip()).first().id if str(_v(row,['Job ID','job_code'])).strip() and db.query(Job).filter(Job.job_code==str(_v(row,['Job ID','job_code'])).strip()).first() else None),'joining_date':parse_date(_v(row,['Joining Date','joining_date'])),'salary':num(_v(row,['Salary','salary'])),'billing_amount':num(_v(row,['Billing Amount','billing_amount'])),'recruitment_fee':num(_v(row,['Recruitment Fee','recruitment_fee'])),'invoice_number':str(_v(row,['Invoice Number','invoice_number'])),'invoice_date':parse_date(_v(row,['Invoice Date','invoice_date'])),'payment_due_date':parse_date(_v(row,['Payment Due Date','payment_due_date'])),'payment_status':str(_v(row,['Payment Status','payment_status'],'Pending')),'guarantee_end':parse_date(_v(row,['Guarantee End Date','Guarantee End','guarantee_end'])),'replacement_status':str(_v(row,['Replacement Status','replacement_status'],'Not Applicable')),'remarks':str(_v(row,['Remarks','remarks']))}
                obj=Placement(**vals);db.add(obj);created+=1;action='create'
            db.flush();after=_snapshot(obj);db.add(ImportRow(batch_id=batch.id,entity_type=entity.title().rstrip('s'),entity_id=obj.id,action=action,before_json=json.dumps(before,default=str),after_json=json.dumps(after,default=str),source_row=idx+2))
            if (created+updated)%250==0:db.commit()
        except Exception as e:
            errors+=1;error_rows.append({'row':idx+2,'error':str(e)})
    return created,updated,errors,error_rows

@app.post('/api/import/{entity}/preview')
async def import_entity_preview(entity:str,file:UploadFile=File(...)):
    entity=entity.lower()
    if entity not in IMPORT_DEFINITIONS: raise HTTPException(404,'Unsupported import entity')
    try: df=_read_upload_dataframe(await file.read(),file.filename or '')
    except Exception as e: raise HTTPException(400,f'Could not read file: {e}')
    return {'entity':entity,'rows':len(df),'columns':list(df.columns),'sample':df.head(10).fillna('').to_dict(orient='records')}

@app.post('/api/import/{entity}')
async def import_entity(entity:str,file:UploadFile=File(...),db:Session=Depends(db)):
    entity=entity.lower()
    if entity not in IMPORT_DEFINITIONS: raise HTTPException(404,'Unsupported import entity')
    try: df=_read_upload_dataframe(await file.read(),file.filename or '')
    except Exception as e: raise HTTPException(400,f'Could not read file: {e}')
    batch=ImportBatch(batch_code=f'IMP-{datetime.now().strftime("%Y%m%d-%H%M%S")}-{secrets.token_hex(3).upper()}',entity=entity.title(),filename=file.filename or '',status='Processing',rows_total=len(df),rollback_available=True);db.add(batch);db.flush()
    created,updated,errors,error_rows=_import_entity_rows(entity,df,batch,db)
    batch.status='Completed';batch.created_count=created;batch.updated_count=updated;batch.error_count=errors;db.commit()
    return {'batch_id':batch.id,'batch_code':batch.batch_code,'created':created,'updated':updated,'errors':errors,'error_rows':error_rows[:1000]}

@app.get('/api/audit')
def audit_log(limit:int=500,user_id:Optional[int]=None,entity:str='',action:str='',db:Session=Depends(db)):
    q=db.query(AuditLog)
    if user_id:q=q.filter(AuditLog.user_id==user_id)
    if entity:q=q.filter(AuditLog.entity_type==entity)
    if action:q=q.filter(AuditLog.action==action)
    return [{'id':x.id,'user_id':x.user_id,'username':x.username or 'system','action':x.action,'entity':x.entity_type,'entity_id':x.entity_id,'details':x.details,'ip_address':x.ip_address or '','created_at':x.created_at.isoformat()} for x in q.order_by(AuditLog.created_at.desc()).limit(min(limit,2000)).all()]
@app.get('/api/audit/entity/{entity}/{entity_id}')
def audit_entity(entity:str,entity_id:int,db:Session=Depends(db)):
    return [{'id':x.id,'username':x.username or 'system','action':x.action,'details':x.details,'created_at':x.created_at.isoformat()} for x in db.query(AuditLog).filter(AuditLog.entity_type==entity,AuditLog.entity_id==entity_id).order_by(AuditLog.created_at.desc()).limit(300).all()]
@app.get('/api/settings')
def get_settings():
    with SessionLocal() as s:
        c=company_profile_row(s)
        return {'app_name':settings.app_name,'company_name':c.display_name or c.legal_name or settings.company_name,'database':settings.database_url.split(':',1)[0],'telegram_enabled':settings.telegram_enabled,'telegram_configured':bool(settings.telegram_bot_token and settings.telegram_chat_id),'document_root':settings.document_root,'backup_root':settings.backup_root,'smtp_enabled':settings.smtp_enabled,'smtp_host':settings.smtp_host,'smtp_port':settings.smtp_port,'smtp_username':settings.smtp_username,'smtp_from_email':settings.smtp_from_email,'smtp_use_tls':settings.smtp_use_tls,'smtp_use_ssl':settings.smtp_use_ssl,'smtp_configured':bool(settings.smtp_host and settings.smtp_from_email),'currency':c.currency,'timezone':c.timezone,'date_format':c.date_format,'financial_year':c.financial_year,'logo_path':c.logo_path,'scheduler_enabled':True,'scheduler_interval_seconds':60}
class TelegramIn(BaseModel):enabled:bool;bot_token:str='';chat_id:str=''
@app.post('/api/settings/telegram')
def telegram_settings(x:TelegramIn):
    global settings;token=x.bot_token or settings.telegram_bot_token;chat=x.chat_id or settings.telegram_chat_id;settings.telegram_enabled=x.enabled;settings.telegram_bot_token=token;settings.telegram_chat_id=chat
    env=BASE/'.env';existing=env.read_text() if env.exists() else '';vals={'TELEGRAM_ENABLED':str(x.enabled).lower(),'TELEGRAM_BOT_TOKEN':token,'TELEGRAM_CHAT_ID':chat};lines=[l for l in existing.splitlines() if not any(l.startswith(k+'=') for k in vals)]+[f'{k}={v}' for k,v in vals.items()];env.write_text('\n'.join(lines)+'\n');_tmp=SessionLocal();audit(_tmp,'settings_update','Settings',0,json.dumps({'section':'telegram','enabled':x.enabled,'chat_id':chat}));_tmp.close();return {'ok':True}
class SMTPIn(BaseModel):enabled:bool;host:str='';port:int=587;username:str='';password:str='';from_email:str='';use_tls:bool=True;use_ssl:bool=False
@app.post('/api/settings/email')
def email_settings(x:SMTPIn):
    global settings
    password=x.password or settings.smtp_password
    settings.smtp_enabled=x.enabled;settings.smtp_host=x.host.strip();settings.smtp_port=int(x.port or 587);settings.smtp_username=x.username.strip();settings.smtp_password=password;settings.smtp_from_email=x.from_email.strip() or settings.smtp_username;settings.smtp_use_tls=x.use_tls;settings.smtp_use_ssl=x.use_ssl
    env=BASE/'.env';existing=env.read_text() if env.exists() else ''
    vals={'SMTP_ENABLED':str(settings.smtp_enabled).lower(),'SMTP_HOST':settings.smtp_host,'SMTP_PORT':str(settings.smtp_port),'SMTP_USERNAME':settings.smtp_username,'SMTP_PASSWORD':settings.smtp_password,'SMTP_FROM_EMAIL':settings.smtp_from_email,'SMTP_USE_TLS':str(settings.smtp_use_tls).lower(),'SMTP_USE_SSL':str(settings.smtp_use_ssl).lower()}
    lines=[l for l in existing.splitlines() if not any(l.startswith(k+'=') for k in vals)]+[f'{k}={v}' for k,v in vals.items()]
    env.write_text('\n'.join(lines)+'\n');_tmp=SessionLocal();audit(_tmp,'settings_update','Settings',0,json.dumps({'section':'email','enabled':settings.smtp_enabled,'host':settings.smtp_host,'port':settings.smtp_port,'username':settings.smtp_username,'from_email':settings.smtp_from_email}));_tmp.close();return {'ok':True}

@app.post('/api/settings/telegram/test')
def telegram_test(db:Session=Depends(db)):return {'ok':send_telegram_sync('✅ RecruitIQ Telegram connection test successful.',db,'test:'+datetime.now().strftime('%Y%m%d%H%M%S'),'test')[0]}

class TelegramRecipientIn(BaseModel):
    name:str
    recipient_type:str='private'
    chat_id:str=''
    username:str=''
    phone_number:str=''
    title:str=''
    notes:str=''
    active:bool=True

class TelegramSendIn(BaseModel):
    recipient_ids:list[int]
    message:str
    disable_notification:bool=False

async def telegram_api(method:str, payload:dict|None=None):
    if not settings.telegram_bot_token:
        raise HTTPException(400,'Telegram bot token is not configured')
    url=f'https://api.telegram.org/bot{settings.telegram_bot_token}/{method}'
    try:
        async with httpx.AsyncClient(timeout=30) as client:
            r=await client.post(url,json=payload or {})
            data=r.json()
            if not data.get('ok'):
                raise HTTPException(400,data.get('description') or f'Telegram API error ({r.status_code})')
            return data.get('result')
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(502,f'Could not reach Telegram: {e}')

@app.get('/api/telegram/recipients')
def telegram_recipients(db:Session=Depends(db)):
    rows=db.query(TelegramRecipient).order_by(TelegramRecipient.active.desc(),TelegramRecipient.name.asc()).all()
    return [{'id':x.id,'name':x.name,'recipient_type':x.recipient_type,'chat_id':x.chat_id,'username':x.username or '','phone_number':x.phone_number or '','title':x.title or '','notes':x.notes or '','active':x.active,'created_at':x.created_at.isoformat() if x.created_at else '','updated_at':x.updated_at.isoformat() if x.updated_at else ''} for x in rows]

@app.post('/api/telegram/recipients')
def create_telegram_recipient(x:TelegramRecipientIn,db:Session=Depends(db)):
    if x.recipient_type not in {'private','group','channel'}: raise HTTPException(400,'Recipient type must be private, group or channel')
    chat_id=x.chat_id.strip()
    if not chat_id: raise HTTPException(400,'Chat ID is required. For private users, Telegram bots need the chat ID after the user has started the bot.')
    if db.query(TelegramRecipient).filter(TelegramRecipient.chat_id==chat_id).first(): raise HTTPException(409,'A Telegram recipient with this chat ID already exists')
    r=TelegramRecipient(name=x.name.strip(),recipient_type=x.recipient_type,chat_id=chat_id,username=x.username.strip(),phone_number=x.phone_number.strip(),title=x.title.strip(),notes=x.notes.strip(),active=x.active)
    db.add(r);db.commit();db.refresh(r);return {'ok':True,'id':r.id}

@app.put('/api/telegram/recipients/{rid}')
def update_telegram_recipient(rid:int,x:TelegramRecipientIn,db:Session=Depends(db)):
    r=db.get(TelegramRecipient,rid)
    if not r: raise HTTPException(404,'Telegram recipient not found')
    if x.recipient_type not in {'private','group','channel'}: raise HTTPException(400,'Invalid recipient type')
    chat_id=x.chat_id.strip()
    if not chat_id: raise HTTPException(400,'Chat ID is required')
    dupe=db.query(TelegramRecipient).filter(TelegramRecipient.chat_id==chat_id,TelegramRecipient.id!=rid).first()
    if dupe: raise HTTPException(409,'Another Telegram recipient already uses this chat ID')
    r.name=x.name.strip();r.recipient_type=x.recipient_type;r.chat_id=chat_id;r.username=x.username.strip();r.phone_number=x.phone_number.strip();r.title=x.title.strip();r.notes=x.notes.strip();r.active=x.active
    db.commit();return {'ok':True}

@app.delete('/api/telegram/recipients/{rid}')
def delete_telegram_recipient(rid:int,db:Session=Depends(db)):
    r=db.get(TelegramRecipient,rid)
    if not r: raise HTTPException(404,'Telegram recipient not found')
    db.delete(r);db.commit();return {'ok':True}

@app.post('/api/telegram/sync')
async def telegram_sync(db:Session=Depends(db)):
    # getUpdates is the simplest LAN-friendly way to discover private chats and groups that have interacted with this bot.
    result=await telegram_api('getUpdates',{'limit':100,'timeout':0,'allowed_updates':['message','my_chat_member','chat_member']})
    seen={}
    for u in result or []:
        chat=None
        msg=u.get('message') or u.get('edited_message') or u.get('channel_post')
        if msg: chat=msg.get('chat')
        if not chat and u.get('my_chat_member'): chat=(u['my_chat_member'].get('chat') or {})
        if not chat and u.get('chat_member'): chat=(u['chat_member'].get('chat') or {})
        if not chat or 'id' not in chat: continue
        cid=str(chat['id']); seen[cid]=chat
    added=[];existing=[]
    for cid,ch in seen.items():
        r=db.query(TelegramRecipient).filter(TelegramRecipient.chat_id==cid).first()
        title=ch.get('title') or ' '.join([x for x in [ch.get('first_name'),ch.get('last_name')] if x]) or ch.get('username') or cid
        typ=ch.get('type') or 'private'
        if typ not in {'private','group','supergroup','channel'}: continue
        rtype='private' if typ=='private' else ('group' if typ in {'group','supergroup'} else 'channel')
        if r:
            r.name=title;r.title=ch.get('title') or r.title;r.username=ch.get('username') or r.username;existing.append(r.id)
        else:
            r=TelegramRecipient(name=title,recipient_type=rtype,chat_id=cid,username=ch.get('username') or '',title=ch.get('title') or '',active=True)
            db.add(r);db.flush();added.append(r.id)
    db.commit()
    return {'ok':True,'found':len(seen),'added':len(added),'updated':len(existing),'note':'Private users appear only after they interact with/start the bot; groups/channels must be known to the bot.'}

@app.post('/api/telegram/send')
async def telegram_send_many(x:TelegramSendIn,db:Session=Depends(db)):
    msg=x.message.strip()
    if not msg: raise HTTPException(400,'Message cannot be empty')
    if not x.recipient_ids: raise HTTPException(400,'Select at least one recipient')
    recipients=db.query(TelegramRecipient).filter(TelegramRecipient.id.in_(x.recipient_ids),TelegramRecipient.active==True).all()
    if not recipients: raise HTTPException(400,'No active Telegram recipients selected')
    sent=failed=0;results=[]
    for r in recipients:
        log=TelegramMessageLog(recipient_id=r.id,chat_id=r.chat_id,recipient_name=r.name,recipient_type=r.recipient_type,message=msg,status='pending')
        db.add(log);db.commit();db.refresh(log)
        try:
            result=await telegram_api('sendMessage',{'chat_id':r.chat_id,'text':msg,'disable_notification':bool(x.disable_notification)})
            log.status='sent';log.telegram_message_id=result.get('message_id') if isinstance(result,dict) else None;log.sent_at=datetime.utcnow();sent+=1
            results.append({'recipient_id':r.id,'name':r.name,'ok':True})
        except HTTPException as e:
            log.status='failed';log.error=str(e.detail);failed+=1;results.append({'recipient_id':r.id,'name':r.name,'ok':False,'error':str(e.detail)})
        db.commit()
    return {'ok':failed==0,'sent':sent,'failed':failed,'results':results}

@app.get('/api/telegram/messages')
def telegram_messages(limit:int=200,db:Session=Depends(db)):
    rows=db.query(TelegramMessageLog).order_by(TelegramMessageLog.created_at.desc()).limit(min(limit,1000)).all()
    return [{'id':x.id,'recipient_name':x.recipient_name,'recipient_type':x.recipient_type,'chat_id':x.chat_id,'message':x.message,'status':x.status,'error':x.error or '','sent_at':x.sent_at.isoformat() if x.sent_at else '','created_at':x.created_at.isoformat() if x.created_at else ''} for x in rows]

@app.get('/api/telegram/recipient/{rid}')
async def telegram_recipient_info(rid:int,db:Session=Depends(db)):
    r=db.get(TelegramRecipient,rid)
    if not r: raise HTTPException(404,'Telegram recipient not found')
    try: chat=await telegram_api('getChat',{'chat_id':r.chat_id})
    except HTTPException as e: chat={'error':str(e.detail)}
    return {'recipient':{'id':r.id,'name':r.name,'recipient_type':r.recipient_type,'chat_id':r.chat_id,'username':r.username,'phone_number':r.phone_number,'title':r.title,'active':r.active},'telegram':chat}


# ===================== Enterprise / Administration extensions =====================

def company_profile_row(db:Session):
    row=db.get(CompanyProfile,1)
    if not row:
        row=CompanyProfile(id=1,legal_name=settings.company_name,display_name=settings.company_name,timezone=settings.timezone,currency='INR',date_format='DD-MM-YYYY',financial_year=f'{datetime.now().year}-{str(datetime.now().year+1)[-2:]}')
        db.add(row);db.commit();db.refresh(row)
    return row

def serialize_company(c):
    return {k:getattr(c,k) or '' for k in ['id','legal_name','display_name','logo_path','address','city','state','country','pin','phone','email','website','gst_number','pan_number','registration_number','currency','timezone','date_format','financial_year','primary_contact_name','primary_contact_email','primary_contact_phone','email_signature','telegram_signature','footer_text','brand_color','secondary_color']}

@app.get('/api/company-profile')
def get_company_profile(db:Session=Depends(db)):
    return serialize_company(company_profile_row(db))

class CompanyProfileIn(BaseModel):
    legal_name:str='';display_name:str='';address:str='';city:str='';state:str='';country:str='India';pin:str='';phone:str='';email:str='';website:str='';gst_number:str='';pan_number:str='';registration_number:str='';currency:str='INR';timezone:str='Asia/Kolkata';date_format:str='DD-MM-YYYY';financial_year:str='';primary_contact_name:str='';primary_contact_email:str='';primary_contact_phone:str='';email_signature:str='';telegram_signature:str='';footer_text:str='';brand_color:str='#2563eb';secondary_color:str='#0f172a'

@app.put('/api/company-profile')
def update_company_profile(x:CompanyProfileIn,db:Session=Depends(db)):
    c=company_profile_row(db)
    for k,v in x.model_dump().items():setattr(c,k,v)
    c.updated_at=datetime.utcnow();db.commit()
    settings.company_name=c.display_name or c.legal_name or settings.company_name
    audit(db,'company_profile_update','CompanyProfile',c.id,json.dumps({'display_name':c.display_name,'legal_name':c.legal_name,'currency':c.currency,'timezone':c.timezone}))
    return serialize_company(c)

@app.post('/api/company-profile/logo')
async def upload_company_logo(file:UploadFile=File(...),db:Session=Depends(db)):
    c=company_profile_row(db);safe=Path(file.filename or 'logo').name
    ext=Path(safe).suffix.lower()
    if ext not in {'.png','.jpg','.jpeg','.webp','.svg'}:raise HTTPException(400,'Logo must be PNG, JPG, JPEG, WEBP or SVG')
    folder=Path(settings.document_root)/'Company';folder.mkdir(parents=True,exist_ok=True)
    dest=folder/f'company_logo{ext}';dest.write_bytes(await file.read());c.logo_path=str(dest);db.commit()
    return {'ok':True,'logo_path':c.logo_path,'scheduler_enabled':True,'scheduler_interval_seconds':60}

class BranchIn(BaseModel):name:str;code:str='';address:str='';city:str='';state:str='';country:str='India';active:bool=True
class DepartmentIn(BaseModel):name:str;code:str='';active:bool=True
class TeamIn(BaseModel):name:str;department_id:Optional[int]=None;branch_id:Optional[int]=None;manager_user_id:Optional[int]=None;active:bool=True

@app.get('/api/org/branches')
def get_branches(db:Session=Depends(db)):
    return [{'id':x.id,'name':x.name,'code':x.code or '','address':x.address or '','city':x.city or '','state':x.state or '','country':x.country or '','active':x.active} for x in db.query(Branch).order_by(Branch.name).all()]
@app.post('/api/org/branches')
def create_branch(x:BranchIn,db:Session=Depends(db)):
    b=Branch(**x.model_dump());db.add(b);db.commit();return {'ok':True,'id':b.id}
@app.put('/api/org/branches/{bid}')
def update_branch(bid:int,x:BranchIn,db:Session=Depends(db)):
    b=db.get(Branch,bid)
    if not b:raise HTTPException(404,'Branch not found')
    for k,v in x.model_dump().items():setattr(b,k,v)
    db.commit();return {'ok':True}
@app.delete('/api/org/branches/{bid}')
def delete_branch(bid:int,db:Session=Depends(db)):
    b=db.get(Branch,bid)
    if not b:raise HTTPException(404,'Branch not found')
    db.delete(b);db.commit();return {'ok':True}

@app.get('/api/org/departments')
def get_departments(db:Session=Depends(db)):
    return [{'id':x.id,'name':x.name,'code':x.code or '','active':x.active} for x in db.query(Department).order_by(Department.name).all()]
@app.post('/api/org/departments')
def create_department(x:DepartmentIn,db:Session=Depends(db)):
    d=Department(**x.model_dump());db.add(d);db.commit();return {'ok':True,'id':d.id}
@app.put('/api/org/departments/{did}')
def update_department(did:int,x:DepartmentIn,db:Session=Depends(db)):
    d=db.get(Department,did)
    if not d:raise HTTPException(404,'Department not found')
    for k,v in x.model_dump().items():setattr(d,k,v)
    db.commit();return {'ok':True}
@app.delete('/api/org/departments/{did}')
def delete_department(did:int,db:Session=Depends(db)):
    d=db.get(Department,did)
    if not d:raise HTTPException(404,'Department not found')
    db.delete(d);db.commit();return {'ok':True}

@app.get('/api/org/teams')
def get_teams(db:Session=Depends(db)):
    out=[]
    for x in db.query(Team).order_by(Team.name).all():
        d=db.get(Department,x.department_id) if x.department_id else None;b=db.get(Branch,x.branch_id) if x.branch_id else None;u=db.get(User,x.manager_user_id) if x.manager_user_id else None
        out.append({'id':x.id,'name':x.name,'department_id':x.department_id,'department':d.name if d else '','branch_id':x.branch_id,'branch':b.name if b else '','manager_user_id':x.manager_user_id,'manager':(u.full_name or u.username) if u else '','active':x.active})
    return out
@app.post('/api/org/teams')
def create_team(x:TeamIn,db:Session=Depends(db)):
    t=Team(**x.model_dump());db.add(t);db.commit();return {'ok':True,'id':t.id}
@app.put('/api/org/teams/{tid}')
def update_team(tid:int,x:TeamIn,db:Session=Depends(db)):
    t=db.get(Team,tid)
    if not t:raise HTTPException(404,'Team not found')
    for k,v in x.model_dump().items():setattr(t,k,v)
    db.commit();return {'ok':True}
@app.delete('/api/org/teams/{tid}')
def delete_team(tid:int,db:Session=Depends(db)):
    t=db.get(Team,tid)
    if not t:raise HTTPException(404,'Team not found')
    db.delete(t);db.commit();return {'ok':True}

class TaskIn(BaseModel):title:str;description:str='';due_at:Optional[str]=None;priority:str='Medium';status:str='Pending';assigned_user_id:Optional[int]=None;entity_type:str='';entity_id:Optional[int]=None

@app.get('/api/tasks/calendar')
def tasks_calendar(start:str='',end:str='',db:Session=Depends(db)):
    sd=parse_date(start) if start else date.today()-timedelta(days=30);ed=parse_date(end) if end else date.today()+timedelta(days=90)
    rows=db.query(Task).filter(Task.due_at.isnot(None)).order_by(Task.due_at).all();out=[]
    for t in rows:
        d=t.due_at.date() if t.due_at else None
        if d and sd<=d<=ed: out.append({'id':t.id,'title':t.title,'start':t.due_at.isoformat(),'end':t.due_at.isoformat(),'status':t.status,'priority':t.priority,'assigned_to':(db.get(User,t.assigned_user_id).full_name if t.assigned_user_id and db.get(User,t.assigned_user_id) else ''),'entity_type':t.entity_type,'entity_id':t.entity_id})
    return out

@app.get('/api/tasks')
def get_tasks(status:str='',assigned_user_id:Optional[int]=None,from_date:str='',to_date:str='',db:Session=Depends(db)):
    q=db.query(Task)
    actor=actor_info(); actor_user=db.get(User,actor.get('id')) if actor.get('id') else None
    if not actor_user or actor_user.role not in {'admin','superadmin','manager'}:
        q=q.filter(or_(Task.created_by_user_id==actor.get('id'),Task.assigned_user_id==actor.get('id')))
    if status:q=q.filter(Task.status==status)
    if assigned_user_id:q=q.filter(Task.assigned_user_id==assigned_user_id)
    if from_date:q=q.filter(Task.due_at>=datetime.combine(parse_date(from_date),datetime.min.time()))
    if to_date:q=q.filter(Task.due_at<=datetime.combine(parse_date(to_date),datetime.max.time()))
    out=[]
    for t in q.order_by(Task.due_at.asc().nullslast(),Task.id.desc()).limit(5000).all():
        u=db.get(User,t.assigned_user_id) if t.assigned_user_id else None
        creator=db.get(User,getattr(t,'created_by_user_id',None)) if getattr(t,'created_by_user_id',None) else None
        out.append({'id':t.id,'title':t.title,'description':t.description or '','due_at':t.due_at.isoformat() if t.due_at else '','priority':t.priority,'status':t.status,'assigned_user_id':t.assigned_user_id,'assigned_to':(u.full_name or u.username) if u else '','created_by_user_id':getattr(t,'created_by_user_id',None),'created_by':(creator.full_name or creator.username) if creator else '','entity_type':t.entity_type or '','entity_id':t.entity_id,'completed_at':t.completed_at.isoformat() if t.completed_at else '','created_at':t.created_at.isoformat() if t.created_at else ''})
    return out
@app.post('/api/tasks')
def create_task(x:TaskIn,db:Session=Depends(db)):
    data=x.model_dump();data['due_at']=parse_dt(x.due_at);data['assigned_user_id']=data['assigned_user_id'] or actor_info().get('id')
    if data['assigned_user_id'] and not db.get(User,data['assigned_user_id']):raise HTTPException(422,'Assigned user was not found')
    t=Task(**data);db.add(t);db.commit();return {'ok':True,'id':t.id}
@app.put('/api/tasks/{tid}')
def update_task(tid:int,x:TaskIn,db:Session=Depends(db)):
    t=db.get(Task,tid)
    if not t:raise HTTPException(404,'Task not found')
    actor=actor_info(); actor_user=db.get(User,actor.get('id')) if actor.get('id') else None
    if (not actor_user or actor_user.role not in {'admin','superadmin','manager'}) and actor.get('id') not in {getattr(t,'created_by_user_id',None),t.assigned_user_id}:
        raise HTTPException(404,'Task not found or not assigned to you')
    data=x.model_dump();data['due_at']=parse_dt(x.due_at)
    for k,v in data.items():setattr(t,k,v)
    if t.status=='Completed' and not t.completed_at:t.completed_at=datetime.utcnow()
    if t.status!='Completed':t.completed_at=None
    db.commit();return {'ok':True}
@app.delete('/api/tasks/{tid}')
def delete_task(tid:int,db:Session=Depends(db)):
    t=db.get(Task,tid)
    if not t:raise HTTPException(404,'Task not found')
    actor=actor_info(); actor_user=db.get(User,actor.get('id')) if actor.get('id') else None
    if (not actor_user or actor_user.role not in {'admin','superadmin','manager'}) and actor.get('id') not in {getattr(t,'created_by_user_id',None),t.assigned_user_id}:
        raise HTTPException(404,'Task not found or not assigned to you')
    db.delete(t);db.commit();return {'ok':True}

def _visible_followups(db:Session, include_closed:bool=False):
    q=db.query(Activity)
    if not include_closed:q=q.filter(or_(Activity.status.is_(None),Activity.status=='Pending'))
    actor=actor_info(); actor_user=db.get(User,actor.get('id')) if actor.get('id') else None
    if not actor_user or actor_user.role not in {'admin','superadmin','manager'}:
        q=q.filter(or_(Activity.created_by_user_id==actor.get('id'),Activity.assigned_user_id==actor.get('id')))
    return q

@app.get('/api/followups')
def get_followups(status:str='Pending',db:Session=Depends(db)):
    include_closed=status.lower()=='all'
    q=_visible_followups(db,include_closed)
    if status and not include_closed:q=q.filter(Activity.status==status)
    rows=q.order_by(Activity.next_action_date.asc().nullslast(),Activity.created_at.desc()).limit(5000).all()
    labels=user_labels(db,[getattr(x,'created_by_user_id',None) for x in rows]+[getattr(x,'assigned_user_id',None) for x in rows])
    out=[]
    for x in rows:
        c=db.get(Candidate,x.candidate_id)
        out.append({'id':x.id,'candidate_id':x.candidate_id,'candidate':serialize_candidate(c).get('name','') if c else 'Deleted candidate','activity_type':x.activity_type or 'Follow-up','notes':x.notes or '','next_action':x.next_action or '','date':str(x.next_action_date or ''),'recruiter':x.recruiter or '','status':getattr(x,'status','Pending') or 'Pending','assigned_user_id':getattr(x,'assigned_user_id',None),'assigned_to':labels.get(getattr(x,'assigned_user_id',None),''),'created_by':labels.get(getattr(x,'created_by_user_id',None),''),'completed_at':getattr(x,'completed_at',None).isoformat() if getattr(x,'completed_at',None) else ''})
    return out

@app.get('/api/users/assignable')
def assignable_users(db:Session=Depends(db)):
    return [{'id':u.id,'username':u.username,'full_name':u.full_name or u.username} for u in db.query(User).filter(User.active==True).order_by(User.full_name,User.username).all()]

class FollowupUpdateIn(BaseModel):status:str='Pending';assigned_user_id:Optional[int]=None;next_action:str='';next_action_date:Optional[str]=None;notes:str='';activity_type:str='Call'
@app.put('/api/followups/{aid}')
def update_followup(aid:int,x:FollowupUpdateIn,db:Session=Depends(db)):
    a=_visible_followups(db,True).filter(Activity.id==aid).first()
    if not a:raise HTTPException(404,'Follow-up not found or not assigned to you')
    if x.assigned_user_id and not db.get(User,x.assigned_user_id):raise HTTPException(422,'Assigned user was not found')
    a.status=x.status or 'Pending'; a.assigned_user_id=x.assigned_user_id or a.assigned_user_id; a.next_action=x.next_action; a.next_action_date=parse_date(x.next_action_date); a.notes=x.notes; a.activity_type=x.activity_type
    a.completed_at=datetime.utcnow() if a.status=='Completed' else None
    db.commit(); return {'ok':True,'id':a.id}

class CommunicationIn(BaseModel):candidate_id:Optional[int]=None;client_id:Optional[int]=None;job_id:Optional[int]=None;channel:str='Note';direction:str='outbound';recipient:str='';subject:str='';message:str='';status:str='Logged'
@app.get('/api/communications')
def get_communications(candidate_id:Optional[int]=None,client_id:Optional[int]=None,job_id:Optional[int]=None,channel:str='',db:Session=Depends(db)):
    q=db.query(Communication)
    if candidate_id:q=q.filter(Communication.candidate_id==candidate_id)
    if client_id:q=q.filter(Communication.client_id==client_id)
    if job_id:q=q.filter(Communication.job_id==job_id)
    if channel:q=q.filter(Communication.channel==channel)
    return [{'id':x.id,'candidate_id':x.candidate_id,'client_id':x.client_id,'job_id':x.job_id,'channel':x.channel,'direction':x.direction,'recipient':x.recipient,'subject':x.subject,'message':x.message,'status':x.status,'created_at':x.created_at.isoformat()} for x in q.order_by(Communication.created_at.desc()).limit(2000).all()]
@app.post('/api/communications')
def create_communication(x:CommunicationIn,db:Session=Depends(db)):
    c=Communication(**x.model_dump());db.add(c);db.commit();return {'ok':True,'id':c.id}
@app.put('/api/communications/{cid}')
def update_communication(cid:int,x:CommunicationIn,db:Session=Depends(db)):
    c=db.get(Communication,cid)
    if not c: raise HTTPException(404,'Communication not found')
    for k,v in x.model_dump().items(): setattr(c,k,v)
    db.commit(); return {'ok':True}

@app.delete('/api/communications/{cid}')
def delete_communication(cid:int,db:Session=Depends(db)):
    c=db.get(Communication,cid)
    if not c: raise HTTPException(404,'Communication not found')
    db.delete(c);db.commit();return {'ok':True}

class EmailTemplateIn(BaseModel):name:str;subject:str;body:str;active:bool=True
@app.get('/api/email-templates')
def get_email_templates(db:Session=Depends(db)):
    return [{'id':x.id,'name':x.name,'subject':x.subject,'body':x.body,'active':x.active} for x in db.query(EmailTemplate).order_by(EmailTemplate.name).all()]
@app.post('/api/email-templates')
def create_email_template(x:EmailTemplateIn,db:Session=Depends(db)):
    e=EmailTemplate(**x.model_dump());db.add(e);db.commit();return {'ok':True,'id':e.id}
@app.put('/api/email-templates/{eid}')
def update_email_template(eid:int,x:EmailTemplateIn,db:Session=Depends(db)):
    e=db.get(EmailTemplate,eid)
    if not e:raise HTTPException(404,'Template not found')
    for k,v in x.model_dump().items():setattr(e,k,v)
    db.commit();return {'ok':True}
@app.delete('/api/email-templates/{eid}')
def delete_email_template(eid:int,db:Session=Depends(db)):
    e=db.get(EmailTemplate,eid)
    if not e:raise HTTPException(404,'Template not found')
    db.delete(e);db.commit();return {'ok':True}

class SavedSearchIn(BaseModel):name:str;entity:str='candidates';filters:dict={};shared:bool=False
@app.get('/api/saved-searches')
def get_saved_searches(entity:str='candidates',db:Session=Depends(db)):
    rows=db.query(SavedSearch).filter(or_(SavedSearch.owner_user_id==actor_info().get('id'),SavedSearch.shared==True,SavedSearch.owner_user_id.is_(None))).filter(SavedSearch.entity==entity).order_by(SavedSearch.name).all()
    return [{'id':x.id,'name':x.name,'entity':x.entity,'filters':json.loads(x.filters or '{}'),'shared':x.shared,'owner_user_id':x.owner_user_id} for x in rows]
@app.post('/api/saved-searches')
def create_saved_search(x:SavedSearchIn,db:Session=Depends(db)):
    r=SavedSearch(name=x.name,entity=x.entity,filters=json.dumps(x.filters),shared=x.shared,owner_user_id=actor_info().get('id'));db.add(r);db.commit();return {'ok':True,'id':r.id}
@app.delete('/api/saved-searches/{sid}')
def delete_saved_search(sid:int,db:Session=Depends(db)):
    r=db.get(SavedSearch,sid)
    if not r:raise HTTPException(404,'Saved search not found')
    if r.owner_user_id not in {actor_info().get('id'),None} and actor_info().get('username') not in {'admin'}:raise HTTPException(403,'Not your saved search')
    db.delete(r);db.commit();return {'ok':True}

class WorkflowRuleIn(BaseModel):name:str;event_type:str;condition_value:str='';action_type:str='create_task';action_config:dict={};active:bool=True
@app.get('/api/workflow-rules')
def get_workflow_rules(db:Session=Depends(db)):
    return [{'id':x.id,'name':x.name,'event_type':x.event_type,'condition_value':x.condition_value,'action_type':x.action_type,'action_config':json.loads(x.action_config or '{}'),'active':x.active} for x in db.query(WorkflowRule).order_by(WorkflowRule.name).all()]
@app.post('/api/workflow-rules')
def create_workflow_rule(x:WorkflowRuleIn,db:Session=Depends(db)):
    r=WorkflowRule(name=x.name,event_type=x.event_type,condition_value=x.condition_value,action_type=x.action_type,action_config=json.dumps(x.action_config),active=x.active);db.add(r);db.commit();return {'ok':True,'id':r.id}
@app.put('/api/workflow-rules/{rid}')
def update_workflow_rule(rid:int,x:WorkflowRuleIn,db:Session=Depends(db)):
    r=db.get(WorkflowRule,rid)
    if not r:raise HTTPException(404,'Workflow rule not found')
    r.name=x.name;r.event_type=x.event_type;r.condition_value=x.condition_value;r.action_type=x.action_type;r.action_config=json.dumps(x.action_config);r.active=x.active;db.commit();return {'ok':True}
@app.delete('/api/workflow-rules/{rid}')
def delete_workflow_rule(rid:int,db:Session=Depends(db)):
    r=db.get(WorkflowRule,rid)
    if not r:raise HTTPException(404,'Workflow rule not found')
    db.delete(r);db.commit();return {'ok':True}

def create_task_internal(db,title,description='',due_at=None,assigned_user_id=None,entity_type='',entity_id=None,priority='Medium'):
    t=Task(title=title,description=description,due_at=due_at,assigned_user_id=assigned_user_id,entity_type=entity_type,entity_id=entity_id,priority=priority);db.add(t);return t

def run_workflow_rules(db):
    today=date.today();created=[];messages=[]
    for r in db.query(WorkflowRule).filter_by(active=True).all():
        try: cfg=json.loads(r.action_config or '{}')
        except: cfg={}
        n=int(r.condition_value or 0) if str(r.condition_value or '').isdigit() else 0
        matched=[]
        if r.event_type=='contract_expiry_days':
            for c in db.query(Contract).filter(Contract.end_date.isnot(None)).all():
                days=(c.end_date-today).days
                if days==n:matched.append(('contract',c.id,days,c.candidate_id))
        elif r.event_type=='document_expiry_days':
            for d in db.query(Document).filter(Document.expiry_date.isnot(None)).all():
                days=(d.expiry_date-today).days
                if days==n:matched.append(('document',d.id,days,d.candidate_id))
        elif r.event_type=='followup_overdue_days':
            cutoff=today-timedelta(days=n)
            for a in db.query(Activity).filter(Activity.next_action_date.isnot(None),Activity.next_action_date<=cutoff).all():matched.append(('followup',a.id,(today-a.next_action_date).days,a.candidate_id))
        elif r.event_type=='requirement_age_days':
            cutoff=today-timedelta(days=n)
            for j in db.query(Job).filter(Job.open_date.isnot(None),Job.open_date<=cutoff,Job.status=='Open').all():matched.append(('job',j.id,(today-j.open_date).days,None))
        elif r.event_type=='interview_feedback_hours':
            cutoff=datetime.utcnow()-timedelta(hours=n)
            for i in db.query(Interview).filter(Interview.status=='Feedback Pending',Interview.scheduled_at<=cutoff).all():matched.append(('interview',i.id,n,None))
        for et,eid,val,cid in matched:
            key=f'workflow:{r.id}:{et}:{eid}:{today}'
            if db.query(AlertLog).filter_by(alert_key=key).first():continue
            entity_name='';
            if cid:
                cc=db.get(Candidate,cid);entity_name=f'{cc.first_name or ""} {cc.last_name or ""}'.strip() if cc else f'#{cid}'
            if r.action_type=='create_task':
                task_title=cfg.get('title') or f'{r.name}: {entity_name or et.title()}';assigned=cfg.get('assigned_user_id') or actor_info().get('id')
                create_task_internal(db,task_title,cfg.get('description',''),datetime.utcnow(),assigned,et,eid,cfg.get('priority','Medium'));created.append(task_title)
            elif r.action_type=='telegram':
                text=cfg.get('message') or f'🔔 {r.name}\n{entity_name or et.title()}\nReference: {eid}';ok,detail=send_telegram_sync(text,db,key,'workflow');messages.append({'rule':r.name,'ok':ok,'detail':detail})
                continue
            db.add(AlertLog(alert_key=key,alert_type='workflow',message=r.name,channel='internal',status='created'))
    db.commit();return {'tasks_created':created,'telegram':messages}

@app.post('/api/workflows/run')
def workflows_run(db:Session=Depends(db)): return {'ok':True,**run_workflow_rules(db)}

@app.get('/api/reports/summary')
def report_summary(db:Session=Depends(db)):
    t=date.today();
    return {'candidates':db.query(Candidate).count(),'active_candidates':db.query(Candidate).filter(Candidate.status!='Archived').count(),'open_jobs':db.query(Job).filter(Job.status=='Open').count(),'clients':db.query(Client).count(),'interviews':db.query(Interview).count(),'pending_feedback':db.query(Interview).filter(Interview.status=='Feedback Pending').count(),'offers':db.query(Offer).count(),'pending_offers':db.query(Offer).filter(Offer.status=='Pending').count(),'placements':db.query(Placement).count(),'active_contracts':db.query(Contract).filter(Contract.status=='Active').count(),'contract_expiring_30':db.query(Contract).filter(Contract.end_date.between(t,t+timedelta(days=30))).count(),'revenue':float(db.query(func.coalesce(func.sum(Placement.recruitment_fee),0)).scalar() or 0),'outstanding':float(db.query(func.coalesce(func.sum(Placement.recruitment_fee),0)).filter(Placement.payment_status!='Paid').scalar() or 0)}
@app.get('/api/reports/recruiter')
def report_recruiters(db:Session=Depends(db)):
    extras=job_extras(db);teams=[job_team(j,extras) for j in db.query(Job).all()]
    own=job_extras(db,'candidate');mine=[job_team(c,own) for c in db.query(Candidate).all()]
    names=sorted({n for t in teams+mine for n in t})
    out=[]
    for name in names:
        out.append({'recruiter':name,'candidates':sum(name in t for t in mine),'jobs':sum(name in t for t in teams),'placements':db.query(Placement).join(Candidate,Placement.candidate_id==Candidate.id).filter(Candidate.recruiter==name).count()})
    return out
@app.get('/api/reports/client')
def report_clients(db:Session=Depends(db)):
    out=[]
    for c in db.query(Client).order_by(Client.name).all():
        out.append({'client':c.name,'jobs':db.query(Job).filter(Job.client_id==c.id).count(),'placements':db.query(Placement).filter(Placement.client_id==c.id).count(),'revenue':float(db.query(func.coalesce(func.sum(Placement.recruitment_fee),0)).filter(Placement.client_id==c.id).scalar() or 0)})
    return out
@app.get('/api/reports/funnel')
def report_funnel(db:Session=Depends(db)):
    return [{'stage':stage,'count':db.query(JobCandidate).filter(JobCandidate.stage==stage).count()} for stage in STATUSES]

@app.get('/api/reports/data-quality')
def report_data_quality(db:Session=Depends(db)):
    total=db.query(Candidate).count()
    missing={
        'Missing phone':db.query(Candidate).filter(or_(Candidate.phone==None,Candidate.phone=='')).count(),
        'Missing email':db.query(Candidate).filter(or_(Candidate.email==None,Candidate.email=='')).count(),
        'Missing company':db.query(Candidate).filter(or_(Candidate.current_company==None,Candidate.current_company=='')).count(),
        'Missing experience':db.query(Candidate).filter(Candidate.total_experience==None).count(),
        'Missing notice period':db.query(Candidate).filter(Candidate.notice_period==None).count(),
        'Missing recruiter':db.query(Candidate).filter(or_(Candidate.recruiter==None,Candidate.recruiter=='')).count(),
        'Potential duplicate phone/email':0,
        'Profiles not verified >180d':db.query(Candidate).filter(or_(Candidate.last_verified==None,Candidate.last_verified<date.today()-timedelta(days=180))).count(),
    }
    dup_phone=db.query(Candidate.phone).filter(Candidate.phone!='',Candidate.phone!=None).group_by(Candidate.phone).having(func.count(Candidate.id)>1).count()
    dup_email=db.query(Candidate.email).filter(Candidate.email!='',Candidate.email!=None).group_by(Candidate.email).having(func.count(Candidate.id)>1).count()
    missing['Potential duplicate phone/email']=dup_phone+dup_email
    return {'total_candidates':total,'metrics':missing}

@app.get('/api/system/health')
def system_health(db:Session=Depends(db)):
    root=Path(settings.document_root);usage=shutil.disk_usage(root.parent if root.parent.exists() else BASE)
    doc_count=db.query(Document).count();
    last_backup=max(Path(settings.backup_root).glob('*.zip'),default=None,key=lambda p:p.stat().st_mtime if p.exists() else 0)
    return {'status':'ok','database':settings.database_url.split(':',1)[0],'document_root':str(root),'documents':doc_count,'disk_total_gb':round(usage.total/1024**3,2),'disk_free_gb':round(usage.free/1024**3,2),'backup_last':last_backup.name if last_backup else 'Never','telegram_configured':bool(settings.telegram_bot_token),'smtp_configured':bool(settings.smtp_host and settings.smtp_from_email)}

class RestoreMode(BaseModel):confirm:bool=False
@app.post('/api/backup/restore')
async def restore_backup(file:UploadFile=File(...),db:Session=Depends(db)):
    if not settings.database_url.startswith('sqlite:///'):raise HTTPException(400,'Restore assistant currently supports SQLite database backups only; use PostgreSQL native backups for PostgreSQL.')
    if not (file.filename or '').lower().endswith('.zip'):raise HTTPException(400,'Upload a RecruitIQ backup ZIP')
    raw=await file.read();tmp=Path(settings.backup_root)/'_restore_upload.zip';tmp.write_bytes(raw)
    db_path=Path(settings.database_url.replace('sqlite:///',''))
    with zipfile.ZipFile(tmp) as z:
        names=set(z.namelist());db_name='database/recruitiq.db'
        if db_name not in names:raise HTTPException(400,'Backup ZIP does not contain database/recruitiq.db')
        safety=Path(settings.backup_root)/f'pre_restore_{datetime.now().strftime("%Y%m%d_%H%M%S")}.db'
        if db_path.exists():shutil.copy2(db_path,safety)
        z.extract(db_name,Path(settings.backup_root)/'_restore_extract')
        restored=Path(settings.backup_root)/'_restore_extract'/db_name
        db.close();shutil.copy2(restored,db_path)
    tmp.unlink(missing_ok=True);return {'ok':True,'message':'SQLite database restored. Restart RecruitIQ to reload the application schema.','safety_backup':str(safety) if 'safety' in locals() else ''}

class CandidateSkillIn(BaseModel):skill:str;years:Optional[float]=None;skill_type:str='Primary'
@app.get('/api/candidates/{cid}/skills')
def candidate_skills(cid:int,db:Session=Depends(db)):
    return [{'id':x.id,'skill':x.skill,'years':x.years,'skill_type':x.skill_type} for x in db.query(CandidateSkill).filter_by(candidate_id=cid).order_by(CandidateSkill.skill).all()]
@app.post('/api/candidates/{cid}/skills')
def add_candidate_skill(cid:int,x:CandidateSkillIn,db:Session=Depends(db)):
    if not db.get(Candidate,cid):raise HTTPException(404,'Candidate not found')
    r=CandidateSkill(candidate_id=cid,**x.model_dump());db.add(r);db.commit();return {'ok':True,'id':r.id}
@app.delete('/api/candidate-skills/{sid}')
def delete_candidate_skill(sid:int,db:Session=Depends(db)):
    r=db.get(CandidateSkill,sid)
    if not r:raise HTTPException(404,'Skill not found')
    db.delete(r);db.commit();return {'ok':True}

class EducationIn(BaseModel):degree:str='';specialization:str='';institution:str='';year:str='';qualification_type:str='Academic'
@app.get('/api/candidates/{cid}/education')
def candidate_education(cid:int,db:Session=Depends(db)):
    return [{'id':x.id,'degree':x.degree,'specialization':x.specialization,'institution':x.institution,'year':x.year,'qualification_type':x.qualification_type or 'Academic'} for x in db.query(CandidateEducation).filter_by(candidate_id=cid).order_by(CandidateEducation.year.desc()).all()]
@app.post('/api/candidates/{cid}/education')
def add_candidate_education(cid:int,x:EducationIn,db:Session=Depends(db)):
    if not db.get(Candidate,cid):raise HTTPException(404,'Candidate not found')
    r=CandidateEducation(candidate_id=cid,**x.model_dump());db.add(r);db.commit();return {'ok':True,'id':r.id}
@app.delete('/api/candidate-education/{eid}')
def delete_candidate_education(eid:int,db:Session=Depends(db)):
    r=db.get(CandidateEducation,eid)
    if not r:raise HTTPException(404,'Education record not found')
    db.delete(r);db.commit();return {'ok':True}


@app.put('/api/candidate-skills/{sid}')
def update_candidate_skill(sid:int,x:CandidateSkillIn,db:Session=Depends(db)):
    r=db.get(CandidateSkill,sid)
    if not r: raise HTTPException(404,'Skill record not found')
    r.skill=x.skill.strip(); r.years=x.years; r.skill_type=x.skill_type or 'Primary'; db.commit(); return {'ok':True}

@app.put('/api/candidate-education/{eid}')
def update_candidate_education(eid:int,x:EducationIn,db:Session=Depends(db)):
    r=db.get(CandidateEducation,eid)
    if not r: raise HTTPException(404,'Education record not found')
    for k,v in x.model_dump().items(): setattr(r,k,v)
    db.commit(); return {'ok':True}

@app.get('/api/candidates/{cid}/client-profile')
def candidate_client_profile(cid:int,include_contact:bool=False,db:Session=Depends(db)):
    c=db.get(Candidate,cid)
    if not c: raise HTTPException(404,'Candidate not found')
    skills=db.query(CandidateSkill).filter_by(candidate_id=cid).order_by(CandidateSkill.skill_type,CandidateSkill.skill).all()
    edu=db.query(CandidateEducation).filter_by(candidate_id=cid).order_by(CandidateEducation.year.desc()).all()
    emp=db.query(Employment).filter_by(candidate_id=cid).order_by(Employment.start_date.desc()).all()
    # Client-facing profile intentionally omits personal contact details by default.
    from reportlab.lib.pagesizes import A4
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image as RLImage
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.enums import TA_CENTER
    bio=io.BytesIO()
    doc=SimpleDocTemplate(bio,pagesize=A4,rightMargin=40,leftMargin=40,topMargin=38,bottomMargin=38,title=f'{c.candidate_code} Client Profile')
    styles=getSampleStyleSheet(); title=ParagraphStyle('title2',parent=styles['Title'],alignment=TA_CENTER,spaceAfter=10)
    story=[]
    cp=db.query(CompanyProfile).first()
    company=(cp.display_name or cp.legal_name) if cp else 'RecruitIQ'
    story.append(Paragraph(company,styles['Heading2']))
    story.append(Paragraph('Candidate Profile',title))
    story.append(Paragraph(f'<b>{c.first_name or ""} {c.last_name or ""}</b> &nbsp; | &nbsp; {c.designation or "Professional"}',styles['Heading2']))
    if c.photo_path and Path(c.photo_path).exists():
        try:
            img=RLImage(c.photo_path,width=72,height=72); story.append(img)
        except Exception: pass
    story.append(Spacer(1,8))
    summary=[['Experience',f'{c.total_experience or "-"} years'],['Relevant Experience',f'{c.relevant_experience or "-"} years'],['Current Company',c.current_company or '-'],['Location',c.city or '-'],['Availability',c.availability or '-'],['Notice Period',f'{c.notice_period} days' if c.notice_period is not None else '-'],['Employment Type',c.employment_type or '-']]
    if include_contact:
        summary += [['Email',c.email or '-'],['Phone',c.phone or '-']]
    t=Table(summary,colWidths=[140,350]);t.setStyle(TableStyle([('BACKGROUND',(0,0),(0,-1),colors.HexColor('#eef2f7')),('GRID',(0,0),(-1,-1),0.3,colors.grey),('VALIGN',(0,0),(-1,-1),'TOP'),('FONTNAME',(0,0),(0,-1),'Helvetica-Bold'),('PADDING',(0,0),(-1,-1),6)]));story.append(t);story.append(Spacer(1,12))
    story.append(Paragraph('Key Skills',styles['Heading2']))
    story.append(Paragraph(', '.join([x.skill + (f' ({x.years:g}y)' if x.years is not None else '') for x in skills]) or 'Not provided',styles['BodyText']))
    story.append(Spacer(1,8)); story.append(Paragraph('Academic Qualifications',styles['Heading2']))
    et=[[x.degree or '-',x.specialization or '-',x.institution or '-',x.year or '-'] for x in edu]
    if et:
        et.insert(0,['Degree','Specialization','Institution','Year']);tt=Table(et,colWidths=[105,130,210,45]);tt.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#eef2f7')),('GRID',(0,0),(-1,-1),0.3,colors.grey),('FONTNAME',(0,0),(-1,0),'Helvetica-Bold'),('PADDING',(0,0),(-1,-1),5)]));story.append(tt)
    else: story.append(Paragraph('Not provided',styles['BodyText']))
    story.append(Spacer(1,8)); story.append(Paragraph('Employment History',styles['Heading2']))
    hist=[[x.company or '-',x.designation or '-',str(x.start_date or ''),str(x.end_date or 'Present'),x.location or '-'] for x in emp]
    if hist:
        hist.insert(0,['Company','Designation','From','To','Location']);ht=Table(hist,colWidths=[145,130,65,65,85]);ht.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#eef2f7')),('GRID',(0,0),(-1,-1),0.3,colors.grey),('FONTNAME',(0,0),(-1,0),'Helvetica-Bold'),('PADDING',(0,0),(-1,-1),5)]));story.append(ht)
    else: story.append(Paragraph('Not provided',styles['BodyText']))
    story.append(Spacer(1,12)); story.append(Paragraph('Confidential — prepared for recruitment evaluation. Personal contact details are excluded unless explicitly enabled.',styles['Italic']))
    doc.build(story);bio.seek(0)
    safe=f'{c.candidate_code}_Client_Profile.pdf'
    return StreamingResponse(bio,media_type='application/pdf',headers={'Content-Disposition':f'attachment; filename="{safe}"'})

@app.get('/api/candidates/{cid}/anonymized-resume')
def anonymized_resume(cid:int,db:Session=Depends(db)):
    c=db.get(Candidate,cid)
    if not c:raise HTTPException(404,'Candidate not found')
    try:
        from docx import Document as D
        doc=D();doc.add_heading('Candidate Profile',0);doc.add_paragraph(f'Candidate Code: {c.candidate_code}')
        doc.add_heading('Professional Summary',1);doc.add_paragraph(f'{c.designation or "Professional"} with {c.total_experience or "-"} years of experience.')
        tbl=doc.add_table(rows=0, cols=2)
        for k,v in [('Designation',c.designation),('Current Company',c.current_company),('Experience',c.total_experience),('Relevant Experience',c.relevant_experience),('Location',c.city),('Notice Period',c.notice_period),('Availability',c.availability),('Employment Type',c.employment_type)]:
            cells=tbl.add_row().cells;cells[0].text=k;cells[1].text=str(v if v is not None else '')
        bio=io.BytesIO();doc.save(bio);bio.seek(0)
        return StreamingResponse(bio,media_type='application/vnd.openxmlformats-officedocument.wordprocessingml.document',headers={'Content-Disposition':f'attachment; filename={c.candidate_code}_Anonymized_Profile.docx'})
    except Exception as e:raise HTTPException(500,f'Could not build anonymized profile: {e}')


class ScheduledExportIn(BaseModel):
    name:str;entity:str='candidates';filter_json:dict={};frequency:str='daily';hour:int=9;minute:int=0;destination_type:str='local';destination:str='';active:bool=True
@app.get('/api/scheduled-exports')
def get_scheduled_exports(db:Session=Depends(db)):
    return [{'id':x.id,'name':x.name,'entity':x.entity,'filter_json':json.loads(x.filter_json or '{}'),'frequency':x.frequency,'hour':x.hour,'minute':x.minute,'destination_type':x.destination_type,'destination':x.destination or '','active':x.active,'last_run':x.last_run.isoformat() if x.last_run else ''} for x in db.query(ScheduledExport).order_by(ScheduledExport.name).all()]
@app.post('/api/scheduled-exports')
def create_scheduled_export(x:ScheduledExportIn,db:Session=Depends(db)):
    if x.entity not in {'candidates','clients','jobs','interviews','contracts','placements'}:raise HTTPException(400,'Unsupported scheduled export entity')
    r=ScheduledExport(name=x.name,entity=x.entity,filter_json=json.dumps(x.filter_json),frequency=x.frequency,hour=max(0,min(23,int(x.hour))),minute=max(0,min(59,int(x.minute))),destination_type=x.destination_type,destination=x.destination,active=x.active);db.add(r);db.commit();return {'ok':True,'id':r.id}
@app.put('/api/scheduled-exports/{sid}')
def update_scheduled_export(sid:int,x:ScheduledExportIn,db:Session=Depends(db)):
    r=db.get(ScheduledExport,sid)
    if not r:raise HTTPException(404,'Scheduled export not found')
    for k,v in x.model_dump().items():setattr(r,k,v if k!='filter_json' else json.dumps(v))
    r.hour=max(0,min(23,int(x.hour)));r.minute=max(0,min(59,int(x.minute)));db.commit();return {'ok':True}
@app.delete('/api/scheduled-exports/{sid}')
def delete_scheduled_export(sid:int,db:Session=Depends(db)):
    r=db.get(ScheduledExport,sid)
    if not r:raise HTTPException(404,'Scheduled export not found')
    db.delete(r);db.commit();return {'ok':True}

def _export_dataframe(entity, db, filters=None):
    filters = filters or {}
    if entity == 'candidates':
        rows=candidate_query(db,filters).limit(100000).all()
        return pd.DataFrame([serialize_candidate(c) for c in rows])
    if entity == 'clients':
        rows=db.query(Client).order_by(Client.name).limit(100000).all()
        return pd.DataFrame([{'ID':c.id,'Client Name':c.name,'Industry':c.industry or '', 'Website':c.website or '', 'Address':c.address or '', 'City':c.city or '', 'State':c.state or '', 'Country':c.country or '', 'Account Manager':c.account_manager or '', 'Payment Terms':c.payment_terms or '', 'Status':c.status or '', 'Remarks':c.remarks or ''} for c in rows])
    if entity == 'jobs':
        rows=db.query(Job).order_by(Job.created_at.desc()).limit(100000).all()
        extras=job_extras(db);return pd.DataFrame([{'ID':j.id,'Job ID':j.job_code,'Client':(db.get(Client,j.client_id).name if j.client_id and db.get(Client,j.client_id) else ''),'Job Title':j.title,'Department':j.department or '','Location':j.location or '','Work Mode':j.work_mode or '','Min Experience':j.min_experience,'Max Experience':j.max_experience,'Required Skills':j.required_skills or '','Preferred Skills':j.preferred_skills or '','Min CTC':j.min_ctc,'Max CTC':j.max_ctc,'Openings':j.openings,'Open Date':str(j.open_date or ''),'Target Closure':str(j.target_closure or ''),'Employment Type':j.employment_type or '','Contract Duration':j.contract_duration or '','Notice Requirement':j.notice_requirement,'Recruiter':', '.join(job_team(j,extras)),'HR Owner':extras.get(j.id,{}).get('requirement_owner',''),'Priority':j.priority or '','Status':j.status or '','Description':j.description or '','Remarks':j.remarks or ''} for j in rows])
    if entity == 'interviews':
        rows=db.query(Interview).order_by(Interview.scheduled_at.desc()).limit(100000).all()
        out=[]
        for x in rows:
            jc=db.get(JobCandidate,x.job_candidate_id);c=db.get(Candidate,jc.candidate_id) if jc else None;j=db.get(Job,jc.job_id) if jc else None
            out.append({'ID':x.id,'Job Candidate ID':x.job_candidate_id,'Candidate':serialize_candidate(c)['name'] if c else '','Job':j.title if j else '','Scheduled At':x.scheduled_at.isoformat() if x.scheduled_at else '','Round':x.round or '','Interviewer':x.interviewer or '','Meeting Link':x.meeting_link or '','Status':x.status or '','Feedback':x.feedback or ''})
        return pd.DataFrame(out)
    if entity == 'contracts':
        rows=db.query(Contract).order_by(Contract.end_date.asc()).limit(100000).all();out=[]
        for x in rows:
            c=db.get(Candidate,x.candidate_id);cl=db.get(Client,x.client_id) if x.client_id else None;j=db.get(Job,x.job_id) if x.job_id else None
            out.append({'ID':x.id,'Candidate ID':x.candidate_id,'Candidate':serialize_candidate(c)['name'] if c else '','Client':cl.name if cl else '','Job ID':j.job_code if j else '','Start Date':str(x.start_date or ''),'End Date':str(x.end_date or ''),'Billing Rate':x.billing_rate,'Salary':x.salary,'Notice Period':x.notice_period,'Renewal Status':x.renewal_status or '','Renewal Date':str(x.renewal_date or ''),'Status':x.status or '','Exit Date':str(x.exit_date or ''),'Exit Reason':x.exit_reason or '','Bench Status':x.bench_status or '','Resource Status':x.resource_status or '','Notes':x.notes or ''})
        return pd.DataFrame(out)
    if entity == 'placements':
        rows=db.query(Placement).order_by(Placement.joining_date.desc()).limit(100000).all();out=[]
        for x in rows:
            c=db.get(Candidate,x.candidate_id);cl=db.get(Client,x.client_id) if x.client_id else None;j=db.get(Job,x.job_id) if x.job_id else None
            out.append({'ID':x.id,'Candidate ID':x.candidate_id,'Candidate':serialize_candidate(c)['name'] if c else '','Client':cl.name if cl else '','Job ID':j.job_code if j else '','Joining Date':str(x.joining_date or ''),'Salary':x.salary,'Billing Amount':x.billing_amount,'Recruitment Fee':x.recruitment_fee,'Invoice Number':x.invoice_number or '','Invoice Date':str(x.invoice_date or ''),'Payment Due Date':str(x.payment_due_date or ''),'Payment Status':x.payment_status or '','Guarantee End':str(x.guarantee_end or ''),'Replacement Status':x.replacement_status or '','Remarks':x.remarks or ''})
        return pd.DataFrame(out)
    raise HTTPException(400,'Unsupported export entity')

def _write_export(df, fmt, filename):
    if fmt == 'csv':
        bio=io.BytesIO();bio.write(df.to_csv(index=False).encode('utf-8-sig'));bio.seek(0);return StreamingResponse(bio,media_type='text/csv; charset=utf-8',headers={'Content-Disposition':f'attachment; filename={filename}.csv'})
    bio=io.BytesIO()
    with pd.ExcelWriter(bio,engine='openpyxl') as w:
        df.to_excel(w,index=False,sheet_name='Export')
        ws=w.sheets['Export'];ws.freeze_panes='A2';ws.auto_filter.ref=ws.dimensions
        for col in ws.columns:
            max_len=max((len(str(c.value or '')) for c in col),default=10);ws.column_dimensions[col[0].column_letter].width=min(max(max_len+2,12),45)
    bio.seek(0);return StreamingResponse(bio,media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',headers={'Content-Disposition':f'attachment; filename={filename}.xlsx'})

def _send_scheduled_export_email(path, name, recipients, db):
    emails=[x.strip() for x in str(recipients or '').split(',') if x.strip()]
    if not emails: raise RuntimeError('No email recipients configured')
    if not settings.smtp_enabled or not settings.smtp_host or not settings.smtp_from_email:
        raise RuntimeError('SMTP email is not configured')
    cp=company_profile_row(db);display=cp.display_name or cp.legal_name or settings.company_name or 'RecruitIQ'
    msg=EmailMessage();msg['Subject']=f'{display} - Scheduled Export - {name}';msg['From']=settings.smtp_from_email or settings.smtp_username;msg['To']=', '.join(emails)
    body=(cp.email_signature or display or 'RecruitIQ').strip()
    msg.set_content(f'Please find attached the scheduled {name} export.\n\n{body}')
    data=Path(path).read_bytes();msg.add_attachment(data,maintype='application',subtype='vnd.openxmlformats-officedocument.spreadsheetml.sheet',filename=Path(path).name)
    if settings.smtp_use_ssl:
        with smtplib.SMTP_SSL(settings.smtp_host,settings.smtp_port,timeout=20) as smtp:
            if settings.smtp_username:smtp.login(settings.smtp_username,settings.smtp_password)
            smtp.send_message(msg)
    else:
        with smtplib.SMTP(settings.smtp_host,settings.smtp_port,timeout=20) as smtp:
            smtp.ehlo()
            if settings.smtp_use_tls:smtp.starttls();smtp.ehlo()
            if settings.smtp_username:smtp.login(settings.smtp_username,settings.smtp_password)
            smtp.send_message(msg)
    return emails

def _send_scheduled_export_telegram(path, name, chats, db):
    chat_ids=[x.strip() for x in str(chats or '').split(',') if x.strip()]
    if not chat_ids: raise RuntimeError('No Telegram chat IDs configured')
    if not settings.telegram_bot_token: raise RuntimeError('Telegram bot token is not configured')
    cp=company_profile_row(db);caption=f"{cp.display_name or cp.legal_name or settings.company_name or 'RecruitIQ'}\nScheduled export: {name}"
    url=f'https://api.telegram.org/bot{settings.telegram_bot_token}/sendDocument'
    results=[]
    with httpx.Client(timeout=30) as client:
        for chat_id in chat_ids:
            with open(path,'rb') as fh:
                r=client.post(url,data={'chat_id':chat_id,'caption':caption},files={'document':(Path(path).name,fh,'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')})
            try:data=r.json()
            except Exception:data={}
            results.append({'chat_id':chat_id,'ok':bool(data.get('ok')),'detail':data.get('description','')})
    if not all(x['ok'] for x in results): raise RuntimeError('One or more Telegram deliveries failed: '+json.dumps(results))
    return results

def run_scheduled_export_job(r,db):
    try:p=json.loads(r.filter_json or '{}')
    except:p={}
    df=_export_dataframe(r.entity,db,p);stamp=datetime.now().strftime('%Y%m%d_%H%M%S');base=Path(settings.backup_root)/'ScheduledExports';base.mkdir(parents=True,exist_ok=True);path=base/f'{r.name.replace(" ","_")}_{stamp}.xlsx';df.to_excel(path,index=False)
    delivery={'type':r.destination_type or 'local','destination':r.destination or '','status':'Saved'}
    try:
        dtype=(r.destination_type or 'local').lower()
        if dtype=='email':delivery['recipients']=_send_scheduled_export_email(path,r.name,r.destination,db);delivery['status']='Sent'
        elif dtype=='telegram':delivery['results']=_send_scheduled_export_telegram(path,r.name,r.destination,db);delivery['status']='Sent'
        elif dtype!='local':raise RuntimeError('Unsupported scheduled export destination: '+dtype)
    except Exception as exc:
        delivery['status']='Failed';delivery['error']=str(exc)
        audit(db,'scheduled_export_delivery_failed','ScheduledExport',r.id,json.dumps(delivery))
        raise
    r.last_run=datetime.utcnow();db.commit();return {'ok':True,'path':str(path),'records':len(df),'delivery':delivery}

@app.post('/api/scheduled-exports/{sid}/run')
def run_one_scheduled_export(sid:int,db:Session=Depends(db)):
    r=db.get(ScheduledExport,sid)
    if not r:raise HTTPException(404,'Scheduled export not found')
    return run_scheduled_export_job(r,db)

@app.post('/api/backup')
def backup(db:Session=Depends(db)):
    stamp=datetime.now().strftime('%Y%m%d_%H%M%S');out=Path(settings.backup_root)/f'RecruitIQ_Backup_{stamp}.zip'
    with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
        if settings.database_url.startswith('sqlite:///'):
            dbfile=Path(settings.database_url.replace('sqlite:///',''))
            if dbfile.exists():z.write(dbfile,'database/recruitiq.db')
        root=Path(settings.document_root)
        if root.exists():
            for p in root.rglob('*'):
                if p.is_file():z.write(p,'documents/'+str(p.relative_to(root)))
    return {'ok':True,'filename':out.name}


# ---- v11.0 administrative convenience endpoints ----
@app.get('/api/exports/history')
def export_history(db:Session=Depends(db)):
    rows=db.query(ScheduledExport).order_by(ScheduledExport.last_run.desc()).limit(200).all()
    return [{'id':x.id,'name':x.name,'last_run':x.last_run.isoformat() if x.last_run else '','active':x.active} for x in rows]

@app.get('/api/health/ready')
def ready():
    return {'ready':True,'version':'12.0'}




class MessageTemplateIn(BaseModel):
    channel:str='telegram'
    name:str
    subject:str=''
    body:str
    active:bool=True
@app.get('/api/message-templates')
def get_message_templates(channel:str='',db:Session=Depends(db)):
    defaults=[
        ('email','Candidate Interview Invitation','Interview invitation — {{candidate_name}}','Hello {{candidate_name}},\n\nYour interview for {{job_title}} with {{company_name}} is scheduled on {{interview_date}}.\n\nRegards,\nRecruitment Team'),
        ('email','Candidate Submission to Client','Profile submitted — {{candidate_name}}','Hello {{candidate_name}},\n\nYour profile has been shared with {{company_name}} for {{job_title}}. We will update you on the next step.\n\nRegards,\nRecruitment Team'),
        ('email','Client Candidate Submission','Candidate profile — {{candidate_name}}','Hello {{company_name}},\n\nPlease find the profile of {{candidate_name}} for {{job_title}}. Please share your feedback.\n\nRegards,\nRecruitment Team'),
        ('telegram','Candidate Interview Reminder','','Hello {{candidate_name}}, your interview for {{job_title}} with {{company_name}} is on {{interview_date}}.'),
        ('telegram','Client Feedback Reminder','','Hello {{company_name}}, please share interview feedback for {{candidate_name}} — {{job_title}}.'),
        ('telegram','Candidate Follow-up','','Hello {{candidate_name}}, this is a follow-up regarding {{job_title}}. Please share your availability.')
    ]
    for channel_name,name,subject,body in defaults:
        if not db.query(MessageTemplate).filter_by(channel=channel_name,name=name).first():db.add(MessageTemplate(channel=channel_name,name=name,subject=subject,body=body,active=True))
    db.commit()
    q=db.query(MessageTemplate)
    if channel:q=q.filter(MessageTemplate.channel==channel)
    return [{'id':x.id,'channel':x.channel,'name':x.name,'subject':x.subject,'body':x.body,'active':x.active} for x in q.order_by(MessageTemplate.channel,MessageTemplate.name).all()]
@app.post('/api/message-templates')
def create_message_template(x:MessageTemplateIn,db:Session=Depends(db)):
    if x.channel not in {'email','telegram'}:raise HTTPException(400,'Channel must be email or telegram')
    row=MessageTemplate(**x.model_dump());db.add(row);db.commit();return {'ok':True,'id':row.id}
@app.put('/api/message-templates/{tid}')
def update_message_template(tid:int,x:MessageTemplateIn,db:Session=Depends(db)):
    row=db.get(MessageTemplate,tid)
    if not row:raise HTTPException(404,'Template not found')
    for k,v in x.model_dump().items():setattr(row,k,v)
    db.commit();return {'ok':True}
@app.delete('/api/message-templates/{tid}')
def delete_message_template(tid:int,db:Session=Depends(db)):
    row=db.get(MessageTemplate,tid)
    if not row:raise HTTPException(404,'Template not found')
    db.delete(row);db.commit();return {'ok':True}

@app.get('/api/dashboard/eligible-unscheduled')
def dashboard_eligible_unscheduled(db:Session=Depends(db)):
    rows=candidate_tracker('',db)
    return [x for x in rows if x.get('eligible') and not x.get('interview_id')]


@app.post('/api/candidates')
def create_candidate(x:CandidateIn,db:Session=Depends(db)):
    c=Candidate(candidate_code=candidate_code(db),**candidate_values(x));db.add(c);db.commit();db.refresh(c);um=user_labels(db,[getattr(c,'created_by_user_id',None),getattr(c,'updated_by_user_id',None)]);return serialize_candidate(c,um)
@app.put('/api/candidates/{cid}')
def update_candidate(cid:int,x:CandidateIn,db:Session=Depends(db)):
    c=db.get(Candidate,cid)
    if not c:raise HTTPException(404,'Candidate not found')
    for k,v in candidate_values(x).items():setattr(c,k,v)
    c.updated_at=datetime.utcnow();db.commit();um=user_labels(db,[getattr(c,'created_by_user_id',None),getattr(c,'updated_by_user_id',None)]);return serialize_candidate(c,um)
@app.delete('/api/candidates/{cid}')
def delete_candidate(cid:int,db:Session=Depends(db)):
    c=db.get(Candidate,cid)
    if not c:raise HTTPException(404,'Candidate not found')
    code=c.candidate_code
    # Delete dependent records explicitly so deletion works reliably across SQLite/PostgreSQL
    # even when the database was created before every foreign key had ON DELETE CASCADE.
    if globals().get('cleanup_recruitment_work'): cleanup_recruitment_work(db,cid)
    jc_ids=[row[0] for row in db.query(JobCandidate.id).filter(JobCandidate.candidate_id==cid).all()]
    if jc_ids:
        db.query(Interview).filter(Interview.job_candidate_id.in_(jc_ids)).delete(synchronize_session=False)
        db.query(Offer).filter(Offer.job_candidate_id.in_(jc_ids)).delete(synchronize_session=False)
    for m in [JobCandidateSelection,JobCandidate,Activity,Employment,Document,Contract,Placement,SubmissionItem,
              CandidateSkill,CandidateEducation,Communication,Task]:
        if hasattr(m,'candidate_id'):
            db.query(m).filter(m.candidate_id==cid).delete(synchronize_session=False)
    # Any submission rows already removed above; submission logs remain as historical communication records.
    folder=Path(settings.document_root)/'Candidates'/code
    if folder.exists():shutil.rmtree(folder,ignore_errors=True)
    db.delete(c);db.commit();return {'ok':True,'deleted':code}

class ActivityIn(BaseModel):activity_type:str='Call';notes:str='';next_action:str='';next_action_date:Optional[str]=None;recruiter:str='';assigned_user_id:Optional[int]=None
@app.post('/api/candidates/{cid}/activities')
def add_activity(cid:int,x:ActivityIn,db:Session=Depends(db)):
    if not db.get(Candidate,cid):raise HTTPException(404,'Candidate not found')
    if x.next_action_date and globals().get('candidate_work_closed') and candidate_work_closed(db,cid):
        raise HTTPException(409,'Reopen recruitment work before adding a follow-up')
    if x.assigned_user_id and not db.get(User,x.assigned_user_id):raise HTTPException(422,'Assigned user was not found')
    a=Activity(candidate_id=cid,activity_type=x.activity_type,notes=x.notes,next_action=x.next_action,next_action_date=parse_date(x.next_action_date),recruiter=x.recruiter,assigned_user_id=x.assigned_user_id or actor_info().get('id'),status='Pending');db.add(a);db.commit();return {'ok':True,'id':a.id}

@app.post('/api/candidates/{cid}/documents')
async def upload_document(cid:int,file:UploadFile=File(...),category:str=Form('Other'),expiry_date:str=Form(''),db:Session=Depends(db)):
    c=db.get(Candidate,cid)
    if not c:raise HTTPException(404,'Candidate not found')
    safe=Path(file.filename or 'document').name;raw=await file.read();sha=hashlib.sha256(raw).hexdigest()
    old=db.query(Document).filter_by(candidate_id=cid,sha256=sha).first()
    if old:return {'duplicate':True,'document_id':old.id}
    folder=Path(settings.document_root)/'Candidates'/c.candidate_code/category.replace('/','_');folder.mkdir(parents=True,exist_ok=True)
    ver=(db.query(func.max(Document.version)).filter_by(candidate_id=cid,category=category).scalar() or 0)+1;dest=folder/f'v{ver}_{safe}';dest.write_bytes(raw)
    d=Document(candidate_id=cid,filename=safe,category=category,version=ver,mime_type=file.content_type or '',size=len(raw),sha256=sha,storage_path=str(dest),expiry_date=parse_date(expiry_date),uploaded_by=actor_info().get('username') or 'system');db.add(d)
    if category.lower()=='resume':
        txt=extract_text(dest)
        # keep parsed text in a private file so search can be expanded later without bloating the candidate row
        (folder/f'v{ver}_{safe}.txt').write_text(txt,encoding='utf-8')
    db.commit();return {'ok':True,'document_id':d.id,'version':ver}

@app.post('/api/documents/upload')
async def upload_generic_document(entity_type:str=Form('candidate'),entity_id:int=Form(...),file:UploadFile=File(...),category:str=Form('Other'),expiry_date:str=Form(''),db:Session=Depends(db)):
    entity_type=entity_type.strip().lower()
    allowed={'candidate':'Candidates','client':'Clients','job':'Jobs','interview':'Interviews','offer':'Offers','contract':'Contracts','placement':'Placements','company':'Company'}
    if entity_type not in allowed: raise HTTPException(400,'Unsupported entity type')
    entity_map={'candidate':Candidate,'client':Client,'job':Job,'interview':Interview,'offer':Offer,'contract':Contract,'placement':Placement,'company':CompanyProfile}
    model=entity_map[entity_type];entity=db.get(model,entity_id)
    if not entity: raise HTTPException(404,f'{entity_type.title()} not found')
    if entity_type=='candidate': key=getattr(entity,'candidate_code',f'ID-{entity_id}')
    elif entity_type=='job': key=getattr(entity,'job_code',f'ID-{entity_id}')
    elif entity_type=='client': key=getattr(entity,'name',f'ID-{entity_id}')
    else: key=f'{entity_type.title()}-{entity_id}'
    safe=Path(file.filename or 'document').name;raw=await file.read();sha=hashlib.sha256(raw).hexdigest()
    old=db.query(Document).filter_by(entity_type=entity_type,entity_id=entity_id,sha256=sha).first()
    if old:return {'duplicate':True,'document_id':old.id}
    folder=Path(settings.document_root)/allowed[entity_type]/str(key).replace('/','_')/category.replace('/','_');folder.mkdir(parents=True,exist_ok=True)
    ver=(db.query(func.max(Document.version)).filter_by(entity_type=entity_type,entity_id=entity_id,category=category).scalar() or 0)+1
    dest=folder/f'v{ver}_{safe}';dest.write_bytes(raw)
    d=Document(candidate_id=entity_id if entity_type=='candidate' else None,entity_type=entity_type,entity_id=entity_id,filename=safe,category=category,version=ver,mime_type=file.content_type or '',size=len(raw),sha256=sha,storage_path=str(dest),expiry_date=parse_date(expiry_date),uploaded_by=actor_info().get('username') or 'system')
    db.add(d);db.commit()
    txt=extract_text(dest)
    if txt: dest.with_suffix(dest.suffix+'.txt').write_text(txt,encoding='utf-8')
    return {'ok':True,'document_id':d.id,'version':ver,'entity_type':entity_type,'entity_id':entity_id}

@app.get('/api/documents/{did}/text')
def document_text(did:int,db:Session=Depends(db)):
    d=db.get(Document,did)
    if not d or not Path(d.storage_path).exists(): raise HTTPException(404,'Document not found')
    return {'id':d.id,'filename':d.filename,'text':extract_text(Path(d.storage_path))[:50000]}

class DocumentUpdateIn(BaseModel):expiry_date:Optional[str]=None;verified:Optional[bool]=None;category:Optional[str]=None
@app.put('/api/documents/{did}')
def update_document(did:int,x:DocumentUpdateIn,db:Session=Depends(db)):
    d=db.get(Document,did)
    if not d: raise HTTPException(404,'Document not found')
    if x.expiry_date is not None: d.expiry_date=parse_date(x.expiry_date)
    if x.verified is not None: d.verified=bool(x.verified)
    if x.category is not None and x.category.strip(): d.category=x.category.strip()
    db.commit();return {'ok':True}

@app.get('/api/documents')
def documents(q:str='',category:str='',candidate_id:Optional[int]=None,db:Session=Depends(db)):
    query=db.query(Document)
    if q:
        like=f'%{q}%';query=query.filter(Document.filename.ilike(like))
    if category:query=query.filter(Document.category==category)
    if candidate_id:query=query.filter(Document.candidate_id==candidate_id)
    out=[]
    for d in query.order_by(Document.created_at.desc()).limit(5000).all():
        c=db.get(Candidate,d.candidate_id) if d.candidate_id else None
        entity_name=f'{c.first_name} {c.last_name}'.strip() if c else (f'{d.entity_type}:{d.entity_id}' if d.entity_id else '')
        out.append({'id':d.id,'filename':d.filename,'category':d.category,'version':d.version,'expiry_date':str(d.expiry_date or ''),'size':d.size,'verified':d.verified,'candidate_id':d.candidate_id,'entity_type':getattr(d,'entity_type','candidate') or 'candidate','entity_id':getattr(d,'entity_id',None),'candidate':entity_name,'uploaded_by':getattr(d,'uploaded_by','') or '','created_at':d.created_at.isoformat() if d.created_at else '','created_by':user_labels(db,[getattr(d,'created_by_user_id',None)]).get(getattr(d,'created_by_user_id',None),''),'updated_by':user_labels(db,[getattr(d,'updated_by_user_id',None)]).get(getattr(d,'updated_by_user_id',None),'')})
    return out
@app.get('/api/documents/{did}/download')
def download_document(did:int,db:Session=Depends(db)):
    d=db.get(Document,did)
    if not d or not Path(d.storage_path).exists():raise HTTPException(404,'Document not found')
    # Download access is itself auditable without exposing file contents.
    audit(db,'document_download','Document',d.id,json.dumps({'filename':d.filename,'entity_type':d.entity_type,'entity_id':d.entity_id}))
    return FileResponse(d.storage_path,filename=d.filename,media_type=d.mime_type or 'application/octet-stream')
@app.delete('/api/documents/{did}')
def delete_document(did:int,db:Session=Depends(db)):
    d=db.get(Document,did)
    if not d:raise HTTPException(404,'Document not found')
    p=Path(d.storage_path);db.delete(d);db.commit();p.unlink(missing_ok=True);return {'ok':True}

class EmploymentIn(BaseModel):company:str;designation:str='';start_date:Optional[str]=None;end_date:Optional[str]=None;employment_type:str='';location:str='';ctc:Optional[float]=None;reason_leaving:str=''
@app.get('/api/candidates/{cid}/employment-history')
def get_employment_history(cid:int,db:Session=Depends(db)):
    if not db.get(Candidate,cid): raise HTTPException(404,'Candidate not found')
    return [{'id':e.id,'candidate_id':e.candidate_id,'company':e.company or '','designation':e.designation or '','start_date':str(e.start_date or ''),'end_date':str(e.end_date or ''),'employment_type':e.employment_type or '','location':e.location or '','ctc':e.ctc,'reason_leaving':e.reason_leaving or ''} for e in db.query(Employment).filter_by(candidate_id=cid).order_by(Employment.start_date.desc()).all()]
@app.post('/api/candidates/{cid}/employment-history')
def create_employment(cid:int,x:EmploymentIn,db:Session=Depends(db)):
    if not db.get(Candidate,cid): raise HTTPException(404,'Candidate not found')
    d=x.model_dump();d['candidate_id']=cid;d['start_date']=parse_date(x.start_date);d['end_date']=parse_date(x.end_date);e=Employment(**d);db.add(e);db.commit();return {'ok':True,'id':e.id}
@app.put('/api/employment-history/{eid}')
def update_employment(eid:int,x:EmploymentIn,db:Session=Depends(db)):
    e=db.get(Employment,eid)
    if not e: raise HTTPException(404,'Employment record not found')
    d=x.model_dump();d['start_date']=parse_date(x.start_date);d['end_date']=parse_date(x.end_date)
    for k,v in d.items():setattr(e,k,v)
    db.commit();return {'ok':True}
@app.delete('/api/employment-history/{eid}')
def delete_employment(eid:int,db:Session=Depends(db)):
    e=db.get(Employment,eid)
    if not e: raise HTTPException(404,'Employment record not found')
    db.delete(e);db.commit();return {'ok':True}

class ClientIn(BaseModel):name:str;industry:str='';website:str='';address:str='';city:str='';state:str='';country:str='India';account_manager:str='';payment_terms:str='';status:str='Active';remarks:str=''
@app.get('/api/clients')
def clients(q:str='',db:Session=Depends(db)):
    query=db.query(Client)
    if q:query=query.filter(Client.name.ilike(f'%{q}%'))
    rows=query.order_by(Client.name).all();um=user_labels(db,[getattr(c,'created_by_user_id',None) for c in rows]+[getattr(c,'updated_by_user_id',None) for c in rows]);return [{'id':c.id,'name':c.name,'industry':c.industry or '','website':c.website or '','address':c.address or '','city':c.city or '','state':c.state or '','country':c.country or '','account_manager':c.account_manager or '','payment_terms':c.payment_terms or '','status':c.status,'contacts':db.query(ClientContact).filter_by(client_id=c.id).count(),'jobs':db.query(Job).filter_by(client_id=c.id).count(),'remarks':c.remarks or '','created_at':c.created_at.isoformat() if c.created_at else '','updated_at':c.updated_at.isoformat() if getattr(c,'updated_at',None) else '','created_by':um.get(getattr(c,'created_by_user_id',None),''),'updated_by':um.get(getattr(c,'updated_by_user_id',None),'')} for c in rows]
@app.post('/api/clients')
def create_client(x:ClientIn,db:Session=Depends(db)):
    c=Client(**x.model_dump());db.add(c);db.commit();db.refresh(c);return {'id':c.id,'name':c.name}
@app.put('/api/clients/{cid}')
def update_client(cid:int,x:ClientIn,db:Session=Depends(db)):
    c=db.get(Client,cid)
    if not c:raise HTTPException(404,'Client not found')
    for k,v in x.model_dump().items():setattr(c,k,v)
    db.commit();return {'ok':True}
@app.delete('/api/clients/{cid}')
def delete_client(cid:int,db:Session=Depends(db)):
    c=db.get(Client,cid)
    if not c:raise HTTPException(404,'Client not found')
    job_ids=[row[0] for row in db.query(Job.id).filter(Job.client_id==cid).all()]
    if job_ids:
        jc_ids=[row[0] for row in db.query(JobCandidate.id).filter(JobCandidate.job_id.in_(job_ids)).all()]
        if jc_ids:
            db.query(Interview).filter(Interview.job_candidate_id.in_(jc_ids)).delete(synchronize_session=False)
            db.query(Offer).filter(Offer.job_candidate_id.in_(jc_ids)).delete(synchronize_session=False)
        for m in [JobCandidateSelection,JobCandidate,Activity,Contract,Placement,SubmissionItem,SubmissionLog]:
            if hasattr(m,'job_id'): db.query(m).filter(m.job_id.in_(job_ids)).delete(synchronize_session=False)
        # Contract/placement are additionally linked to client directly.
        db.query(Contract).filter(Contract.client_id==cid).delete(synchronize_session=False)
        db.query(Placement).filter(Placement.client_id==cid).delete(synchronize_session=False)
        db.query(Job).filter(Job.id.in_(job_ids)).delete(synchronize_session=False)
    db.query(ClientContact).filter(ClientContact.client_id==cid).delete(synchronize_session=False)
    db.query(Document).filter(Document.entity_type=='client',Document.entity_id==cid).delete(synchronize_session=False)
    db.delete(c);db.commit();return {'ok':True}
class ContactIn(BaseModel):name:str;designation:str='';email:str='';phone:str='';contact_type:str='HR';notes:str=''
@app.post('/api/clients/{cid}/contacts')
def add_contact(cid:int,x:ContactIn,db:Session=Depends(db)):
    if not db.get(Client,cid):raise HTTPException(404,'Client not found')
    c=ClientContact(client_id=cid,**x.model_dump());db.add(c);db.commit();return {'ok':True,'id':c.id}

class JobIn(BaseModel):client_id:Optional[int]=None;title:str;department:str='';location:str='';work_mode:str='Hybrid';min_experience:Optional[float]=None;max_experience:Optional[float]=None;required_skills:str='';preferred_skills:str='';min_ctc:Optional[float]=None;max_ctc:Optional[float]=None;openings:int=1;open_date:Optional[str]=None;target_closure:Optional[str]=None;employment_type:str='Permanent';contract_duration:str='';notice_requirement:Optional[int]=None;recruiter:str='';priority:str='Medium';status:str='Open';description:str='';remarks:str='';sla_submission_hours:Optional[int]=24;sla_feedback_hours:Optional[int]=24;branch_id:Optional[int]=None;department_id:Optional[int]=None
def job_values(x):
    d=x.model_dump();d['open_date']=parse_date(d['open_date']);d['target_closure']=parse_date(d['target_closure']);return d
@app.get('/api/jobs')
def jobs(status:str='',q:str='',db:Session=Depends(db)):
    query=db.query(Job)
    if status:query=query.filter(Job.status==status)
    if q:query=query.filter(or_(Job.title.ilike(f'%{q}%'),Job.job_code.ilike(f'%{q}%')))
    rows=query.order_by(Job.created_at.desc()).all();um=user_labels(db,[getattr(j,'created_by_user_id',None) for j in rows]+[getattr(j,'updated_by_user_id',None) for j in rows]);return [{'id':j.id,'job_code':j.job_code,'client_id':j.client_id,'client':db.get(Client,j.client_id).name if db.get(Client,j.client_id) else '','title':j.title,'location':j.location or '','work_mode':j.work_mode or '','min_experience':j.min_experience,'max_experience':j.max_experience,'openings':j.openings,'target_closure':str(j.target_closure or ''),'employment_type':j.employment_type or '','recruiter':j.recruiter or '','priority':j.priority,'status':j.status,'required_skills':j.required_skills or '','created_at':j.created_at.isoformat() if j.created_at else '','updated_at':j.updated_at.isoformat() if getattr(j,'updated_at',None) else '','created_by':um.get(getattr(j,'created_by_user_id',None),''),'updated_by':um.get(getattr(j,'updated_by_user_id',None),'')} for j in rows]
@app.post('/api/jobs')
def create_job(x:JobIn,db:Session=Depends(db)):
    if x.client_id is not None and not db.get(Client,x.client_id):raise HTTPException(400,'Invalid client')
    j=Job(job_code=job_code(db),**job_values(x));db.add(j);db.commit();db.refresh(j);return {'id':j.id,'job_code':j.job_code}
@app.put('/api/jobs/{jid}')
def update_job(jid:int,x:JobIn,db:Session=Depends(db)):
    j=db.get(Job,jid)
    if not j:raise HTTPException(404,'Job not found')
    for k,v in job_values(x).items():setattr(j,k,v)
    db.commit();return {'ok':True}
@app.delete('/api/jobs/{jid}')
def delete_job(jid:int,db:Session=Depends(db)):
    j=db.get(Job,jid)
    if not j:raise HTTPException(404,'Job not found')
    jc_ids=[row[0] for row in db.query(JobCandidate.id).filter(JobCandidate.job_id==jid).all()]
    if jc_ids:
        db.query(Interview).filter(Interview.job_candidate_id.in_(jc_ids)).delete(synchronize_session=False)
        db.query(Offer).filter(Offer.job_candidate_id.in_(jc_ids)).delete(synchronize_session=False)
    for m,field in [(JobCandidateSelection,'job_id'),(JobCandidate,'job_id'),(Activity,'job_id'),(Contract,'job_id'),(Placement,'job_id'),(SubmissionItem,'job_id'),(SubmissionLog,'job_id')]:
        db.query(m).filter(getattr(m,field)==jid).delete(synchronize_session=False)
    db.query(Document).filter(Document.entity_type=='job',Document.entity_id==jid).delete(synchronize_session=False)
    db.query(Task).filter(Task.entity_type=='job',Task.entity_id==jid).delete(synchronize_session=False)
    db.query(Communication).filter(Communication.job_id==jid).delete(synchronize_session=False)
    db.delete(j);db.commit();return {'ok':True}

class JobCandidateIn(BaseModel):
    candidate_id:int;stage:str='Sourced';feedback:str='';rejection_reason:str='';flag:str='';shortlisted:bool=False;do_not_submit:bool=False;submitted_by:str='';client_response:str=''
class SelectionIn(BaseModel):
    candidate_id:int;flag:str='';shortlisted:bool=False;do_not_submit:bool=False;notes:str=''
class SubmissionEmailIn(BaseModel):
    contact_ids:list[int]=[];to_emails:list[str]=[];cc_emails:list[str]=[];candidate_ids:list[int]=[];subject:str;body:str;attach_resumes:bool=True

def _selection_map(db:Session,jid:int):
    return {x.candidate_id:x for x in db.query(JobCandidateSelection).filter_by(job_id=jid).all()}
def _linked_map(db:Session,jid:int):
    return {x.candidate_id:x for x in db.query(JobCandidate).filter_by(job_id=jid).all()}

@app.get('/api/jobs/{jid}')
def get_job(jid:int,db:Session=Depends(db)):
    j=db.get(Job,jid)
    if not j: raise HTTPException(404,'Job not found')
    client=db.get(Client,j.client_id) if j.client_id else None
    return {'id':j.id,'job_code':j.job_code,'client_id':j.client_id,'client':client.name if client else '','title':j.title,'department':j.department or '','location':j.location or '','work_mode':j.work_mode or '', 'min_experience':j.min_experience,'max_experience':j.max_experience,'required_skills':j.required_skills or '','preferred_skills':j.preferred_skills or '','min_ctc':j.min_ctc,'max_ctc':j.max_ctc,'openings':j.openings,'open_date':str(j.open_date or ''),'target_closure':str(j.target_closure or ''),'employment_type':j.employment_type or '','contract_duration':j.contract_duration or '','notice_requirement':j.notice_requirement,'recruiter':j.recruiter or '','priority':j.priority,'status':j.status,'description':j.description or '','remarks':j.remarks or '','sla_submission_hours':j.sla_submission_hours,'sla_feedback_hours':j.sla_feedback_hours,'branch_id':j.branch_id,'department_id':j.department_id,'created_by':user_labels(db,[getattr(j,'created_by_user_id',None)]).get(getattr(j,'created_by_user_id',None),'system'),'updated_by':user_labels(db,[getattr(j,'updated_by_user_id',None)]).get(getattr(j,'updated_by_user_id',None),'system'),'updated_at':j.updated_at.isoformat() if getattr(j,'updated_at',None) else ''}

@app.get('/api/clients/{cid}/contacts')
def client_contacts(cid:int,db:Session=Depends(db)):
    if not db.get(Client,cid): raise HTTPException(404,'Client not found')
    return [{'id':c.id,'name':c.name or '','designation':c.designation or '','email':c.email or '','phone':c.phone or '','contact_type':c.contact_type or '','notes':c.notes or ''} for c in db.query(ClientContact).filter_by(client_id=cid).order_by(ClientContact.name).all()]

@app.get('/api/jobs/{jid}/submissions')
def job_submissions(jid:int,db:Session=Depends(db)):
    if not db.get(Job,jid): raise HTTPException(404,'Job not found')
    logs=[]
    for x in db.query(SubmissionLog).filter_by(job_id=jid).order_by(SubmissionLog.created_at.desc()).limit(100).all():
        items=[]
        for it in db.query(SubmissionItem).filter_by(submission_id=x.id).all():
            c=db.get(Candidate,it.candidate_id);items.append({'candidate_id':it.candidate_id,'candidate':serialize_candidate(c)['name'] if c else ''})
        logs.append({'id':x.id,'to':x.recipient_to or '','cc':x.recipient_cc or '','subject':x.subject,'status':x.status,'error':x.error or '','sent_at':x.sent_at.isoformat() if x.sent_at else '','created_at':x.created_at.isoformat(),'candidates':items})
    return logs

@app.post('/api/jobs/{jid}/candidate-selection')
def save_candidate_selection(jid:int,x:SelectionIn,db:Session=Depends(db)):
    if not db.get(Job,jid) or not db.get(Candidate,x.candidate_id): raise HTTPException(400,'Invalid job/candidate')
    m=db.query(JobCandidateSelection).filter_by(job_id=jid,candidate_id=x.candidate_id).first()
    if not m:
        m=JobCandidateSelection(job_id=jid,candidate_id=x.candidate_id);db.add(m)
    m.flag=x.flag.strip();m.shortlisted=bool(x.shortlisted);m.do_not_submit=bool(x.do_not_submit);m.notes=x.notes or '';m.updated_at=datetime.utcnow()
    jc=db.query(JobCandidate).filter_by(job_id=jid,candidate_id=x.candidate_id).first()
    if jc:
        jc.flag=m.flag;jc.shortlisted=m.shortlisted;jc.do_not_submit=m.do_not_submit
    db.commit()
    return {'ok':True,'candidate_id':x.candidate_id,'flag':m.flag,'shortlisted':m.shortlisted,'do_not_submit':m.do_not_submit}

@app.post('/api/jobs/{jid}/candidates')
def add_job_candidate(jid:int,x:JobCandidateIn,db:Session=Depends(db)):
    if not db.get(Job,jid) or not db.get(Candidate,x.candidate_id):raise HTTPException(400,'Invalid job/candidate')
    if globals().get('candidate_work_closed') and candidate_work_closed(db,x.candidate_id):
        raise HTTPException(409,'Reopen recruitment work before linking another job')
    if db.query(JobCandidate).filter_by(job_id=jid,candidate_id=x.candidate_id).first():raise HTTPException(409,'Candidate already linked')
    m=db.query(JobCandidateSelection).filter_by(job_id=jid,candidate_id=x.candidate_id).first()
    jc=JobCandidate(job_id=jid,**x.model_dump())
    if m:
        jc.flag=m.flag;jc.shortlisted=m.shortlisted;jc.do_not_submit=m.do_not_submit
    db.add(jc);db.commit();return {'ok':True,'id':jc.id}

def compute_matching_candidates(db:Session,j:Job,q='',location='',employment_type='',availability='',status='',experience_min=None,experience_max=None,notice_max=None,ctc_max=None,include_linked=False,limit=500,use_job_defaults=True,enforce_criteria=True):
    linked=_linked_map(db,j.id); selections=_selection_map(db,j.id)
    linked_ids=set(linked)
    qy=db.query(Candidate)
    loc=(location or (j.location if use_job_defaults else '') or '').strip();et=employment_type or '';av=availability or '';st=status or ''
    emin=experience_min if experience_min is not None else (j.min_experience if use_job_defaults else None);emax=experience_max if experience_max is not None else (j.max_experience if use_job_defaults else None);nmax=notice_max if notice_max is not None else (j.notice_requirement if use_job_defaults else None);cmax=ctc_max if ctc_max is not None else (j.max_ctc if use_job_defaults else None)
    if st: qy=qy.filter(Candidate.status==st)
    else: qy=qy.filter(Candidate.status.notin_(['Archived','Rejected','Do Not Contact']))
    if et: qy=qy.filter(Candidate.employment_type==et)
    if av: qy=qy.filter(Candidate.availability==av)
    if loc and enforce_criteria:
        like=f'%{loc}%'; qy=qy.filter(or_(Candidate.city.ilike(like),Candidate.state.ilike(like),Candidate.address.ilike(like),Candidate.preferred_location.ilike(like)))
    if enforce_criteria and emin is not None: qy=qy.filter(or_(Candidate.total_experience.is_(None),Candidate.total_experience>=emin))
    if enforce_criteria and emax is not None: qy=qy.filter(or_(Candidate.total_experience.is_(None),Candidate.total_experience<=emax))
    if enforce_criteria and nmax is not None: qy=qy.filter(or_(Candidate.notice_period.is_(None),Candidate.notice_period<=nmax))
    if enforce_criteria and cmax is not None: qy=qy.filter(or_(Candidate.current_ctc.is_(None),Candidate.current_ctc<=cmax))
    if q:
        like=f'%{q}%'; qy=qy.filter(or_(Candidate.first_name.ilike(like),Candidate.last_name.ilike(like),Candidate.phone.ilike(like),Candidate.email.ilike(like),Candidate.current_company.ilike(like),Candidate.designation.ilike(like),Candidate.tags.ilike(like),Candidate.remarks.ilike(like)))
    if not include_linked and linked_ids: qy=qy.filter(~Candidate.id.in_(linked_ids))
    candidates=qy.order_by(Candidate.updated_at.desc()).limit(min(max(limit*3,100),3000)).all()
    required=[x.strip().lower() for x in (j.required_skills or '').replace(';',',').split(',') if x.strip()]
    preferred=[x.strip().lower() for x in (j.preferred_skills or '').replace(';',',').split(',') if x.strip()]
    out=[]
    for c in candidates:
        hay=' '.join([c.tags or '',c.designation or '',c.current_company or '',c.remarks or '']+[x.skill for x in db.query(CandidateSkill).filter_by(candidate_id=c.id).all()]).lower()
        try:
            docs=db.query(Document).filter_by(candidate_id=c.id,category='Resume').order_by(Document.version.desc()).limit(1).all()
            if docs:
                tp=Path(docs[0].storage_path).with_suffix(Path(docs[0].storage_path).suffix+'.txt')
                if tp.exists(): hay += ' '+tp.read_text(encoding='utf-8',errors='ignore').lower()[:100000]
        except Exception: pass
        req_hits=[x for x in required if x in hay];pref_hits=[x for x in preferred if x in hay]
        if not enforce_criteria and required and not req_hits and c.id not in linked_ids: continue
        score=55*len(req_hits)/len(required) if required else 55
        score += 10*len(pref_hits)/len(preferred) if preferred else 10
        if emin is not None and c.total_experience is not None: score += 15
        elif emin is None and emax is None: score += 15
        if loc and ((c.city and loc.lower() in c.city.lower()) or (c.state and loc.lower() in c.state.lower())): score += 10
        elif not loc: score += 10
        if nmax is not None and c.notice_period is not None and c.notice_period<=nmax: score += 10
        elif nmax is None: score += 10
        if cmax is not None and c.current_ctc is not None and c.current_ctc<=cmax: score += 10
        elif cmax is None: score += 10
        score=min(100,round(score,1));reasons=[]
        unmatched=[x for x in required if x not in req_hits]
        if req_hits: reasons.append('Skills: '+', '.join(req_hits))
        if required and not req_hits: reasons.append('Required skills not found in profile/resume')
        if loc: reasons.append('Location: '+(c.city or c.state or 'not specified'))
        if emin is not None or emax is not None: reasons.append(f'Experience: {c.total_experience if c.total_experience is not None else "not specified"}')
        if nmax is not None: reasons.append(f'Notice: {c.notice_period if c.notice_period is not None else "not specified"}')
        m=selections.get(c.id);jc=linked.get(c.id);flag=(jc.flag if jc else None) or (m.flag if m else '')
        shortlisted=bool((jc.shortlisted if jc else False) or (m.shortlisted if m else False));dn=bool((jc.do_not_submit if jc else False) or (m.do_not_submit if m else False))
        out.append({**serialize_candidate(c),'match_score':score,'matched_skills':req_hits,'preferred_skills':pref_hits,'unmatched_skills':unmatched,'match_reason':' • '.join(reasons),'already_linked':c.id in linked_ids,'flag':flag,'shortlisted':shortlisted,'do_not_submit':dn,'pipeline_stage':jc.stage if jc else '','client_response':jc.client_response if jc else ''})
    out.sort(key=lambda x:(x['match_score'],x.get('updated_at','')),reverse=True)
    return out[:limit]

@app.get('/api/jobs/{jid}/matching-candidates')
def matching_candidates(jid:int,q:str='',location:str='',employment_type:str='',availability:str='',status:str='',experience_min:Optional[float]=None,experience_max:Optional[float]=None,notice_max:Optional[int]=None,ctc_max:Optional[float]=None,include_linked:bool=False,manual:bool=False,partial:bool=True,limit:int=500,db:Session=Depends(db)):
    j=db.get(Job,jid)
    if not j: raise HTTPException(404,'Job not found')
    return compute_matching_candidates(db,j,q,location,employment_type,availability,status,experience_min,experience_max,notice_max,ctc_max,include_linked,limit,True,not partial)

@app.get('/api/jobs/{jid}/matching-candidates.xlsx')
def export_job_matches_xlsx(jid:int, q:str='',location:str='',employment_type:str='',availability:str='',status:str='',experience_min:Optional[float]=None,experience_max:Optional[float]=None,notice_max:Optional[int]=None,ctc_max:Optional[float]=None,include_linked:bool=True,candidate_ids:str='',view:str='all',db:Session=Depends(db)):
    j=db.get(Job,jid)
    if not j: raise HTTPException(404,'Job not found')
    rows=compute_matching_candidates(db,j,q,location,employment_type,availability,status,experience_min,experience_max,notice_max,ctc_max,include_linked,2000)
    ids={int(x) for x in candidate_ids.split(',') if x.strip().isdigit()}
    if ids: rows=[r for r in rows if r['id'] in ids]
    if view=='flagged': rows=[r for r in rows if r.get('flag')]
    elif view=='shortlisted': rows=[r for r in rows if r.get('shortlisted')]
    df=pd.DataFrame([{'Candidate Code':r['candidate_code'],'Candidate Name':r['name'],'Experience':r['experience'],'Relevant Experience':r['relevant_experience'],'Location':r['city'],'Current Company':r['company'],'Designation':r['designation'],'Notice Days':r['notice_period'],'Current CTC LPA':r['current_ctc'],'Expected CTC LPA':r['expected_ctc'],'Availability':r['availability'],'Match %':r['match_score'],'Matched Skills':', '.join(r['matched_skills']),'Flag':r['flag'],'Shortlisted':'Yes' if r['shortlisted'] else 'No','Do Not Submit':'Yes' if r['do_not_submit'] else 'No','Pipeline Stage':r['pipeline_stage'],'Client Response':r['client_response'],'Match Reason':r['match_reason']} for r in rows])
    bio=io.BytesIO()
    with pd.ExcelWriter(bio,engine='openpyxl') as writer:
        df.to_excel(writer,index=False,sheet_name='Suitable Candidates');pd.DataFrame([{'Job':j.title,'Job Code':j.job_code,'Client':db.get(Client,j.client_id).name if j.client_id else '','Generated':datetime.now().isoformat(),'Records':len(df)}]).to_excel(writer,index=False,sheet_name='Summary')
    bio.seek(0);return StreamingResponse(bio,media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',headers={'Content-Disposition':f'attachment; filename={j.job_code}_Suitable_Candidates.xlsx'})

@app.get('/api/jobs/{jid}/matching-candidates.csv')
def export_job_matches_csv(jid:int, q:str='',location:str='',employment_type:str='',availability:str='',status:str='',experience_min:Optional[float]=None,experience_max:Optional[float]=None,notice_max:Optional[int]=None,ctc_max:Optional[float]=None,include_linked:bool=True,candidate_ids:str='',view:str='all',db:Session=Depends(db)):
    j=db.get(Job,jid)
    if not j: raise HTTPException(404,'Job not found')
    rows=compute_matching_candidates(db,j,q,location,employment_type,availability,status,experience_min,experience_max,notice_max,ctc_max,include_linked,2000)
    ids={int(x) for x in candidate_ids.split(',') if x.strip().isdigit()}
    if ids: rows=[r for r in rows if r['id'] in ids]
    if view=='flagged': rows=[r for r in rows if r.get('flag')]
    elif view=='shortlisted': rows=[r for r in rows if r.get('shortlisted')]
    df=pd.DataFrame([{'Candidate Code':r['candidate_code'],'Candidate Name':r['name'],'Experience':r['experience'],'Location':r['city'],'Company':r['company'],'Designation':r['designation'],'Notice Days':r['notice_period'],'Current CTC LPA':r['current_ctc'],'Match %':r['match_score'],'Matched Skills':', '.join(r['matched_skills']),'Flag':r['flag'],'Shortlisted':'Yes' if r['shortlisted'] else 'No','Do Not Submit':'Yes' if r['do_not_submit'] else 'No','Pipeline Stage':r['pipeline_stage'],'Client Response':r['client_response']} for r in rows])
    bio=io.StringIO();df.to_csv(bio,index=False);return StreamingResponse(iter([bio.getvalue()]),media_type='text/csv',headers={'Content-Disposition':f'attachment; filename={j.job_code}_Suitable_Candidates.csv'})

@app.post('/api/jobs/{jid}/submission-pack')
def submission_pack(jid:int, x:dict, db:Session=Depends(db)):
    j=db.get(Job,jid)
    if not j: raise HTTPException(404,'Job not found')
    ids=[int(v) for v in (x.get('candidate_ids') or [])]
    candidates=[db.get(Candidate,i) for i in ids];candidates=[c for c in candidates if c and not c.do_not_contact]
    if not candidates: raise HTTPException(400,'No valid candidates selected')
    tmp=io.BytesIO()
    with zipfile.ZipFile(tmp,'w',zipfile.ZIP_DEFLATED) as z:
        summary=pd.DataFrame([{'Candidate Code':c.candidate_code,'Candidate Name':f'{c.first_name or ""} {c.last_name or ""}'.strip(),'Experience':c.total_experience,'Relevant Experience':c.relevant_experience,'Location':c.city or '','Current Company':c.current_company or '','Designation':c.designation or '','Notice Days':c.notice_period,'Availability':c.availability or ''} for c in candidates])
        bio=io.BytesIO();summary.to_excel(bio,index=False);z.writestr('Candidate_Summary.xlsx',bio.getvalue())
        for c in candidates:
            d=db.query(Document).filter_by(candidate_id=c.id,category='Resume').order_by(Document.version.desc()).first()
            if d and Path(d.storage_path).exists():z.write(d.storage_path,f'Resumes/{c.candidate_code}_{Path(d.filename).name}')
    tmp.seek(0);return StreamingResponse(tmp,media_type='application/zip',headers={'Content-Disposition':f'attachment; filename={j.job_code}_Submission_Pack.zip'})

@app.post('/api/jobs/{jid}/submissions/email')
def send_job_submission_email(jid:int,x:SubmissionEmailIn,db:Session=Depends(db)):
    j=db.get(Job,jid)
    if not j: raise HTTPException(404,'Job not found')
    emails=[]
    for cid in x.contact_ids:
        c=db.get(ClientContact,cid)
        if c and c.client_id==j.client_id and c.email: emails.append(c.email.strip())
    emails += [e.strip() for e in x.to_emails if e.strip()]
    cc=[e.strip() for e in x.cc_emails if e.strip()]
    emails=list(dict.fromkeys(emails));cc=list(dict.fromkeys(cc))
    if not emails: raise HTTPException(400,'Select at least one requirement user/contact with an email address')
    candidates=[]
    blocked=[]
    for cid in x.candidate_ids:
        c=db.get(Candidate,cid)
        if not c: continue
        m=db.query(JobCandidateSelection).filter_by(job_id=jid,candidate_id=cid).first();jc=db.query(JobCandidate).filter_by(job_id=jid,candidate_id=cid).first()
        if c.do_not_contact or (m and m.do_not_submit) or (jc and jc.do_not_submit) or (globals().get('candidate_work_closed') and candidate_work_closed(db,cid)): blocked.append(c)
        else: candidates.append(c)
    if not candidates: raise HTTPException(400,'No submit-ready candidates selected')
    body_lines=[x.body.strip(),'\nCandidate Summary:\n']
    html=[f'<p>{esc_html(x.body).replace(chr(10),"<br>")}</p><hr><table border="1" cellpadding="6" cellspacing="0" style="border-collapse:collapse"><tr><th>Candidate</th><th>Experience</th><th>Location</th><th>Designation</th><th>Notice</th><th>Availability</th></tr>']
    for c in candidates:
        name=f'{c.first_name or ""} {c.last_name or ""}'.strip();body_lines.append(f'- {name}: {c.total_experience or "-"} yrs | {c.city or "-"} | {c.designation or "-"} | Notice {c.notice_period if c.notice_period is not None else "-"} days')
        html.append(f'<tr><td>{esc_html(name)}</td><td>{c.total_experience if c.total_experience is not None else "-"}</td><td>{esc_html(c.city or "-")}</td><td>{esc_html(c.designation or "-")}</td><td>{c.notice_period if c.notice_period is not None else "-"}</td><td>{esc_html(c.availability or "-")}</td></tr>')
    html.append('</table>')
    cp=company_profile_row(db)
    signature=(cp.email_signature or '').strip()
    footer=(cp.footer_text or '').strip()
    display_name=(cp.display_name or cp.legal_name or settings.company_name or 'RecruitIQ').strip()
    if signature:
        body_lines.extend(['', signature])
        html.append('<hr><div>'+esc_html(signature).replace(chr(10),'<br>')+'</div>')
    elif display_name:
        body_lines.extend(['', display_name])
        html.append('<hr><div>'+esc_html(display_name)+'</div>')
    if footer:
        body_lines.extend(['', footer])
        html.append('<div>'+esc_html(footer).replace(chr(10),'<br>')+'</div>')
    html_body=''.join(html)
    msg=EmailMessage();msg['Subject']=x.subject;msg['From']=settings.smtp_from_email or settings.smtp_username;msg['To']=', '.join(emails)
    if cc: msg['Cc']=', '.join(cc)
    msg.set_content('\n'.join(body_lines));msg.add_alternative(html_body,'html')
    attachments=[]
    if x.attach_resumes:
        for c in candidates:
            d=db.query(Document).filter_by(candidate_id=c.id,category='Resume').order_by(Document.version.desc()).first()
            if d and Path(d.storage_path).exists():
                data=Path(d.storage_path).read_bytes();mime=(d.mime_type or 'application/octet-stream').split('/');msg.add_attachment(data,maintype=mime[0],subtype=mime[1] if len(mime)>1 else 'octet-stream',filename=f'{c.candidate_code}_{d.filename}');attachments.append(d.filename)
    log=SubmissionLog(job_id=jid,recipient_to=', '.join(emails),recipient_cc=', '.join(cc),subject=x.subject,body=x.body,status='Pending',created_by='web');db.add(log);db.flush()
    for c in candidates: db.add(SubmissionItem(submission_id=log.id,job_id=jid,candidate_id=c.id))
    db.commit()
    try:
        if not settings.smtp_enabled or not settings.smtp_host or not settings.smtp_from_email:
            raise RuntimeError('SMTP email is not configured. Configure SMTP in Settings before sending.')
        if settings.smtp_use_ssl:
            with smtplib.SMTP_SSL(settings.smtp_host,settings.smtp_port,timeout=20) as smtp:
                if settings.smtp_username: smtp.login(settings.smtp_username,settings.smtp_password)
                smtp.send_message(msg)
        else:
            with smtplib.SMTP(settings.smtp_host,settings.smtp_port,timeout=20) as smtp:
                smtp.ehlo()
                if settings.smtp_use_tls: smtp.starttls();smtp.ehlo()
                if settings.smtp_username: smtp.login(settings.smtp_username,settings.smtp_password)
                smtp.send_message(msg)
        log.status='Sent';log.sent_at=datetime.utcnow();db.commit()
        for c in candidates:
            jc=db.query(JobCandidate).filter_by(job_id=jid,candidate_id=c.id).first()
            if not jc: jc=JobCandidate(job_id=jid,candidate_id=c.id,stage='Submitted');db.add(jc)
            jc.stage='Submitted';jc.submitted_at=datetime.utcnow();jc.submitted_by='web';
            due_at=(datetime.utcnow()+timedelta(hours=(j.sla_feedback_hours or 24))).date()
            db.add(Activity(candidate_id=c.id,job_id=jid,activity_type='Client Submission',notes=f'Submitted for {j.title}',next_action='Client feedback',next_action_date=due_at,recruiter=j.recruiter or ''))
        db.commit();return {'ok':True,'submission_id':log.id,'sent_to':emails,'cc':cc,'candidates_sent':len(candidates),'blocked':[f'{c.first_name or ""} {c.last_name or ""}'.strip() for c in blocked],'attachments':attachments}
    except Exception as e:
        log.status='Failed';log.error=str(e);db.commit();raise HTTPException(400,str(e))

def esc_html(v):
    import html
    return html.escape(str(v or ''))

@app.get('/api/jobs/{jid}/candidates')
def job_candidates(jid:int,db:Session=Depends(db)):
    out=[]
    for jc in db.query(JobCandidate).filter_by(job_id=jid).all():
        c=db.get(Candidate,jc.candidate_id);out.append({'id':jc.id,'candidate_id':jc.candidate_id,'candidate':serialize_candidate(c)['name'] if c else '','stage':jc.stage,'feedback':jc.feedback or '','submitted_at':jc.submitted_at.isoformat(),'flag':jc.flag or '','shortlisted':bool(jc.shortlisted),'do_not_submit':bool(jc.do_not_submit),'client_response':jc.client_response or ''})
    return out
@app.get('/api/candidate-tracker')
def candidate_tracker(q:str='',db:Session=Depends(db)):
    """Tracked pipeline entries plus potential skill matches across open requirements."""
    links={(x.job_id,x.candidate_id):x for x in db.query(JobCandidate).all()}
    selections={(x.job_id,x.candidate_id):x for x in db.query(JobCandidateSelection).all()}
    rows=[]
    for job in db.query(Job).filter(Job.status=='Open').all():
        matches=compute_matching_candidates(db,job,include_linked=True,limit=10000,use_job_defaults=True,enforce_criteria=False)
        for match in matches:
            jid,cid=job.id,match['id']; candidate=db.get(Candidate,cid)
            link=links.get((jid,cid)); selection=selections.get((jid,cid))
            if not (link or selection or match['match_score']>0): continue
            client=db.get(Client,job.client_id) if job.client_id else None
            interviews=db.query(Interview).filter_by(job_candidate_id=link.id).order_by(Interview.scheduled_at.desc()).all() if link else []
            upcoming=next((x for x in interviews if x.status in {'Scheduled','Rescheduled','Feedback Pending'}),None)
            row={'candidate_id':cid,'candidate':serialize_candidate(candidate)['name'],'candidate_code':candidate.candidate_code,
                 'job_id':jid,'job_code':job.job_code,'job':job.title,'client':client.name if client else '',
                 'eligible':not bool((selection or link) and getattr(selection or link,'do_not_submit',False)) and not (globals().get('candidate_work_closed') and candidate_work_closed(db,cid)),
                 'flag':getattr(selection or link,'flag','') or '', 'shortlisted':bool(getattr(selection or link,'shortlisted',False)),
                 'stage':link.stage if link else 'Potential match — not submitted',
                 'submitted_at':link.submitted_at.isoformat() if link and link.submitted_at else '',
                 'interview_status':upcoming.status if upcoming else '','interview_at':upcoming.scheduled_at.isoformat() if upcoming and upcoming.scheduled_at else '',
                 'interview_id':upcoming.id if upcoming else None,'job_candidate_id':link.id if link else None,'match_score':match['match_score'],
                 'matched_skills':match['matched_skills'],'unmatched_skills':match['unmatched_skills'],
                 'match_reason':match['match_reason'],'potential':not bool(link)}
            searchable=' '.join(str(row.get(k,'')).lower() for k in ('candidate','candidate_code','job','job_code','client','stage','flag','matched_skills','unmatched_skills'))
            if not q or q.lower() in searchable: rows.append(row)
    return sorted(rows,key=lambda x:(x['candidate'].lower(),-x['match_score'],x['job'].lower()))

@app.put('/api/job-candidates/{jcid}')
def update_job_candidate(jcid:int,x:JobCandidateIn,db:Session=Depends(db)):
    jc=db.get(JobCandidate,jcid)
    if not jc:raise HTTPException(404,'Link not found')
    for k,v in x.model_dump().items():setattr(jc,k,v)
    db.commit();return {'ok':True}

class InterviewIn(BaseModel):job_candidate_id:int;scheduled_at:str;round:str='Interview';interviewer:str='';meeting_link:str='';mode:str='Online';location:str='';score:Optional[float]=None;client_feedback:str='';candidate_feedback:str='';notes:str='';status:str='Scheduled';feedback:str='' 
@app.get('/api/interviews')
def interviews(db:Session=Depends(db)):
    out=[]
    for i in db.query(Interview).order_by(Interview.scheduled_at.desc()).limit(2000).all():
        jc=db.get(JobCandidate,i.job_candidate_id);c=db.get(Candidate,jc.candidate_id) if jc else None;j=db.get(Job,jc.job_id) if jc else None;cl=db.get(Client,j.client_id) if j and j.client_id else None
        out.append({'id':i.id,'job_candidate_id':i.job_candidate_id,'candidate_id':c.id if c else None,'candidate':serialize_candidate(c)['name'] if c else '','job_id':j.id if j else None,'job':j.title if j else '','job_code':j.job_code if j else '','client_id':cl.id if cl else None,'company':cl.name if cl else '','scheduled_at':i.scheduled_at.isoformat() if i.scheduled_at else '','round':i.round or '','interviewer':i.interviewer or '','meeting_link':i.meeting_link or '','mode':getattr(i,'mode','Online') or '','location':getattr(i,'location','') or '','score':getattr(i,'score',None),'client_feedback':getattr(i,'client_feedback','') or '','candidate_feedback':getattr(i,'candidate_feedback','') or '','notes':getattr(i,'notes','') or '','status':i.status,'feedback':i.feedback or ''})
    return out
@app.post('/api/interviews')
def create_interview(x:InterviewIn,db:Session=Depends(db)):
    if not db.get(JobCandidate,x.job_candidate_id):raise HTTPException(400,'Invalid job candidate')
    if globals().get('candidate_work_closed') and candidate_work_closed(db,db.get(JobCandidate,x.job_candidate_id).candidate_id):
        raise HTTPException(409,'Reopen recruitment work before scheduling another interview')
    i=Interview(job_candidate_id=x.job_candidate_id,scheduled_at=parse_dt(x.scheduled_at),round=x.round,interviewer=x.interviewer,meeting_link=x.meeting_link,mode=x.mode,location=x.location,score=x.score,client_feedback=x.client_feedback,candidate_feedback=x.candidate_feedback,notes=x.notes,status=x.status,feedback=x.feedback);db.add(i);db.commit();return {'ok':True,'id':i.id}
@app.put('/api/interviews/{iid}')
def update_interview(iid:int,x:InterviewIn,db:Session=Depends(db)):
    i=db.get(Interview,iid)
    if not i:raise HTTPException(404,'Interview not found')
    for k,v in x.model_dump().items():setattr(i,k,parse_dt(v) if k=='scheduled_at' else v)
    if x.feedback:i.feedback_at=datetime.utcnow()
    db.commit();return {'ok':True}
@app.delete('/api/interviews/{iid}')
def delete_interview(iid:int,db:Session=Depends(db)):
    i=db.get(Interview,iid)
    if not i:raise HTTPException(404,'Interview not found')
    db.delete(i);db.commit();return {'ok':True}
@app.get('/api/interviews/{iid}/summary')
def interview_summary(iid:int,db:Session=Depends(db)):
    i=db.get(Interview,iid)
    if not i:raise HTTPException(404,'Interview not found')
    jc=db.get(JobCandidate,i.job_candidate_id);c=db.get(Candidate,jc.candidate_id) if jc else None;j=db.get(Job,jc.job_id) if jc else None;cl=db.get(Client,j.client_id) if j and j.client_id else None
    rounds=[]
    if jc:
        for x in db.query(Interview).filter(Interview.job_candidate_id==jc.id).order_by(Interview.scheduled_at.asc()).all():
            rounds.append({'id':x.id,'scheduled_at':x.scheduled_at.isoformat() if x.scheduled_at else '','round':x.round or '','interviewer':x.interviewer or '','status':x.status or '','score':x.score,'feedback':x.feedback or '','client_feedback':getattr(x,'client_feedback','') or '','candidate_feedback':getattr(x,'candidate_feedback','') or '','notes':getattr(x,'notes','') or ''})
    return {'candidate_id':c.id if c else None,'candidate':serialize_candidate(c)['name'] if c else '','candidate_email':c.email if c else '','job_id':j.id if j else None,'job':j.title if j else '','company':cl.name if cl else '','rounds':rounds}
@app.post('/api/interviews/{iid}/summary/email')
def email_interview_summary(iid:int,x:dict,db:Session=Depends(db)):
    summary=interview_summary(iid,db); recipients=[e.strip() for e in (x.get('to') or '').replace(';',',').split(',') if e.strip()]
    if not recipients: raise HTTPException(400,'Enter at least one recipient email')
    if not settings.smtp_enabled or not settings.smtp_host or not settings.smtp_from_email: raise HTTPException(400,'SMTP is not configured')
    display=(company_profile_row(db).display_name or settings.company_name or 'RecruitIQ').strip()
    subject=x.get('subject') or f"Interview Summary - {summary['candidate']} - {summary['job']}"
    lines=[f"Candidate: {summary['candidate']}",f"Client: {summary['company'] or '-'}",f"Job: {summary['job'] or '-'}",'', 'Interview History:']
    for r in summary['rounds']:
        lines.append(f"{r['scheduled_at']} | {r['round']} | {r['interviewer']} | {r['status']} | Score: {r['score'] if r['score'] is not None else '-'}")
        if r['feedback']: lines.append(f"Feedback: {r['feedback']}")
        if r['client_feedback']: lines.append(f"Client Feedback: {r['client_feedback']}")
        if r['candidate_feedback']: lines.append(f"Candidate Feedback: {r['candidate_feedback']}")
    body=x.get('body') or '\n'.join(lines)+f"\n\nRegards,\n{display}"
    msg=EmailMessage();msg['Subject']=subject;msg['From']=settings.smtp_from_email or settings.smtp_username;msg['To']=', '.join(recipients);msg.set_content(body)
    try:
        if settings.smtp_use_ssl:
            with smtplib.SMTP_SSL(settings.smtp_host,settings.smtp_port,timeout=20) as smtp:
                if settings.smtp_username:smtp.login(settings.smtp_username,settings.smtp_password)
                smtp.send_message(msg)
        else:
            with smtplib.SMTP(settings.smtp_host,settings.smtp_port,timeout=20) as smtp:
                smtp.ehlo();
                if settings.smtp_use_tls:smtp.starttls();smtp.ehlo()
                if settings.smtp_username:smtp.login(settings.smtp_username,settings.smtp_password)
                smtp.send_message(msg)
    except Exception as e: raise HTTPException(502,f'Email send failed: {e}')
    return {'ok':True,'sent_to':recipients}

class OfferIn(BaseModel):job_candidate_id:int;offer_date:Optional[str]=None;salary:Optional[float]=None;joining_date:Optional[str]=None;status:str='Pending';decline_reason:str='';notes:str=''
@app.get('/api/offers')
def offers(db:Session=Depends(db)):
    out=[]
    for o in db.query(Offer).order_by(Offer.offer_date.desc()).all():
        jc=db.get(JobCandidate,o.job_candidate_id);c=db.get(Candidate,jc.candidate_id) if jc else None;j=db.get(Job,jc.job_id) if jc else None;cl=db.get(Client,j.client_id) if j and j.client_id else None
        out.append({'id':o.id,'candidate_id':c.id if c else None,'candidate':serialize_candidate(c)['name'] if c else '','job_id':j.id if j else None,'job':j.title if j else '','client_id':cl.id if cl else None,'company':cl.name if cl else '','offer_date':str(o.offer_date or ''),'salary':o.salary,'joining_date':str(o.joining_date or ''),'status':o.status,'decline_reason':o.decline_reason or '','skills':candidate_profile_summary(db,c.id if c else None)['skills'],'education':candidate_profile_summary(db,c.id if c else None)['education']})
    return out
@app.post('/api/offers')
def create_offer(x:OfferIn,db:Session=Depends(db)):
    o=Offer(job_candidate_id=x.job_candidate_id,offer_date=parse_date(x.offer_date),salary=x.salary,joining_date=parse_date(x.joining_date),status=x.status,decline_reason=x.decline_reason,notes=x.notes);db.add(o);db.commit();return {'ok':True,'id':o.id}

class ContractIn(BaseModel):candidate_id:int;client_id:Optional[int]=None;job_id:Optional[int]=None;start_date:Optional[str]=None;end_date:Optional[str]=None;billing_rate:Optional[float]=None;salary:Optional[float]=None;notice_period:Optional[int]=None;renewal_status:str='Not Started';renewal_date:Optional[str]=None;status:str='Active';notes:str='';exit_date:Optional[str]=None;exit_reason:str='';bench_status:str='Not Bench';resource_status:str='Active'
def contract_values(x):
    d=x.model_dump()
    for k in ['start_date','end_date','renewal_date','exit_date']:d[k]=parse_date(d[k])
    return d
@app.get('/api/contracts')
def contracts(status:str='',db:Session=Depends(db)):
    query=db.query(Contract)
    if status:query=query.filter(Contract.status==status)
    out=[]
    for x in query.order_by(Contract.end_date).all():
        c=db.get(Candidate,x.candidate_id);cl=db.get(Client,x.client_id) if x.client_id else None;j=db.get(Job,x.job_id) if x.job_id else None;out.append({'id':x.id,'candidate_id':x.candidate_id,'candidate':serialize_candidate(c)['name'] if c else '','client_id':x.client_id,'client':cl.name if cl else '','job_id':x.job_id,'job':j.title if j else '','start_date':str(x.start_date or ''),'end_date':str(x.end_date or ''),'billing_rate':x.billing_rate,'salary':x.salary,'monthly_profit':(x.billing_rate or 0)-(x.salary or 0),'renewal_status':x.renewal_status,'renewal_date':str(x.renewal_date or ''),'status':x.status,'skills':candidate_profile_summary(db,c.id if c else None)['skills'],'education':candidate_profile_summary(db,c.id if c else None)['education']})
    return out
@app.post('/api/contracts')
def create_contract(x:ContractIn,db:Session=Depends(db)):
    if not db.get(Candidate,x.candidate_id):raise HTTPException(400,'Invalid candidate')
    c=Contract(**contract_values(x));db.add(c);db.flush();db.add(ContractHistory(contract_id=c.id,event_type='Created',notes='Contract created',new_status=c.status));db.commit();return {'ok':True,'id':c.id}
@app.put('/api/contracts/{cid}')
def update_contract(cid:int,x:ContractIn,db:Session=Depends(db)):
    c=db.get(Contract,cid)
    if not c:raise HTTPException(404,'Contract not found')
    old_status=c.status
    for k,v in contract_values(x).items():setattr(c,k,v)
    db.add(ContractHistory(contract_id=c.id,event_type='Updated',notes='Contract details updated',old_status=old_status,new_status=c.status))
    db.commit();return {'ok':True}

@app.delete('/api/contracts/{cid}')
def delete_contract(cid:int,db:Session=Depends(db)):
    c=db.get(Contract,cid)
    if not c: raise HTTPException(404,'Contract not found')
    db.query(ContractHistory).filter_by(contract_id=cid).delete(synchronize_session=False)
    db.delete(c);db.commit();return {'ok':True}

class PlacementIn(BaseModel):candidate_id:int;client_id:Optional[int]=None;job_id:Optional[int]=None;joining_date:Optional[str]=None;salary:Optional[float]=None;billing_amount:Optional[float]=None;recruitment_fee:Optional[float]=None;invoice_number:str='';invoice_date:Optional[str]=None;payment_due_date:Optional[str]=None;payment_status:str='Pending';guarantee_end:Optional[str]=None;replacement_status:str='Not Applicable';remarks:str=''
def placement_values(x):
    d=x.model_dump()
    for k in ['joining_date','invoice_date','payment_due_date','guarantee_end']:d[k]=parse_date(d[k])
    return d
@app.get('/api/placements')
def placements(db:Session=Depends(db)):
    out=[]
    for p in db.query(Placement).order_by(Placement.joining_date.desc()).all():
        c=db.get(Candidate,p.candidate_id);cl=db.get(Client,p.client_id) if p.client_id else None;j=db.get(Job,p.job_id) if p.job_id else None;out.append({'id':p.id,'candidate_id':p.candidate_id,'candidate':serialize_candidate(c)['name'] if c else '','client_id':p.client_id,'client':cl.name if cl else '','job_id':p.job_id,'job':j.title if j else '','joining_date':str(p.joining_date or ''),'salary':p.salary,'billing_amount':p.billing_amount,'recruitment_fee':p.recruitment_fee,'invoice_number':p.invoice_number or '','payment_status':p.payment_status,'guarantee_end':str(p.guarantee_end or ''),'replacement_status':p.replacement_status,'skills':candidate_profile_summary(db,c.id if c else None)['skills'],'education':candidate_profile_summary(db,c.id if c else None)['education']})
    return out
@app.post('/api/placements')
def create_placement(x:PlacementIn,db:Session=Depends(db)):
    p=Placement(**placement_values(x));db.add(p);db.commit();return {'ok':True,'id':p.id}

@app.post('/api/candidates/{cid}/photo')
async def upload_candidate_photo(cid:int,file:UploadFile=File(...),db:Session=Depends(db)):
    c=db.get(Candidate,cid)
    if not c: raise HTTPException(404,'Candidate not found')
    ext=Path(file.filename or '').suffix.lower()
    if ext not in {'.png','.jpg','.jpeg','.webp'}: raise HTTPException(400,'Profile picture must be PNG, JPG, JPEG or WEBP')
    data=await file.read()
    if len(data)>5*1024*1024: raise HTTPException(400,'Profile picture must be <= 5 MB')
    root=Path(settings.document_root)/'profile_pictures';root.mkdir(parents=True,exist_ok=True)
    target=root/f'candidate_{cid}{ext}';target.write_bytes(data);c.photo_path=str(target);db.commit();return {'ok':True,'photo_url':f'/api/candidates/{cid}/photo'}
@app.get('/api/candidates/{cid}/photo')
def candidate_photo(cid:int,db:Session=Depends(db)):
    c=db.get(Candidate,cid)
    if not c or not c.photo_path or not Path(c.photo_path).exists(): raise HTTPException(404,'Profile picture not found')
    return FileResponse(c.photo_path)

@app.get('/api/candidates/{cid}/360')
def candidate_360(cid:int,db:Session=Depends(db)):
    c=db.get(Candidate,cid)
    if not c: raise HTTPException(404,'Candidate not found')
    jobs=[]
    for jc in db.query(JobCandidate).filter_by(candidate_id=cid).all():
        j=db.get(Job,jc.job_id);cl=db.get(Client,j.client_id) if j and j.client_id else None
        jobs.append({'job_id':jc.job_id,'job_code':j.job_code if j else '','job':j.title if j else '','client_id':j.client_id if j else None,'client':cl.name if cl else '','stage':jc.stage,'client_response':jc.client_response or ''})
    offers=[]
    for o in db.query(Offer).join(JobCandidate).filter(JobCandidate.candidate_id==cid).all():
        jc=db.get(JobCandidate,o.job_candidate_id);j=db.get(Job,jc.job_id) if jc else None;cl=db.get(Client,j.client_id) if j and j.client_id else None
        offers.append({'id':o.id,'job_id':j.id if j else None,'job':j.title if j else '','client_id':cl.id if cl else None,'client':cl.name if cl else '','offer_date':str(o.offer_date or ''),'salary':o.salary,'joining_date':str(o.joining_date or ''),'status':o.status})
    contracts=[]
    for x in db.query(Contract).filter_by(candidate_id=cid).all():
        cl=db.get(Client,x.client_id) if x.client_id else None;j=db.get(Job,x.job_id) if x.job_id else None
        contracts.append({'id':x.id,'client_id':x.client_id,'client':cl.name if cl else '','job_id':x.job_id,'job':j.title if j else '','start_date':str(x.start_date or ''),'end_date':str(x.end_date or ''),'monthly_profit':(x.billing_rate or 0)-(x.salary or 0),'status':x.status,'renewal_status':x.renewal_status})
    placements=[]
    for pp in db.query(Placement).filter_by(candidate_id=cid).all():
        cl=db.get(Client,pp.client_id) if pp.client_id else None;j=db.get(Job,pp.job_id) if pp.job_id else None
        placements.append({'id':pp.id,'client_id':pp.client_id,'client':cl.name if cl else '','job_id':pp.job_id,'job':j.title if j else '','invoice_number':pp.invoice_number or '','payment_status':pp.payment_status,'recruitment_fee':pp.recruitment_fee,'guarantee_end':str(pp.guarantee_end or '')})
    return {'jobs':jobs,'interviews':candidate_interview_history(cid,db),'offers':offers,'contracts':contracts,'placements':placements}

@app.get('/api/candidates/{cid}/interview-history')
def candidate_interview_history(cid:int,db:Session=Depends(db)):
    out=[]
    q=db.query(Interview).join(JobCandidate,Interview.job_candidate_id==JobCandidate.id).filter(JobCandidate.candidate_id==cid).order_by(Interview.scheduled_at.desc()).all()
    for i in q:
        jc=db.get(JobCandidate,i.job_candidate_id); j=db.get(Job,jc.job_id) if jc else None
        out.append({'id':i.id,'job_candidate_id':i.job_candidate_id,'job_id':j.id if j else None,'job':j.title if j else '','job_code':j.job_code if j else '','company':cl.name if (j and j.client_id and (cl:=db.get(Client,j.client_id))) else '','scheduled_at':i.scheduled_at.isoformat() if i.scheduled_at else '','round':i.round or '','interviewer':i.interviewer or '','status':i.status or '','score':getattr(i,'score',None),'skills':candidate_profile_summary(db,cid)['skills'],'education':candidate_profile_summary(db,cid)['education'],'feedback':i.feedback or '','meeting_link':i.meeting_link or ''})
    return out

@app.get('/api/offers/{oid}')
def get_offer(oid:int,db:Session=Depends(db)):
    o=db.get(Offer,oid)
    if not o: raise HTTPException(404,'Offer not found')
    jc=db.get(JobCandidate,o.job_candidate_id); c=db.get(Candidate,jc.candidate_id) if jc else None; j=db.get(Job,jc.job_id) if jc else None; cl=db.get(Client,j.client_id) if j and j.client_id else None
    return {'id':o.id,'job_candidate_id':o.job_candidate_id,'candidate_id':c.id if c else None,'candidate':serialize_candidate(c)['name'] if c else '','job_id':j.id if j else None,'job':j.title if j else '','job_code':j.job_code if j else '','client_id':cl.id if cl else None,'company':cl.name if cl else '','offer_date':str(o.offer_date or ''),'salary':o.salary,'joining_date':str(o.joining_date or ''),'status':o.status,'decline_reason':o.decline_reason or '','skills':candidate_profile_summary(db,c.id if c else None)['skills'],'education':candidate_profile_summary(db,c.id if c else None)['education'],'notes':o.notes or ''}
@app.put('/api/offers/{oid}')
def update_offer(oid:int,x:OfferIn,db:Session=Depends(db)):
    o=db.get(Offer,oid)
    if not o: raise HTTPException(404,'Offer not found')
    for k,v in x.model_dump().items(): setattr(o,k,parse_date(v) if k in {'offer_date','joining_date'} else v)
    db.commit(); return {'ok':True}

@app.delete('/api/offers/{oid}')
def delete_offer(oid:int,db:Session=Depends(db)):
    o=db.get(Offer,oid)
    if not o: raise HTTPException(404,'Offer not found')
    db.delete(o);db.commit();return {'ok':True}

@app.get('/api/contracts/{cid}')
def get_contract(cid:int,db:Session=Depends(db)):
    x=db.get(Contract,cid)
    if not x: raise HTTPException(404,'Contract not found')
    c=db.get(Candidate,x.candidate_id); cl=db.get(Client,x.client_id) if x.client_id else None; j=db.get(Job,x.job_id) if x.job_id else None
    monthly_profit=(x.billing_rate or 0)-(x.salary or 0); days=((x.end_date-x.start_date).days+1) if x.start_date and x.end_date else None
    history=db.query(ContractHistory).filter_by(contract_id=x.id).order_by(ContractHistory.event_date.desc()).all()
    return {'id':x.id,'candidate_id':x.candidate_id,'candidate':serialize_candidate(c)['name'] if c else '','client_id':x.client_id,'client':cl.name if cl else '','job_id':x.job_id,'job':j.title if j else '','job_code':j.job_code if j else '','start_date':str(x.start_date or ''),'end_date':str(x.end_date or ''),'billing_rate':x.billing_rate,'salary':x.salary,'monthly_profit':monthly_profit,'annual_profit':monthly_profit*12,'contract_days':days,'notice_period':x.notice_period,'renewal_status':x.renewal_status,'renewal_date':str(x.renewal_date or ''),'status':x.status,'notes':x.notes or '','exit_date':str(x.exit_date or ''),'exit_reason':x.exit_reason or '','bench_status':x.bench_status,'resource_status':x.resource_status,'history':[{'id':h.id,'event_date':h.event_date.isoformat() if h.event_date else '','event_type':h.event_type,'notes':h.notes or '','old_status':h.old_status or '','new_status':h.new_status or ''} for h in history]}
@app.get('/api/contracts/{cid}/profit')
def contract_profit(cid:int,db:Session=Depends(db)):
    x=get_contract(cid,db);return {'contract_id':cid,'candidate':x['candidate'],'client':x['client'],'job':x['job'],'billing_rate':x['billing_rate'] or 0,'salary':x['salary'] or 0,'monthly_profit':x['monthly_profit'],'annual_profit':x['annual_profit'],'contract_days':x['contract_days']}

@app.get('/api/placements/{pid}')
def get_placement(pid:int,db:Session=Depends(db)):
    p=db.get(Placement,pid)
    if not p: raise HTTPException(404,'Placement not found')
    c=db.get(Candidate,p.candidate_id);cl=db.get(Client,p.client_id) if p.client_id else None;j=db.get(Job,p.job_id) if p.job_id else None
    return {'id':p.id,'candidate_id':p.candidate_id,'candidate':serialize_candidate(c)['name'] if c else '','client_id':p.client_id,'client':cl.name if cl else '','job_id':p.job_id,'job':j.title if j else '','job_code':j.job_code if j else '','joining_date':str(p.joining_date or ''),'salary':p.salary,'billing_amount':p.billing_amount,'recruitment_fee':p.recruitment_fee,'estimated_profit':p.recruitment_fee or 0,'invoice_number':p.invoice_number or '','invoice_date':str(p.invoice_date or ''),'payment_due_date':str(p.payment_due_date or ''),'payment_status':p.payment_status,'guarantee_end':str(p.guarantee_end or ''),'replacement_status':p.replacement_status,'remarks':p.remarks or ''}
@app.put('/api/placements/{pid}')
def update_placement(pid:int,x:PlacementIn,db:Session=Depends(db)):
    p=db.get(Placement,pid)
    if not p: raise HTTPException(404,'Placement not found')
    for k,v in placement_values(x).items(): setattr(p,k,v)
    db.commit(); return {'ok':True}

@app.delete('/api/placements/{pid}')
def delete_placement(pid:int,db:Session=Depends(db)):
    p=db.get(Placement,pid)
    if not p: raise HTTPException(404,'Placement not found')
    db.delete(p);db.commit();return {'ok':True}

def db_job_to_dict(j,db):
    cl=db.get(Client,j.client_id) if j.client_id else None
    return {'id':j.id,'job_code':j.job_code,'client_id':j.client_id,'client':cl.name if cl else '','title':j.title,'location':j.location or '','status':j.status,'priority':j.priority,'openings':j.openings,'target_closure':str(j.target_closure or ''),'required_skills':j.required_skills or ''}

@app.get('/api/clients/{cid}/360')
def client_360(cid:int,db:Session=Depends(db)):
    cl=db.get(Client,cid)
    if not cl: raise HTTPException(404,'Client not found')
    jobs=[db_job_to_dict(j,db) for j in db.query(Job).filter_by(client_id=cid).order_by(Job.created_at.desc()).all()]
    contracts=[]
    for x in db.query(Contract).filter_by(client_id=cid).order_by(Contract.end_date).all():
        c=db.get(Candidate,x.candidate_id);contracts.append({'id':x.id,'candidate_id':x.candidate_id,'candidate':serialize_candidate(c)['name'] if c else '','job_id':x.job_id,'start_date':str(x.start_date or ''),'end_date':str(x.end_date or ''),'billing_rate':x.billing_rate,'salary':x.salary,'monthly_profit':(x.billing_rate or 0)-(x.salary or 0),'renewal_status':x.renewal_status,'status':x.status})
    placements=[]
    for pp in db.query(Placement).filter_by(client_id=cid).order_by(Placement.joining_date.desc()).all():
        c=db.get(Candidate,pp.candidate_id);jj=db.get(Job,pp.job_id) if pp.job_id else None;placements.append({'id':pp.id,'candidate_id':pp.candidate_id,'candidate':serialize_candidate(c)['name'] if c else '','job_id':pp.job_id,'job':jj.title if jj else '','joining_date':str(pp.joining_date or ''),'recruitment_fee':pp.recruitment_fee,'invoice_number':pp.invoice_number or '','invoice_date':str(pp.invoice_date or ''),'payment_due_date':str(pp.payment_due_date or ''),'billing_amount':pp.billing_amount,'recruitment_fee':pp.recruitment_fee,'payment_status':pp.payment_status,'guarantee_end':str(pp.guarantee_end or '')})
    comms=get_communications(client_id=cid,db=db)
    return {'client':{'id':cl.id,'name':cl.name},'jobs':jobs,'contracts':contracts,'placements':placements,'communications':comms}

@app.get('/api/jobs/{jid}/360')
def job_360(jid:int,db:Session=Depends(db)):
    j=db.get(Job,jid)
    if not j: raise HTTPException(404,'Job not found')
    candidates=[]
    for jc in db.query(JobCandidate).filter_by(job_id=jid).all():
        c=db.get(Candidate,jc.candidate_id);candidates.append({'id':jc.id,'candidate_id':jc.candidate_id,'candidate':serialize_candidate(c)['name'] if c else '','stage':jc.stage,'client_response':jc.client_response or ''})
    interviews=[]
    for i in db.query(Interview).join(JobCandidate).filter(JobCandidate.job_id==jid).order_by(Interview.scheduled_at.desc()).all():
        jc=db.get(JobCandidate,i.job_candidate_id);c=db.get(Candidate,jc.candidate_id) if jc else None;interviews.append({'id':i.id,'candidate_id':c.id if c else None,'candidate':serialize_candidate(c)['name'] if c else '','scheduled_at':i.scheduled_at.isoformat() if i.scheduled_at else '','round':i.round,'status':i.status})
    offers=[]
    for o in db.query(Offer).join(JobCandidate).filter(JobCandidate.job_id==jid).all():
        jc=db.get(JobCandidate,o.job_candidate_id);c=db.get(Candidate,jc.candidate_id) if jc else None;cl=db.get(Client,j.client_id) if j.client_id else None;offers.append({'id':o.id,'candidate_id':c.id if c else None,'candidate':serialize_candidate(c)['name'] if c else '','company':cl.name if cl else '','status':o.status,'salary':o.salary,'joining_date':str(o.joining_date or '')})
    contracts=[]
    for x in db.query(Contract).filter_by(job_id=jid).all():
        c=db.get(Candidate,x.candidate_id);contracts.append({'id':x.id,'candidate_id':x.candidate_id,'candidate':serialize_candidate(c)['name'] if c else '','client_id':x.client_id,'start_date':str(x.start_date or ''),'end_date':str(x.end_date or ''),'monthly_profit':(x.billing_rate or 0)-(x.salary or 0),'status':x.status})
    placements=[]
    for x in db.query(Placement).filter_by(job_id=jid).all():
        c=db.get(Candidate,x.candidate_id);placements.append({'id':x.id,'candidate_id':x.candidate_id,'candidate':serialize_candidate(c)['name'] if c else '','client_id':x.client_id,'invoice_number':x.invoice_number or '','payment_status':x.payment_status,'recruitment_fee':x.recruitment_fee})
    return {'job':db_job_to_dict(j,db)|{'description':j.description or ''},'candidates':candidates,'interviews':interviews,'offers':offers,'contracts':contracts,'placements':placements}

# Alerts / Telegram
async def telegram_send(message:str):
    if not settings.telegram_enabled or not settings.telegram_bot_token or not settings.telegram_chat_id:return False,'Telegram not configured'
    url=f'https://api.telegram.org/bot{settings.telegram_bot_token}/sendMessage'
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            r=await client.post(url,json={'chat_id':settings.telegram_chat_id,'text':message});return r.is_success,r.text
    except Exception as e:return False,str(e)
def send_telegram_sync(message,s,key,typ):
    if s.query(AlertLog).filter_by(alert_key=key).first():return False,'already sent'
    import asyncio;ok,detail=asyncio.run(telegram_send(message));s.add(AlertLog(alert_key=key,alert_type=typ,message=message,channel='telegram',status='sent' if ok else 'failed'));s.commit();return ok,detail
@app.get('/api/alerts')
def alert_list(db:Session=Depends(db)):
    t=date.today();d30=t+timedelta(days=30);d90=t+timedelta(days=90)
    rows=[]
    for c in db.query(Candidate).filter(Candidate.contract_end.between(t,d90)).all():rows.append({'type':'Contract Expiry','date':str(c.contract_end),'candidate_id':c.id,'candidate':serialize_candidate(c)['name'],'days':(c.contract_end-t).days})
    for d in db.query(Document).filter(Document.expiry_date.between(t,d90)).all():rows.append({'type':'Document Expiry','date':str(d.expiry_date),'candidate_id':d.candidate_id,'candidate':serialize_candidate(db.get(Candidate,d.candidate_id))['name'] if db.get(Candidate,d.candidate_id) else '','days':(d.expiry_date-t).days,'document':d.filename})
    for a in db.query(Activity).filter(Activity.next_action_date<=d90,Activity.next_action_date.isnot(None)).all():rows.append({'type':'Follow-up','date':str(a.next_action_date),'candidate_id':a.candidate_id,'candidate':serialize_candidate(db.get(Candidate,a.candidate_id))['name'] if db.get(Candidate,a.candidate_id) else '','days':(a.next_action_date-t).days,'action':a.next_action})
    for p in db.query(Placement).filter(Placement.guarantee_end.between(t,d90)).all():rows.append({'type':'Guarantee Expiry','date':str(p.guarantee_end),'candidate_id':p.candidate_id,'candidate':serialize_candidate(db.get(Candidate,p.candidate_id))['name'] if db.get(Candidate,p.candidate_id) else '','days':(p.guarantee_end-t).days})
    return sorted(rows,key=lambda x:(x['days'],x['type']))
@app.post('/api/alerts/run')
def run_alerts(db:Session=Depends(db)):
    t=date.today();sent=0; milestones={90,60,45,30,15,7,3,1,0}
    for c in db.query(Candidate).filter(Candidate.contract_end.isnot(None),Candidate.contract_end>=t).all():
        days=(c.contract_end-t).days
        if days in milestones:
            msg=f'🔔 RecruitIQ Contract Expiry\nCandidate: {c.first_name} {c.last_name}\nCompany: {c.current_company or "-"}\nExpiry: {c.contract_end}\nRemaining: {days} days\nRecruiter: {c.recruiter or "-"}';ok,_=send_telegram_sync(msg,db,f'contract:{c.id}:{c.contract_end}:{days}','contract');sent+=int(ok)
    for a in db.query(Activity).filter(Activity.next_action_date<=t,Activity.next_action_date.isnot(None)).all():
        c=db.get(Candidate,a.candidate_id)
        if c:
            msg=f'📞 RecruitIQ Follow-up Due\nCandidate: {c.first_name} {c.last_name}\nAction: {a.next_action or "-"}\nDue: {a.next_action_date}\nRecruiter: {a.recruiter or c.recruiter or "-"}';ok,_=send_telegram_sync(msg,db,f'followup:{a.id}:{a.next_action_date}','followup');sent+=int(ok)
    return {'sent':sent}

# Import/export
EXPORT_FIELDS=['candidate_code','name','phone','email','city','state','country','company','designation','experience','relevant_experience','current_ctc','expected_ctc','notice_period','joining_date','contract_start','contract_end','employment_type','availability','source','recruiter','status','tags','remarks','consent_status','consent_date','consent_source','do_not_contact','do_not_contact_reason','retention_date','exit_date','exit_reason','resource_status','preferred_location','work_mode','last_verified','created_at','created_by','updated_at','updated_by']
ALIASES={'candidate_id':['candidate id','candidate code','candidate_id'],'first_name':['first name','firstname'],'last_name':['last name','lastname'],'name':['name','candidate name','full name'],'phone':['phone','mobile','mobile no','mobile number'],'email':['email','email id'],'city':['city','location'],'state':['state'],'country':['country'],'current_company':['current company','company'],'designation':['designation','current designation'],'total_experience':['total experience','experience','total exp'],'relevant_experience':['relevant experience'],'current_ctc':['current ctc','ctc'],'expected_ctc':['expected ctc'],'notice_period':['notice period','notice'],'joining_date':['joining date'],'contract_start':['contract start date','contract start'],'contract_end':['contract end date','contract end'],'employment_type':['employment type'],'availability':['availability'],'source':['source'],'recruiter':['recruiter'],'status':['status'],'tags':['tags'],'remarks':['remarks'],'consent_status':['consent status'],'last_verified':['last verified'],'linkedin':['linkedin url','linkedin'],'github':['github url','github'],'address':['address'],'preferred_location':['preferred location'],'work_mode':['work mode'],'consent_date':['consent date'],'consent_source':['consent source'],'do_not_contact':['do not contact'],'do_not_contact_reason':['do not contact reason'],'retention_date':['retention date'],'exit_date':['exit date'],'exit_reason':['exit reason'],'resource_status':['resource status']}
def detect_mapping(cols):
    low={str(c).strip().lower():c for c in cols};m={}
    for target,als in ALIASES.items():
        for a in als:
            if a in low:m[target]=low[a];break
    return m
def export_df(s,p):
    found=candidate_query(s,p).limit(100000).all();own=job_extras(s,'candidate')
    df=pd.DataFrame([serialize_candidate(c) for c in found],columns=EXPORT_FIELDS)
    df['all_recruiters']=[', '.join(job_team(c,own)) for c in found]
    return df
@app.get('/api/export/candidates.xlsx')
def export_xlsx(q:str='',status:str='',employment_type:str='',availability:str='',source:str='',recruiter:str='',city:str='',state:str='',current_company:str='',experience_min:Optional[float]=None,experience_max:Optional[float]=None,notice_max:Optional[int]=None,ctc_min:Optional[float]=None,ctc_max:Optional[float]=None,contract_before:str='',contract_after:str='',followup_due:bool=False,db:Session=Depends(db)):
    p=locals();df=export_df(db,p);bio=io.BytesIO()
    with pd.ExcelWriter(bio,engine='openpyxl') as w:
        df.to_excel(w,index=False,sheet_name='Candidates');pd.DataFrame([{'Generated':datetime.now().isoformat(),'Records':len(df),'Filters':json.dumps({k:v for k,v in p.items() if k!='db' and v not in ('',None,False)})}]).to_excel(w,index=False,sheet_name='Summary')
    bio.seek(0);return StreamingResponse(bio,media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',headers={'Content-Disposition':'attachment; filename=RecruitIQ_Candidates_Filtered.xlsx'})
@app.get('/api/export/candidates.csv')
def export_csv(q:str='',status:str='',employment_type:str='',availability:str='',source:str='',recruiter:str='',city:str='',state:str='',current_company:str='',experience_min:Optional[float]=None,experience_max:Optional[float]=None,notice_max:Optional[int]=None,ctc_min:Optional[float]=None,ctc_max:Optional[float]=None,contract_before:str='',contract_after:str='',followup_due:bool=False,db:Session=Depends(db)):
    df=export_df(db,locals());bio=io.StringIO();df.to_csv(bio,index=False);return StreamingResponse(iter([bio.getvalue()]),media_type='text/csv',headers={'Content-Disposition':'attachment; filename=RecruitIQ_Candidates_Filtered.csv'})
@app.post('/api/import/candidates/preview')
async def import_preview(file:UploadFile=File(...)):
    raw=await file.read();name=(file.filename or '').lower()
    try:df=pd.read_csv(io.BytesIO(raw)) if name.endswith('.csv') else pd.read_excel(io.BytesIO(raw))
    except Exception as e:raise HTTPException(400,f'Could not read file: {e}')
    return {'rows':len(df),'columns':list(df.columns),'mapping':detect_mapping(list(df.columns)),'sample':df.head(10).fillna('').to_dict(orient='records')}
@app.post('/api/import/candidates')
async def import_candidates(file:UploadFile=File(...),db:Session=Depends(db)):
    raw=await file.read();original_name=file.filename or 'import';name=original_name.lower()
    try:df=pd.read_csv(io.BytesIO(raw)) if name.endswith('.csv') else pd.read_excel(io.BytesIO(raw))
    except Exception as e:raise HTTPException(400,f'Could not read file: {e}')
    mp=detect_mapping(df.columns);created=updated=errors=0;error_rows=[]
    batch=ImportBatch(batch_code=f'IMP-{datetime.now().strftime("%Y%m%d-%H%M%S")}-{secrets.token_hex(3).upper()}',entity='Candidate',filename=original_name,status='Processing',rows_total=len(df),rollback_available=True);db.add(batch);db.flush()
    DATE_IMPORT={'joining_date':'joining_date','contract_start':'contract_start','contract_end':'contract_end','last_verified':'last_verified','consent_date':'consent_date','retention_date':'retention_date','exit_date':'exit_date'}
    for idx,row in df.iterrows():
        try:
            def val(k,default=''):
                col=mp.get(k);v=row[col] if col in row.index else default;return '' if pd.isna(v) else v
            full=str(val('name')).strip();first=str(val('first_name')).strip();last=str(val('last_name')).strip()
            if not first and full:
                parts=full.split();first=parts[0];last=' '.join(parts[1:])
            if not first:raise ValueError('Missing candidate name')
            phone=str(val('phone')).strip();email=str(val('email')).strip()
            source_code=str(val('candidate_id')).strip()
            c=None
            if source_code:
                c=db.query(Candidate).filter(Candidate.candidate_code==source_code).first()
            if not c and phone:c=db.query(Candidate).filter(Candidate.phone==phone).first()
            if not c and email:c=db.query(Candidate).filter(Candidate.email==email).first()
            vals={'first_name':first,'last_name':last,'phone':phone,'email':email,'city':str(val('city')),'state':str(val('state')),'country':str(val('country','India')),'current_company':str(val('current_company')),'designation':str(val('designation')),'total_experience':num(val('total_experience')),'relevant_experience':num(val('relevant_experience')),'current_ctc':num(val('current_ctc')),'expected_ctc':num(val('expected_ctc')),'notice_period':int(num(val('notice_period'))) if num(val('notice_period')) is not None else None,'joining_date':parse_date(val('joining_date')),'contract_start':parse_date(val('contract_start')),'contract_end':parse_date(val('contract_end')),'employment_type':str(val('employment_type','Permanent')),'availability':str(val('availability','Available')),'source':str(val('source','Other')),'recruiter':str(val('recruiter')),'status':str(val('status','Active')),'tags':str(val('tags')),'remarks':str(val('remarks')),'consent_status':str(val('consent_status')),'linkedin':str(val('linkedin')),'github':str(val('github')),'last_verified':parse_date(val('last_verified')),'preferred_location':str(val('preferred_location')),'work_mode':str(val('work_mode')),'consent_date':parse_date(val('consent_date')),'consent_source':str(val('consent_source')),'do_not_contact_reason':str(val('do_not_contact_reason')),'retention_date':parse_date(val('retention_date')),'exit_date':parse_date(val('exit_date')),'exit_reason':str(val('exit_reason')),'resource_status':str(val('resource_status','Available'))}
            if c:
                before=_snapshot(c)
                for k,v in vals.items():setattr(c,k,v)
                db.flush();after=_snapshot(c);db.add(ImportRow(batch_id=batch.id,entity_type='Candidate',entity_id=c.id,action='update',before_json=json.dumps(before,default=str),after_json=json.dumps(after,default=str),source_row=idx+2));updated+=1
            else:
                code=source_code or candidate_code(db)
                if db.query(Candidate).filter(Candidate.candidate_code==code).first():
                    code=candidate_code(db)
                c=Candidate(candidate_code=code,**vals);db.add(c);db.flush();after=_snapshot(c);db.add(ImportRow(batch_id=batch.id,entity_type='Candidate',entity_id=c.id,action='create',before_json='',after_json=json.dumps(after,default=str),source_row=idx+2));created+=1
            if (created+updated)%250==0:db.commit()
        except Exception as e:
            errors+=1;error_rows.append({'row':idx+2,'error':str(e)})
    batch.status='Completed';batch.created_count=created;batch.updated_count=updated;batch.error_count=errors;batch.rollback_available=True;db.commit()
    return {'batch_id':batch.id,'batch_code':batch.batch_code,'created':created,'updated':updated,'errors':errors,'error_rows':error_rows[:1000]}

@app.get('/api/import-batches')
def import_batches(limit:int=100,db:Session=Depends(db)):
    return [{'id':x.id,'batch_code':x.batch_code,'entity':x.entity,'filename':x.filename,'status':x.status,'rows_total':x.rows_total,'created':x.created_count,'updated':x.updated_count,'errors':x.error_count,'rollback_available':bool(x.rollback_available),'created_at':x.created_at.isoformat() if x.created_at else ''} for x in db.query(ImportBatch).order_by(ImportBatch.created_at.desc()).limit(min(limit,500)).all()]

@app.post('/api/import-batches/{batch_id}/rollback')
def rollback_import(batch_id:int,db:Session=Depends(db)):
    batch=db.get(ImportBatch,batch_id)
    if not batch: raise HTTPException(404,'Import batch not found')
    if not batch.rollback_available: raise HTTPException(400,'This import batch is already rolled back or unavailable')
    rows=db.query(ImportRow).filter_by(batch_id=batch_id).order_by(ImportRow.id.desc()).all();restored=deleted=0
    type_map={'Candidate':Candidate,'Client':Client,'Job':Job,'Interview':Interview,'Contract':Contract,'Placement':Placement}
    for r in rows:
        model=type_map.get(r.entity_type) or type_map.get(str(batch.entity).title().rstrip('s'))
        if not model: continue
        obj=db.get(model,r.entity_id)
        if r.action=='create':
            if obj: db.delete(obj);deleted+=1
        elif r.action=='update' and obj:
            before=json.loads(r.before_json or '{}')
            for k,v in before.items():
                if not hasattr(obj,k):continue
                setattr(obj,k,parse_date(v) if k in DATE_FIELDS else v)
            restored+=1
    batch.rollback_available=False;batch.status='Rolled Back';db.commit();audit(db,'import_rollback','ImportBatch',batch.id,json.dumps({'batch_code':batch.batch_code,'restored':restored,'deleted':deleted}));return {'ok':True,'batch_code':batch.batch_code,'restored':restored,'deleted':deleted}

def template_xlsx(kind):
    fields={'candidates':['Candidate ID','First Name','Last Name','Phone','Email','City','State','Country','Address','Preferred Location','Work Mode','Current Company','Designation','Total Experience','Relevant Experience','Current CTC','Expected CTC','Notice Period','Joining Date','Employment Type','Contract Start Date','Contract End Date','Availability','Source','Recruiter','Status','Tags','Remarks','Consent Status','Consent Date','Consent Source','Do Not Contact','Do Not Contact Reason','Retention Date','Exit Date','Exit Reason','Resource Status','Last Verified','LinkedIn URL','GitHub URL'],'jobs':['Job ID','Client','Job Title','Department','Location','Work Mode','Min Experience','Max Experience','Required Skills','Preferred Skills','Min CTC','Max CTC','Openings','Open Date','Target Closure Date','Employment Type','Contract Duration','Notice Requirement','Recruiter','Priority','Status','Description','Remarks'],'clients':['Client ID','Client Name','Industry','Website','Address','City','State','Country','Account Manager','Payment Terms','Status','Remarks'],'contracts':['Candidate ID','Candidate Name','Client','Job ID','Start Date','End Date','Billing Rate','Salary','Notice Period','Renewal Status','Renewal Date','Status','Notes'],'placements':['Candidate ID','Candidate Name','Client','Job ID','Joining Date','Salary','Billing Amount','Recruitment Fee','Invoice Number','Invoice Date','Payment Due Date','Payment Status','Guarantee End Date','Replacement Status','Remarks'],'interviews':['Job Candidate ID','Scheduled At','Round','Interviewer','Meeting Link','Status','Feedback']}
    data={f:[''] for f in fields[kind]};df=pd.DataFrame(data);sample=df.copy();sample.iloc[0]=['EXAMPLE' if i==0 else '' for i in range(len(df.columns))];bio=io.BytesIO()
    with pd.ExcelWriter(bio,engine='openpyxl') as w:
        df.to_excel(w,index=False,sheet_name='Template');sample.to_excel(w,index=False,sheet_name='Example')
    bio.seek(0);return bio
@app.get('/api/templates/{kind}.xlsx')
def template(kind:str):
    if kind not in {'candidates','jobs','clients','contracts','placements','interviews'}:raise HTTPException(404,'Unknown template')
    return StreamingResponse(template_xlsx(kind),media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',headers={'Content-Disposition':f'attachment; filename=RecruitIQ_{kind.title()}_Template.xlsx'})


EXPORT_ENTITY_MAP={'candidates':'Candidate','clients':'Client','jobs':'Job','interviews':'Interview','contracts':'Contract','placements':'Placement'}
@app.get('/api/export/{entity}.xlsx')
def export_entity_xlsx(entity:str,request:Request,db:Session=Depends(db)):
    entity=entity.lower()
    if entity not in EXPORT_ENTITY_MAP: raise HTTPException(404,'Unsupported export entity')
    # candidates support the existing rich filter params; other entities export the full dataset with optional q.
    filters={k:v for k,v in request.query_params.items() if v not in {'','None','null'}}
    df=_export_dataframe(entity,db,filters if entity=='candidates' else {})
    return _write_export(df,'xlsx',f'RecruitIQ_{entity}_Export_{datetime.now().strftime("%Y%m%d_%H%M%S")}')

@app.get('/api/export/{entity}.csv')
def export_entity_csv(entity:str,request:Request,db:Session=Depends(db)):
    entity=entity.lower()
    if entity not in EXPORT_ENTITY_MAP: raise HTTPException(404,'Unsupported export entity')
    filters={k:v for k,v in request.query_params.items() if v not in {'','None','null'}}
    df=_export_dataframe(entity,db,filters if entity=='candidates' else {})
    return _write_export(df,'csv',f'RecruitIQ_{entity}_Export_{datetime.now().strftime("%Y%m%d_%H%M%S")}')

IMPORT_DEFINITIONS={
 'clients': {'name':'Client Name','required':['Client Name']},
 'jobs': {'name':'Job Title','required':['Job Title']},
 'interviews': {'name':'Scheduled At','required':['Scheduled At']},
 'contracts': {'name':'Candidate ID','required':['Candidate ID']},
 'placements': {'name':'Candidate ID','required':['Candidate ID']},
}
def _read_upload_dataframe(raw,filename):
    name=(filename or '').lower()
    return pd.read_csv(io.BytesIO(raw)) if name.endswith('.csv') else pd.read_excel(io.BytesIO(raw))
def _v(row,aliases,default=''):
    for a in aliases:
        if a in row.index:
            v=row[a]
            return '' if pd.isna(v) else v
    return default
def _candidate_lookup(db,raw_id='',name=''):
    c=None
    if str(raw_id).strip():
        try:c=db.get(Candidate,int(float(str(raw_id))))
        except:pass
        if not c:c=db.query(Candidate).filter(Candidate.candidate_code==str(raw_id).strip()).first()
    if not c and name:
        parts=str(name).strip().split();q=db.query(Candidate).filter(Candidate.first_name.ilike(parts[0]))
        c=q.first()
    return c

def _import_entity_rows(entity,df,batch,db):
    created=updated=errors=0;error_rows=[]
    for idx,row in df.iterrows():
        try:
            obj=None;before={};after={}
            if entity=='clients':
                name=str(_v(row,['Company Name','Client Name','name'])).strip()
                if not name: raise ValueError('Missing Client Name')
                obj=db.query(Client).filter(Client.name==name).first()
                vals={'name':name,'industry':str(_v(row,['Industry','industry'])),'website':str(_v(row,['Website','website'])),'address':str(_v(row,['Address','address'])),'city':str(_v(row,['City','city'])),'state':str(_v(row,['State','state'])),'country':str(_v(row,['Country','country'],'India')),'account_manager':str(_v(row,['Account Manager','account_manager'])),'payment_terms':str(_v(row,['Payment Terms','payment_terms'])),'status':str(_v(row,['Status','status'],'Active')),'remarks':str(_v(row,['Remarks','remarks']))}
                if obj: before=_snapshot(obj); [setattr(obj,k,v) for k,v in vals.items()]; updated+=1; action='update'
                else: obj=Client(**vals);db.add(obj);created+=1;action='create'
            elif entity=='jobs':
                title=str(_v(row,['Job Title','Title','title'])).strip()
                if not title: raise ValueError('Missing Job Title')
                cname=str(_v(row,['Client','Client Name'])).strip();cl=db.query(Client).filter(Client.name==cname).first() if cname else None
                vals={'job_code':job_code(db),'client_id':cl.id if cl else None,'title':title,'department':str(_v(row,['Department','department'])),'location':str(_v(row,['Location','location'])),'work_mode':str(_v(row,['Work Mode','work_mode'],'Hybrid')),'min_experience':num(_v(row,['Min Experience','min_experience'])),'max_experience':num(_v(row,['Max Experience','max_experience'])),'required_skills':str(_v(row,['Required Skills','required_skills'])),'preferred_skills':str(_v(row,['Preferred Skills','preferred_skills'])),'min_ctc':num(_v(row,['Min CTC','min_ctc'])),'max_ctc':num(_v(row,['Max CTC','max_ctc'])),'openings':int(num(_v(row,['Openings','openings'],'1')) or 1),'open_date':parse_date(_v(row,['Open Date','open_date'])),'target_closure':parse_date(_v(row,['Target Closure Date','target_closure'])),'employment_type':str(_v(row,['Employment Type','employment_type'],'Permanent')),'contract_duration':str(_v(row,['Contract Duration','contract_duration'])),'notice_requirement':int(num(_v(row,['Notice Requirement','notice_requirement']))) if num(_v(row,['Notice Requirement','notice_requirement'])) is not None else None,'recruiter':str(_v(row,['Recruiter','recruiter'])),'priority':str(_v(row,['Priority','priority'],'Medium')),'status':str(_v(row,['Status','status'],'Open')),'description':str(_v(row,['Description','description'])),'remarks':str(_v(row,['Remarks','remarks'])),'sla_submission_hours':int(num(_v(row,['SLA Submission Hours','sla_submission_hours'],'24')) or 24),'sla_feedback_hours':int(num(_v(row,['SLA Feedback Hours','sla_feedback_hours'],'24')) or 24)}
                obj=None
                jid=str(_v(row,['Job ID','job_code'])).strip()
                if jid: obj=db.query(Job).filter(Job.job_code==jid).first()
                if obj: before=_snapshot(obj); vals.pop('job_code',None); [setattr(obj,k,v) for k,v in vals.items()]; updated+=1; action='update'
                else:
                    vals['job_code']=jid or job_code(db)
                    if db.query(Job).filter(Job.job_code==vals['job_code']).first(): vals['job_code']=job_code(db)
                    obj=Job(**vals);db.add(obj);created+=1;action='create'
            elif entity=='interviews':
                raw_jcid=_v(row,['Job Candidate ID','job_candidate_id'])
                jcid=int(num(raw_jcid) or 0)
                jc=db.get(JobCandidate,jcid) if jcid else None
                if not jc:
                    cand_key=_v(row,['Candidate ID','candidate_id'])
                    job_key=_v(row,['Job ID','job_code'])
                    cand=_candidate_lookup(db,cand_key,str(_v(row,['Candidate Name','candidate_name'])))
                    job_code_value=str(job_key).strip()
                    job=db.query(Job).filter(Job.job_code==job_code_value).first() if job_code_value else None
                    if cand and job:
                        jc=db.query(JobCandidate).filter(JobCandidate.candidate_id==cand.id,JobCandidate.job_id==job.id).first()
                        if not jc:
                            jc=JobCandidate(candidate_id=cand.id,job_id=job.id,stage='Sourced',submitted_by=actor_info().get('username') or 'import')
                            db.add(jc);db.flush()
                if not jc: raise ValueError('Job Candidate not found. Provide a valid Job Candidate ID or Candidate ID + Job ID.')
                vals={'job_candidate_id':jc.id,'scheduled_at':parse_dt(_v(row,['Scheduled At','scheduled_at'])),'round':str(_v(row,['Round','round'],'Interview')),'interviewer':str(_v(row,['Interviewer','interviewer'])),'meeting_link':str(_v(row,['Meeting Link','meeting_link'])),'status':str(_v(row,['Status','status'],'Scheduled')),'feedback':str(_v(row,['Feedback','feedback']))}
                obj=Interview();[setattr(obj,k,v) for k,v in vals.items()];db.add(obj);created+=1;action='create'
            elif entity=='contracts':
                c=_candidate_lookup(db,_v(row,['Candidate ID','candidate_id']),str(_v(row,['Candidate Name','candidate_name'])))
                if not c: raise ValueError('Candidate not found')
                clname=str(_v(row,['Client','Client Name']));cl=db.query(Client).filter(Client.name==clname).first() if clname else None
                vals={'candidate_id':c.id,'client_id':cl.id if cl else None,'job_id':(db.query(Job).filter(Job.job_code==str(_v(row,['Job ID','job_code'])).strip()).first().id if str(_v(row,['Job ID','job_code'])).strip() and db.query(Job).filter(Job.job_code==str(_v(row,['Job ID','job_code'])).strip()).first() else None),'start_date':parse_date(_v(row,['Start Date','start_date'])),'end_date':parse_date(_v(row,['End Date','end_date'])),'billing_rate':num(_v(row,['Billing Rate','billing_rate'])),'salary':num(_v(row,['Salary','salary'])),'notice_period':int(num(_v(row,['Notice Period','notice_period']))) if num(_v(row,['Notice Period','notice_period'])) is not None else None,'renewal_status':str(_v(row,['Renewal Status','renewal_status'],'Not Started')),'renewal_date':parse_date(_v(row,['Renewal Date','renewal_date'])),'status':str(_v(row,['Status','status'],'Active')),'notes':str(_v(row,['Notes','notes'])),'exit_date':parse_date(_v(row,['Exit Date','exit_date'])),'exit_reason':str(_v(row,['Exit Reason','exit_reason'])),'bench_status':str(_v(row,['Bench Status','bench_status'],'Not Bench')),'resource_status':str(_v(row,['Resource Status','resource_status'],'Active'))}
                obj=Contract(**vals);db.add(obj);created+=1;action='create'
            elif entity=='placements':
                c=_candidate_lookup(db,_v(row,['Candidate ID','candidate_id']),str(_v(row,['Candidate Name','candidate_name'])))
                if not c: raise ValueError('Candidate not found')
                clname=str(_v(row,['Client','Client Name']));cl=db.query(Client).filter(Client.name==clname).first() if clname else None
                vals={'candidate_id':c.id,'client_id':cl.id if cl else None,'job_id':(db.query(Job).filter(Job.job_code==str(_v(row,['Job ID','job_code'])).strip()).first().id if str(_v(row,['Job ID','job_code'])).strip() and db.query(Job).filter(Job.job_code==str(_v(row,['Job ID','job_code'])).strip()).first() else None),'joining_date':parse_date(_v(row,['Joining Date','joining_date'])),'salary':num(_v(row,['Salary','salary'])),'billing_amount':num(_v(row,['Billing Amount','billing_amount'])),'recruitment_fee':num(_v(row,['Recruitment Fee','recruitment_fee'])),'invoice_number':str(_v(row,['Invoice Number','invoice_number'])),'invoice_date':parse_date(_v(row,['Invoice Date','invoice_date'])),'payment_due_date':parse_date(_v(row,['Payment Due Date','payment_due_date'])),'payment_status':str(_v(row,['Payment Status','payment_status'],'Pending')),'guarantee_end':parse_date(_v(row,['Guarantee End Date','Guarantee End','guarantee_end'])),'replacement_status':str(_v(row,['Replacement Status','replacement_status'],'Not Applicable')),'remarks':str(_v(row,['Remarks','remarks']))}
                obj=Placement(**vals);db.add(obj);created+=1;action='create'
            db.flush();after=_snapshot(obj);db.add(ImportRow(batch_id=batch.id,entity_type=entity.title().rstrip('s'),entity_id=obj.id,action=action,before_json=json.dumps(before,default=str),after_json=json.dumps(after,default=str),source_row=idx+2))
            if (created+updated)%250==0:db.commit()
        except Exception as e:
            errors+=1;error_rows.append({'row':idx+2,'error':str(e)})
    return created,updated,errors,error_rows

@app.post('/api/import/{entity}/preview')
async def import_entity_preview(entity:str,file:UploadFile=File(...)):
    entity=entity.lower()
    if entity not in IMPORT_DEFINITIONS: raise HTTPException(404,'Unsupported import entity')
    try: df=_read_upload_dataframe(await file.read(),file.filename or '')
    except Exception as e: raise HTTPException(400,f'Could not read file: {e}')
    return {'entity':entity,'rows':len(df),'columns':list(df.columns),'sample':df.head(10).fillna('').to_dict(orient='records')}

@app.post('/api/import/{entity}')
async def import_entity(entity:str,file:UploadFile=File(...),db:Session=Depends(db)):
    entity=entity.lower()
    if entity not in IMPORT_DEFINITIONS: raise HTTPException(404,'Unsupported import entity')
    try: df=_read_upload_dataframe(await file.read(),file.filename or '')
    except Exception as e: raise HTTPException(400,f'Could not read file: {e}')
    batch=ImportBatch(batch_code=f'IMP-{datetime.now().strftime("%Y%m%d-%H%M%S")}-{secrets.token_hex(3).upper()}',entity=entity.title(),filename=file.filename or '',status='Processing',rows_total=len(df),rollback_available=True);db.add(batch);db.flush()
    created,updated,errors,error_rows=_import_entity_rows(entity,df,batch,db)
    batch.status='Completed';batch.created_count=created;batch.updated_count=updated;batch.error_count=errors;db.commit()
    return {'batch_id':batch.id,'batch_code':batch.batch_code,'created':created,'updated':updated,'errors':errors,'error_rows':error_rows[:1000]}

@app.get('/api/audit')
def audit_log(limit:int=500,user_id:Optional[int]=None,entity:str='',action:str='',db:Session=Depends(db)):
    q=db.query(AuditLog)
    if user_id:q=q.filter(AuditLog.user_id==user_id)
    if entity:q=q.filter(AuditLog.entity_type==entity)
    if action:q=q.filter(AuditLog.action==action)
    return [{'id':x.id,'user_id':x.user_id,'username':x.username or 'system','action':x.action,'entity':x.entity_type,'entity_id':x.entity_id,'details':x.details,'ip_address':x.ip_address or '','created_at':x.created_at.isoformat()} for x in q.order_by(AuditLog.created_at.desc()).limit(min(limit,2000)).all()]
@app.get('/api/audit/entity/{entity}/{entity_id}')
def audit_entity(entity:str,entity_id:int,db:Session=Depends(db)):
    return [{'id':x.id,'username':x.username or 'system','action':x.action,'details':x.details,'created_at':x.created_at.isoformat()} for x in db.query(AuditLog).filter(AuditLog.entity_type==entity,AuditLog.entity_id==entity_id).order_by(AuditLog.created_at.desc()).limit(300).all()]
@app.get('/api/settings')
def get_settings():
    with SessionLocal() as s:
        c=company_profile_row(s)
        return {'app_name':settings.app_name,'company_name':c.display_name or c.legal_name or settings.company_name,'database':settings.database_url.split(':',1)[0],'telegram_enabled':settings.telegram_enabled,'telegram_configured':bool(settings.telegram_bot_token and settings.telegram_chat_id),'document_root':settings.document_root,'backup_root':settings.backup_root,'smtp_enabled':settings.smtp_enabled,'smtp_host':settings.smtp_host,'smtp_port':settings.smtp_port,'smtp_username':settings.smtp_username,'smtp_from_email':settings.smtp_from_email,'smtp_use_tls':settings.smtp_use_tls,'smtp_use_ssl':settings.smtp_use_ssl,'smtp_configured':bool(settings.smtp_host and settings.smtp_from_email),'currency':c.currency,'timezone':c.timezone,'date_format':c.date_format,'financial_year':c.financial_year,'logo_path':c.logo_path,'scheduler_enabled':True,'scheduler_interval_seconds':60}
class TelegramIn(BaseModel):enabled:bool;bot_token:str='';chat_id:str=''
@app.post('/api/settings/telegram')
def telegram_settings(x:TelegramIn):
    global settings;token=x.bot_token or settings.telegram_bot_token;chat=x.chat_id or settings.telegram_chat_id;settings.telegram_enabled=x.enabled;settings.telegram_bot_token=token;settings.telegram_chat_id=chat
    env=BASE/'.env';existing=env.read_text() if env.exists() else '';vals={'TELEGRAM_ENABLED':str(x.enabled).lower(),'TELEGRAM_BOT_TOKEN':token,'TELEGRAM_CHAT_ID':chat};lines=[l for l in existing.splitlines() if not any(l.startswith(k+'=') for k in vals)]+[f'{k}={v}' for k,v in vals.items()];env.write_text('\n'.join(lines)+'\n');_tmp=SessionLocal();audit(_tmp,'settings_update','Settings',0,json.dumps({'section':'telegram','enabled':x.enabled,'chat_id':chat}));_tmp.close();return {'ok':True}
class SMTPIn(BaseModel):enabled:bool;host:str='';port:int=587;username:str='';password:str='';from_email:str='';use_tls:bool=True;use_ssl:bool=False
@app.post('/api/settings/email')
def email_settings(x:SMTPIn):
    global settings
    password=x.password or settings.smtp_password
    settings.smtp_enabled=x.enabled;settings.smtp_host=x.host.strip();settings.smtp_port=int(x.port or 587);settings.smtp_username=x.username.strip();settings.smtp_password=password;settings.smtp_from_email=x.from_email.strip() or settings.smtp_username;settings.smtp_use_tls=x.use_tls;settings.smtp_use_ssl=x.use_ssl
    env=BASE/'.env';existing=env.read_text() if env.exists() else ''
    vals={'SMTP_ENABLED':str(settings.smtp_enabled).lower(),'SMTP_HOST':settings.smtp_host,'SMTP_PORT':str(settings.smtp_port),'SMTP_USERNAME':settings.smtp_username,'SMTP_PASSWORD':settings.smtp_password,'SMTP_FROM_EMAIL':settings.smtp_from_email,'SMTP_USE_TLS':str(settings.smtp_use_tls).lower(),'SMTP_USE_SSL':str(settings.smtp_use_ssl).lower()}
    lines=[l for l in existing.splitlines() if not any(l.startswith(k+'=') for k in vals)]+[f'{k}={v}' for k,v in vals.items()]
    env.write_text('\n'.join(lines)+'\n');_tmp=SessionLocal();audit(_tmp,'settings_update','Settings',0,json.dumps({'section':'email','enabled':settings.smtp_enabled,'host':settings.smtp_host,'port':settings.smtp_port,'username':settings.smtp_username,'from_email':settings.smtp_from_email}));_tmp.close();return {'ok':True}

@app.post('/api/settings/telegram/test')
def telegram_test(db:Session=Depends(db)):return {'ok':send_telegram_sync('✅ RecruitIQ Telegram connection test successful.',db,'test:'+datetime.now().strftime('%Y%m%d%H%M%S'),'test')[0]}

class TelegramRecipientIn(BaseModel):
    name:str
    recipient_type:str='private'
    chat_id:str=''
    username:str=''
    phone_number:str=''
    title:str=''
    notes:str=''
    active:bool=True

class TelegramSendIn(BaseModel):
    recipient_ids:list[int]
    message:str
    disable_notification:bool=False

async def telegram_api(method:str, payload:dict|None=None):
    if not settings.telegram_bot_token:
        raise HTTPException(400,'Telegram bot token is not configured')
    url=f'https://api.telegram.org/bot{settings.telegram_bot_token}/{method}'
    try:
        async with httpx.AsyncClient(timeout=30) as client:
            r=await client.post(url,json=payload or {})
            data=r.json()
            if not data.get('ok'):
                raise HTTPException(400,data.get('description') or f'Telegram API error ({r.status_code})')
            return data.get('result')
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(502,f'Could not reach Telegram: {e}')

@app.get('/api/telegram/recipients')
def telegram_recipients(db:Session=Depends(db)):
    rows=db.query(TelegramRecipient).order_by(TelegramRecipient.active.desc(),TelegramRecipient.name.asc()).all()
    return [{'id':x.id,'name':x.name,'recipient_type':x.recipient_type,'chat_id':x.chat_id,'username':x.username or '','phone_number':x.phone_number or '','title':x.title or '','notes':x.notes or '','active':x.active,'created_at':x.created_at.isoformat() if x.created_at else '','updated_at':x.updated_at.isoformat() if x.updated_at else ''} for x in rows]

@app.post('/api/telegram/recipients')
def create_telegram_recipient(x:TelegramRecipientIn,db:Session=Depends(db)):
    if x.recipient_type not in {'private','group','channel'}: raise HTTPException(400,'Recipient type must be private, group or channel')
    chat_id=x.chat_id.strip()
    if not chat_id: raise HTTPException(400,'Chat ID is required. For private users, Telegram bots need the chat ID after the user has started the bot.')
    if db.query(TelegramRecipient).filter(TelegramRecipient.chat_id==chat_id).first(): raise HTTPException(409,'A Telegram recipient with this chat ID already exists')
    r=TelegramRecipient(name=x.name.strip(),recipient_type=x.recipient_type,chat_id=chat_id,username=x.username.strip(),phone_number=x.phone_number.strip(),title=x.title.strip(),notes=x.notes.strip(),active=x.active)
    db.add(r);db.commit();db.refresh(r);return {'ok':True,'id':r.id}

@app.put('/api/telegram/recipients/{rid}')
def update_telegram_recipient(rid:int,x:TelegramRecipientIn,db:Session=Depends(db)):
    r=db.get(TelegramRecipient,rid)
    if not r: raise HTTPException(404,'Telegram recipient not found')
    if x.recipient_type not in {'private','group','channel'}: raise HTTPException(400,'Invalid recipient type')
    chat_id=x.chat_id.strip()
    if not chat_id: raise HTTPException(400,'Chat ID is required')
    dupe=db.query(TelegramRecipient).filter(TelegramRecipient.chat_id==chat_id,TelegramRecipient.id!=rid).first()
    if dupe: raise HTTPException(409,'Another Telegram recipient already uses this chat ID')
    r.name=x.name.strip();r.recipient_type=x.recipient_type;r.chat_id=chat_id;r.username=x.username.strip();r.phone_number=x.phone_number.strip();r.title=x.title.strip();r.notes=x.notes.strip();r.active=x.active
    db.commit();return {'ok':True}

@app.delete('/api/telegram/recipients/{rid}')
def delete_telegram_recipient(rid:int,db:Session=Depends(db)):
    r=db.get(TelegramRecipient,rid)
    if not r: raise HTTPException(404,'Telegram recipient not found')
    db.delete(r);db.commit();return {'ok':True}

@app.post('/api/telegram/sync')
async def telegram_sync(db:Session=Depends(db)):
    # getUpdates is the simplest LAN-friendly way to discover private chats and groups that have interacted with this bot.
    result=await telegram_api('getUpdates',{'limit':100,'timeout':0,'allowed_updates':['message','my_chat_member','chat_member']})
    seen={}
    for u in result or []:
        chat=None
        msg=u.get('message') or u.get('edited_message') or u.get('channel_post')
        if msg: chat=msg.get('chat')
        if not chat and u.get('my_chat_member'): chat=(u['my_chat_member'].get('chat') or {})
        if not chat and u.get('chat_member'): chat=(u['chat_member'].get('chat') or {})
        if not chat or 'id' not in chat: continue
        cid=str(chat['id']); seen[cid]=chat
    added=[];existing=[]
    for cid,ch in seen.items():
        r=db.query(TelegramRecipient).filter(TelegramRecipient.chat_id==cid).first()
        title=ch.get('title') or ' '.join([x for x in [ch.get('first_name'),ch.get('last_name')] if x]) or ch.get('username') or cid
        typ=ch.get('type') or 'private'
        if typ not in {'private','group','supergroup','channel'}: continue
        rtype='private' if typ=='private' else ('group' if typ in {'group','supergroup'} else 'channel')
        if r:
            r.name=title;r.title=ch.get('title') or r.title;r.username=ch.get('username') or r.username;existing.append(r.id)
        else:
            r=TelegramRecipient(name=title,recipient_type=rtype,chat_id=cid,username=ch.get('username') or '',title=ch.get('title') or '',active=True)
            db.add(r);db.flush();added.append(r.id)
    db.commit()
    return {'ok':True,'found':len(seen),'added':len(added),'updated':len(existing),'note':'Private users appear only after they interact with/start the bot; groups/channels must be known to the bot.'}

@app.post('/api/telegram/send')
async def telegram_send_many(x:TelegramSendIn,db:Session=Depends(db)):
    msg=x.message.strip()
    if not msg: raise HTTPException(400,'Message cannot be empty')
    if not x.recipient_ids: raise HTTPException(400,'Select at least one recipient')
    recipients=db.query(TelegramRecipient).filter(TelegramRecipient.id.in_(x.recipient_ids),TelegramRecipient.active==True).all()
    if not recipients: raise HTTPException(400,'No active Telegram recipients selected')
    sent=failed=0;results=[]
    for r in recipients:
        log=TelegramMessageLog(recipient_id=r.id,chat_id=r.chat_id,recipient_name=r.name,recipient_type=r.recipient_type,message=msg,status='pending')
        db.add(log);db.commit();db.refresh(log)
        try:
            result=await telegram_api('sendMessage',{'chat_id':r.chat_id,'text':msg,'disable_notification':bool(x.disable_notification)})
            log.status='sent';log.telegram_message_id=result.get('message_id') if isinstance(result,dict) else None;log.sent_at=datetime.utcnow();sent+=1
            results.append({'recipient_id':r.id,'name':r.name,'ok':True})
        except HTTPException as e:
            log.status='failed';log.error=str(e.detail);failed+=1;results.append({'recipient_id':r.id,'name':r.name,'ok':False,'error':str(e.detail)})
        db.commit()
    return {'ok':failed==0,'sent':sent,'failed':failed,'results':results}

@app.get('/api/telegram/messages')
def telegram_messages(limit:int=200,db:Session=Depends(db)):
    rows=db.query(TelegramMessageLog).order_by(TelegramMessageLog.created_at.desc()).limit(min(limit,1000)).all()
    return [{'id':x.id,'recipient_name':x.recipient_name,'recipient_type':x.recipient_type,'chat_id':x.chat_id,'message':x.message,'status':x.status,'error':x.error or '','sent_at':x.sent_at.isoformat() if x.sent_at else '','created_at':x.created_at.isoformat() if x.created_at else ''} for x in rows]

@app.get('/api/telegram/recipient/{rid}')
async def telegram_recipient_info(rid:int,db:Session=Depends(db)):
    r=db.get(TelegramRecipient,rid)
    if not r: raise HTTPException(404,'Telegram recipient not found')
    try: chat=await telegram_api('getChat',{'chat_id':r.chat_id})
    except HTTPException as e: chat={'error':str(e.detail)}
    return {'recipient':{'id':r.id,'name':r.name,'recipient_type':r.recipient_type,'chat_id':r.chat_id,'username':r.username,'phone_number':r.phone_number,'title':r.title,'active':r.active},'telegram':chat}


# ===================== Enterprise / Administration extensions =====================

def company_profile_row(db:Session):
    row=db.get(CompanyProfile,1)
    if not row:
        row=CompanyProfile(id=1,legal_name=settings.company_name,display_name=settings.company_name,timezone=settings.timezone,currency='INR',date_format='DD-MM-YYYY',financial_year=f'{datetime.now().year}-{str(datetime.now().year+1)[-2:]}')
        db.add(row);db.commit();db.refresh(row)
    return row

def serialize_company(c):
    return {k:getattr(c,k) or '' for k in ['id','legal_name','display_name','logo_path','address','city','state','country','pin','phone','email','website','gst_number','pan_number','registration_number','currency','timezone','date_format','financial_year','primary_contact_name','primary_contact_email','primary_contact_phone','email_signature','telegram_signature','footer_text','brand_color','secondary_color']}

@app.get('/api/company-profile')
def get_company_profile(db:Session=Depends(db)):
    return serialize_company(company_profile_row(db))

class CompanyProfileIn(BaseModel):
    legal_name:str='';display_name:str='';address:str='';city:str='';state:str='';country:str='India';pin:str='';phone:str='';email:str='';website:str='';gst_number:str='';pan_number:str='';registration_number:str='';currency:str='INR';timezone:str='Asia/Kolkata';date_format:str='DD-MM-YYYY';financial_year:str='';primary_contact_name:str='';primary_contact_email:str='';primary_contact_phone:str='';email_signature:str='';telegram_signature:str='';footer_text:str='';brand_color:str='#2563eb';secondary_color:str='#0f172a'

@app.put('/api/company-profile')
def update_company_profile(x:CompanyProfileIn,db:Session=Depends(db)):
    c=company_profile_row(db)
    for k,v in x.model_dump().items():setattr(c,k,v)
    c.updated_at=datetime.utcnow();db.commit()
    settings.company_name=c.display_name or c.legal_name or settings.company_name
    audit(db,'company_profile_update','CompanyProfile',c.id,json.dumps({'display_name':c.display_name,'legal_name':c.legal_name,'currency':c.currency,'timezone':c.timezone}))
    return serialize_company(c)

@app.post('/api/company-profile/logo')
async def upload_company_logo(file:UploadFile=File(...),db:Session=Depends(db)):
    c=company_profile_row(db);safe=Path(file.filename or 'logo').name
    ext=Path(safe).suffix.lower()
    if ext not in {'.png','.jpg','.jpeg','.webp','.svg'}:raise HTTPException(400,'Logo must be PNG, JPG, JPEG, WEBP or SVG')
    folder=Path(settings.document_root)/'Company';folder.mkdir(parents=True,exist_ok=True)
    dest=folder/f'company_logo{ext}';dest.write_bytes(await file.read());c.logo_path=str(dest);db.commit()
    return {'ok':True,'logo_path':c.logo_path,'scheduler_enabled':True,'scheduler_interval_seconds':60}

class BranchIn(BaseModel):name:str;code:str='';address:str='';city:str='';state:str='';country:str='India';active:bool=True
class DepartmentIn(BaseModel):name:str;code:str='';active:bool=True
class TeamIn(BaseModel):name:str;department_id:Optional[int]=None;branch_id:Optional[int]=None;manager_user_id:Optional[int]=None;active:bool=True

@app.get('/api/org/branches')
def get_branches(db:Session=Depends(db)):
    return [{'id':x.id,'name':x.name,'code':x.code or '','address':x.address or '','city':x.city or '','state':x.state or '','country':x.country or '','active':x.active} for x in db.query(Branch).order_by(Branch.name).all()]
@app.post('/api/org/branches')
def create_branch(x:BranchIn,db:Session=Depends(db)):
    b=Branch(**x.model_dump());db.add(b);db.commit();return {'ok':True,'id':b.id}
@app.put('/api/org/branches/{bid}')
def update_branch(bid:int,x:BranchIn,db:Session=Depends(db)):
    b=db.get(Branch,bid)
    if not b:raise HTTPException(404,'Branch not found')
    for k,v in x.model_dump().items():setattr(b,k,v)
    db.commit();return {'ok':True}
@app.delete('/api/org/branches/{bid}')
def delete_branch(bid:int,db:Session=Depends(db)):
    b=db.get(Branch,bid)
    if not b:raise HTTPException(404,'Branch not found')
    db.delete(b);db.commit();return {'ok':True}

@app.get('/api/org/departments')
def get_departments(db:Session=Depends(db)):
    return [{'id':x.id,'name':x.name,'code':x.code or '','active':x.active} for x in db.query(Department).order_by(Department.name).all()]
@app.post('/api/org/departments')
def create_department(x:DepartmentIn,db:Session=Depends(db)):
    d=Department(**x.model_dump());db.add(d);db.commit();return {'ok':True,'id':d.id}
@app.put('/api/org/departments/{did}')
def update_department(did:int,x:DepartmentIn,db:Session=Depends(db)):
    d=db.get(Department,did)
    if not d:raise HTTPException(404,'Department not found')
    for k,v in x.model_dump().items():setattr(d,k,v)
    db.commit();return {'ok':True}
@app.delete('/api/org/departments/{did}')
def delete_department(did:int,db:Session=Depends(db)):
    d=db.get(Department,did)
    if not d:raise HTTPException(404,'Department not found')
    db.delete(d);db.commit();return {'ok':True}

@app.get('/api/org/teams')
def get_teams(db:Session=Depends(db)):
    out=[]
    for x in db.query(Team).order_by(Team.name).all():
        d=db.get(Department,x.department_id) if x.department_id else None;b=db.get(Branch,x.branch_id) if x.branch_id else None;u=db.get(User,x.manager_user_id) if x.manager_user_id else None
        out.append({'id':x.id,'name':x.name,'department_id':x.department_id,'department':d.name if d else '','branch_id':x.branch_id,'branch':b.name if b else '','manager_user_id':x.manager_user_id,'manager':(u.full_name or u.username) if u else '','active':x.active})
    return out
@app.post('/api/org/teams')
def create_team(x:TeamIn,db:Session=Depends(db)):
    t=Team(**x.model_dump());db.add(t);db.commit();return {'ok':True,'id':t.id}
@app.put('/api/org/teams/{tid}')
def update_team(tid:int,x:TeamIn,db:Session=Depends(db)):
    t=db.get(Team,tid)
    if not t:raise HTTPException(404,'Team not found')
    for k,v in x.model_dump().items():setattr(t,k,v)
    db.commit();return {'ok':True}
@app.delete('/api/org/teams/{tid}')
def delete_team(tid:int,db:Session=Depends(db)):
    t=db.get(Team,tid)
    if not t:raise HTTPException(404,'Team not found')
    db.delete(t);db.commit();return {'ok':True}

class TaskIn(BaseModel):title:str;description:str='';due_at:Optional[str]=None;priority:str='Medium';status:str='Pending';assigned_user_id:Optional[int]=None;entity_type:str='';entity_id:Optional[int]=None

@app.get('/api/tasks/calendar')
def tasks_calendar(start:str='',end:str='',db:Session=Depends(db)):
    sd=parse_date(start) if start else date.today()-timedelta(days=30);ed=parse_date(end) if end else date.today()+timedelta(days=90)
    rows=db.query(Task).filter(Task.due_at.isnot(None)).order_by(Task.due_at).all();out=[]
    for t in rows:
        d=t.due_at.date() if t.due_at else None
        if d and sd<=d<=ed: out.append({'id':t.id,'title':t.title,'start':t.due_at.isoformat(),'end':t.due_at.isoformat(),'status':t.status,'priority':t.priority,'assigned_to':(db.get(User,t.assigned_user_id).full_name if t.assigned_user_id and db.get(User,t.assigned_user_id) else ''),'entity_type':t.entity_type,'entity_id':t.entity_id})
    return out

@app.get('/api/tasks')
def get_tasks(status:str='',assigned_user_id:Optional[int]=None,from_date:str='',to_date:str='',db:Session=Depends(db)):
    q=db.query(Task)
    if status:q=q.filter(Task.status==status)
    if assigned_user_id:q=q.filter(Task.assigned_user_id==assigned_user_id)
    if from_date:q=q.filter(Task.due_at>=datetime.combine(parse_date(from_date),datetime.min.time()))
    if to_date:q=q.filter(Task.due_at<=datetime.combine(parse_date(to_date),datetime.max.time()))
    out=[]
    for t in q.order_by(Task.due_at.asc().nullslast(),Task.id.desc()).limit(5000).all():
        u=db.get(User,t.assigned_user_id) if t.assigned_user_id else None
        creator=db.get(User,getattr(t,'created_by_user_id',None)) if getattr(t,'created_by_user_id',None) else None
        out.append({'id':t.id,'title':t.title,'description':t.description or '','due_at':t.due_at.isoformat() if t.due_at else '','priority':t.priority,'status':t.status,'assigned_user_id':t.assigned_user_id,'assigned_to':(u.full_name or u.username) if u else '','created_by_user_id':getattr(t,'created_by_user_id',None),'created_by':(creator.full_name or creator.username) if creator else '','entity_type':t.entity_type or '','entity_id':t.entity_id,'completed_at':t.completed_at.isoformat() if t.completed_at else '','created_at':t.created_at.isoformat() if t.created_at else ''})
    return out
@app.post('/api/tasks')
def create_task(x:TaskIn,db:Session=Depends(db)):
    data=x.model_dump();data['due_at']=parse_dt(x.due_at);data['assigned_user_id']=data['assigned_user_id'] or actor_info().get('id')
    if data['assigned_user_id'] and not db.get(User,data['assigned_user_id']):raise HTTPException(422,'Assigned user was not found')
    t=Task(**data);db.add(t);db.commit();return {'ok':True,'id':t.id}
@app.put('/api/tasks/{tid}')
def update_task(tid:int,x:TaskIn,db:Session=Depends(db)):
    t=db.get(Task,tid)
    if not t:raise HTTPException(404,'Task not found')
    data=x.model_dump();data['due_at']=parse_dt(x.due_at)
    for k,v in data.items():setattr(t,k,v)
    if t.status=='Completed' and not t.completed_at:t.completed_at=datetime.utcnow()
    if t.status!='Completed':t.completed_at=None
    db.commit();return {'ok':True}
@app.delete('/api/tasks/{tid}')
def delete_task(tid:int,db:Session=Depends(db)):
    t=db.get(Task,tid)
    if not t:raise HTTPException(404,'Task not found')
    db.delete(t);db.commit();return {'ok':True}

class CommunicationIn(BaseModel):candidate_id:Optional[int]=None;client_id:Optional[int]=None;job_id:Optional[int]=None;channel:str='Note';direction:str='outbound';recipient:str='';subject:str='';message:str='';status:str='Logged'
@app.get('/api/communications')
def get_communications(candidate_id:Optional[int]=None,client_id:Optional[int]=None,job_id:Optional[int]=None,channel:str='',db:Session=Depends(db)):
    q=db.query(Communication)
    if candidate_id:q=q.filter(Communication.candidate_id==candidate_id)
    if client_id:q=q.filter(Communication.client_id==client_id)
    if job_id:q=q.filter(Communication.job_id==job_id)
    if channel:q=q.filter(Communication.channel==channel)
    return [{'id':x.id,'candidate_id':x.candidate_id,'client_id':x.client_id,'job_id':x.job_id,'channel':x.channel,'direction':x.direction,'recipient':x.recipient,'subject':x.subject,'message':x.message,'status':x.status,'created_at':x.created_at.isoformat()} for x in q.order_by(Communication.created_at.desc()).limit(2000).all()]
@app.post('/api/communications')
def create_communication(x:CommunicationIn,db:Session=Depends(db)):
    c=Communication(**x.model_dump());db.add(c);db.commit();return {'ok':True,'id':c.id}
@app.put('/api/communications/{cid}')
def update_communication(cid:int,x:CommunicationIn,db:Session=Depends(db)):
    c=db.get(Communication,cid)
    if not c: raise HTTPException(404,'Communication not found')
    for k,v in x.model_dump().items(): setattr(c,k,v)
    db.commit(); return {'ok':True}

@app.delete('/api/communications/{cid}')
def delete_communication(cid:int,db:Session=Depends(db)):
    c=db.get(Communication,cid)
    if not c: raise HTTPException(404,'Communication not found')
    db.delete(c);db.commit();return {'ok':True}

class EmailTemplateIn(BaseModel):name:str;subject:str;body:str;active:bool=True
@app.get('/api/email-templates')
def get_email_templates(db:Session=Depends(db)):
    return [{'id':x.id,'name':x.name,'subject':x.subject,'body':x.body,'active':x.active} for x in db.query(EmailTemplate).order_by(EmailTemplate.name).all()]
@app.post('/api/email-templates')
def create_email_template(x:EmailTemplateIn,db:Session=Depends(db)):
    e=EmailTemplate(**x.model_dump());db.add(e);db.commit();return {'ok':True,'id':e.id}
@app.put('/api/email-templates/{eid}')
def update_email_template(eid:int,x:EmailTemplateIn,db:Session=Depends(db)):
    e=db.get(EmailTemplate,eid)
    if not e:raise HTTPException(404,'Template not found')
    for k,v in x.model_dump().items():setattr(e,k,v)
    db.commit();return {'ok':True}
@app.delete('/api/email-templates/{eid}')
def delete_email_template(eid:int,db:Session=Depends(db)):
    e=db.get(EmailTemplate,eid)
    if not e:raise HTTPException(404,'Template not found')
    db.delete(e);db.commit();return {'ok':True}

class SavedSearchIn(BaseModel):name:str;entity:str='candidates';filters:dict={};shared:bool=False
@app.get('/api/saved-searches')
def get_saved_searches(entity:str='candidates',db:Session=Depends(db)):
    rows=db.query(SavedSearch).filter(or_(SavedSearch.owner_user_id==actor_info().get('id'),SavedSearch.shared==True,SavedSearch.owner_user_id.is_(None))).filter(SavedSearch.entity==entity).order_by(SavedSearch.name).all()
    return [{'id':x.id,'name':x.name,'entity':x.entity,'filters':json.loads(x.filters or '{}'),'shared':x.shared,'owner_user_id':x.owner_user_id} for x in rows]
@app.post('/api/saved-searches')
def create_saved_search(x:SavedSearchIn,db:Session=Depends(db)):
    r=SavedSearch(name=x.name,entity=x.entity,filters=json.dumps(x.filters),shared=x.shared,owner_user_id=actor_info().get('id'));db.add(r);db.commit();return {'ok':True,'id':r.id}
@app.delete('/api/saved-searches/{sid}')
def delete_saved_search(sid:int,db:Session=Depends(db)):
    r=db.get(SavedSearch,sid)
    if not r:raise HTTPException(404,'Saved search not found')
    if r.owner_user_id not in {actor_info().get('id'),None} and actor_info().get('username') not in {'admin'}:raise HTTPException(403,'Not your saved search')
    db.delete(r);db.commit();return {'ok':True}

class WorkflowRuleIn(BaseModel):name:str;event_type:str;condition_value:str='';action_type:str='create_task';action_config:dict={};active:bool=True
@app.get('/api/workflow-rules')
def get_workflow_rules(db:Session=Depends(db)):
    return [{'id':x.id,'name':x.name,'event_type':x.event_type,'condition_value':x.condition_value,'action_type':x.action_type,'action_config':json.loads(x.action_config or '{}'),'active':x.active} for x in db.query(WorkflowRule).order_by(WorkflowRule.name).all()]
@app.post('/api/workflow-rules')
def create_workflow_rule(x:WorkflowRuleIn,db:Session=Depends(db)):
    r=WorkflowRule(name=x.name,event_type=x.event_type,condition_value=x.condition_value,action_type=x.action_type,action_config=json.dumps(x.action_config),active=x.active);db.add(r);db.commit();return {'ok':True,'id':r.id}
@app.put('/api/workflow-rules/{rid}')
def update_workflow_rule(rid:int,x:WorkflowRuleIn,db:Session=Depends(db)):
    r=db.get(WorkflowRule,rid)
    if not r:raise HTTPException(404,'Workflow rule not found')
    r.name=x.name;r.event_type=x.event_type;r.condition_value=x.condition_value;r.action_type=x.action_type;r.action_config=json.dumps(x.action_config);r.active=x.active;db.commit();return {'ok':True}
@app.delete('/api/workflow-rules/{rid}')
def delete_workflow_rule(rid:int,db:Session=Depends(db)):
    r=db.get(WorkflowRule,rid)
    if not r:raise HTTPException(404,'Workflow rule not found')
    db.delete(r);db.commit();return {'ok':True}

def create_task_internal(db,title,description='',due_at=None,assigned_user_id=None,entity_type='',entity_id=None,priority='Medium'):
    t=Task(title=title,description=description,due_at=due_at,assigned_user_id=assigned_user_id,entity_type=entity_type,entity_id=entity_id,priority=priority);db.add(t);return t

def run_workflow_rules(db):
    today=date.today();created=[];messages=[]
    for r in db.query(WorkflowRule).filter_by(active=True).all():
        try: cfg=json.loads(r.action_config or '{}')
        except: cfg={}
        n=int(r.condition_value or 0) if str(r.condition_value or '').isdigit() else 0
        matched=[]
        if r.event_type=='contract_expiry_days':
            for c in db.query(Contract).filter(Contract.end_date.isnot(None)).all():
                days=(c.end_date-today).days
                if days==n:matched.append(('contract',c.id,days,c.candidate_id))
        elif r.event_type=='document_expiry_days':
            for d in db.query(Document).filter(Document.expiry_date.isnot(None)).all():
                days=(d.expiry_date-today).days
                if days==n:matched.append(('document',d.id,days,d.candidate_id))
        elif r.event_type=='followup_overdue_days':
            cutoff=today-timedelta(days=n)
            for a in db.query(Activity).filter(Activity.next_action_date.isnot(None),Activity.next_action_date<=cutoff).all():matched.append(('followup',a.id,(today-a.next_action_date).days,a.candidate_id))
        elif r.event_type=='requirement_age_days':
            cutoff=today-timedelta(days=n)
            for j in db.query(Job).filter(Job.open_date.isnot(None),Job.open_date<=cutoff,Job.status=='Open').all():matched.append(('job',j.id,(today-j.open_date).days,None))
        elif r.event_type=='interview_feedback_hours':
            cutoff=datetime.utcnow()-timedelta(hours=n)
            for i in db.query(Interview).filter(Interview.status=='Feedback Pending',Interview.scheduled_at<=cutoff).all():matched.append(('interview',i.id,n,None))
        for et,eid,val,cid in matched:
            key=f'workflow:{r.id}:{et}:{eid}:{today}'
            if db.query(AlertLog).filter_by(alert_key=key).first():continue
            entity_name='';
            if cid:
                cc=db.get(Candidate,cid);entity_name=f'{cc.first_name or ""} {cc.last_name or ""}'.strip() if cc else f'#{cid}'
            if r.action_type=='create_task':
                task_title=cfg.get('title') or f'{r.name}: {entity_name or et.title()}';assigned=cfg.get('assigned_user_id') or actor_info().get('id')
                create_task_internal(db,task_title,cfg.get('description',''),datetime.utcnow(),assigned,et,eid,cfg.get('priority','Medium'));created.append(task_title)
            elif r.action_type=='telegram':
                text=cfg.get('message') or f'🔔 {r.name}\n{entity_name or et.title()}\nReference: {eid}';ok,detail=send_telegram_sync(text,db,key,'workflow');messages.append({'rule':r.name,'ok':ok,'detail':detail})
                continue
            db.add(AlertLog(alert_key=key,alert_type='workflow',message=r.name,channel='internal',status='created'))
    db.commit();return {'tasks_created':created,'telegram':messages}

@app.post('/api/workflows/run')
def workflows_run(db:Session=Depends(db)): return {'ok':True,**run_workflow_rules(db)}

@app.get('/api/reports/summary')
def report_summary(db:Session=Depends(db)):
    t=date.today();
    return {'candidates':db.query(Candidate).count(),'active_candidates':db.query(Candidate).filter(Candidate.status!='Archived').count(),'open_jobs':db.query(Job).filter(Job.status=='Open').count(),'clients':db.query(Client).count(),'interviews':db.query(Interview).count(),'pending_feedback':db.query(Interview).filter(Interview.status=='Feedback Pending').count(),'offers':db.query(Offer).count(),'pending_offers':db.query(Offer).filter(Offer.status=='Pending').count(),'placements':db.query(Placement).count(),'active_contracts':db.query(Contract).filter(Contract.status=='Active').count(),'contract_expiring_30':db.query(Contract).filter(Contract.end_date.between(t,t+timedelta(days=30))).count(),'revenue':float(db.query(func.coalesce(func.sum(Placement.recruitment_fee),0)).scalar() or 0),'outstanding':float(db.query(func.coalesce(func.sum(Placement.recruitment_fee),0)).filter(Placement.payment_status!='Paid').scalar() or 0)}
@app.get('/api/reports/recruiter')
def report_recruiters(db:Session=Depends(db)):
    names=sorted({x.recruiter for x in db.query(Candidate).filter(Candidate.recruiter!='').all()})
    out=[]
    for name in names:
        out.append({'recruiter':name,'candidates':sum(name in t for t in mine),'jobs':db.query(Job).filter(Job.recruiter==name).count(),'placements':db.query(Placement).join(Candidate,Placement.candidate_id==Candidate.id).filter(Candidate.recruiter==name).count()})
    return out
@app.get('/api/reports/client')
def report_clients(db:Session=Depends(db)):
    out=[]
    for c in db.query(Client).order_by(Client.name).all():
        out.append({'client':c.name,'jobs':db.query(Job).filter(Job.client_id==c.id).count(),'placements':db.query(Placement).filter(Placement.client_id==c.id).count(),'revenue':float(db.query(func.coalesce(func.sum(Placement.recruitment_fee),0)).filter(Placement.client_id==c.id).scalar() or 0)})
    return out
@app.get('/api/reports/funnel')
def report_funnel(db:Session=Depends(db)):
    return [{'stage':stage,'count':db.query(JobCandidate).filter(JobCandidate.stage==stage).count()} for stage in ['Sourced','Screening','Interested','Submitted','Client Shortlist','Interview','Selected','Offer','Joining','Rejected','Withdrawn']]

@app.get('/api/reports/data-quality')
def report_data_quality(db:Session=Depends(db)):
    total=db.query(Candidate).count()
    missing={
        'Missing phone':db.query(Candidate).filter(or_(Candidate.phone==None,Candidate.phone=='')).count(),
        'Missing email':db.query(Candidate).filter(or_(Candidate.email==None,Candidate.email=='')).count(),
        'Missing company':db.query(Candidate).filter(or_(Candidate.current_company==None,Candidate.current_company=='')).count(),
        'Missing experience':db.query(Candidate).filter(Candidate.total_experience==None).count(),
        'Missing notice period':db.query(Candidate).filter(Candidate.notice_period==None).count(),
        'Missing recruiter':db.query(Candidate).filter(or_(Candidate.recruiter==None,Candidate.recruiter=='')).count(),
        'Potential duplicate phone/email':0,
        'Profiles not verified >180d':db.query(Candidate).filter(or_(Candidate.last_verified==None,Candidate.last_verified<date.today()-timedelta(days=180))).count(),
    }
    dup_phone=db.query(Candidate.phone).filter(Candidate.phone!='',Candidate.phone!=None).group_by(Candidate.phone).having(func.count(Candidate.id)>1).count()
    dup_email=db.query(Candidate.email).filter(Candidate.email!='',Candidate.email!=None).group_by(Candidate.email).having(func.count(Candidate.id)>1).count()
    missing['Potential duplicate phone/email']=dup_phone+dup_email
    return {'total_candidates':total,'metrics':missing}

@app.get('/api/system/health')
def system_health(db:Session=Depends(db)):
    root=Path(settings.document_root);usage=shutil.disk_usage(root.parent if root.parent.exists() else BASE)
    doc_count=db.query(Document).count();
    last_backup=max(Path(settings.backup_root).glob('*.zip'),default=None,key=lambda p:p.stat().st_mtime if p.exists() else 0)
    return {'status':'ok','database':settings.database_url.split(':',1)[0],'document_root':str(root),'documents':doc_count,'disk_total_gb':round(usage.total/1024**3,2),'disk_free_gb':round(usage.free/1024**3,2),'backup_last':last_backup.name if last_backup else 'Never','telegram_configured':bool(settings.telegram_bot_token),'smtp_configured':bool(settings.smtp_host and settings.smtp_from_email)}

class RestoreMode(BaseModel):confirm:bool=False
@app.post('/api/backup/restore')
async def restore_backup(file:UploadFile=File(...),db:Session=Depends(db)):
    if not settings.database_url.startswith('sqlite:///'):raise HTTPException(400,'Restore assistant currently supports SQLite database backups only; use PostgreSQL native backups for PostgreSQL.')
    if not (file.filename or '').lower().endswith('.zip'):raise HTTPException(400,'Upload a RecruitIQ backup ZIP')
    raw=await file.read();tmp=Path(settings.backup_root)/'_restore_upload.zip';tmp.write_bytes(raw)
    db_path=Path(settings.database_url.replace('sqlite:///',''))
    with zipfile.ZipFile(tmp) as z:
        names=set(z.namelist());db_name='database/recruitiq.db'
        if db_name not in names:raise HTTPException(400,'Backup ZIP does not contain database/recruitiq.db')
        safety=Path(settings.backup_root)/f'pre_restore_{datetime.now().strftime("%Y%m%d_%H%M%S")}.db'
        if db_path.exists():shutil.copy2(db_path,safety)
        z.extract(db_name,Path(settings.backup_root)/'_restore_extract')
        restored=Path(settings.backup_root)/'_restore_extract'/db_name
        db.close();shutil.copy2(restored,db_path)
    tmp.unlink(missing_ok=True);return {'ok':True,'message':'SQLite database restored. Restart RecruitIQ to reload the application schema.','safety_backup':str(safety) if 'safety' in locals() else ''}

class CandidateSkillIn(BaseModel):skill:str;years:Optional[float]=None;skill_type:str='Primary'
@app.get('/api/candidates/{cid}/skills')
def candidate_skills(cid:int,db:Session=Depends(db)):
    return [{'id':x.id,'skill':x.skill,'years':x.years,'skill_type':x.skill_type} for x in db.query(CandidateSkill).filter_by(candidate_id=cid).order_by(CandidateSkill.skill).all()]
@app.post('/api/candidates/{cid}/skills')
def add_candidate_skill(cid:int,x:CandidateSkillIn,db:Session=Depends(db)):
    if not db.get(Candidate,cid):raise HTTPException(404,'Candidate not found')
    r=CandidateSkill(candidate_id=cid,**x.model_dump());db.add(r);db.commit();return {'ok':True,'id':r.id}
@app.delete('/api/candidate-skills/{sid}')
def delete_candidate_skill(sid:int,db:Session=Depends(db)):
    r=db.get(CandidateSkill,sid)
    if not r:raise HTTPException(404,'Skill not found')
    db.delete(r);db.commit();return {'ok':True}

class EducationIn(BaseModel):degree:str='';specialization:str='';institution:str='';year:str=''
@app.get('/api/candidates/{cid}/education')
def candidate_education(cid:int,db:Session=Depends(db)):
    return [{'id':x.id,'degree':x.degree,'specialization':x.specialization,'institution':x.institution,'year':x.year} for x in db.query(CandidateEducation).filter_by(candidate_id=cid).order_by(CandidateEducation.year.desc()).all()]
@app.post('/api/candidates/{cid}/education')
def add_candidate_education(cid:int,x:EducationIn,db:Session=Depends(db)):
    if not db.get(Candidate,cid):raise HTTPException(404,'Candidate not found')
    r=CandidateEducation(candidate_id=cid,**x.model_dump());db.add(r);db.commit();return {'ok':True,'id':r.id}
@app.delete('/api/candidate-education/{eid}')
def delete_candidate_education(eid:int,db:Session=Depends(db)):
    r=db.get(CandidateEducation,eid)
    if not r:raise HTTPException(404,'Education record not found')
    db.delete(r);db.commit();return {'ok':True}


@app.put('/api/candidate-skills/{sid}')
def update_candidate_skill(sid:int,x:CandidateSkillIn,db:Session=Depends(db)):
    r=db.get(CandidateSkill,sid)
    if not r: raise HTTPException(404,'Skill record not found')
    r.skill=x.skill.strip(); r.years=x.years; r.skill_type=x.skill_type or 'Primary'; db.commit(); return {'ok':True}

@app.put('/api/candidate-education/{eid}')
def update_candidate_education(eid:int,x:EducationIn,db:Session=Depends(db)):
    r=db.get(CandidateEducation,eid)
    if not r: raise HTTPException(404,'Education record not found')
    for k,v in x.model_dump().items(): setattr(r,k,v)
    db.commit(); return {'ok':True}

@app.get('/api/candidates/{cid}/client-profile')
def candidate_client_profile(cid:int,include_contact:bool=False,db:Session=Depends(db)):
    c=db.get(Candidate,cid)
    if not c: raise HTTPException(404,'Candidate not found')
    skills=db.query(CandidateSkill).filter_by(candidate_id=cid).order_by(CandidateSkill.skill_type,CandidateSkill.skill).all()
    edu=db.query(CandidateEducation).filter_by(candidate_id=cid).order_by(CandidateEducation.year.desc()).all()
    emp=db.query(Employment).filter_by(candidate_id=cid).order_by(Employment.start_date.desc()).all()
    # Client-facing profile intentionally omits personal contact details by default.
    from reportlab.lib.pagesizes import A4
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image as RLImage
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.enums import TA_CENTER
    bio=io.BytesIO()
    doc=SimpleDocTemplate(bio,pagesize=A4,rightMargin=40,leftMargin=40,topMargin=38,bottomMargin=38,title=f'{c.candidate_code} Client Profile')
    styles=getSampleStyleSheet(); title=ParagraphStyle('title2',parent=styles['Title'],alignment=TA_CENTER,spaceAfter=10)
    story=[]
    cp=db.query(CompanyProfile).first()
    company=(cp.display_name or cp.legal_name) if cp else 'RecruitIQ'
    story.append(Paragraph(company,styles['Heading2']))
    story.append(Paragraph('Candidate Profile',title))
    story.append(Paragraph(f'<b>{c.first_name or ""} {c.last_name or ""}</b> &nbsp; | &nbsp; {c.designation or "Professional"}',styles['Heading2']))
    if c.photo_path and Path(c.photo_path).exists():
        try:
            img=RLImage(c.photo_path,width=72,height=72); story.append(img)
        except Exception: pass
    story.append(Spacer(1,8))
    summary=[['Experience',f'{c.total_experience or "-"} years'],['Relevant Experience',f'{c.relevant_experience or "-"} years'],['Current Company',c.current_company or '-'],['Location',c.city or '-'],['Availability',c.availability or '-'],['Notice Period',f'{c.notice_period} days' if c.notice_period is not None else '-'],['Employment Type',c.employment_type or '-']]
    if include_contact:
        summary += [['Email',c.email or '-'],['Phone',c.phone or '-']]
    t=Table(summary,colWidths=[140,350]);t.setStyle(TableStyle([('BACKGROUND',(0,0),(0,-1),colors.HexColor('#eef2f7')),('GRID',(0,0),(-1,-1),0.3,colors.grey),('VALIGN',(0,0),(-1,-1),'TOP'),('FONTNAME',(0,0),(0,-1),'Helvetica-Bold'),('PADDING',(0,0),(-1,-1),6)]));story.append(t);story.append(Spacer(1,12))
    story.append(Paragraph('Key Skills',styles['Heading2']))
    story.append(Paragraph(', '.join([x.skill + (f' ({x.years:g}y)' if x.years is not None else '') for x in skills]) or 'Not provided',styles['BodyText']))
    story.append(Spacer(1,8)); story.append(Paragraph('Academic Qualifications',styles['Heading2']))
    et=[[x.degree or '-',x.specialization or '-',x.institution or '-',x.year or '-'] for x in edu]
    if et:
        et.insert(0,['Degree','Specialization','Institution','Year']);tt=Table(et,colWidths=[105,130,210,45]);tt.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#eef2f7')),('GRID',(0,0),(-1,-1),0.3,colors.grey),('FONTNAME',(0,0),(-1,0),'Helvetica-Bold'),('PADDING',(0,0),(-1,-1),5)]));story.append(tt)
    else: story.append(Paragraph('Not provided',styles['BodyText']))
    story.append(Spacer(1,8)); story.append(Paragraph('Employment History',styles['Heading2']))
    hist=[[x.company or '-',x.designation or '-',str(x.start_date or ''),str(x.end_date or 'Present'),x.location or '-'] for x in emp]
    if hist:
        hist.insert(0,['Company','Designation','From','To','Location']);ht=Table(hist,colWidths=[145,130,65,65,85]);ht.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#eef2f7')),('GRID',(0,0),(-1,-1),0.3,colors.grey),('FONTNAME',(0,0),(-1,0),'Helvetica-Bold'),('PADDING',(0,0),(-1,-1),5)]));story.append(ht)
    else: story.append(Paragraph('Not provided',styles['BodyText']))
    story.append(Spacer(1,12)); story.append(Paragraph('Confidential — prepared for recruitment evaluation. Personal contact details are excluded unless explicitly enabled.',styles['Italic']))
    doc.build(story);bio.seek(0)
    safe=f'{c.candidate_code}_Client_Profile.pdf'
    return StreamingResponse(bio,media_type='application/pdf',headers={'Content-Disposition':f'attachment; filename="{safe}"'})

@app.get('/api/candidates/{cid}/anonymized-resume')
def anonymized_resume(cid:int,db:Session=Depends(db)):
    c=db.get(Candidate,cid)
    if not c:raise HTTPException(404,'Candidate not found')
    try:
        from docx import Document as D
        doc=D();doc.add_heading('Candidate Profile',0);doc.add_paragraph(f'Candidate Code: {c.candidate_code}')
        doc.add_heading('Professional Summary',1);doc.add_paragraph(f'{c.designation or "Professional"} with {c.total_experience or "-"} years of experience.')
        tbl=doc.add_table(rows=0, cols=2)
        for k,v in [('Designation',c.designation),('Current Company',c.current_company),('Experience',c.total_experience),('Relevant Experience',c.relevant_experience),('Location',c.city),('Notice Period',c.notice_period),('Availability',c.availability),('Employment Type',c.employment_type)]:
            cells=tbl.add_row().cells;cells[0].text=k;cells[1].text=str(v if v is not None else '')
        bio=io.BytesIO();doc.save(bio);bio.seek(0)
        return StreamingResponse(bio,media_type='application/vnd.openxmlformats-officedocument.wordprocessingml.document',headers={'Content-Disposition':f'attachment; filename={c.candidate_code}_Anonymized_Profile.docx'})
    except Exception as e:raise HTTPException(500,f'Could not build anonymized profile: {e}')


class ScheduledExportIn(BaseModel):
    name:str;entity:str='candidates';filter_json:dict={};frequency:str='daily';hour:int=9;minute:int=0;destination_type:str='local';destination:str='';active:bool=True
@app.get('/api/scheduled-exports')
def get_scheduled_exports(db:Session=Depends(db)):
    return [{'id':x.id,'name':x.name,'entity':x.entity,'filter_json':json.loads(x.filter_json or '{}'),'frequency':x.frequency,'hour':x.hour,'minute':x.minute,'destination_type':x.destination_type,'destination':x.destination or '','active':x.active,'last_run':x.last_run.isoformat() if x.last_run else ''} for x in db.query(ScheduledExport).order_by(ScheduledExport.name).all()]
@app.post('/api/scheduled-exports')
def create_scheduled_export(x:ScheduledExportIn,db:Session=Depends(db)):
    if x.entity not in {'candidates','clients','jobs','interviews','contracts','placements'}:raise HTTPException(400,'Unsupported scheduled export entity')
    r=ScheduledExport(name=x.name,entity=x.entity,filter_json=json.dumps(x.filter_json),frequency=x.frequency,hour=max(0,min(23,int(x.hour))),minute=max(0,min(59,int(x.minute))),destination_type=x.destination_type,destination=x.destination,active=x.active);db.add(r);db.commit();return {'ok':True,'id':r.id}
@app.put('/api/scheduled-exports/{sid}')
def update_scheduled_export(sid:int,x:ScheduledExportIn,db:Session=Depends(db)):
    r=db.get(ScheduledExport,sid)
    if not r:raise HTTPException(404,'Scheduled export not found')
    for k,v in x.model_dump().items():setattr(r,k,v if k!='filter_json' else json.dumps(v))
    r.hour=max(0,min(23,int(x.hour)));r.minute=max(0,min(59,int(x.minute)));db.commit();return {'ok':True}
@app.delete('/api/scheduled-exports/{sid}')
def delete_scheduled_export(sid:int,db:Session=Depends(db)):
    r=db.get(ScheduledExport,sid)
    if not r:raise HTTPException(404,'Scheduled export not found')
    db.delete(r);db.commit();return {'ok':True}

def _export_dataframe(entity, db, filters=None):
    filters = filters or {}
    if entity == 'candidates':
        rows=candidate_query(db,filters).limit(100000).all()
        return pd.DataFrame([serialize_candidate(c) for c in rows])
    if entity == 'clients':
        rows=db.query(Client).order_by(Client.name).limit(100000).all()
        return pd.DataFrame([{'ID':c.id,'Client Name':c.name,'Industry':c.industry or '', 'Website':c.website or '', 'Address':c.address or '', 'City':c.city or '', 'State':c.state or '', 'Country':c.country or '', 'Account Manager':c.account_manager or '', 'Payment Terms':c.payment_terms or '', 'Status':c.status or '', 'Remarks':c.remarks or ''} for c in rows])
    if entity == 'jobs':
        rows=db.query(Job).order_by(Job.created_at.desc()).limit(100000).all()
        extras=job_extras(db);return pd.DataFrame([{'ID':j.id,'Job ID':j.job_code,'Client':(db.get(Client,j.client_id).name if j.client_id and db.get(Client,j.client_id) else ''),'Job Title':j.title,'Department':j.department or '','Location':j.location or '','Work Mode':j.work_mode or '','Min Experience':j.min_experience,'Max Experience':j.max_experience,'Required Skills':j.required_skills or '','Preferred Skills':j.preferred_skills or '','Min CTC':j.min_ctc,'Max CTC':j.max_ctc,'Openings':j.openings,'Open Date':str(j.open_date or ''),'Target Closure':str(j.target_closure or ''),'Employment Type':j.employment_type or '','Contract Duration':j.contract_duration or '','Notice Requirement':j.notice_requirement,'Recruiter':', '.join(job_team(j,extras)),'HR Owner':extras.get(j.id,{}).get('requirement_owner',''),'Priority':j.priority or '','Status':j.status or '','Description':j.description or '','Remarks':j.remarks or ''} for j in rows])
    if entity == 'interviews':
        rows=db.query(Interview).order_by(Interview.scheduled_at.desc()).limit(100000).all()
        out=[]
        for x in rows:
            jc=db.get(JobCandidate,x.job_candidate_id);c=db.get(Candidate,jc.candidate_id) if jc else None;j=db.get(Job,jc.job_id) if jc else None
            out.append({'ID':x.id,'Job Candidate ID':x.job_candidate_id,'Candidate':serialize_candidate(c)['name'] if c else '','Job':j.title if j else '','Scheduled At':x.scheduled_at.isoformat() if x.scheduled_at else '','Round':x.round or '','Interviewer':x.interviewer or '','Meeting Link':x.meeting_link or '','Status':x.status or '','Feedback':x.feedback or ''})
        return pd.DataFrame(out)
    if entity == 'contracts':
        rows=db.query(Contract).order_by(Contract.end_date.asc()).limit(100000).all();out=[]
        for x in rows:
            c=db.get(Candidate,x.candidate_id);cl=db.get(Client,x.client_id) if x.client_id else None;j=db.get(Job,x.job_id) if x.job_id else None
            out.append({'ID':x.id,'Candidate ID':x.candidate_id,'Candidate':serialize_candidate(c)['name'] if c else '','Client':cl.name if cl else '','Job ID':j.job_code if j else '','Start Date':str(x.start_date or ''),'End Date':str(x.end_date or ''),'Billing Rate':x.billing_rate,'Salary':x.salary,'Notice Period':x.notice_period,'Renewal Status':x.renewal_status or '','Renewal Date':str(x.renewal_date or ''),'Status':x.status or '','Exit Date':str(x.exit_date or ''),'Exit Reason':x.exit_reason or '','Bench Status':x.bench_status or '','Resource Status':x.resource_status or '','Notes':x.notes or ''})
        return pd.DataFrame(out)
    if entity == 'placements':
        rows=db.query(Placement).order_by(Placement.joining_date.desc()).limit(100000).all();out=[]
        for x in rows:
            c=db.get(Candidate,x.candidate_id);cl=db.get(Client,x.client_id) if x.client_id else None;j=db.get(Job,x.job_id) if x.job_id else None
            out.append({'ID':x.id,'Candidate ID':x.candidate_id,'Candidate':serialize_candidate(c)['name'] if c else '','Client':cl.name if cl else '','Job ID':j.job_code if j else '','Joining Date':str(x.joining_date or ''),'Salary':x.salary,'Billing Amount':x.billing_amount,'Recruitment Fee':x.recruitment_fee,'Invoice Number':x.invoice_number or '','Invoice Date':str(x.invoice_date or ''),'Payment Due Date':str(x.payment_due_date or ''),'Payment Status':x.payment_status or '','Guarantee End':str(x.guarantee_end or ''),'Replacement Status':x.replacement_status or '','Remarks':x.remarks or ''})
        return pd.DataFrame(out)
    raise HTTPException(400,'Unsupported export entity')

def _write_export(df, fmt, filename):
    if fmt == 'csv':
        bio=io.BytesIO();bio.write(df.to_csv(index=False).encode('utf-8-sig'));bio.seek(0);return StreamingResponse(bio,media_type='text/csv; charset=utf-8',headers={'Content-Disposition':f'attachment; filename={filename}.csv'})
    bio=io.BytesIO()
    with pd.ExcelWriter(bio,engine='openpyxl') as w:
        df.to_excel(w,index=False,sheet_name='Export')
        ws=w.sheets['Export'];ws.freeze_panes='A2';ws.auto_filter.ref=ws.dimensions
        for col in ws.columns:
            max_len=max((len(str(c.value or '')) for c in col),default=10);ws.column_dimensions[col[0].column_letter].width=min(max(max_len+2,12),45)
    bio.seek(0);return StreamingResponse(bio,media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',headers={'Content-Disposition':f'attachment; filename={filename}.xlsx'})

def _send_scheduled_export_email(path, name, recipients, db):
    emails=[x.strip() for x in str(recipients or '').split(',') if x.strip()]
    if not emails: raise RuntimeError('No email recipients configured')
    if not settings.smtp_enabled or not settings.smtp_host or not settings.smtp_from_email:
        raise RuntimeError('SMTP email is not configured')
    cp=company_profile_row(db);display=cp.display_name or cp.legal_name or settings.company_name or 'RecruitIQ'
    msg=EmailMessage();msg['Subject']=f'{display} - Scheduled Export - {name}';msg['From']=settings.smtp_from_email or settings.smtp_username;msg['To']=', '.join(emails)
    body=(cp.email_signature or display or 'RecruitIQ').strip()
    msg.set_content(f'Please find attached the scheduled {name} export.\n\n{body}')
    data=Path(path).read_bytes();msg.add_attachment(data,maintype='application',subtype='vnd.openxmlformats-officedocument.spreadsheetml.sheet',filename=Path(path).name)
    if settings.smtp_use_ssl:
        with smtplib.SMTP_SSL(settings.smtp_host,settings.smtp_port,timeout=20) as smtp:
            if settings.smtp_username:smtp.login(settings.smtp_username,settings.smtp_password)
            smtp.send_message(msg)
    else:
        with smtplib.SMTP(settings.smtp_host,settings.smtp_port,timeout=20) as smtp:
            smtp.ehlo()
            if settings.smtp_use_tls:smtp.starttls();smtp.ehlo()
            if settings.smtp_username:smtp.login(settings.smtp_username,settings.smtp_password)
            smtp.send_message(msg)
    return emails

def _send_scheduled_export_telegram(path, name, chats, db):
    chat_ids=[x.strip() for x in str(chats or '').split(',') if x.strip()]
    if not chat_ids: raise RuntimeError('No Telegram chat IDs configured')
    if not settings.telegram_bot_token: raise RuntimeError('Telegram bot token is not configured')
    cp=company_profile_row(db);caption=f"{cp.display_name or cp.legal_name or settings.company_name or 'RecruitIQ'}\nScheduled export: {name}"
    url=f'https://api.telegram.org/bot{settings.telegram_bot_token}/sendDocument'
    results=[]
    with httpx.Client(timeout=30) as client:
        for chat_id in chat_ids:
            with open(path,'rb') as fh:
                r=client.post(url,data={'chat_id':chat_id,'caption':caption},files={'document':(Path(path).name,fh,'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')})
            try:data=r.json()
            except Exception:data={}
            results.append({'chat_id':chat_id,'ok':bool(data.get('ok')),'detail':data.get('description','')})
    if not all(x['ok'] for x in results): raise RuntimeError('One or more Telegram deliveries failed: '+json.dumps(results))
    return results

def run_scheduled_export_job(r,db):
    try:p=json.loads(r.filter_json or '{}')
    except:p={}
    df=_export_dataframe(r.entity,db,p);stamp=datetime.now().strftime('%Y%m%d_%H%M%S');base=Path(settings.backup_root)/'ScheduledExports';base.mkdir(parents=True,exist_ok=True);path=base/f'{r.name.replace(" ","_")}_{stamp}.xlsx';df.to_excel(path,index=False)
    delivery={'type':r.destination_type or 'local','destination':r.destination or '','status':'Saved'}
    try:
        dtype=(r.destination_type or 'local').lower()
        if dtype=='email':delivery['recipients']=_send_scheduled_export_email(path,r.name,r.destination,db);delivery['status']='Sent'
        elif dtype=='telegram':delivery['results']=_send_scheduled_export_telegram(path,r.name,r.destination,db);delivery['status']='Sent'
        elif dtype!='local':raise RuntimeError('Unsupported scheduled export destination: '+dtype)
    except Exception as exc:
        delivery['status']='Failed';delivery['error']=str(exc)
        audit(db,'scheduled_export_delivery_failed','ScheduledExport',r.id,json.dumps(delivery))
        raise
    r.last_run=datetime.utcnow();db.commit();return {'ok':True,'path':str(path),'records':len(df),'delivery':delivery}

@app.post('/api/scheduled-exports/{sid}/run')
def run_one_scheduled_export(sid:int,db:Session=Depends(db)):
    r=db.get(ScheduledExport,sid)
    if not r:raise HTTPException(404,'Scheduled export not found')
    return run_scheduled_export_job(r,db)

@app.post('/api/backup')
def backup(db:Session=Depends(db)):
    stamp=datetime.now().strftime('%Y%m%d_%H%M%S');out=Path(settings.backup_root)/f'RecruitIQ_Backup_{stamp}.zip'
    with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
        if settings.database_url.startswith('sqlite:///'):
            dbfile=Path(settings.database_url.replace('sqlite:///',''))
            if dbfile.exists():z.write(dbfile,'database/recruitiq.db')
        root=Path(settings.document_root)
        if root.exists():
            for p in root.rglob('*'):
                if p.is_file():z.write(p,'documents/'+str(p.relative_to(root)))
    return {'ok':True,'filename':out.name}


# ---- v11.0 administrative convenience endpoints ----
@app.get('/api/exports/history')
def export_history(db:Session=Depends(db)):
    rows=db.query(ScheduledExport).order_by(ScheduledExport.last_run.desc()).limit(200).all()
    return [{'id':x.id,'name':x.name,'last_run':x.last_run.isoformat() if x.last_run else '','active':x.active} for x in rows]

@app.get('/api/health/ready')
def ready():
    return {'ready':True,'version':'12.0'}




class MessageTemplateIn(BaseModel):
    channel:str='telegram'
    name:str
    subject:str=''
    body:str
    active:bool=True
@app.get('/api/message-templates')
def get_message_templates(channel:str='',db:Session=Depends(db)):
    defaults=[
        ('email','Candidate Interview Invitation','Interview invitation — {{candidate_name}}','Hello {{candidate_name}},\n\nYour interview for {{job_title}} with {{company_name}} is scheduled on {{interview_date}}.\n\nRegards,\nRecruitment Team'),
        ('email','Candidate Submission to Client','Profile submitted — {{candidate_name}}','Hello {{candidate_name}},\n\nYour profile has been shared with {{company_name}} for {{job_title}}. We will update you on the next step.\n\nRegards,\nRecruitment Team'),
        ('email','Client Candidate Submission','Candidate profile — {{candidate_name}}','Hello {{company_name}},\n\nPlease find the profile of {{candidate_name}} for {{job_title}}. Please share your feedback.\n\nRegards,\nRecruitment Team'),
        ('telegram','Candidate Interview Reminder','','Hello {{candidate_name}}, your interview for {{job_title}} with {{company_name}} is on {{interview_date}}.'),
        ('telegram','Client Feedback Reminder','','Hello {{company_name}}, please share interview feedback for {{candidate_name}} — {{job_title}}.'),
        ('telegram','Candidate Follow-up','','Hello {{candidate_name}}, this is a follow-up regarding {{job_title}}. Please share your availability.')
    ]
    for channel_name,name,subject,body in defaults:
        if not db.query(MessageTemplate).filter_by(channel=channel_name,name=name).first():db.add(MessageTemplate(channel=channel_name,name=name,subject=subject,body=body,active=True))
    db.commit()
    q=db.query(MessageTemplate)
    if channel:q=q.filter(MessageTemplate.channel==channel)
    return [{'id':x.id,'channel':x.channel,'name':x.name,'subject':x.subject,'body':x.body,'active':x.active} for x in q.order_by(MessageTemplate.channel,MessageTemplate.name).all()]
@app.post('/api/message-templates')
def create_message_template(x:MessageTemplateIn,db:Session=Depends(db)):
    if x.channel not in {'email','telegram'}:raise HTTPException(400,'Channel must be email or telegram')
    row=MessageTemplate(**x.model_dump());db.add(row);db.commit();return {'ok':True,'id':row.id}
@app.put('/api/message-templates/{tid}')
def update_message_template(tid:int,x:MessageTemplateIn,db:Session=Depends(db)):
    row=db.get(MessageTemplate,tid)
    if not row:raise HTTPException(404,'Template not found')
    for k,v in x.model_dump().items():setattr(row,k,v)
    db.commit();return {'ok':True}
@app.delete('/api/message-templates/{tid}')
def delete_message_template(tid:int,db:Session=Depends(db)):
    row=db.get(MessageTemplate,tid)
    if not row:raise HTTPException(404,'Template not found')
    db.delete(row);db.commit();return {'ok':True}

@app.get('/api/dashboard/eligible-unscheduled')
def dashboard_eligible_unscheduled(db:Session=Depends(db)):
    rows=candidate_tracker('',db)
    return [x for x in rows if x.get('eligible') and not x.get('interview_id')]



# v13.5 standard interview outcomes and audit-response privacy.
_AUDIT_PRIVATE={'password','current_password','new_password','totp_secret','secret','token','bot_token','smtp_password','sha256','storage_path','email','phone','address','ip_address'}
def _safe_audit(value,key=''):
    if any(x in str(key).lower() for x in _AUDIT_PRIVATE): return '[redacted]'
    if isinstance(value,dict): return {k:_safe_audit(v,k) for k,v in value.items()}
    if isinstance(value,list): return [_safe_audit(v,key) for v in value]
    return value
@app.middleware('http')
async def protect_audit_responses(request,call_next):
    response=await call_next(request)
    if not request.url.path.startswith('/api/audit') or response.status_code>=400:return response
    try:
        body=b''.join([chunk async for chunk in response.body_iterator]); payload=json.loads(body.decode())
        if isinstance(payload,list):
            for row in payload:
                if isinstance(row,dict) and 'details' in row:
                    try: row['details']=json.dumps(_safe_audit(json.loads(row['details'])))
                    except Exception: row['details']='[redacted]'
                if isinstance(row,dict): row['ip_address']='[redacted]'
        return JSONResponse(payload,status_code=response.status_code)
    except Exception:return response

def ensure_standard_interview_statuses():
    values=['Scheduled','Confirmed','Feedback Pending','Completed','Qualified','On Hold','Selected','Joined','Rejected','No Show','Cancelled','Withdrawn']; s=SessionLocal()
    try:
        have={x.value for x in s.query(CommonOption).filter(CommonOption.category=='interview_status').all()}
        for index,value in enumerate(values):
            if value not in have:s.add(CommonOption(category='interview_status',value=value,active=True,sort_order=index+1))
        s.commit()
    finally:s.close()
ensure_standard_interview_statuses()

from .cv import current_job, keywords
from .tracker import STATUSES, existing_candidate, fill_blanks, install as install_tracker
from .ats import install as install_ats
install_ats(globals())

from .recruitment_work import install as install_recruitment_work
install_recruitment_work(globals())

from .interview_history import install as install_interview_history
install_interview_history(globals())

install_tracker(globals())

from .access import install as install_access
install_access(globals())
