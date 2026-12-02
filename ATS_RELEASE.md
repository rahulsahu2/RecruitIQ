# ATS inputs release

## Form layout follow-up

- Primary fields follow the ATS document order. Existing non-document fields
  remain under Additional operational fields rather than being deleted.
- Client contract upload, start/end dates, status and additional documents are
  grouped together under Contract & Documentation.
- Popups have 16px inner spacing and retain scrolling.
- Attachment controls list supported selection formats, including PDF and Word.
  Uploading a document is distinct from the PDF/DOCX resume-extraction feature.
- TAT has an explicit number and Hours/Days unit; both are required together.
- Client status uses a dropdown.
- Extended regression tests round-trip every ATS field, multiple client
  attachments and a synthetic DOCX job description (upload, download and text).
- Browser checks verify all three form sequences, absence of duplicate input
  names, popup spacing and successful saves.

## Scope

This release implements the approved ATS Inputs document additions to client,
requirement and candidate forms. It does not certify completion of the older
18-item feature audit.

- Clients / Onboarding: ID, locations, onboarding date, primary SPOC,
  escalation contact, account manager choices, submission format, agreements
  and multiple categorized attachments.
- Job Requirements: sub-locations, optional age range, JD URL/file, recruitment
  requirement, CV count, received date, TAT/unit, requirement type, and interview
  date/time/mode/location/link/interviewer/round defaults.
- Candidates: optional gender/DOB, highest qualification, resume URL/file,
  recruiter choices, notice-period suggestions and clearer field labels.
- Existing matching inputs retain their meaning. Age and gender are not used
  to rank or exclude candidates. Highest qualification does not fabricate an
  academic-history entry; full education records remain independently editable.
- Record edits preserve omitted fields. Upload retries reuse the saved record.
- New interviews use requirement defaults, which recruiters can review/change.

## Verification

Run `python tests/test_ats_inputs.py` with the project's dependencies installed.
The test creates a disposable SQLite database and document folder; it never
uses the configured production database. It covers authentication, create/edit,
partial-update preservation, invalid input rejection, attachments, candidate
linking and interview creation.

Browser checks on the disposable application verified client/job/candidate
forms, saving, reopening job values, candidate details in the profile, interview
default prefill and successful interview creation. Popup body inspection showed
scrolling enabled and zero left margin. Production PostgreSQL and external
email/Telegram delivery are not certified by these tests.

## Backup and deployment

Pre-change Git backup: `../RecruitIQ_before_ATS_20260929.bundle`, verified complete
history at `047b59cc13e510f95dae2d57cd453e26ee22ca2a`.
This is a code backup, not a production database or uploaded-file backup.

The new `ats_inputs` table is additive. Existing tables and matching columns
are not dropped or renamed. Reverting the release leaves the extra data table
intact. Documents continue to use the existing application's storage; ensure
that production document storage is persistent before relying on uploads.
