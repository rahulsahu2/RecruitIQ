# RecruitIQ v10 — Administration, Permissions & Audit Trail

## First login

Default administrator:

- Username: `admin`
- Password: `admin`

The first login requires an administrator to change the password to a value of at least 8 characters.

## Roles

Built-in roles:

- Super Administrator
- Administrator
- Manager
- Recruiter
- Coordinator
- Finance
- Viewer

The Administration screen allows administrators to manage users and grant permissions to roles.

## Permissions

Permissions are enforced server-side. The UI also hides sections that the current user cannot access.

Examples include:

- Candidate create / edit / delete / import / export
- Document view / upload / download / delete
- Job create / edit / delete / matching / submission / export
- Client management
- Interview management
- Offer management
- Contract management
- Placement management
- Alerts and communications
- Audit log
- Settings
- Master data
- Backup
- User administration
- Role and permission administration

## Provenance / Created By / Updated By

Business records have provenance fields:

- `created_by_user_id`
- `updated_by_user_id`
- `created_at`
- `updated_at`

This is stored for candidates, employment history, clients, client contacts, jobs, job/candidate records, submissions, interviews, offers, contracts, placements, activities, documents, users and master options.

## Field-level audit

Every create, update and delete is recorded in `audit_logs` with:

- User ID
- Username
- Action
- Entity type
- Entity ID
- LAN IP address
- Timestamp
- Field-level old/new values for updates
- Full post-create / pre-delete snapshot where applicable

Sensitive secrets such as password hashes and SMTP/Telegram credentials are never written to audit details.

## Record history

Candidate, Job and Client windows include a History button. This shows who changed the record and exactly which fields changed.

## Bulk imports

Large candidate imports are recorded as one summary audit event to avoid generating an uncontrolled number of audit rows, while every created/updated record still receives `created_by_user_id` / `updated_by_user_id`.
