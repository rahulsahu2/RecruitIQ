# RecruitIQ Complete User and Administration Guide

Application workflow reference 467dbae with expanded form documentation revision 13 October 2026

This guide explains how recruiters, coordinators, managers and administrators use RecruitIQ from first contact to recruitment closure. Start with the daily workflow, then use the section index to find a screen, field, status or troubleshooting procedure. Your organization should decide who approves submissions, offers, sensitive document collection and permanent deletion.

RecruitIQ connects records; it does not make hiring decisions for you. A match score, a saved shortlist, a scheduled interview and an actual client submission are different things. Review candidate consent, requirement details and the correct company relationship before acting.

Screenshots use fictional training records and disabled external messaging. They illustrate controls, not your live workload. Scroll within long forms and horizontally within wide tables to see additional fields. The offline HTML contains its screenshots; the offline ZIP also includes the editable Markdown and original images.

The expanded form walkthroughs distinguish **New**, **Edit**, **Save**, **Close**, upload, import and export. Start at the named menu, confirm the record code, review every field including collapsed sections, save once, then reopen and verify. A screenshot of an editor is not proof that every save, deletion, delivery or backup operation succeeded. Section 29 records observed limitations and screenshot coverage exceptions.

Use the guide search to find a chapter, your browser's Find command to locate an exact field within it, and Enlarge screenshot to read the captured controls at full size. The offline HTML includes all 102 illustrations without an internet connection; downloading the ZIP also preserves the editable source and original images.

## 1 Getting started and daily work

Sign in with your own account at the address supplied by your administrator. Do not share administrator credentials. An initial account may require a password change. If two-factor authentication is enabled, use the current code from your authenticator application.

For a new recruitment case, follow this order:

1. Search Candidates by name, email, phone or candidate code before creating a record.
2. Add or import the candidate, review identity and contact details, assign a handler, then maintain skills, education, employment and documents in the profile.
3. Create or check the client company and its contacts. Create an open job requirement for that company.
4. Review Find Suitable Candidates or Candidate Tracker. Check the score, matched skills, missing information and the candidate's willingness.
5. Add the candidate to the relevant job. Submit the profile only after reviewing the recipient, message, attachments and client submission format.
6. Schedule each interview round against the correct candidate and requirement. Confirm the appointment through the appropriate communication channel.
7. Record feedback and outcomes. Create an offer, contract or placement when that business event actually exists.
8. Complete follow-ups and tasks. Close the candidate's overall recruitment work only after reviewing remaining organization opportunities.

At the start of each day, check due follow-ups, open tasks, upcoming interviews, pending feedback and eligible candidates without interviews. At the end of the day, record outcomes, set the next action and check failed communications. Do not delete records to make a count disappear.

## 2 Navigation windows and table controls

The left menu includes Dashboard, Candidates, Clients, Job Requirements, Candidate Tracker, Interviews, Offers, Contracts, Placements, Tasks, Follow-ups, Communications, Reports, Documents, Import / Export, Alerts, Audit Log, Settings, Help & Manual, Telegram and Administration. Permissions can hide pages or prevent actions even when another user can perform them.

The three-line button next to the title hides/restores the side panel. Its preference is stored in the browser. Global candidate search runs when you press Enter. Candidate names and job links open related records. Company links are available where exposed; not every company label is clickable.

Current record windows are in-page windows with a Close control and a scrolling body. Scroll inside the window to reach lower sections. Older screenshots showing separate browser windows can differ. Closing does not undo a saved change. Check the success message before closing; reopen the relevant page if the view is stale after a successful save.

Click a sortable heading to reverse table order. Horizontal scrolling reveals additional columns. Candidates now separates Candidate, Email and Recruitment status rather than stacking them below the name. Filters and sorting change views, not stored data. Bulk selection affects visible selectable rows; clear selection when changing context.

Column dragging, saved per-user column order and copying another user's complete appearance are not part of the current documented workflow.

### Screen action reference

| Screen | Main controls | What to verify |
| --- | --- | --- |
| Candidates | Apply, Clear, Save Search, Compare Selected, Export Selected, Open, Delete Selected | Correct filters, selected codes and authorization |
| Candidate profile | Edit, Add Skill, Add Qualification, Add Employer, Upload Document, Audit History, Generate Client Profile, Delete | Correct person, structured rows, attachments and refreshed results |
| Clients | Add/edit client, contacts, agreement attachments and company links where available | Company ownership, contact recipients and agreement category |
| Job Requirements | Add/edit requirement, Find Suitable Candidates, Browse All Candidates, Add Selected, email submission and pipeline controls | Required skills, candidate job link, real submission and intended client |
| Candidate Tracker | Clear filters, Add & Schedule, Schedule Interview, Requirement, Interview | Exact candidate requirement pair and appointment |
| Interviews | New, Edit, History / Summary, Delete, Export CSV and status/round filters | Correct round, saved time, history versus current state |
| Offers | New/edit and available delete/filter controls | Candidate job link, accepted versus actual joined outcome |
| Contracts | View / Edit, Profit, renewal/history controls and Delete where exposed | Dates, billing/salary inputs, renewal and retained evidence |
| Placements | New/edit, filters, export and available delete controls | Exact job, joining date, invoice and payment evidence |
| Tasks | New/edit, status filters, Export CSV and available Delete | Assignee, due date, linked entity and completion |
| Follow-ups | Add, View, Mark done, Cancel follow-up, Reopen | Correct action/date and history after resolution |
| Communications | New/edit/log controls and recipient/channel fields | Whether the action saves a log or actually sends |
| Documents | Search filename/category, Open, metadata Edit and entity upload | Actual file content, owner, category, expiry and permissions |
| Import / Export | Preview, templates, import history, Rollback, Create Backup | Row errors, duplicates, batch scope and actual backup coverage |
| Alerts | Run Alert Check and linked records | Underlying source resolved, not merely a dismissed message |
| Settings | Configure Company, System Health, SMTP/Telegram Save, Test, Manage Organization, Manage Workflow, Run Rules, template managers, Create/Restore Backup | Permission, external effects, safe recipients and backup compatibility |
| Telegram | Sync Chats, Add/edit/delete recipient, Test Bot, Send Message, Message History | Chat ID, active destination, real sends and errors |
| Administration | Add/edit users, role editor and Edit Permissions | Least privilege, active access and audit accountability |
| Profile | Change Password and two-factor controls | Current credentials, confirmation, authenticator setup and secure handling |
| Help & Manual | Open Complete User Guide, Download Editable Guide, guide search, Print or save as PDF | Current guide revision and required section |

The buttons visible to your account are the authority for its allowed actions. A referenced legacy or permission-restricted control may not be displayed. For any Delete, Rollback or Restore action, review scope and recoverability before proceeding; a guide is not authorization to remove live records.

## 3 Records and their relationships

| Record | Meaning | Related information |
| --- | --- | --- |
| Candidate | A person's reviewed recruitment profile | Skills, education, employment, documents, jobs, interviews and follow-ups |
| Client | Organization receiving recruitment services | Contacts, requirements, agreements and commercial records |
| Job requirement | Vacancy or group of openings at one client | Matching, pipeline, submissions and interview rounds |
| Candidate job link | One candidate considered for one requirement | Job-specific stage, flags, submissions, interviews and offers |
| Interview | One appointment or round | Schedule, interviewer, result, feedback and history |
| Offer | Proposed employment terms after selection | Acceptance and planned joining date |
| Contract | Recorded contract lifecycle | Start/end dates, billing, salary and renewal |
| Placement | Joining and its commercial record | Joining date, fee, invoice, payment and guarantee |
| Recruitment work | Candidate's overall open/completed case | Closure and guards against new submissions/bookings |

A job is the client's requirement; an offer is the proposed package for a selected candidate. Interviews belong to the candidate job relationship. An offer is not required to schedule an interview.

## 4 Dashboard counts and next actions

Dashboard summarizes stored records. Open the corresponding module to investigate an unexpected count; do not add dummy records merely to eliminate a zero. Candidates, Open Requirements, Clients, Documents, Pending Offers, Open Tasks and Active Contractors have different underlying definitions.

Upcoming interview counts depend on appointment date and status. A past round can remain Scheduled in history without being upcoming. Due follow-ups are pending dated actions that have reached their due date; future pending actions still appear in Follow-ups. Mark done clears an active due date while retaining completion history.

Eligible — Interview Not Scheduled counts candidate requirement pairs, not necessarily distinct people. One candidate matching three requirements can produce three rows. The card opens Candidate Tracker. Confirm its Interview filter and minimum score; Clear filters restores a broader view.

Financial summaries reflect entered placement/contract amounts. A saved fee is not proof of receipt; inspect payment status and invoice evidence. Quick actions open create/import screens. Run Alerts and Run Automation initiate checks, not guaranteed notification delivery.

![Figure 1 Dashboard summary and quick actions on fictional records](static/guide-images/dashboard.jpg)

## 5 Candidate search filters and bulk actions

Search text finds identity or keywords. Other filters include status, employment type, availability, source, recruiter, city/state, company, experience range, notice days, CTC range, contract dates and due follow-ups. Combine filters carefully; an old criterion can hide the correct record.

Apply runs the criteria. Clear resets them. Hide Filters creates table space without necessarily clearing values. Saved searches preserve useful filter combinations, not a frozen copy of candidates. Compare Selected requires two or more candidates and does not submit them to a job. Export Selected XLSX and other exports create copies that must be protected outside the app.

The candidate name or Open shows the profile. Delete Selected permanently removes the selected records and can remove related history/documents. Its authentication screen lists the targets and asks for the current administrator password. Verify every code first. There is no ordinary undo or recycle bin for candidate deletion; use closure or archive/status when history must remain.

![Figure 2 Candidate filters and separate name email and recruitment status columns](static/guide-images/candidates.jpg)

### Selection export and deletion walkthrough

Tick the checkbox beside each intended candidate, not a skill or shortlist checkbox on another screen. Compare Selected needs at least two profiles; Export Selected XLSX needs at least one. Clear or review ticks after changing filters. The row code identifies the record even when names repeat.

For approved permanent deletion, open Delete Selected and review the named targets and codes in the authentication window. Enter your own current administrator credential only when actually authorized to delete them. **Authenticate & Delete Selected Candidates is the irreversible action**, not the act of opening this window. Close cancels without deleting. Use status or recruitment completion to retain recruitment history. Do not copy a password from a training screenshot; all password inputs shown here are blank.

![Candidate deletion target review and blank authentication input](static/guide-images/candidate-delete-authentication.jpg)

## 6 Candidate entry and handler ownership

Choose + Candidate. The primary ATS form follows this sequence; retained existing fields are under Additional operational fields:

