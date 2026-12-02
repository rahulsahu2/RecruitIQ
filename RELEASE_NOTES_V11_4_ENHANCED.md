# RecruitIQ v11.4 Enhanced — Functional Review & Changes

## Requested changes implemented

### Offers
- Company / client name is shown in the Offers table.
- Candidate, company and requirement can be opened from an offer.
- Existing offers can now be viewed and edited.
- Offer detail includes salary, joining date, status, decline reason and notes.

### Candidate profile
- Profile picture upload/replace support (PNG/JPG/JPEG/WEBP, max 5 MB).
- Candidate profile now contains a recruitment/commercial history section:
  - Jobs / requirements
  - Interviews
  - Offers
  - Contracts
  - Placements / invoices
- Each related record has a View/Edit/open action.
- Interview history specifically shows interviews arranged for the candidate, including requirement, round, interviewer, status and feedback.

### Contracts
- Contract Lifecycle window now has View/Edit functionality.
- Lifecycle history is recorded for contract creation and subsequent updates.
- Contract window links to Candidate, Client and Job.
- Candidate Profit window is available directly from Contracts.
- Profit shows billing, salary, monthly gross margin and annualized gross margin.
- Contract table now shows Job and Monthly Profit.
- Job is a proper dropdown instead of requiring a raw Job ID.

### Clients
- Client edit window now contains a Client 360 section.
- Jobs/Requirements can be opened and edited directly from the client.
- Contracts can be opened/edited from the client.
- Placements/invoices can be opened/edited from the client.
- Client communications are visible in the 360 data.

### Jobs
- Job window can open the related Client.
- Existing Job view/edit remains available.
- Pipeline, candidate matching and job report remain available.

### Placements
- Placement records can now be viewed and edited.
- Placement detail includes Candidate, Client, Job, invoice, payment, guarantee and replacement information.
- Invoice detail can be opened directly from the Placements tab.
- Candidate, Client and Job can be opened from the placement.

### Interviews
- Existing interviews can now be viewed/edited from the Interviews tab.
- Candidate History remains available.
- Candidate profile shows all interviews arranged through linked requirements.

### Tasks
- Existing task edit functionality retained.
- Demo tasks have been seeded into the bundled SQLite database.

### Communications
- Communication records can now be viewed/edited.
- Candidate, Client and Job links are available from communication history.
- Demo communication history has been seeded.

## Important reliability fix

The date parser was corrected so ISO browser dates such as `2026-12-01` are interpreted as 1 December 2026. Earlier versions could interpret browser ISO dates with day-first parsing and shift dates incorrectly.

Excel numeric dates continue to use the Excel epoch, avoiding the previous 1970-01-01 import problem.

## Login / startup

- Windows launcher uses port **8766**.
- SQLite uses the local `data/recruitiq.db` path.
- `admin / admin` works directly in the bundled demo database.
- The launcher waits for `/health` before opening the browser.
- The server console remains open so startup errors are visible.

## Bundled demo operations data

The bundled demo database contains sample records for:
- 10 candidates
- 5 clients
- 10 jobs
- 10 interviews
- 6 offers
- 6 contracts
- 4 placements
- 15 tasks
- 20 communications

`seed_demo_operations.py` and `seed_demo_operations.bat` are included for rebuilding a small linked demo dataset.

## Broader audit completed

The main relationship paths were reviewed so users are not forced to leave the current business context merely to inspect a related record:

Candidate → Jobs → Interviews → Offers → Contracts → Placements
Client → Jobs → Contracts → Placements → Communications
Job → Client → Candidate Pipeline → Interviews → Offers
Contract → Candidate → Client → Job → Profit/Lifecycle
Placement → Candidate → Client → Job → Invoice/Payment/Guarantee

## Remaining larger roadmap items

These are not required for the current requested fixes but should be considered for the next production-hardening phase:

1. Dedicated invoice entity with invoice line items, tax, credit notes and payment receipts.
2. Contract amendment/version records with a formal approval workflow.
3. Placement profitability after recruiter cost, statutory cost and other overheads.
4. Calendar provider integration (Google/Outlook) and two-way interview sync.
5. Full email inbox synchronization and threaded conversations.
6. WhatsApp Business API integration.
7. Candidate duplicate detection/merge wizard with field-level conflict resolution.
8. Document OCR and structured extraction for resumes/KYC.
9. Advanced saved views with user/team sharing and scheduled delivery.
10. SLA dashboards with escalation history and breach analytics.
11. Full financial ledger for invoices, collections and recruiter profitability.
12. Automated backup retention policy and tested disaster-recovery restore workflow.
13. PostgreSQL migration testing under concurrent LAN users.
14. SSO/AD/2FA enforcement for production deployment.
15. Field-level security for sensitive candidate and commercial fields.
16. API/webhook documentation and integration test suite.
17. Automated browser regression testing on Windows before each release.
