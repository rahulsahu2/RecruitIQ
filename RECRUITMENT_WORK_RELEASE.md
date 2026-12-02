# Recruitment work and follow-up update — 5 October 2026

## How to use

- **Follow-ups → Mark done** removes an item from pending/due reminders without deleting its history. Use the View selector for Pending, Completed, Cancelled or All. Cancel and Reopen are available, and a follow-up can be added from this page or its candidate profile. Pending includes future actions, not just overdue actions.
- **Candidate Profile → Recruitment work** provides a separate overall work state. Choose Joined, Rejected, Withdrawn or Other, add a reason, and select Mark recruitment work done. The checked option cancels remaining follow-ups while retaining their history.
- Pending interviews must have their outcomes recorded or be cancelled before overall work can be completed. Rejected closure is blocked while an organization still has an active opportunity. Cancelling an interview appointment alone does not mean the job opportunity was rejected.
- Overall closure does not rewrite each organization's job stage, offer, contract or placement. Joined/Rejected closure updates the candidate's overall status. Reopen restores the previous candidate status; cancelled follow-ups stay in history and can be reopened explicitly.
- Closed cases stop appearing as new potential matches. Existing job links remain visible as history, but cannot receive new interview bookings or client submissions until work is reopened.
- **Status colours**, at the top of each page, is an optional per-user preference saved in the database. Green = Joined, Yellow = no interview assigned, Purple = interview lined up / awaiting feedback, Pink = rejected/inactive, Grey = other completed work, Blue = active recruitment. Labels remain visible when colours are off. Colours represent overall candidate state, not the result at a particular company.
- Candidate-linked rows use the same colours across pages, including tracker, interview and follow-up tables. Profiles use the same state. Rows without an identified candidate are not coloured.

## Verification

- `tests/test_ats_inputs.py`: existing field persistence, partial updates, authentication, validation and attachment checks passed.
- `tests/test_recruitment_work.py`: completion/cancellation/reopening/rescheduling, due counts, future follow-ups, repeated completion, organization closure guards, interview guards, candidate matching after closure/reopening, audit history, preference separation, permission checks, legacy follow-up creation guards, deletion cleanup passed.
- Python compilation and JavaScript syntax checks passed.
- Browser acceptance against an isolated SQLite fixture: Add Follow-up, Mark done, completed history, case Joined completion, same-window refresh, Reopen, yellow/purple/green backgrounds, colour-off mode, preference retained after reload, tracker and interview row colours passed. No browser console errors observed in the checked flows.

## Data safety and boundaries

New state uses three additive tables: followup_resolutions, recruitment_work and status_colour_preferences. No existing candidate/job records are deleted or reset on deployment. Original follow-up due dates remain in resolution history; the active Activity date is cleared on completion/cancellation so existing reminders and dashboard counts exclude resolved items.

Pre-change Git-history backup: `D:\Codes_Claude\New_Apps\RecruitIQ_v3\RecruitIQ_before_workflow_20261005.bundle`. This is a source backup, not a production database/document backup.

All mutations in acceptance tests used disposable local fixtures, with external messaging disabled. These checks are not a certification of all earlier feature requests or live production workflows.