| Order | Fields | Entry guidance |
| --- | --- | --- |
| 1 | First name and last name | Reviewed identity; never qualifications or resume fragments |
| 2 | Email and phone | Verify the intended contact and check for duplicates |
| 3 | Gender and date of birth | Optional; collect only when your recruitment policy permits |
| 4 | Highest qualification | Summary only; detailed education is entered separately |
| 5 | City, state and country | Current location, not an assumed job location |
| 6 | Experience, current company and designation | Known values in consistent units |
| 7 | Current and expected CTC | Use the displayed LPA or other stated unit consistently |
| 8 | Notice period | Number of days; use zero only when verified |
| 9 | Resume upload and URL | Authorized attachment or valid link |
| 10 | Source | Where the profile originated |

Expand Additional operational fields for availability, employment type, relevant experience, candidate status, recruiter, tags, consent and other retained fields. Do not clear known values simply because they are outside the primary sequence. ATS partial corrections preserve omitted fields; spreadsheet imports have different overwrite behavior, described in section 22. Preferred location and work mode can exist in records/other views but are not exposed in every captured candidate editor.

Handler / Recruiter identifies responsibility. Use the account/display-name convention used by your team. Ownership does not automatically create a task, transfer existing tasks, send a notification or submit the person. Assign related tasks separately.

Candidate codes, creation date and creator are recorded automatically. Check the success message and reopen the profile to verify the saved record. Avoid repeated Save clicks while processing.

![Figure 3 Candidate entry form with ATS fields and resume attachment control](static/guide-images/candidate-form.jpg)

### New candidate core inputs

Open Candidates > + Candidate, or the top + Candidate button. First Name identifies the new record; Last Name completes the name. Email uses an email input and Contact Number is a contact value, not a numeric experience field. Search these identifiers first because manual creation is not a general duplicate-merge process.

Gender and Date of Birth are optional. Highest Qualification is a summary, not a detailed education row. Current Location / City, State and Country describe the candidate, not the vacancy. Total Experience is a number in years; Current Company and Designation describe their present employment. CTC inputs are labelled LPA; Notice Days is a day count. An unknown value is not zero.

Resume / CV selects attachments, while Resume / CV URL stores a link. Neither action fills skills or academics automatically. Candidate Source records how the profile was received; choose the correct source rather than accepting a default blindly. The + control beside master-data choices adds a choice where supported, not a new form field. Created On, Created By and Candidate ID are generated; they are not editable identity inputs.

![New candidate core details and resume selection](static/guide-images/candidate-new-top.jpg)

### Additional candidate inputs

Open Additional operational fields. Enter Address, Relevant Experience in years, Joining Date and Contract Start/End only when known. Choose Employment Type and Availability independently. Handling Recruiter assigns responsibility. Status describes the candidate's overall record, not one company's interview result.

LinkedIn and GitHub store links; Tags are search labels and do not create structured skills. Consent Status records your consent description; Do not contact is a separate restriction. Last Verified records the verification date. Remarks stores relevant recruiting notes, not passwords or unnecessary identity information. The Saved attachments area lists already stored files. No file chosen means no new attachment selected; it does not mean older attachments are absent.

![New candidate additional fields and Create Candidate action](static/guide-images/candidate-new-operational.jpg)

Choose Create Candidate once. Check the success message, saved code, core details and attachments. If record creation succeeds but a later attachment fails, find the saved record and retry only the missing upload. Creating another candidate is not the correct retry for an upload failure.

### Edit an existing candidate

Open the intended profile and its main Edit button. Confirm CAND code and populated values before changing anything. The edit form has the same core and additional areas but uses Save Changes and may expose Delete. Change only reviewed facts; inspect defaults and blank selections before saving. Close discards unsaved form edits, not changes already saved.

![Populated candidate Edit form core details](static/guide-images/candidate-edit-top.jpg)

![Populated candidate Edit form operational fields and save controls](static/guide-images/candidate-edit-operational.jpg)

After saving, reopen the profile and verify handler, status, experience, contact details and files. Check matching again after changing skills, location or experience. Editing a candidate does not automatically reschedule interviews, revise an offer or change every organization's job stage.

## 7 Candidate profile maintenance

The profile connects summary, handler, recruitment work, skills, education, employment, interviews, eligible jobs, commercial history and documents. Edit changes core details. Generate Client Profile prepares a sharing-oriented summary; review it for confidentiality and accuracy before sending. Audit History shows recorded actors and changes.

### Skills

Use Add Skill for one genuine skill per row, such as Python, SQL, Excel or Recruitment. The captured editor accepts text, years and Type choices including Primary, Secondary, Domain, Tool, Language and Other. An enhanced inline editor, where actually available, provides common skill suggestions and Primary/Secondary choices. Enter years only when known. Edit corrects a row; Delete removes it. Re-run matching after meaningful corrections.

Cities, institutions, years, section headings and resume sentence fragments are not skills. Remove them during extraction review or correct saved rows. General candidate tags do not replace structured skills.

### Education certifications and courses

Add Qualification exposes Degree / Qualification, Specialization, Institution and Year in the legacy editor shown in the screenshot. Where the enhanced editor displays Type, select Academic, Certification, Course, License or Training. If Type is absent, use a clear qualification name and attach the supporting certificate rather than assuming its category was saved. Suggestions and additional text depend on the editor presented. There is no separate course-duration or certificate-renewal lifecycle; use document expiry where appropriate.

Highest Qualification in the ATS form does not create a detailed academic-history row automatically. Add each actual degree/course separately. Suggestions are editable conveniences, not verification. Use the area's Edit/Delete controls for the intended entry.

### Employment and profile picture

Employment history includes employer, designation, dates, work type, location, CTC and reason for leaving. Distinguish present and past employment, and leave unknown values blank. Upload/replace a picture only when authorized; picture and resume upload are different actions.

The source includes a same-profile editor enhancement, but the captured layout still opens the legacy qualification window. Follow the actual editor shown: review the fields, save, then verify the profile's refreshed values. If an inline editor is present near the top, use its Save/Cancel and scroll upward to locate it. Do not assume every profile layout supports inline editing or direct table-cell changes. The discrepancy belongs in the issue list rather than being hidden by the guide.

![Figure 4 Candidate profile with overall work state and linked followup history](static/guide-images/candidate-profile.jpg)

![Figure 5 Legacy qualification editor shown in this layout with degree specialization institution and year](static/guide-images/qualification-editor.jpg)

### Add and edit skills step by step

1. Open the correct candidate profile and scroll to Skills.
2. Choose + Add Skill for a new row, or Edit on the exact existing skill row.
3. Enter one clean Skill name, Years of actual experience and its Type. A list of sentences is not a skill name.
4. Choose Save Skill once. Verify the row and matching score afterward.
5. To remove a wrong row, use that row's Delete only after reviewing the target and any confirmation. It removes that skill, not the candidate or another candidate's skill.

![Add Skill input window](static/guide-images/skill-add.jpg)

![Edit Skill populated with a genuine structured skill](static/guide-images/skill-edit.jpg)

### Add and edit academic qualifications

Choose + Add Qualification. Degree / Qualification is the actual award or course name, Specialization is the subject, Institution is the awarding/study organization and Year is the verified completion year or a clear ongoing value if the editor accepts it. Save Qualification adds one row. Use Edit on the row to correct it; do not add a duplicate as a substitute for editing. Use Delete for that row only when its removal is appropriate.

For a certification/course in the captured four-field editor, use its full name, subject, provider and year and attach evidence under the relevant document category. Do not assume an unshown qualification Type was recorded. Unknown institution/year stays blank; do not put it in Skills instead. Save, check the resulting row and close older overlapping windows before rechecking the freshest profile.

![Add academic qualification input window](static/guide-images/academic-add.jpg)

![Edit academic qualification populated with degree institution and year](static/guide-images/academic-edit.jpg)

### Add and edit employment history

Scroll to Employment History and choose + Add Employer. Enter Company, Designation, Start Date, optional End Date, Employment Type, Location, CTC and Reason for Leaving. Leave End Date blank for a verified current role. Agree the CTC unit with your team because this sub-form does not label it LPA as clearly as the core candidate form. Add Employer saves a new history row; it does not automatically replace Current Company or Designation in the main candidate editor.

Open Edit on that employer row to correct it, then Save Changes. Its Delete targets the employer history entry. A successful save can open a fresh profile while an older one remains underneath; close older windows and reopen from Candidates if you see stale values. Do not click Save repeatedly to refresh.

![Add Employer employment history inputs](static/guide-images/employment-add.jpg)

![Edit Employer with saved company dates and employment type](static/guide-images/employment-edit.jpg)

### Profile picture and document attachment inputs

Upload / Replace Picture selects an authorized image; Save Picture stores it. It is not a CV extraction action. For a resume, certificate or other document, use Documents lower in the profile: File, Category, optional Expiry date and Upload Document. Confirm the filename, category, version and Open link in the resulting table. Other entity uploads are described in section 20.

![Candidate profile picture controls and employer history](static/guide-images/profile-picture-and-employment.jpg)

![Candidate profile document selection category expiry and upload action](static/guide-images/profile-document-upload.jpg)

## 8 Resume extraction and review

Import CV / Resume extracts a draft. Uploading to Documents only attaches a file; it does not automatically overwrite candidate fields.

1. Search for an existing candidate. The current import creates a new record rather than universally merging an existing profile.
2. Open Candidates > Import CV / Resume and select PDF or DOCX.
3. Choose Extract Details, then inspect the text preview and suggested identity, contacts, location, experience, employer, designation, skills and qualifications.
4. Correct the comma-separated skill list. Remove irrelevant, duplicated or unverified terms.
5. Correct each qualification's degree, specialization, institution and year. Add missing education manually after saving.
6. Review availability, notice period and status, then choose Create Candidate & Attach Resume.
7. Verify the resulting candidate, structured skills, education and original resume attachment.

The progress bar represents processing stages, not accuracy or an exact time estimate. Poor scans, images, password protection, columns and unusual formatting can reduce extraction quality. There is no guarantee for every resume format. Use a text-based PDF/DOCX or manual entry when extraction fails. DOC is not an extraction input even where it is accepted as an attachment.

If a staged save fails after candidate creation, search for the resulting profile before retrying. Check which rows/files already exist; restarting the whole create action can produce duplicates. Suggestions never prove skill, education or work experience.

![Figure 6 PDF or DOCX resume upload and Extract Details action](static/guide-images/resume-import.jpg)

### Extracted draft input reference

The review form exposes First Name, Last Name, Email, Phone, Total Experience, City, Current Company, Designation, Notice Period and Extracted Skills. Each detected academic entry has Qualification, Specialization, Institution and Year. Availability and Status are also reviewed; Resume Text Preview is read-only evidence. Create Candidate & Attach Resume is the final save, not Extract Details.

