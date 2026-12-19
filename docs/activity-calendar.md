# Activity calendar

`assets/night-line/activity.svg` is generated from GitHub's official GraphQL contribution calendar.

The `update-contributions.yml` workflow runs daily and on manual dispatch. It uses the default `GITHUB_TOKEN` with `contents: write` permission, fetches the authenticated user's daily counts and total, validates the response, and commits the SVG only when it changes.

No private repository names, PR titles or other private metadata are added to the SVG. The output contains only aggregate daily contribution counts, dates and the contribution total.

Local generation:

```powershell
python scripts/generate_activity.py
python -m unittest discover -s tests -p "test_*.py"
```
