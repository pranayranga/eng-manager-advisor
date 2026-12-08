# Engineering Manager Advisor

A skill (instructions), three scripts and a dashboard page for engineering managers.

## Quick start
1. Open `assets/dashboard.html` in a browser. Click "Load sample data" to look around, or "Load CSV files" for your own.
2. Open the Settings tab: rename "team", turn off metrics you do not track, set targets, and enter site time-zone offsets.
3. Optional: use the scripts, for example `python3 scripts/pod_scorecard.py assets/sample_data/pods.csv`.
4. Optional: save settings from the dashboard (Copy settings JSON) as `config.json` and pass `--config config.json` to the scripts.

## Using it as a Claude skill
Add the packaged `.skill` file to Claude if your organization allows it. On first use the skill asks a short set of questions (`references/intake.md`) and adapts to your level (`references/role_profiles.md`).

## Files
- `SKILL.md` instructions Claude follows
- `references/` intake questions and role profiles
- `scripts/` scorecard, capacity model, DORA from deployment log (standard library only)
- `assets/dashboard.html` the dashboard (works offline except charts and fonts, which load from a CDN)
- `assets/config.default.json` all defaults; `assets/example_context.json` a worked example
- `assets/sample_data/` sample CSVs (made-up data)