Review names against the document heading, remove non-skills, correct education and verify contacts. If academics are not detected, add them through the profile after saving. The import screen creates a candidate; it is not an edit/merge selector. **The post-extraction review screenshot is not included in this revision because the test file upload was denied.** The field reference describes the implemented form, not a fabricated extraction result. No real resume was published to fill that gap.

## 9 Client onboarding contacts and agreements

Create the client before its job. The primary ATS sequence is:

1. Client Details: name, industry, locations handled and onboarding date. The client code is generated automatically.
2. Primary SPOC Details: name, designation, email and number. SPOC means single point of contact.
3. Escalation Contact Details: reporting manager/escalation contact identity and contact information.
4. Account Management: manager, submission format, submission-template attachment, client status and remarks.
5. Contract & Documentation: signed agreement/contract upload, start date, optional end date, agreement status and additional documents.

Agreement choices include Draft, Pending Signature, Signed, Active, Expired and Terminated. Entering a status does not sign an agreement or prove execution. Saving ATS Primary SPOC and Escalation details synchronizes their typed contact records. Check Requirement Users / Contacts afterward; older manually created contacts can remain as additional or duplicate rows. The captured contact list itself has no general contact-row edit button.

The company's signed service agreement is different from the standalone Contracts module for candidate contract lifecycles. One does not automatically create the other. Check file ownership and category before uploading.

![Figure 7 Client list and company actions](static/guide-images/clients.jpg)

![Figure 8 Client onboarding fields in the ATS sequence](static/guide-images/client-form.jpg)

### Create the client in the five form sections

Clients / Onboarding > + Client opens a new record. In Client Details enter Client Name, Industry / Segment, Locations Handled and Client Onboarding Date. Locations Handled can contain several comma-separated places; City in the additional section remains a separate single-city field.

Primary SPOC Details includes name, designation, email and contact number. Escalation Contact Details records the reporting manager/escalation name, designation, email and number. Ensure these are the organization's approved contacts, not the candidate's details.

Account Management includes Account Manager, Client Submission Format, Client Submission Template upload, client Status and Remarks. Standard CV, Client Template, Spreadsheet, Portal or Other describes how the client expects submissions; it does not automatically send them. Select the matching template file where applicable.

![New client core SPOC escalation and account fields](static/guide-images/client-new-top.jpg)

Contract & Documentation includes Signed Agreement / Contract upload, Agreement Start Date, optional Agreement End Date, Agreement Status and Additional Documents. Attach the actual executed copy only when it exists; use Draft/Pending Signature accurately. Each file control allows multiple selection where indicated. Scroll to Save Client; creation of the record and upload of files are separate processing stages, so verify both.

![New client agreement dates status and attachment inputs](static/guide-images/client-new-agreement.jpg)

### Edit the client and preserve its attachments

Select the clickable client name in the list. Confirm CLIENT code and populated contact values. Edit the relevant section and Save Client once. Existing attachments stay listed even when the new file inputs say No file chosen. Reopen the record to check saved contact details, account manager, agreement dates/status and files.

![Existing client edit core and contact values](static/guide-images/client-edit-top.jpg)

![Existing client agreement edit and multiple upload controls](static/guide-images/client-edit-agreement.jpg)

Additional operational fields includes Website, City, State and Payment Terms. Expand it to review values rather than treating the two location inputs as duplicate fields. Payment Terms describes agreed commercial terms; it does not update placement payment status or create an invoice. Saved attachments identifies each document category.

![Client additional fields and retained attachment list](static/guide-images/client-edit-operational.jpg)

### Related postings and contact verification

Client Operations offers + Job, + Contract and + Placement. Always confirm the Client/Company selector in the new form; opening from a client does not guarantee it is preselected in every wrapper. Client 360 lists requirements, contracts, placements/invoices and counts. Open the relevant View / Edit action, verify the relationship and return to the original client afterward. Those counts do not prove every association or payment is correct.

![Client operations linked posting buttons and requirement contacts](static/guide-images/client-related-records.jpg)

## 10 Job requirements and job description uploads

Choose + Requirement after checking the client. Enter client/title, location/sub-locations, openings, experience range, compensation range and responsible recruiter. Continue with job-description file/URL, recruitment requirement, CV count, interview defaults, received date, TAT, priority, requirement type and remarks.

Required/preferred skills, work mode, employment type, notice requirement and status may be under Additional operational fields. Do not omit matching fields merely because they are below the primary sequence. Optional age/gender information is not used to rank or exclude candidates in the documented matching implementation.

Recruitment Requirement choices are CV Submission, Interview Line-up and Both. Requirement Type can be New Requirement, Replacement, Additional Headcount or Backfill. Use Open for an active vacancy, On Hold for a pause and Closed/Cancelled for actual closure.

TAT requires a number and a unit, for example 8 Hours or 2 Days. Days without a number is incomplete. TAT records an expectation; it does not by itself guarantee a timed notification or create a deadline task.

Interview Defaults includes date/time, mode, location, meeting link, interviewer name/designation and round. These can prefill new bookings, which must still be reviewed. Saving defaults creates no appointment.

Job Description File stores the requirement document. Review it and enter matching skills explicitly. JD upload is not a documented AI parser that automatically fills every matching field. Multiple attachment selection is supported where the control indicates it.

![Figure 9 Open requirements with company location skills and Find Candidates action](static/guide-images/jobs.jpg)

![Figure 10 Requirement entry form with ATS controls and job description attachment](static/guide-images/job-form.jpg)

### Post a new requirement

Jobs / Requirements > + Requirement opens the posting form. Select Client, Job Title, Primary Job Location and Sub-locations. Number of Positions is the opening count; Number of CVs Required later in the form is a sourcing target, not the same number. Enter minimum/maximum experience in years and CTC range in LPA. Verify the ranges and recruiter. Optional age fields are not matching filters in the current implementation.

Select Job Description File or enter Job Description URL. Set Recruitment Requirement and Number of CVs Required. Enter the interview defaults only when known, then Requirement Received Date, TAT number, TAT Unit, Priority, Requirement Type and Remarks / Special Instructions. Select the correct client even when opening from a client's + Job button. Saving a job never creates an interview merely because date/time defaults were entered.

![New requirement job and client posting inputs](static/guide-images/job-new-top.jpg)

### Edit core requirements and interview defaults

Open the job's Open button or clickable title. Confirm JOB code before editing. A core correction uses Save Requirement. Defaults include Interview Date, Interview Time, Interview Mode, Interview Location, Meeting Link, Interviewer Name, Interviewer Designation and Interview Round. A default change affects subsequent prefilling, not an already saved appointment; reschedule that appointment through Interviews.

![Saved job core details and JD attachment selector](static/guide-images/job-edit-top.jpg)

![Job interview defaults TAT count unit and special instructions](static/guide-images/job-edit-defaults.jpg)

### Matching and operational requirement fields

Expand Additional operational fields to enter Department, Work Mode, Branch, Department Master, Required Skills, Preferred Skills, Notice Requirement, Open Date, Target Closure, Employment Type, Contract Duration, Status, CV Submission SLA (hours), Client Feedback SLA (hours) and Description. Department text and Department Master are different controls; follow your organization's convention. Required Skills drives matching; an attached JD or Description alone does not create structured job skills.

Use comma-separated clean skill names. Notice Requirement is a maximum day count where used; leave unknown constraints blank. Target Closure, TAT and the two SLA hour values represent different expectations and do not automatically create equivalent reminders. Review the saved attachments and Save Requirement. Re-run matching after changing criteria. Closed/Cancelled requirements are not new sourcing opportunities.

![Job matching fields status notice SLA values and description](static/guide-images/job-edit-matching.jpg)

## 11 Finding candidates and understanding matching

Open a job and Find Suitable Candidates. Check job skills/defaults, adjust search filters and run the search. Results can be narrower than Candidate Tracker. Browse All Candidates or the manual chooser allows deliberate consideration outside the normal match criteria.

The score combines required/preferred skill overlap and available experience, location, notice and compensation signals, capped at 100. It is not a probability of selection or a verified eligibility certificate. Blank job constraints can contribute default points, so a high score for an underspecified job requires careful review.

Partial skill matches can be shown without exclusion solely for missing/different location. Explicit filters, Do Not Submit, closed work and other criteria still matter. Correct missing facts or keep them unknown rather than inventing data to improve a score.

Review matched/missing skills, practical constraints, consent and the actual resume. Tick candidates and use Add Selected/Add Selected to Tracker. Already-linked candidates may have disabled checkboxes; inspect the existing relationship instead of duplicating it.

Priority/Ready to Submit flags, shortlist ticks and saved matching results are sourcing aids. They do not prove the profile was sent. Review Do Not Submit restrictions before sharing.

![Figure 11 Find Suitable Candidates filters matching results and selection controls](static/guide-images/matching.jpg)

### Find and select candidate controls

The job's Find Candidates opens search controls below the requirement. Keyword / Skill, Location, experience bounds, Max Notice Days, Max Current CTC LPA, Employment Type, Availability and Candidate Status narrow the results. Include already linked determines whether existing pipeline entries are shown. Use Find Suitable Candidates to run those criteria; Browse All Candidates broadens the current search. Inspect the resulting criteria/count rather than assuming a button label means unrestricted eligibility.

Results have a Match percentage, candidate code, Flag, Shortlist, Do Not Submit and profile/experience data. Select All, Clear Selection and Select Not Working affect eligible visible checkboxes, not every candidate in the database. Already-linked rows can have a disabled selection box. Add Selected or a row's Add to Job creates the relationship; it is not proof of client delivery. Flag/shortlist controls are sourcing metadata. Recheck restrictions before sending.

![Matching results with flags shortlist restrictions selection and export actions](static/guide-images/matching-actions.jpg)

Export Selected uses checked rows, Export Flagged uses flag criteria and Export Shortlisted uses shortlisted rows. Submission Pack produces a sharing package where the action works; review every document before distribution. Submission History records actual stored submission actions and can legitimately be empty. A Sourced pipeline row may show a creation timestamp under Submitted in this layout; do not interpret that timestamp as independent delivery evidence.

![Submission history window before any recorded email submission](static/guide-images/submission-history.jpg)

### Job pipeline schedule controls

Pipeline lists linked candidates and their current stage/flag/client feedback. The Schedule an interview chooser accepts a candidate already linked to this requirement. Choose the intended person and Schedule Interview, then review the booking form and save separately. If a manual candidate is missing, review Browse All Candidates and add the relationship first; an offer is not needed.

