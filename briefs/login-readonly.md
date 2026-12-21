# Brief: a Korean work app behind a login, read only (Android)

Read AGENT_BRIEF.md first: its tools, rules and final report all apply.
Only the goal, the scope and the rules below change.

## What the app is
A Korean work app for company staff. After login it shows the state of the
company's systems in a few tabs (lists, details, settings). The login screen has
sign-up and password reset links: open them and look, but never submit them.

## Login
- The test accounts are in `briefs/test-account.md`: use the one listed for your
  PERSONA id (or the one listed for every persona), and only that one. Never
  invent other IDs, e-mails or passwords: this replaces the "change one thing"
  rule of AGENT_BRIEF.md for the login step. On a failed login, only check what
  you typed (keyboard language, capitals, the last character) and try again.
  Never type the account anywhere except the app's login fields, and never
  write it in your report or findings.
- The accounts have different permissions. The admin account sees management
  menus (adding and editing agents or services, often behind a menu or a long
  press) and every service; the regular account does not see those menus and
  sees only the services it is in charge of. Write in your report which
  permission you had, and report anything that does not fit it: a management
  menu shown to the regular account, a button that ends in a "no permission"
  error, a list that is empty for no visible reason.
- If that file is missing, or the login keeps failing after 3 attempts with the
  given account, report it as a blocker with the exact message on screen, then check
  what you can before login (layout, text, error messages) and write the report.

## Read only (strict)
The app talks to a shared server. Do NOT finish any action that changes data:
- Never tap the final button that saves, submits, sends, registers, deletes,
  approves, rejects, judges, changes a password or changes a setting
  (저장, 등록, 삭제, 승인, 거절, 확인/완료 on a form, 변경, 적용...).
- You MAY open those screens and forms, type into fields to check layout,
  the keyboard and validation messages, then leave with back or cancel
  (취소, 닫기). If you are not sure whether a button saves, do not tap it.
- Toggles and switches in settings count as changes: look at them, do not flip them.
- Logging out at the end is allowed.

## Known limits of this run (do NOT report these as bugs)
- Push notifications do not arrive on this emulator.
- A map screen may show a notice instead of a map ("지도를 표시할 수 없습니다").
- The data on the server is test data: odd names or old dates are expected.
  DO report a screen that stays loading, an error banner, or "서버에 연결할 수
  없습니다", with the exact text and the step that caused it.

## Your goal, as your persona
1. First launch: permission prompts, the login screen, logging in. Note every
   moment where a new user would not know what to do.
2. Visit every tab. In each, open at least one item's details, scroll to the end,
   pull to refresh, and go back.
3. Settings: open each entry and read it, without changing anything.
4. Close the app completely and open it again: are you still logged
   in, and on which screen?
5. Korean text: cut-off labels at your font size, wrong particles (을/를, 이/가),
   mixed English, untranslated system strings, odd date or time formats.
   Dark mode: unreadable text or icons.

## Report
Write report.md in Korean (title fields in findings.json may stay short Korean too).
