# RecruitIQ v5 - Critical Fixes

This build fixes the candidate/requirement creation blockers reported during testing.

## Candidate save
- Blank optional numeric fields are converted to null in the browser.
- Backend CandidateIn also accepts blank numeric values safely.
- Candidate creation/edit works when only basic fields are entered.
- Validation errors are shown to the user.

## Requirement save
- Requirements can be created without selecting a client.
- Optional numeric fields can remain blank.
- Requirement creation/edit validation is handled cleanly.

## Floating windows
- The window host is a full-screen fixed layer.
- Windows are pointer-interactive and independently draggable.
- Multiple windows can remain open at the same time.
- Clicking a window brings it to the front.
- Minimize/close remain independent.

## Master data
- Add-new dropdown values are inserted into the active dropdown immediately.

## Verification
- Python backend syntax checked with py_compile.
- JavaScript syntax checked with node --check.
- API smoke tests verified candidate creation with blank optional numeric values and requirement creation without a client.