Some captured pipeline columns are plain text, not an editable stage dropdown. Do not assume clicking a Stage cell saves a change. If the expected editor is absent, preserve the real outcome in the available interview/communication records and report the missing pipeline editor; do not mark a submission complete merely to bypass it.

![Job pipeline linked candidate chooser and interview scheduling action](static/guide-images/job-pipeline.jpg)

## 12 Candidate Tracker and multiple organizations

The tracker contains candidate requirement pairs. A person can appear at multiple organizations or on several requirements at one organization. Each row has an independent stage and interview state. Review all rows to determine where a profile was considered, sent and interviewed.

Filter by Candidate, Company, Requirement, Minimum Match %, Skills / gaps, Submission stage and Interview. Clear filters restores the broader view. Overall Recruitment status is separate from each row's stage/result.

Potential match — not submitted means the profile was not automatically sent. Add & Schedule creates the link if needed and opens booking; Schedule Interview opens an existing link. Neither opening the form nor adding a link sends a client submission or invitation by itself.

Eligible Jobs & Status in the profile lists related requirements, scores, gaps and stage. Open the requirement for pipeline, contacts and submission information. Do not reject the whole candidate because one company rejected them while another opportunity remains active.

Example: Priya is considered by two clients. Record Submitted for the first job only when the profile was actually sent, and retain Sourced for the second until its own action occurs. An interview or rejection at the first company must not overwrite the second opportunity.

![Figure 12 One candidate tracked independently at two organizations](static/guide-images/tracker.jpg)

## 13 Submissions messages and invitations

Submission is deliberate sharing for one requirement. Review the client submission format and approved profile. In the requirement's email submission window, check selected candidates, latest-resume attachment setting, client contacts, additional To addresses, CC, subject and body.

Use Preview before Send Email. Confirm attachment ownership and recipients. Templates are drafts: replace placeholders and remove unnecessary personal data. Check the delivery result and linked communication/submission information afterward. A failure is not a successful submission merely because a stage says Submitted.

For externally sent profiles, record the real job stage and Communication with date, recipient and channel. Booking stores an appointment but does not universally send email/Telegram invitations. Send or record the invitation separately and use Confirmed only after actual confirmation.

Keep audiences separate. Candidate invitations explain the role, appointment, location/link and contact; client submissions provide the approved profile and request feedback. Send to Candidate / Company requires explicit recipient review; it is not automatic audience separation.

The intended Email Selected composer includes requirement, client-contact checkboxes, Additional To Emails, CC Emails, Subject, Message, Attach latest resumes and selected-candidate summary. Preview reviews the body; Send Email is the external action. **The captured current wrapper did not open this composer and reported a missing submission function.** Its fields are described here as an unavailable path, not as a completed sending walkthrough. Use an approved external mail workflow and record the real communication only after actual delivery, or have the application issue repaired. Do not repeatedly click the broken button or silently substitute a different recipient.

## 14 Interview booking outcomes and history

Open Interviews or schedule from the tracker. Choose candidate/requirement/company, Scheduled At, round, interviewer, mode, location and meeting link. Review prefilled defaults. Manual selection can include candidates not normally shortlisted, subject to permissions and closed-work guards.

Use a new record for a genuine new round; edit the existing one for a correction, reschedule or outcome. Maintain general/client/candidate feedback, score and internal notes. Save only intended changes.

| Status | Appropriate use |
| --- | --- |
| Scheduled | Appointment booked |
| Confirmed | Relevant parties confirmed |
| Rescheduled | Appointment moved and new time reviewed where this choice is exposed; it is absent from the captured current dropdown |
| Feedback Pending | Round occurred and decision is awaited |
| Completed | Round finished, without implying selection |
| Qualified | Candidate passed this round |
| On Hold | Decision or next step paused |
| Selected | Client selected the candidate |
| Joined | Actual joining confirmed |
| Rejected | Rejected for this round/requirement |
| No Show | Candidate did not attend |
| Cancelled | Appointment cancelled |
| Withdrawn | Candidate/process withdrew |

Interview status, candidate status and job stage are separate. Check the pipeline and overall work after an outcome. Not Joined is not a dedicated current interview-dropdown workflow; record the accurate withdrawal/cancellation/rejection and explanatory note rather than misusing Joined.

### Current rounds and the status timeline

History / Summary and the profile show current rounds plus Interview status change history. The timeline retains recorded transitions rather than only the latest status.

| Column | Meaning |
| --- | --- |
| Changed at UTC | Time the status change was saved, not appointment time |
| Scheduled interview date/time | Appointment value saved at that point in the audit trail |
| Joining date | Date from a currently linked placement or offer where available |
| Changed by | Account making the recorded change |
| Company requirement round | Related interview context |
| Previous status and New status | Recorded transition |

Earlier status rows retain their earlier appointment when rescheduled. Feedback-only saves should not create false transitions. This is status history, not every text edit; use Audit History for wider changes. Missing old audit data cannot be reconstructed safely.

Offer dates are labelled Offer (planned) and are not proof of joining. No joining date is inferred from choosing Joined. The joining column reflects current linked commercial records, not immutable joining-date snapshots; permissions control visibility. Missing dates show not recorded.

Audit times are labelled UTC. Scheduled values show entered appointment time; agree the timezone with candidate/client, particularly across regions. The edit form preserves the saved value rather than repeatedly converting and shifting it. Earlier saved dates were not automatically rewritten by that correction.

Copy Summary and Send to Candidate / Company use the dialog's message text. Review it separately; do not assume every history column is included in a copied/emailed message.

![Figure 13 Interview list with schedule round result and history controls](static/guide-images/interviews.jpg)

![Figure 14 Interview edit form preserving the saved appointment time](static/guide-images/interview-form.jpg)

![Figure 15 Recorded status transitions separate from appointment and joining dates](static/guide-images/interview-history.jpg)

### Interview input walkthrough

Interviews > + Interview creates a round. Candidate / Requirement / Company identifies the job-candidate relationship. Review the job and company from the requirement itself if the chooser displays a dash in the company position. The captured new chooser initially lists existing links; Candidate Tracker or Add to Job provides a path to create a deliberate manual relationship first.

Scheduled At is a date and time. Round, Interviewer and Mode describe the appointment; Location / Meeting Room and Meeting Link are different fields. Score is the recorded evaluation, not match percentage. Status stores the current round result. General Feedback, Client Feedback, Candidate Feedback and Internal Notes retain different sources; do not automatically send internal notes to a candidate or client.

![New interview appointment and round inputs](static/guide-images/interview-new.jpg)

### Interview editing and lower feedback fields

Open Edit on the correct candidate/job/round row. Check appointment time and every selection before saving. A legacy value not in the current dropdown can appear as Select Round; explicitly choose the intended round to avoid losing it. Save Changes updates that record, while a new round requires a new record. History / Summary reviews the result, not a new booking. Close leaves unsaved changes unapplied.

![Populated interview edit inputs for an existing appointment](static/guide-images/interview-edit.jpg)

![Lower interview feedback internal notes and save history controls](static/guide-images/interview-feedback.jpg)

After saving, compare the row, profile history and transition timeline. Check that the date did not shift, the correct round/status remains and an outcome was added only when intended. Deletion can remove the appointment record; cancellation is preferable when historical evidence must remain.

## 15 Offers joining contracts and placements

Create an Offer for real proposed terms. Link the correct candidate job record, then offer date, salary, planned joining date, acceptance/decline/withdrawal and notes as exposed. Accepted does not mean Joined. Record the true non-joining outcome and next action if needed.

Create a Placement for the exact candidate/client/job when joining and commercial details are ready. Fields include joining date, salary, billing amount, recruitment fee, invoice number/date, due date, payment status, guarantee end and replacement information. Another job's placement, or a placement without the exact job link, must not supply an unrelated interview's joining date.

Contracts records candidate, client, job, start/end dates, salary, billing rate, notice, renewal status/date and current state. Profit views calculate entered amounts, not an accounting reconciliation. Use renewal controls and retain history. The client service agreement is maintained separately under client documentation; it creates no candidate offer/contract/placement automatically.

![Figure 16 Offer record with proposed joining date](static/guide-images/offers.jpg)

![Figure 17 Contract dates commercial amounts and lifecycle actions](static/guide-images/contracts.jpg)

![Figure 18 Placement for a fictional joined candidate with payment tracking](static/guide-images/placements.jpg)

### Create and edit offers

Offers > + Offer asks for Candidate / Company / Requirement, Offer Date, Salary, Joining Date, Status, Decline Reason and Notes. Company is derived from the selected requirement, not a separate employer invitation. Review the client/job even when the combined chooser displays a dash. The Salary field is not clearly unit-labelled; use your team's agreed unit and record it in Notes where necessary. Joining Date here is planned.

Save Offer creates the proposed terms. View / Edit populates the same fields and exposes Save Changes and Delete. Pending, Accepted, Declined and Withdrawn are offer states; none alone confirms attendance or actual joining. Do not create a duplicate offer to correct a date. Reopen the saved offer and check the exact candidate/job and status.

![New offer proposed terms and planned joining inputs](static/guide-images/offer-new.jpg)

![Saved offer edit status salary dates and notes](static/guide-images/offer-edit.jpg)

### Create and edit contracts

Contracts > + Contract selects Candidate, Company / Client and Job independently. Verify that the three belong together; None is not a valid factual association merely because it is offered as a choice. Enter Start, End, Salary, Billing Rate, Notice, Renewal Date, Renewal Status, contract Status, Bench Status, Resource Status, Exit Date, Exit Reason and Notes. Salary and billing amounts must use the same monthly unit for the monthly profit calculation.

Renewal Status includes Not Started, Discussing, Renewal Confirmed, Renewal Rejected and Candidate Leaving. Bench Status and Resource Status describe resource management, not interview selection. Save Contract creates/updates the record; View / Edit shows lifecycle history and Profit. A saved future contract marked Active is still a recorded state, not proof the start date has arrived. Check dates and state after saving.

![New contract candidate client job dates and lifecycle inputs](static/guide-images/contract-new.jpg)

![Contract editing renewal bench exit and lifecycle history](static/guide-images/contract-edit.jpg)

### Create and edit placements and invoices

Placements > + Placement selects Candidate, Company / Client and Job, then Joining, Salary, Billing Amount, Recruitment Fee, Invoice Number, Invoice Date, Payment Due, Payment Status, Guarantee End, Replacement Status and Remarks. Confirm actual joining and financial evidence. Pending, Part Paid, Paid and Overdue describe payment, not hiring outcome. Replacement Status is a text input in this captured form.

Save Placement creates the record; View / Edit uses Save Changes on an existing placement. Keep exact job linkage so history can show the correct joining date. Verify fee/billing figures, invoice reference and payment state after saving. Neither a placement nor choosing Paid initiates a bank payment. Use authorized accounting records to reconcile amounts.

