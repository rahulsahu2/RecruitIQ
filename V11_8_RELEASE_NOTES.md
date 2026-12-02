# RecruitIQ v11.8

## Candidate data
- Academic qualifications and skills are first-class candidate information.
- Candidate profile now shows Skills and Academic Qualifications with add/edit/delete.
- Multiple academic qualifications supported.
- Multiple skills supported with years and skill type.
- Skills are included in job matching haystack so CandidateSkill records contribute to matched/unmatched skills.
- Related Interview, Offer, Contract and Placement APIs now expose skills and education summaries.

## Client-facing profile
- Candidate Profile has `Generate Client Profile`.
- Generates a professional PDF with company branding, experience, skills, academic qualifications and employment history.
- Personal email/phone are excluded by default for safer client sharing; endpoint supports explicit `include_contact=true` when required.

## Navigation reliability
- Page dispatcher now catches module loading failures instead of silently leaving the previous tab visible.
- Static asset versions bumped to 18.0.

## Demo data
- Demo seed now creates candidate skills and academic qualifications in addition to employment history and operational data.
