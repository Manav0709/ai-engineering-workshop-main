# Incident runbook (Day 4 hand-in)

| Step | Your answer |
|---|---|
| Who is alerted, and how | The platform on-call receives a PagerDuty alert from the drift check or gateway error monitor; the service owner and security lead are added to the incident channel. |
| Who may press the kill switch, and how it is run | The incident commander or acting service owner may stop releases. Run the approved operator procedure to disable the Day 4 agent route and leave a ticketed change record before resuming. |
| Fallback when the primary provider fails | Route requests to the offline scripted fallback or pause the agent, retain the task in the human queue, and require manual approval before any refund or send action. |
| What the team tells customers and staff | Tell staff that refunds and customer-data actions are temporarily paused; tell customers that their request is being handled manually, without exposing internal PII or incident details. |
| How the incident is recorded and reviewed | Record the alert, timeline, decisions, trace IDs and recovery result in the incident ticket, export the masked traces, and hold a same-day review with platform, security and operations owners. |