![New placement joining invoice payment and guarantee inputs](static/guide-images/placement-new.jpg)

![Placement edit with saved joining and fee values](static/guide-images/placement-edit.jpg)

## 16 Tasks and recruiter assignments

Tasks assign work such as screening profiles, writing requirements, conducting interviews or collecting documents. Enter title, description, assignee, due date/time, priority, status and linked entity type/ID. Handler and task assignee are different choices.

Assign to yourself or another user within permissions and team procedure. Verify numeric entity IDs against the correct record. Filters do not reassign work. Update completion and a useful outcome in available notes/description. Pending, Completed and Cancelled task states are not interview outcomes.

Completing a task does not automatically resolve the candidate's follow-up or overall recruitment work. Complete those records separately where appropriate.

![Figure 19 Assigned task with due date priority and linked candidate](static/guide-images/tasks.jpg)

### Task entry and editing fields

Tasks > + Task opens Task title, Due Date/Time, Priority, Status, Assign To, Linked Entity Type, Linked Record ID and Description. Assign To can use Me or a permitted account. Linked Entity Type is candidate, client, job, contract or placement. Linked Record ID is the internal numeric ID, not CAND/JOB display code; verify it against the actual link before saving. Use Description for the expected action and outcome.

Edit opens a populated task; Save Task updates it and Delete removes it where permitted. Check Due Date/Time carefully: the captured task edit converted a 09:00 list value to 03:30 in its input. Do not save an unintended shift. Agree the timezone, correct the intended value and verify the resulting list. Completed/cancelled tasks remain distinct from Follow-ups and recruitment closure.

![New task assignment priority linked record and description](static/guide-images/task-new.jpg)

![Task editing with due date time assignee and status](static/guide-images/task-edit.jpg)

## 17 Followups completion cancellation and reopening

Use the separate Follow-ups page or candidate Recruitment work section. Add candidate, next action, due date, recruiter and notes. This records a next step; it does not book an interview or send a message.

Mark done changes Pending to Completed, removes active due reminders and preserves history. Cancel follow-up stops unnecessary work without erasing it. View offers Pending, Completed, Cancelled and All. Pending includes future actions too.

Reopen restores pending work with its retained date, which may already be overdue. Closed recruitment work must be reopened before adding/reopening follow-ups. The current list does not offer a universal inline completion-note/rescheduling editor. If no date editor is exposed, cancel the old action, record context in candidate notes and create a new dated follow-up instead of erasing history.

If reminders persist, check for another pending activity/task. Identify the candidate code and action date before resolving the row. Completing the same action twice should not create extra outcomes.

![Figure 20 All view includes pending and completed followups with Mark done Cancel and Reopen](static/guide-images/followups.jpg)

### Followup input and resolution checklist

Choose + Follow-up, select the candidate code/name, enter a concrete Next action, Due date, Recruiter and Notes, then Add follow-up. A date without an action gives the next recruiter little context. A follow-up is date-based here; use a task/interview for a time-specific appointment.

After creation, use Pending to find active actions, Completed for finished ones, Cancelled for stopped ones or All for the full history. Mark done is the clear/completion option; it is not called Delete. Confirm disappearance from Pending and appearance in Completed/All. Reopen can restore an overdue original date; review whether a new dated action is needed. There is no general Edit button for every pending follow-up in the captured list.

![Followup add form with action due date recruiter and notes](static/guide-images/followup-new.jpg)

## 18 Marking recruitment work done

Candidate Profile > Recruitment work is the overall case state, independent of company outcomes. Check active opportunities, pending interviews and pending follow-ups.

1. Record real interview outcomes or cancel appointments that will not occur.
2. Review all organizations and update their actual job-stage outcomes.
3. Choose Joined, Rejected, Withdrawn or Other as the final overall outcome.
4. Enter a closure reason; it is required for Withdrawn and Other.
5. Select cancellation of remaining follow-ups only when they are genuinely unnecessary.
6. Choose Mark recruitment work done and verify the resulting state.

Pending interviews block closure. Rejected closure also requires no active opportunity at another organization. Cancelling an appointment does not reject the job opportunity; review the pipeline stage.

Completed cases stop appearing as new potential matches and cannot receive new bookings/submissions until reopened. Existing links/history remain. Joined/Rejected updates candidate status, not every offer, contract, placement or company stage.

Reopen recruitment work for renewed sourcing. It restores the previous candidate status; cancelled follow-ups stay historical until explicitly reopened. Completion, not deletion, indicates that the team's work is finished.

![Figure 21 Completed Joined work remains visible and can be reopened](static/guide-images/recruitment-done.jpg)

### Completion inputs in the profile

The Recruitment work panel shows counts of active opportunities, pending interviews and follow-ups before the action. Final outcome, Closure reason / notes and Cancel remaining follow-ups are the inputs. Review the cancellation checkbox because it is preselected in the captured form. Mark recruitment work done is the save action and can be blocked by unfinished rounds/opportunities. Reopen reverses the overall work state, not every related organization's decision.

![Candidate overall work completion outcome notes and followup cancellation inputs](static/guide-images/profile-work-inputs.jpg)

## 19 Status colours and appearance

Status colours is an optional top-of-page switch saved per user in the database. It consistently colours identified candidate rows/profiles; labels remain when colours are off.

| Colour | Overall meaning |
| --- | --- |
| Light green | Joined |
| Light yellow | No interview assigned |
| Light purple | Interview lined up or awaiting feedback |
| Light pink | Rejected or inactive |
| Grey | Other completed work |
| Light blue | Active recruitment |

Colours describe overall candidate state, not each company result. Use row stage/result for that decision. Unidentified rows are intentionally not coloured. A past appointment left Scheduled can still affect the overall label.

Earlier browser theme/font helpers are not a complete per-user appearance system. Current Settings does not guarantee theme/colour designers, saved column repositioning or copying another user's layout. Browser zoom improves readability without changing data.

## 20 Documents attachments and file types

Upload to the correct candidate/client/job/contract/placement. Choose category and optional expiry, confirm the saved file and open it to verify content. ATS controls allow multiple selection where indicated.

| Context | Formats and behavior |
| --- | --- |
| Resume extraction | PDF and DOCX |
| ATS attachments | Picker lists PDF, DOC, DOCX, TXT, RTF, XLS, XLSX, CSV, PNG, JPG, JPEG |
| Candidate profile | Picker lists PDF, DOC, DOCX, TXT, PNG, JPG, JPEG, XLSX |
| Other entity uploads | Follow displayed control and server validation; extraction is separate |

Picker selection is not proof of server acceptance for every size/type. Use an approved supported version when rejected; renaming extensions is not validation. Documents stores files without universal parsing.

The vault searches filename/category and exposes Open/metadata Edit by permission. Version and duplicate indicators help but do not verify actual content. Expiry fields can feed alert checks; upload does not automatically verify a document.

Administrators must verify persistent storage and backups. A successful upload is not proof a local deployment disk will retain it through every restart/deployment. Database and document retention need separate checks.

![Figure 22 Central document vault and upload to the correct entity](static/guide-images/documents.jpg)

### Upload to any entity step by step

Documents > Upload to Any Entity requires Entity Type, internal Entity ID, Category, optional Expiry Date and File. Candidate, client, job, contract and placement are supported owner types. Confirm the internal ID from the actual record, not the formatted display code. For candidates the profile's own upload avoids manually entering this ID. Choose Upload once, review success/duplicate messages and Open the saved file afterward.

![Central entity document upload owner ID category expiry and file inputs](static/guide-images/document-entity-upload.jpg)

### Edit document metadata without replacing the file

Use Edit beside the exact vault row. Document Details edits Category, Expiry Date and Verified, then Save. It is not a filename/content replacement editor. Verified is a staff decision after checking evidence, not an automatic outcome of successful upload. A stored category absent from current master choices can show Select Category; explicitly choose the intended supported value before saving or cancel and request the missing option. Upload a revised file through the owner upload and inspect version/duplicate results rather than treating metadata Save as replacement.

![Document metadata category expiry and verification editor](static/guide-images/document-edit.jpg)

## 21 Communications email templates and Telegram

Communications logs calls, meetings, emails, WhatsApp/other channels, direction, recipient, subject, message and record links. Logging is not necessarily sending. Distinguish Save/Log from Send and inspect delivery separately.

Settings > Manage Email Templates maintains the legacy email templates. Settings > Message Templates > Manage Templates manages reusable Email and Telegram messages. Add or edit Channel, Name, Subject, Body and Active state; filter by channel and use Delete only for a genuinely obsolete template. Predefined content includes candidate interview invitations/submission updates, client candidate submissions/feedback reminders and candidate Telegram follow-ups.

Use the correct audience and channel, replace candidate/job/company/date placeholders and review final text. The manager does not guarantee a complete template picker or automatic expansion in every sending screen. Where no picker exists, copy the approved text into the message form and substitute verified values manually.

SMTP needs configured host/port, credentials, enabled sender and service access. Never put credentials in candidate notes or guides. Read failures and check for a prior success before retrying to avoid duplicate messages.

Telegram private users must start/interact with the bot. Sync Chats or an approved chat ID identifies them. Phone / Internal Reference is not a delivery address. A bot cannot address any arbitrary phone number. Groups/channels require posting permission.

Choose active recipients, review Message, optionally select Silent notification and send. Check Sent/Failed counts and Message History. Test Bot is a real message and requires an approved test destination.

![Figure 23 Logged fictional call with candidate client and requirement links](static/guide-images/communications.jpg)

![Figure 24 Email and Telegram template manager with predefined audience specific messages](static/guide-images/message-templates.jpg)

![Figure 25 Telegram gateway and recipient controls with external delivery disabled](static/guide-images/telegram.jpg)

### Log and edit communication records

Communications > + Log Communication selects Candidate, Company and Job independently, then Channel, Direction, Recipient, Subject and Message / Summary. Review all links; matching labels do not automatically align independently chosen records. Save Communication logs the exchange; it sends no email, SMS or WhatsApp message by itself.

Edit preserves the same inputs and exposes Save Changes/Delete. The captured old Phone channel showed Select Channel because the current dropdown uses Call. Do not save a blank or unintended channel; select the correct supported value deliberately. Record the actual contact and result, not a message merely planned for later.

![New communication log links channel recipient subject and summary](static/guide-images/communication-new.jpg)

![Communication editing with populated message and recipient](static/guide-images/communication-edit.jpg)

### Reusable Email and Telegram template inputs

