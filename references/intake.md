# First-run intake

Ask these once (skip anything already known from the chat or from `config.json`), then write the answers into `config.json` using the same shape as `assets/config.default.json`. Keep it to one message; the user can answer in a line each.

1. **Your level:** lead of one team, manager of several teams, or director / head of engineering?
2. **Teams:** how many, and what do you call them (team, pod, squad, tribe)? Rough headcount per team?
3. **Business lines:** one or several? Which teams belong to which?
4. **Sites and time zones:** where is each team based? (Used for overlap, on-call and fairness advice. One site is fine.)
5. **Planning rhythm:** sprint, quarter, or something else? How many weeks in a planning period?
6. **Data you can get:** Jira, Linear, GitHub, a spreadsheet, nothing yet? Which of these do you track: story points, DORA metrics, on-call pages, attrition risk, open roles?
7. **Top three problems right now.**

Then:
- Set `terms`, `planning.weeks`, `sites` (with `utc_offset`) and `role` in `config.json`.
- Switch off (`"on": false`) any metric the user does not track. Metrics with no data are skipped automatically, but switching them off keeps the legend clean.
- Tell the user which tools to start with (scorecard first if they have delivery data, capacity first if staffing is the problem).
