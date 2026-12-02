# RecruitIQ v6 popup/window fix

## Window behavior

RecruitIQ entity forms now open in **real browser child windows** using `window.open()`.

There is no custom draggable in-page popup, no mousemove/mousedown drag handler, and no HTML `<dialog>` implementation.

Each Candidate, Requirement, Client, Contract, Placement, and dashboard detail window is an independent browser window. The browser itself controls move/minimize/maximize/resize behavior.

If Chrome/Edge blocks the new window, allow popups for the RecruitIQ site.

## Cache

The main page loads `app.js?v=6` and child windows load `app.css?v=6` so an older cached popup implementation is not reused.