Settings > Message Templates > Manage Templates > + Template provides Channel, Template Name, Email Subject, Message and Active. Choose Email or Telegram, give it an audience-specific name and add reviewed text. Email Subject is optional for Telegram. Placeholder text such as {{candidate_name}}, {{job_title}}, {{company_name}} and {{interview_date}} is a draft convenience; verify that the sending screen expands it, or replace it manually.

Edit on a template opens populated values. Save Template changes the template, not previously sent messages. Deactivate outdated drafts rather than relying on Delete as an undo for sent content. Do not include credentials or default real recipients in reusable content.

![New reusable message template channel name subject body and active state](static/guide-images/message-template-new.jpg)

![Message template editor with candidate invitation placeholders](static/guide-images/message-template-edit.jpg)

The separate Manage Email Templates manager uses Name, Subject, Body and Active. Its + Template and Edit actions use a legacy editor; Save stores that template. The two managers are separate collections, so an entry in one is not guaranteed to appear in the other. Neither manager guarantees a template selector in every composer.

![Legacy email template manager](static/guide-images/legacy-email-templates.jpg)

![New legacy email template inputs](static/guide-images/email-template-new.jpg)

![Legacy email template edit with a disabled fictional draft](static/guide-images/email-template-edit.jpg)

### Telegram recipient input and edit steps

Telegram > + Recipient takes Display Name, Type, Telegram Chat ID, optional Username, Phone / Internal Reference, Group / Chat Title, Notes and Active. Use the known numeric chat ID and correct Private User/Group/Channel type. A display name or phone alone is not a delivery destination. Add Recipient saves the destination; it does not send a message.

Edit opens the same fields with Save Changes. Active determines availability for sending; verify the destination carefully before enabling it. The screenshots use an inactive dummy destination with ID 0, which is not a usable address and must not be copied into a real configuration.

![New Telegram recipient registration fields](static/guide-images/telegram-recipient-new.jpg)

![Telegram recipient edit with a deliberately inactive dummy destination](static/guide-images/telegram-recipient-edit.jpg)

### Telegram composer and delivery checks

Select approved active recipients, enter the final Message, choose Silent notification only if appropriate and Send Message. That final button is a real external send. Check Sent/Failed results and Message History; a saved recipient or typed text does not prove delivery. Sync Chats retrieves interacted destinations; Test Bot also sends and requires an approved test destination. Disabled configuration or no active recipients prevents a meaningful sending test.

![Telegram message text recipient area silent option and send controls](static/guide-images/telegram-composer.jpg)

### Integration settings inputs

Settings > Telegram has Enabled, Bot Token, Default Chat ID, Save and Test. Email / SMTP has Enabled, Host, Port, Username, Password, From Email and Save Email Settings. Keep secrets private, review server encryption/provider requirements and use approved test recipients. Saving configuration can affect all users, not just your appearance. The screenshot shows external integrations disabled and fictional sender values; it is not a production configuration example.

![SMTP and Telegram configuration inputs without tokens or passwords](static/guide-images/integration-settings.jpg)

## 22 Import export duplicate handling and rollback

Enterprise Import / Export exposes Candidates, Clients, Jobs, Interviews, Contracts and Placements. Each panel has a file chooser, Preview, Import, Template and XLSX/CSV export controls. Duplicate handling is automatic and differs by entity; the captured interface has no row-by-row merge/skip chooser. Use the current entity template rather than reusing obsolete headings; linking and validation differ, so do not assume candidate rules apply unchanged to interviews or commercial records.

1. Prepare a small sample with consistent dates/numbers and the current template.
2. Preview the detected row count and column names. This preview is not a row validation or duplicate report.
3. Review and exclude unwanted rows in the source file before importing; check the entity's automatic update behavior.
4. Import once and inspect results and representative profiles.
5. Retain batch code and approved source file for traceability.

History records created/updated/error counts and rollback availability. Rollback deletes batch-created records and restores its recorded updates; it is not a general undo for later work. Inspect subsequent edits/dependencies before an authorized rollback.

CSV/XLSX and scheduled exports create additional data copies, not synchronization back into RecruitIQ. Limit recipients and protect downloaded files.

![Figure 26 Enterprise import export controls for each supported entity and batch history](static/guide-images/import-export.jpg)

### Choose the correct panel and file

Select the intended entity panel before choosing a file. Candidates CSV is not a Jobs CSV merely because both contain names. Template downloads a blank workbook with the supported headings; Export XLSX/CSV downloads stored records and is a different action. Keep a backup and a protected pre-import export of records you may update.

Start with a few fictional rows in a test environment. Use XLSX or CSV, one heading row and one record per subsequent row. Match the template's names, preserve candidate/job codes and keep phone/identifier columns as text so leading zeros are not lost. Use consistent dates and numeric values without unit words in numeric cells. An Excel display format is not proof that the stored value will be parsed correctly.

### Preview before import

Click Choose File for the correct panel, select the source, then Preview. The captured preview displays **Rows** and **Columns** only. It does not expose a mapping editor, row-specific validation messages, duplicate choices or every sample cell even though the backend can return more information. Compare headings yourself with Template. Do not interpret Rows 2 as two valid, new candidates.

The illustrated first attempt used first_name/last_name/total_experience headings. Its preview could read the file, but the candidate importer did not recognize those name aliases and the import finished with two errors. The corrected candidate example used First Name, Last Name and Total Experience and produced one new record plus one update. This demonstrates why readable files are not necessarily compatible imports.

![Import file selection and preview showing row count and column names](static/guide-images/import-preview.jpg)

### Candidate duplicate matching and overwrite risk

Candidate import checks a supplied Candidate ID/code first, then phone, then email to find an existing record. If none matches, it creates a candidate. There is no universal fuzzy-name matching, and names alone do not safely identify a person. An email or phone shared by different people can update the wrong record. Match codes deliberately and remove ambiguous rows before import.

**Missing or blank columns can clear existing values or apply defaults during an update.** This is not the same as the ATS manual editor preserving omitted fields. In the training example, updating a candidate using a minimal CSV cleared stored company, recruiter, CTC and notice values that were not supplied. Export and preserve all required existing values before an intended update; never test sparse updates on real profiles. Imports do not automatically recreate ATS extras, structured skill/education rows, documents or the original resume from tags/free text.

Typical candidate headings include Candidate ID, First Name, Last Name or Candidate Name, Email, Phone, City, State, Country, Current Company, Designation, Total Experience, Relevant Experience, Current CTC, Expected CTC, Notice Period, Joining Date, Contract Start Date, Contract End Date, Employment Type, Availability, Source, Recruiter, Status, Tags, Remarks and consent/profile fields included in the current template. Use the exact downloaded template; this list is not a substitute for checking accepted headings in your release.

### Other entity import relationships

| Panel | Identity and linkage | Before importing |
| --- | --- | --- |
| Clients | Company Name identifies the client; an exact existing name can update it | Preserve existing commercial/contact values; ATS SPOC/agreement extras are not universally imported |
| Jobs | Job Title is needed; supplied Job ID/code finds an existing job; Client or Client Name links an existing company by name | Create/check clients first and include the correct job code for intentional updates |
| Interviews | Job Candidate ID can link an existing pipeline record; alternatively Candidate ID and Job ID identify the pair | Verify candidate/job codes and Scheduled At; importing can create the missing pipeline link and new interview rows |
| Contracts | Candidate ID/name, Client name and optional job code resolve relationships | Prefer unique candidate code and exact job; repeated rows can create new contracts |
| Placements | Candidate ID/name, Client name and optional Job ID/code resolve relationships | Confirm actual joining, invoice/payment fields and exact job; repeated rows can create new placements |

Some lookups use exact client names or a first-name fallback; these are not reliable general duplicate resolution. A missing client/job can remain unlinked in some import paths. Interviews/contracts/placements do not have the same update-by-existing-code behavior as candidates/jobs. Reimporting them can duplicate events or commercial records. Check the target lists after every small sample before a larger batch.

### Import confirmation result and history

Import is a write action. Review the source filename and entity in the confirmation before accepting. Import can create and update records in the same batch. A temporary result shows Created, Updated, Errors and Batch, then the page refreshes to Import History / Rollback. Record the batch code before moving on.

In Import History check Total, Created, Updated, Errors and Status together. **Completed means processing finished, not that all rows succeeded.** The screenshot shows a Completed batch with two errors and a separate Completed batch with one create, one update and zero errors. Inspect affected records even when Errors is zero, because incorrect factual links can still be technically accepted. The history view does not expose a detailed error-row download or full correction editor; obtain specific errors through authorized support when the result is insufficient. Do not retry the whole batch until you know which rows succeeded.

![Import history with an error batch and a corrected successful batch](static/guide-images/import-history.jpg)

### Rollback is not a general undo

Rollback is offered where the batch retained its snapshots. It removes records created by that batch and restores recorded updates. It does not magically reverse every subsequent edit, attachment or downstream operation. Identify the batch and review later interviews, placements, documents and edits before an authorized rollback. Preserve a backup/export and involve the administrator for live data.

After a permitted rollback, confirm Rolled Back, inspect restored fields and verify that linked history/files are still consistent. If the button is unavailable, do not assume manual deletion is equivalent. This guide illustrates the history/button, not a live rollback test; no production import was reversed for screenshots.

### Export scope and downloaded file checks

The entity panel Export XLSX/CSV buttons export the entity, not an arbitrary selected subset from another page. Candidate list Export XLSX/CSV uses that page's filters; Export Selected XLSX uses its selected IDs. Some module Export CSV buttons use the loaded dataset rather than every visible filter. Verify the downloaded row count and sample records before sharing; never infer scope solely from a filtered table on screen.

An export is a separate file containing recruitment data. Choose a secure destination, check headings/units/date formats, protect personal information and delete copies according to your retention policy. Editing an export does not update RecruitIQ until a deliberate import—and importing it can overwrite values or create duplicates. Scheduled export configuration is a separate workflow in section 23.

### Backup and restore controls on this page

Create Backup and Restore Backup are administrative recovery actions, not ordinary spreadsheet import. The Restore window accepts a backup ZIP and explicitly describes SQLite support. A CSV/XLSX export or source-code ZIP is not a valid replacement for the deployed PostgreSQL database backup. Do not select Restore Database just to check that a file can be read. See section 26 for recovery precautions.

## 23 Alerts automation and scheduled exports

Run Alert Check when authorized, inspect due/expiry rows and fix underlying records. Completed follow-ups clear their active reminder. Removing an alert without resolving its source is unreliable.

Settings > Manage Workflow configures name, event, condition, action, message/task title, priority and active state. Events include contract/document expiry exactly N days, overdue follow-up N days, open requirement age N days and pending interview feedback N hours. Read exact-threshold wording; missing the specified day can matter.

