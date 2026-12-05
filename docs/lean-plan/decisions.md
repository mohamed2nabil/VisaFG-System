# VisaFG lean-plan decisions

## D1 Provider access and polling

- The monitor reads only the public calendar page. No login, no account, no form submission, no booking.
- One city or center at a time, one HTTP request per cycle.
- Interval: 180 seconds with plus or minus 30 seconds jitter. Hard minimum 120 seconds, enforced in code and rejected in config if lower.
- On 429, 403, a CAPTCHA or a challenge page: back off 5, 15, 30, then 60 minutes, mark that request needs_manual, and notify. Never retry faster than the backoff.
- One fixed User-Agent string from config. Never rotated.
- No written authorization from the operator is claimed anywhere. If the operator asks the system to stop, it stops.

## D2 Telegram and secrets

- Token and chat id come from .env only: TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID. .env is gitignored, .env.example lists the keys with empty values.
- The recipient is the owner's own chat id, taken once from @userinfobot at setup. Not per request in v1.
- Message text is Arabic and short: request name, center, and the dates found. No names, no passport numbers, no codes.

## D3 Android relay

- minSdk 26, targetSdk 34. Sideloaded APK only, never the Play Store.
- Permissions: RECEIVE_SMS only. Do not request READ_SMS.
- Foreground service with a persistent notification, plus the battery optimization exemption prompt.
- Forward only a message whose sender matches a configured sender id AND which contains a 4 to 8 digit code. Everything else is ignored and never stored.
- Send as an HTTP POST to the Windows machine on the local network, with a per-device token from config. Queue locally and retry when offline. The listener binds to the LAN interface only and is never exposed to the internet.
- One phone number per request. One device may serve several requests only when they share that phone number.

## D4 Time and form fields

- Timezone Africa/Cairo for scheduling and display. Store timestamps in UTC.
- Calendar dates are taken exactly as the site shows them, with no conversion.
- Booking form fields, located by their label and never by index: applicants count from 1 to 5; passport number per applicant; relationship for applicants 2 to 5 (father, mother, spouse, son, brother, sister); email; mobile number; SMS code.
- If any expected label is missing or ambiguous, stop, mark needs_manual and notify. Never guess, never skip a field, never submit.

## D5 Spec Kit

- Spec Kit is not used. Remove the dead .specify/memory/constitution.md reference from README.md. The hard rules live in docs/lean-plan/AGENTS.md.
