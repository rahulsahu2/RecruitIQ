RecruitIQ v8 Popup Cleanup

All application popup forms now use real browser windows created with window.open().
The old in-page popup title bar and Close button have been removed. The browser window's own close/minimize/maximize controls are used.
The child page has no empty side panel; application content occupies the full popup viewport.

This applies to candidate, job/requirement, client, dashboard drill-down and other windows created through makeWindow().