Actions include Create Task and Telegram Alert. Test with dummy records and approved recipients. Run Rules/Run Automation Now performs a manual check. Inspect created tasks and delivery, not just a completion toast.

Unattended execution depends on a running service and deployment scheduling. A sleeping/restarting test service is not an always-on worker. Check execution history before relying on important deadlines. TAT fields and workflow rules are not automatically interchangeable.

Scheduled Candidate Exports configures entity, frequency, hour/minute, destination type/address and active state. Run an approved test; verify content and delivery. Do not send full candidate exports or secrets to public channels.

![Figure 27 Alert checks and underlying record links](static/guide-images/alerts.jpg)

![Figure 28 Workflow manager with a disabled training rule and scheduled export controls](static/guide-images/automation.jpg)

### Create and edit a workflow rule

Settings > Manage Workflow > + Rule opens Rule Name, Event, Condition, Action, Telegram Message / Task Title, Task Priority and Active. Select the event and enter its numeric day/hour condition in the indicated units. Choose Create Task or Telegram Alert and the corresponding reviewed title/message. Active allows later execution; use a disabled test rule before enabling external messaging.

Save Rule stores the rule. Edit opens an existing rule but the captured legacy editor showed a default event instead of its saved interview-feedback event. Review and deliberately reselect Event and Action before saving; do not assume populated name/condition proves every dropdown was preserved. Delete removes that rule, not tasks/messages already created. Run Now/Run Rules executes active rules and may create tasks or send alerts, so use approved recipients.

![Workflow manager rule and scheduled export controls](static/guide-images/workflow-controls.jpg)

![New workflow rule event condition action title and active inputs](static/guide-images/workflow-new.jpg)

![Workflow edit showing why saved event selection must be reviewed](static/guide-images/workflow-edit.jpg)

### Create and edit a scheduled export

Choose + Schedule. Name describes the purpose; Entity is candidates, clients, jobs, interviews, contracts or placements. Hour and Minute define execution time; Frequency is Daily or Weekly. Destination selects local backup storage, email attachment or Telegram document. Destination addresses are needed for external sending; they are not your candidate contact fields. Active controls unattended execution.

Filter JSON is an optional advanced filter object. Use only supported keys for that entity, such as a reviewed candidate status criterion, and validate the actual output. Invalid JSON displays an error. Empty {} requests an unfiltered export, not an empty file. If unsure, have an administrator configure it and test a small controlled scope. Timezone and deployment scheduling need separate confirmation; a local browser clock is not proof of server execution time.

![New scheduled export entity time destination and filter inputs](static/guide-images/scheduled-export-new.jpg)

Save Schedule creates it. Edit changes the same fields and exposes Delete. Review Active and Destination carefully: changing those affects future data transmission. The example is an inactive local-only schedule. Run can still invoke a manual export; do not run it against real destinations just for a screenshot. Check output content, location and delivery after an approved test.

![Scheduled export edit with a disabled local-only example](static/guide-images/scheduled-export-edit.jpg)

## 24 Reports and audit investigation

Reports includes summary metrics, Recruiter Overview, Client Overview, Recruitment Funnel and Candidate Data Quality. Interpret actual grouping/filters. Changing handler does not prove every historical record was reassigned. The funnel can count the same candidate across multiple jobs.

Data Quality identifies missing/outdated fields, not verified qualifications. Correct known facts and preserve uncertainty. Audit Log/History records actors, actions, entity IDs and times, with sensitive values potentially redacted. Some detail views remain JSON-style; do not assume universal tabular rendering.

Identify record code and unexpected value, inspect the update/actor, compare prior/new values and make an authorized factual correction. Audit is not an undo button. Corrections create new history instead of deleting the original event.

![Figure 29 Summary recruiter client and funnel views](static/guide-images/reports.jpg)

![Figure 30 Audit history from fictional test records](static/guide-images/audit.jpg)

### Candidate audit details and safe correction

Candidate Profile > Audit History opens Candidate History, with action, account, timestamp and changed fields. The screenshot records the minimal-import overwrite, making lost recruiter/CTC/notice/company values visible. Some entries remain JSON-style, not a universal field table. Audit data is evidence of a recorded change, not verification that the new fact is correct.

Compare with approved source information, correct the record through its normal editor and verify a new audit event. Do not delete history to hide mistakes or assume an old snapshot restores itself. Contacts/secret values can be redacted in the audit view; this is intentional privacy protection.

![Candidate audit details documenting changed values after an import update](static/guide-images/profile-audit.jpg)

## 25 Administration security and master data

Create individual accounts and review actual role/module/action permissions. Admin, recruiter, coordinator, finance and viewer users may expose different controls. Server checks can reject an action still visible in a stale browser. Deactivate access when appropriate while retaining audit history; do not give broad admin rights to bypass one missing action.

Use Profile for password changes and available two-factor controls. Keep passwords, bot tokens and recovery secrets out of documentation and notes. Company Profile & Branding manages legal/display details, logo, signatures and footer; Organization manages branches, departments and teams.

Master data updates choices where exposed. Adding a status/source is not adding a new database field, match criterion or rule. An unrestricted administrator form builder is not current functionality. Do not remove core fields/historical values without a migration plan.

![Figure 31 User accounts and role permission controls](static/guide-images/administration.jpg)

### New user and existing account editing

Administration > + User opens Username, Full Name, Email, Role, Password, Active and two-factor status. Use an individual account and least-privilege role. New users must change an initial credential on first sign-in. Password entry is a security action and should be completed by the authorized human; no training credentials are printed here.

Edit on an existing account adds Reset Password (optional), two-factor setup where available and Deactivate. A blank optional reset field does not request a password reset. Changing Role or Active changes access; review authorization before Save User/Deactivate. Do not deactivate your only working administrator. Editing account labels does not reassign every candidate/task automatically.

![New user account identity role and blank password inputs](static/guide-images/user-new.jpg)

![Existing user editing optional reset active state and deactivation controls](static/guide-images/user-edit.jpg)

### Role creation and permission editing

+ Role asks for Role Name, Display Name, Description and permission checkboxes. Role Name is the internal identifier; Display Name is user-facing. Create Role stores the new role. Edit Permissions on an existing role changes permissions for all accounts using it, not only the current account. Review module view, create, edit, delete, import/export and administration permissions separately. Select All is not a safe shortcut for solving one missing action.

Scroll to the lower module groups and Save Permissions only after approval. Read-only users may need multiple view permissions to open related records. A UI button is not sufficient proof of server authorization; refresh/sign in again as appropriate after access changes. The screenshots show an existing Viewer role without applying any changes.

![New role identity description and permission choices](static/guide-images/role-new.jpg)

![Existing role permission editor upper module groups](static/guide-images/role-permissions.jpg)

![Role permission editor lower module groups and save action](static/guide-images/role-permissions-lower.jpg)

### Own profile password and two factor controls

Top Profile > My Profile shows Current Password, New Password, Confirm New Password and Change Password. The displayed minimum is eight characters; follow your organization's stronger policy where required. Enter and submit credentials privately yourself. Check the success message and later sign-in without sharing credentials in notes, screenshots or this guide.

Two-factor status shows Enabled/Disabled and Set up 2FA where available. Setup exposes a secret/current-code workflow; it is intentionally not reproduced in screenshots. Keep the secret/recovery process private and confirm your authenticator before enabling. Do not disable someone else's protection to troubleshoot an unrelated form.

![Own account password input fields and two factor status without credentials](static/guide-images/account-password.jpg)

### Company profile branding and signatures

Settings > Configure Company has Legal Company Name, Display Name, Address, City, State, Country, PIN, Phone, Email, Website, GST/Tax Number, PAN/Tax ID and Registration Number. Enter verified organization details only. Currency, Timezone, Date Format and Financial Year are configuration values; saving them does not rewrite every old numeric/date record.

Primary Contact and their email/phone identify your firm's contact, not a client SPOC. Email Signature, Telegram Signature and Report Footer are shared output text. Brand Color and Secondary Brand Color use colour values; they are organization branding, not a complete per-user theme editor. Save Company Profile stores these values. Logo uses its separate file selector and Upload Logo action; check the displayed image afterward.

![Company profile legal contact currency and timezone inputs](static/guide-images/company-settings.jpg)

![Company signatures footer brand colours save and logo upload inputs](static/guide-images/company-settings-footer.jpg)

### Organization manager availability

Manage Organization displays branches, departments and teams, with name/code and related columns. The intended + Branch/+ Department actions request name and code; + Team requests a name. In the captured in-page layout these actions rely on unsupported prompt windows, so a usable entry form could not be captured. The list has no complete direct edit workflow for every displayed relationship. Do not interpret this screenshot as proof those add/edit actions work; record the issue for repair rather than granting broad permissions or inventing organization rows.

![Organization manager with branch department and team add controls](static/guide-images/organization-manager.jpg)

## 26 Backup deployment and operating checks

Before major changes, back up the actual deployed database and documents. Inspect contents and test recovery on a separate system. Git/source backups and manuals do not back up live PostgreSQL or resumes.

Create Backup/Restore Backup exists, but confirm compatibility with the deployed database. A local SQLite copy is not the live PostgreSQL backup. Check configuration and document coverage separately. Do not overwrite production simply to test restoration.

After deployment, check sign-in, release/assets, candidate search, read-only profile, tracker and representative history. Use isolated data for mutations/deletion tests; do not change real hiring outcomes to test controls. Keep a source backup/commit and validate startup before publishing.

Treat the test deployment as a test environment until persistence, backup/retention, credentials, scheduling and notification delivery have been verified. Reachability alone does not prove continuous service or permanent file storage.

![Figure 32 Settings for branding storage configuration integrations and backup](static/guide-images/settings.jpg)

### Restore input screen and recovery safeguards

Restore Backup opens a ZIP file selector and Restore Database. Its notice states SQLite backup ZIP support and a safety copy before replacement. This does not establish PostgreSQL support, document recovery completeness or that the backup belongs to the current release. Identify database type, backup provenance, contents and recovery procedure before a permitted restore. Do not upload a candidate spreadsheet or ordinary source ZIP here.

Restore is a destructive recovery operation with possible restart requirements. Test only on an isolated compatible system under an approved plan. Validate database records, relationships, attachments and sign-in afterward before considering recovery successful. No live restore, credential reset or permission expansion was performed for these screenshots.

![Backup restore ZIP selection notice and irreversible restore action](static/guide-images/backup-restore.jpg)

## 27 Troubleshooting reference

