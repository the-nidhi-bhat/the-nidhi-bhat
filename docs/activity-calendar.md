# Activity calendar

`assets/night-line/activity.svg` is generated from GitHub's official GraphQL contribution calendar.

The `update-contributions.yml` workflow runs hourly and on manual dispatch. It uses the default `GITHUB_TOKEN` with `contents: write` permission, fetches the repository owner's daily counts and total, validates the response, and commits the SVG only when it changes.

No private repository names, PR titles or other private metadata are added to the SVG. The output contains only aggregate daily contribution counts, dates and the contribution total.

The default query leaves the range to GitHub so the weeks match its rolling calendar. Totals reflect the viewer permissions of the token. Invalid data stops generation before any file is written. No branch protection bypass is attempted.

Pull requests run tests with read-only access. Only the push, scheduled or manually dispatched update job gets write permission. The schedule runs at minute 17 of each hour. Pushes to main and the profile feature branch also refresh their own calendars, except for calendar-only commits. Scheduled runs and manual dispatch require the workflow on the default branch. The first scheduled run and manual dispatch must be checked there after merge.

For local generation, supply GITHUB_TOKEN through your environment and run

```powershell
python scripts/generate_activity.py
python -m unittest discover -s tests -p "test_*.py"
```
