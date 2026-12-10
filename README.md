# repo-pulse

[![ci](https://github.com/simibharaj/repo-pulse/actions/workflows/ci.yml/badge.svg)](https://github.com/simibharaj/repo-pulse/actions/workflows/ci.yml)

Scores every public repo on a GitHub account for the things a reviewer checks first: description, topics, license, README depth, tests, CI and recent activity. It uses the GitHub REST API and has no dependencies beyond Python 3.

Built as an integration for the GitHub Developer Program by a Forward Deployed Engineer who ships production AI systems.

## Run it

```bash
export GITHUB_TOKEN=...   # optional, raises the rate limit
python repo_pulse.py simibharaj --out site
```

Outputs in `site/`: `report.json`, a static `index.html`, and `badge.json` (a shields.io endpoint badge).

## Scoring (100 points)

| Check | Points |
|---|---|
| Description | 10 |
| Topics | 10 |
| License | 10 |
| README of 500+ bytes | 20 |
| Tests | 20 |
| CI workflow | 15 |
| Pushed in the last 90 days | 15 |

Forks and archived repos are skipped. Each repo lists exactly which checks it is missing, so the report doubles as a to-do list.

## Automation

`.github/workflows/pulse.yml` runs daily and uploads the report as a build artifact. `ci.yml` runs the tests.

## Test

```bash
pip install pytest && pytest -q
```

## Support

Open an issue on this repository.

## License

MIT
