# RecruitIQ v11.9 Candidate Profile Fixes

## Critical regression fixed
The v11.8 frontend accidentally contained two `viewCandidate()` implementations. The later legacy implementation overwrote the enhanced implementation, hiding Skills and Academic Qualifications and causing inconsistent candidate-profile behavior.

This build removes the duplicate legacy implementation and keeps the enhanced Candidate Profile as the only canonical implementation.

Candidate Profile includes:
- Profile picture
- Employment History (+ Add Employer, multiple employers)
- Skills (+ Add Skill, edit/delete)
- Academic Qualifications (+ Add Qualification, edit/delete)
- Interview history
- Jobs / Offers / Contracts / Placements
- Generate Client Profile
- Documents

Frontend cache version: 20.0.
