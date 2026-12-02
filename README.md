RecruitIQ v11.6 Enhanced

# RecruitIQ v11.4 - Enhanced Industry-Grade Functional Build

RecruitIQ is a LAN-ready recruitment CRM/ATS and staffing operations platform. This consolidated build brings together the audited feature set: candidate CRM, ATS workflow, client CRM, employment/contract tracking, document vault, import/export/migration, job matching and submission, administration/permissions, audit/provenance, automation, notifications, Telegram, email/SMTP, tasks/calendar, reports, backups and company branding.

## Deployment

- FastAPI + SQLAlchemy
- SQLite by default
- PostgreSQL-ready through `DATABASE_URL`
- LAN host binding via `HOST=0.0.0.0`
- Windows launcher: `start_recruitiq.bat`
- Documents: local server disk or configured NAS/network path

Run:

1. Extract the ZIP.
2. Run `start_recruitiq.bat`.
3. Open `http://localhost:8766`.
4. From another LAN PC use `http://SERVER-IP:8766`.

## Initial administrator

Fresh installation:

- Username: `admin`
- Password: `admin`

For an existing installation, use `reset_admin_password.bat` if the administrator credential is not known.

## Company Profile / Branding

Use `Settings -> Configure Company` to maintain:

- Legal/display company name
- Logo
- Address/contact/website
- GST/PAN/registration values
- Currency/timezone/date format/financial year
- Primary contact
- Email signature
- Telegram signature
- Report footer
- Brand colors

The configured company name is used in the application identity and client-facing email/output context.

## Functional modules

### Candidate CRM
- Candidate CRUD, delete and edit
- Employment history
- Contract/joining dates and employment status
- Availability, employment type, status, source, work mode master data
- Add-new master values from forms
- Multi-criteria filtering with show/hide filter panel
- Sticky/frozen table headers
- Filtered XLSX/CSV exports
- Candidate compare
- Candidate history and field-level audit
- Candidate follow-ups, consent/do-not-contact, preferred location, resource/exit fields
- Candidate rediscovery/matching foundation

### Clients and requirements
- Client CRM and contacts/requirement users
- Jobs/requirements
- Client/branch/department association
- Requirement SLAs
- Candidate pipeline
- Job history and reporting
- Find Suitable Candidates directly from the requirement window
- Not Working quick filter/selection
- Flags, shortlist and Do Not Submit controls
- Duplicate submission prevention
- Submission history
- Email selected candidates to requirement/client contacts
- Candidate submission pack ZIP
- Selected/flagged/shortlisted exports
- Candidate comparison
- Anonymized profile generation

### Interviews, offers, joining, staffing
- Interview scheduling/status/feedback
- Feedback-pending workflow
- Offer tracking
- Joining tracking
- Contract lifecycle and renewal fields
- Contract expiry alert milestones
- Bench/resource/exit tracking
- Placement, invoice/payment, guarantee and replacement tracking

### Documents
- Candidate/client/job/interview/offer/contract/placement/company document storage
- PDF, Word, Excel, CSV, images and common files
- Document versioning
- SHA-256 duplicate detection
- Expiry and verification metadata
- Global Document Vault
- Document download/open
- Extracted text search foundation
- OCR fallback for images and scanned PDFs using Tesseract where installed
- Document download audit logging
- Local or NAS-compatible storage path

### Import / Export / Migration
- XLSX and CSV import/export
- Candidate/client/job/interview/contract/placement entity flows
- Preview/validation
- Column mapping
- Duplicate handling
- Import history
- Error reporting
- Import rollback
- Downloadable templates
- Filtered exports
- Scheduled exports
- Scheduled export destinations: local, email attachment, Telegram document

### Tasks, communications and automation
- Tasks and follow-ups
- Calendar view
- Communication log for candidate/client/job
- Email templates with company signature support
- Workflow rules
- Scheduled exports
- Requirement aging rules
- Contract/document/follow-up/interview feedback automation
- Duplicate notification prevention

### Telegram
- Private users, groups and channels through Bot API chat IDs
- Recipient directory
- Sync chats
- Multiple recipients
- Message history
- Test connection
- Contract/follow-up/workflow alerts
- Scheduled export documents

A Telegram bot cannot message an arbitrary private phone number simply from the phone number; the private account must first interact with the bot so the chat ID can be captured.

### Administration and security
- Super Administrator, Administrator, Manager, Recruiter, Coordinator, Finance, Viewer roles
- Backend-enforced permissions
- User activation/deactivation
- Password reset/change
- First-login forced password change
- TOTP/2FA
- Audit log
- Created By / Updated By / Created At / Updated At metadata
- Field-level old/new change history
- Import/export/document access audit events
- Company administration
- Branch/department/team administration

### Reports and controls
- Executive summary
- Recruiter overview
- Client overview
- Funnel
- Data quality
- System health
- Backup/restore
- Disk/storage monitoring

## PostgreSQL

Set in `.env`:

```ini
DATABASE_URL=postgresql+psycopg://USER:PASSWORD@SERVER/DBNAME
```

PostgreSQL is preferable for many concurrent users and larger installations.

## SMTP

Configure under Settings or `.env`:

```ini
SMTP_ENABLED=true
SMTP_HOST=smtp.example.com
SMTP_PORT=587
SMTP_USERNAME=
SMTP_PASSWORD=
SMTP_FROM_EMAIL=
SMTP_USE_TLS=true
SMTP_USE_SSL=false
```

## Telegram

Configure under Settings or `.env`:

```ini
TELEGRAM_ENABLED=true
TELEGRAM_BOT_TOKEN=YOUR_BOT_TOKEN
TELEGRAM_CHAT_ID=YOUR_DEFAULT_CHAT_ID
```

## Production notes

External providers such as Telegram and SMTP require valid credentials and network access. WhatsApp, external job boards, SSO/Active Directory and client/candidate portals are structured as integration-ready extensions but require the corresponding provider/account configuration before they can be exercised.

Before production use, complete the supplied test plan, including backup/restore verification, permissions testing, large import testing and LAN concurrency testing.

## v11.4 Enhanced relationship navigation

The enhanced build adds Company on Offers, candidate interview history, profile pictures, contract lifecycle/profit views, Client 360 navigation, Placement/Invoice details, View/Edit actions across operational tabs, linked candidate/client/job navigation, demo tasks/communications, and safer ISO date parsing.

For a small linked demo dataset, run `seed_demo_operations.bat`.
