# RecruitIQ v11.5 Enhanced — UX / Relationship Completion

## Requested fixes implemented

### Client profile / 360
- Open related Jobs, Contracts and Placements directly from the client profile.
- Create Job, Contract and Placement directly from the client profile.
- Related candidate, job and invoice/placement information is clickable.
- Placement/invoice details include invoice number/date, due date, billing, recruitment fee, payment, guarantee and replacement status.

### Candidate profile
- Profile picture upload / replacement.
- Employment History can be added from Candidate Profile.
- Multiple employers supported.
- Employment records support company, designation, dates, employment type, location, CTC and reason for leaving.
- Existing employment records can be edited/deleted.
- Interview history explicitly shows interviews arranged by RecruitIQ, all rounds, company, job, interviewer, status, score and feedback.
- Candidate 360 links to jobs, offers, contracts, placements.

### Jobs / suitable candidates
- `Only Not Working` is now a toggle: click once to apply, click again to clear.
- Filter state is preserved when the matching table is re-rendered.
- `Add Selected` now clearly adds candidates to the job pipeline and keeps linked candidates visible after adding.
- Added `Matched Skills / Reason` and `Unmatched Skills / Gaps`.
- Matching result candidate, job and profile links retained.
- Job 360 added inside the Job window for candidates, interviews, offers, contracts and placements.

### Interviews
- Candidate, company and job are visible and directly clickable.
- View/Edit/Delete actions.
- Round is a dropdown.
- Added mode, location, score, client feedback, candidate feedback and internal notes.
- Multi-round history / summary for the complete candidate-job interview cycle.
- Summary can be copied or sent to candidate/company by email when SMTP is configured.
- Filter and CSV export.

### Offers
- Company name added to list and popup.
- Candidate and job direct links.
- View/Edit/Delete.
- Status filter and CSV export.

### Contracts
- Candidate, company and job direct links.
- Lifecycle view/edit/delete.
- Lifecycle history visible in the contract popup.
- Profitability popup: monthly and annual profit.
- Status filter and CSV export.

### Placements / invoices
- Candidate, company and job direct links.
- View/Edit/Delete.
- Full invoice fields visible: number, date, due date, billing amount, recruitment fee and payment status.
- Guarantee / replacement information visible.
- Payment filter and CSV export.

### Tasks
- Linked candidate/client/job/contract/placement can be opened directly.
- View/Edit/Delete.
- Filter and CSV export.
- Added structured linked-record type instead of free-text only.

### Communications
- Candidate, company and job direct links.
- View/Edit/Delete.
- Channel filter and CSV export.

### Popup windows
- Every application popup now has a consistent RecruitIQ header showing popup title and module/context.
- Browser-native window controls remain the only close/resize controls.

### Appearance
- Theme selector: Light, Dark, Blue, Slate.
- Font selector: Inter, Segoe UI, Arial, Roboto, Verdana, Tahoma.
- Preferences are saved locally and applied to main and popup windows.

### Demo data
- 20 employment-history records (multiple employers per candidate).
- 40 interview records demonstrating multi-round history.
- 15 tasks.
- 20 communications.
- Existing candidate/client/job/offer/contract/placement demo data retained.

## Additional audit completed

The following relationship paths were reviewed and completed:

Candidate → Jobs → Interviews → Offers → Contracts → Placements → Invoice/Payment → Guarantee
Client → Jobs → Candidates → Interviews → Offers → Contracts → Placements/Invoices → Communications
Job → Candidates → Interviews → Offers → Contracts → Placements
Interview → Candidate / Company / Job / all interview rounds
Offer → Candidate / Company / Job
Contract → Candidate / Company / Job / Profit / Lifecycle
Placement → Candidate / Company / Job / Invoice / Payment / Guarantee
Task → Candidate / Company / Job / Contract / Placement
Communication → Candidate / Company / Job

## Known architecture boundaries
- Invoice is currently represented as the invoice/commercial section of Placement; a separate invoice entity/ledger is not yet introduced.
- WhatsApp sending remains future-ready/logging architecture; Telegram/email are the current configured communication channels.
- Appearance settings are browser-local preferences rather than company-wide configuration.
