# RecruitIQ v11.3 Import/Date Fixes

- Excel serial dates are now converted using the Excel 1899-12-30 epoch instead of being interpreted as nanoseconds from 1970.
- DateTime Excel serials are handled as well.
- Interview imports accept either a valid Job Candidate ID or Candidate ID + Job ID and create the missing job-candidate link when appropriate.
- Contract and Placement imports now resolve Job ID when supplied.
- Invalid dates become blank/null instead of silently becoming 1970-01-01.
