# Brief: 출발 비서 (Departure Assistant, iOS)

Read AGENT_BRIEF.md first: its tools, rules and final report all apply.
Only the goal and the scope below change.

## What the app is
A Korean app for people who keep leaving home late. The user registers places
(home, destinations) and schedules ("arrive at X by 09:00"). The app works out when
to leave and, at that time, rings an alarm and talks the user out of the door.

## Known limits of this test run (do NOT report these as bugs)
- There is no backend server here. When the app cannot reach it, it computes with
  fixed values and shows "임시값입니다 — <reason>". That banner is expected.
  DO report it if the reason is missing, unclear, or the numbers are shown as if real.
- Without a home place, the home screen shows `--:--` and "계획 불가". Expected.
  DO report it if the screen does not tell the user what to do next.
- If the map key is missing, place registration shows a reason and stops. Expected.
  Report only if that reason is confusing or leaves the user stuck with no way back.
- Real calls, VoIP, AlarmKit ringing and push notifications do not work in the
  Simulator. Do not wait for an alarm to ring. Permission prompts may still appear:
  answer them the way your persona would.

## Your goal, as your persona
1. First launch: onboarding, permission prompts, the first screen. Note every moment
   where a new user would not know what to do.
2. Try to register home and one destination (장소 탭).
3. Create a schedule (일정) with an arrival time, then look at what the home screen
   shows: leave time, call time, warnings.
4. Edit and delete that schedule. Look at history and settings.
5. Korean text: cut-off labels, wrong particles (을/를, 이/가), mixed English,
   untranslated system strings, odd time formats (오전/오후, 24h).

## Report
Write report.md in Korean (title fields in findings.json may stay short Korean too).
