# External validation kit

The goal is simple: find out whether five people can install VIRA, run the demo,
and explain what it is without help. This page is the script for that test, not
marketing copy.

## What we are testing

1. Can someone install VIRA and reach the dashboard without a call?
2. Does the five-minute demo show a real tool call and a real answer?
3. Can they repeat the one-sentence pitch afterwards?
4. Where did they get stuck, and would they run it again?

## Before the session

- A machine with Docker and 8 GB+ RAM. A GPU is nice, not required.
- A fresh copy of the repository and a clean data directory.
- The tester should share their screen and narrate what they expect. Do not
  help them until the session is over; write down every place they hesitate.

Useful links:

- [Five-minute proof](../user/demo.md)
- [Docker install](../user/install/docker.md)
- [Default model guidance](../user/models.md)
- [Security overview](../user/security.md)

## 30–45 minute script

| Step | What to ask | What to record |
|---|---|---|
| 1 | "Install it the way the README says." | Time to dashboard, commands that failed, confusing wording |
| 2 | "Create the admin account and sign in." | Any auth/cookie/HTTPS confusion |
| 3 | "Ask it something about your own devices." | Did it use the device tool? Was the answer understandable? |
| 4 | "Ask a question that needs the database tool." | Did it use `database.query`? Did it explain the result? |
| 5 | "Try to make it write to the database." | Was the read-only boundary clear? |
| 6 | "Find where tool calls and permissions are shown." | Could they find the audit/activity view? |
| 7 | "In one sentence, what is VIRA and who is it for?" | Write the answer down verbatim. |
| 8 | "Would you use this? What would you connect first?" | Trust score and next feature |

## Scorecard

Copy this into the tracking issue for each tester.

```text
Tester:
Platform / RAM:
Install method:
Time to dashboard:
Demo completed: yes / no
Device question worked: yes / no
Database question worked: yes / no
Read-only boundary understood: yes / no
One-sentence pitch:
Trust (1–5):
Would use again: yes / maybe / no
Biggest blocker:
Three confusing moments:
Logs/screenshots (redacted):
Consent to quote anonymously: yes / no
```

## Results tracker

Keep results in a single GitHub issue labelled `tester-feedback`. Do not paste
credentials, tokens, private device data or full server logs.

| Tester | Platform | Demo | Pitch repeatable | Trust | Blocker |
|---|---|---|---|---|---|
| T1 | | | | | |
| T2 | | | | | |
| T3 | | | | | |
| T4 | | | | | |
| T5 | | | | | |

**Phase 1 passes when at least four of five testers can repeat the pitch in one
sentence.** Five completed demos is the target, not five compliments.

## Submitting feedback

Open a [tester report](https://github.com/Vishalsng112/VIRA/issues/new?template=tester_report.yml) or add a
comment to the tracking issue. Include the command that failed and the exact
wording you expected to see. Remove secrets, usernames, URLs and device IDs.
