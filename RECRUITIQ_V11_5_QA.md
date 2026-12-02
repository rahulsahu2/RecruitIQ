# RecruitIQ v11.5 QA Checklist

## Startup / authentication
- [x] Python module compile
- [x] Application import
- [x] Windows `.env` database path remains relative
- [x] Server starts on configured port 8766
- [x] Admin login API tested

## API / data relationships
- [x] Candidate employment history GET/POST/PUT/DELETE routes
- [x] Interview extended fields and multi-round summary
- [x] Interview DELETE
- [x] Offer GET/PUT/DELETE
- [x] Contract GET/profit/PUT/DELETE
- [x] Placement GET/PUT/DELETE
- [x] Communication DELETE
- [x] Client 360
- [x] Job 360
- [x] Candidate 360
- [x] Matching result includes unmatched skills/gaps

## Demo data
- [x] Candidates: 10
- [x] Clients: 5
- [x] Jobs: 10
- [x] Interviews: 40
- [x] Offers: 6
- [x] Contracts: 6
- [x] Placements: 5
- [x] Employment History: 20
- [x] Tasks: 15
- [x] Communications: 20

## Frontend checks
- [x] JavaScript syntax check with Node
- [x] CSS/theme additions
- [x] Popup header markup
- [x] Not Working filter toggle logic
- [x] Add Selected keeps linked candidates visible
- [x] Candidate profile employment actions
- [x] Direct relationship links added across major operational tabs

## Manual Windows browser checks recommended
1. Start `start_recruitiq.bat`.
2. Login with `admin / admin`.
3. Open Clients → client → create/open Job, Contract, Placement.
4. Open Candidates → candidate → Add Employer twice; edit/delete one.
5. Open Jobs → requirement → Find Suitable → Only Not Working → click again to clear.
6. Select candidate → Add Selected; verify it remains visible when Include already linked is enabled.
7. Verify Matched Skills and Unmatched Skills columns.
8. Open Interviews → Edit/Delete/History-Summary → export.
9. Open Offers → verify Company → Edit/Delete → export.
10. Open Contracts → lifecycle/profit/edit/delete → export.
11. Open Placements → invoice fields/edit/delete → export.
12. Open Tasks/Communications → direct links/edit/delete/export.
13. Open Settings → Appearance and verify theme/font persists in popup windows.
