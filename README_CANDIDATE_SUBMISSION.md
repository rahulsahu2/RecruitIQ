# Candidate Shortlist & Submission Workspace

This release adds a complete job-level candidate submission workflow.

## In a Job / Requirement

Open **Find Candidates**. Search results show:

- Match %
- Candidate
- Flag
- Shortlist checkbox
- Do Not Submit checkbox
- Company
- Designation
- Experience
- Notice
- CTC
- Location
- Availability
- Match explanation

## Actions

- **Add Selected**: adds candidates to the job as `Sourced`.
- **Email Selected**: opens a real browser window for candidate submission.
- **Export Selected**: XLSX containing the current suitable candidates selected by checkbox.
- **Export Flagged**: XLSX containing flagged candidates in the current search result.
- **Export Shortlisted**: XLSX containing shortlisted candidates in the current search result.
- **Submission Pack**: ZIP containing a candidate summary workbook and latest resumes when available.
- **Submission History**: shows prior candidate submission emails for the requirement.

## Flags

Default flags:

- Priority
- Hot Candidate
- Ready to Submit
- Contacted
- Resume Verified
- Needs Verification
- Follow-up
- Do Not Submit

New flags can be added from the flag dropdown.

Flags and shortlist status are stored per **job + candidate**, so the same person can be treated differently for different requirements.

## Client / Requirement Users

Edit a client and use **Requirement Users / Client Contacts** to create contacts with email addresses. These contacts are available in the submission email window.

## Email

Actual sending requires SMTP configuration. The email window can also accept additional To/CC addresses. Latest resumes can be attached automatically.

After a successful send, candidates are linked to the job (if necessary), moved to `Submitted`, and a `Client Submission` activity is created.