| Symptom | First checks | Safe next action |
| --- | --- | --- |
| Login fails | Account active, password, 2FA, service | Administrator account review, not database reset |
| Candidate missing | Old filters, spelling, duplicates, permissions | Clear filters and search identity before creating another record |
| Match missing or low | Structured skills, job state, criteria, Do Not Submit, closed work | Review gaps and use authorized manual selection |
| Add Selected inactive | Nothing selected or already linked | Select an unlinked row or inspect its existing pipeline |
| Tracker not submitted | Only potential/link created | Perform or record the actual job-specific submission |
| Interview missing | Wrong link, failed save, stale view | Inspect the saved row and intended profile |
| History looks current only | Rounds table versus timeline, old assets, missing audit | Open timeline/refresh; never invent previous events |
| Joined date missing | Exact linked offer/placement lacks a date or permission | Enter verified date in the correct commercial record |
| Work closure blocked | Pending round or another active opportunity | Record real outcomes, then retry |
| Follow-up still due | Another pending activity/task or stale view | Resolve correct code/date row |
| Junk skills or no education | Extraction quality and unreviewed suggestions | Correct structured rows or enter manually |
| File missing after deploy | Persistence, entity, upload failure, permission | Inspect storage/backup before reuploading |
| Messaging fails | Credentials/config, recipient, chat rights, logs | Fix cause and verify previous success before retrying |
| Automation does nothing | Active rule, threshold, dates, execution | Controlled test and task/log review |
| Popup cannot reach bottom | Body scroll, zoom, stale styles | Scroll inside; preserve input before reopening |

For support record page, candidate/job/client code, action, expected result, error and time with timezone. Share a redacted screenshot if useful. Exclude passwords, tokens and unnecessary resume content.

## 28 Practice scenarios and acceptance checks

Use fictional records in a disposable environment. Disable external sending or use approved test recipients. These scenarios are training checks, not certification that every live feature was audited.

### A One candidate at two organizations

Create Priya Example with Python and SQL, two clients and one job each. Add her after match review. Submit to only one client and check the other remains unsubmitted. Book separate rounds, reject the first opportunity and verify the second remains independently visible.

### B Partial match and manual interview

Create a Python-only candidate with missing location/experience. Review score/gaps for Python and FastAPI. Clear strict filters or use manual selection. Book only after recruiter review and confirm no automatic submission/invitation occurred.

### C Rescheduling and history

Book 10:30, record Confirmed and reschedule to 14:15. Choose Rescheduled where available; if absent, review the appropriate exposed booking status and record the move in notes rather than assuming a missing option was saved. Earlier recorded timeline rows retain the old appointment. Open Edit twice and verify time/status remain unchanged when not intentionally modified.

### D Joining and closure

Record an offer with planned date and verify the planned label. Add the exact-job placement date on confirmed joining, record Joined, finish pending interviews/actions and close overall work. Confirm new bookings require Reopen and history remains.

### E Followup completion

Create a due and a future item. Mark the due action done; confirm removal from due queue and presence under Completed/All. Cancel the future item, check retained history, then Reopen and review its restored date.

### F Documents and extraction

Import a fictional PDF/DOCX and correct skills/education before saving. Check structured rows and original file. Upload JD separately and confirm matching fields need explicit entry. Attach service agreements/additional files to the client, not the candidate.

### G Permissions and notifications

Use a test viewer to check allowed views and rejected edits. Test rules with dummy dates and approved recipients; inspect task/delivery logs. Verify export/backup role boundaries without changing live outcomes or granting wider access.

## 29 Feature boundaries and earlier requests

This is an operating guide, not a claim that all earlier requests are complete.

| Request area | Current boundary |
| --- | --- |
| Interview outcomes | Standard statuses and Joined exist; no dedicated Not Joined workflow |
| Popup spacing and scrolling | Current in-page body scroll, not every older browser-window layout |
| Inline skill/education editing | Enhancement exists, but captured profile still shows the legacy editor; verify the actual layout |
| Refresh after changes | Many saves refresh/reopen; inspect success and reopen stale views |
| Separate browser popups | Current presentation uses in-page windows |
| Audit tables everywhere | Tabular interview timeline; some audit detail remains JSON-style |
| Interview dates | Schedule, change time and linked joining date are distinct |
| Saved columns and shared appearance | No complete per-user layout/copying-user workflow |
| Separate followups | Pending/Completed/Cancelled/All with Mark done, Cancel and Reopen |
| Free APIs and AI helper | No documented operational general-purpose free AI search/helper |
| Company links everywhere | Screen-dependent links; otherwise use Clients/requirement |
| Administrator input builder | ATS forms/options exist; arbitrary core input changes unsupported |
| Alerts and automation | Manual/rule checks; unattended delivery needs execution verification |
| Full help | This guide covers screens, fields, scenarios and limitations |
| Profile documents | Attachment storage is separate from extraction |
| Audience-specific messages | Separate template content and explicit recipients; no universal automatic audience routing |
| Predefined skill/academic choices | Enhanced suggestions accept additional text; legacy editors can remain plain text |
| Courses and certifications | Qualification entries are available; Type depends on editor and must be verified; no separate renewal/duration lifecycle |

### Entry and edit screenshot coverage index

Use the section number below to find the form, its controls, screenshots, save checks and limitations. New and Edit can share fields while performing different actions. Long forms have separate upper/lower images. A list screenshot alone is not counted as an input walkthrough.

| User operation | Section | Screenshot coverage |
| --- | --- | --- |
| Candidate create | 6 | Core and expanded operational inputs plus Create Candidate |
| Candidate main profile edit | 6 | Populated core and operational inputs plus Save Changes |
| Skill add and edit | 7 | Separate Add Skill and Edit Skill forms |
| Academic add and edit | 7 | Separate new and populated qualification forms |
| Courses and certifications | 7 | Same qualification editor; missing Type/category behavior explained |
| Employment add and edit | 7 | Separate new and populated employer forms |
| Profile picture selection | 7 | File and Save Picture controls; no private image uploaded |
| Profile document attachment | 7 and 20 | File category expiry and Upload Document inputs |
| Resume extraction | 8 | Upload screen captured; draft field reference supplied, review screenshot unavailable |
| Selected candidate deletion | 5 | Targets and blank authentication input; no deletion submitted |
| Candidate completion | 18 | Outcome notes cancellation input and completed/reopen state |
| Candidate history | 14 and 24 | Interview timeline and broader audit details |
| Client create | 9 | New contact/account and agreement upload sections |
| Client edit | 9 | Populated contact/account agreement and additional fields |
| Client related postings | 9 | Job contract placement buttons and saved contacts |
| Individual extra client contact edit | 9 | No general contact-row editor exposed; ATS SPOC synchronization described |
| Requirement create and edit | 10 | New form plus populated core defaults/TAT and matching fields |
| Matching selection and export | 11 | Filters results flags restrictions and selection/export controls |
| Pipeline scheduling | 11 and 14 | Linked-candidate chooser and new interview form |
| Multi-company tracker | 12 | Match gaps stage and independent interview actions |
| Client submission composer | 13 | Button covered; composer unavailable through captured wrapper, intended fields and blocker documented |
| Interview create and edit | 14 | New populated edit and lower feedback/notes/save controls |
| Offer create and edit | 15 | New and populated terms/status forms |
| Contract create and edit | 15 | New and populated dates renewal bench/exit history forms |
| Placement create and edit | 15 | New and populated joining invoice payment/guarantee forms |
| Task create and edit | 16 | New and populated assignment due time linkage/status forms |
| Followup add and completion | 17 | Add form and completion/cancel/reopen controls |
| Communication log and edit | 21 | New and populated linked recipient/channel/summary forms |
| Entity upload and document edit | 20 | Owner-ID upload and category/expiry/Verified editor |
| Import and export | 22 | Six panels selected-file preview and success/error history with scope/overwrite guidance |
| Rollback | 22 | Batch button and precautions; destructive rollback not performed |
| Backup restore | 26 | ZIP selector and SQLite notice; no production restore |
| Workflow create and edit | 23 | New and populated event/action/condition forms plus manager |
| Scheduled export create and edit | 23 | New and populated entity/time/destination/filter forms |
| Message template create and edit | 21 | New and populated Email/Telegram template forms |
| Legacy email template create and edit | 21 | Manager plus new and populated legacy forms |
| SMTP and Telegram settings | 21 | Disabled integration inputs without passwords or tokens |
| Telegram recipient create and edit | 21 | New and populated recipient fields; dummy destination inactive |
| Telegram message input | 21 | Message silent option recipients and Send; no external send |
| Company profile configuration | 25 | Legal/contact/timezone and signatures/footer/colours/logo inputs |
| Organization add/edit | 25 | Manager captured; unsupported prompts and absent broad edit workflow described |
| User create and edit | 25 | New and populated accounts with credentials blank |
| Role create and permission edit | 25 | Role identity and upper/lower permission groups |
| Own password and two factor | 25 | Blank password form and status; secrets deliberately not captured |
| Master option and saved search name | 2 and 5 | Existing controls shown; prompt entry is not claimed as a working new form |

### Observed issues to check before saving

These application limitations were found while documenting inputs; they were not repaired by this documentation update. Keep them in the application issue list and verify after a future fix.

1. Email Selected failed to open its composer through the current requirement wrapper. No sending success is claimed.
2. Organization add controls use prompts unsupported by this in-page layout. No fictional form is substituted.
3. Values absent from current dropdown choices can show an empty/default selection, including Technical round, Phone channel and Job Description category. Cancel or explicitly review the intended value before Save.
4. Workflow Event and Action need deliberate review on edit because defaults can appear instead of stored choices.
5. Task Due Date/Time showed a conversion relative to the list. Avoid unintended rescheduling.
6. Sparse candidate imports can clear existing fields. Preview is not complete validation; Completed batches can contain errors.
7. Certain child saves leave an older profile/manager underneath the new view. Close older windows and reopen instead of repeatedly saving.
8. A job opened from a client's + Job action can start without that client selected. Confirm it explicitly.
9. General contact-row edits, arbitrary core input builders, all-page pipeline stage editors and full per-user appearance/column copying are not guaranteed exposed workflows.

The screenshot exception is post-extraction resume review: its field reference is included, but the denied test upload was not bypassed or replaced with an invented extraction. No real resume, credential, two-factor secret, live destructive action or external message was used to make the guide appear complete.

## 30 Administrator handover checklist

Verify accounts/permissions, approved SMTP/bot settings, branding, client contacts, requirement skills, handler conventions and consistent money/date units. Verify backups for the actual database/documents, safe restoration and persistence after deployment.

Train on independent company stages, actual submissions, interview outcomes, planned versus actual joining dates, follow-up completion and overall closure. Run practice scenarios on test data and record results. Keep unresolved issues with dates, codes and reproduction steps rather than declaring the whole app complete after one successful screen.

Maintain this guide for each workflow release. Keep old Word copies as earlier references and use the revision at the top of this guide for current operating instructions.
