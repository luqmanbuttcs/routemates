# Ready to deploy?

**Nothing is deployed.** This page says only what was checked on the laptop. The steps are in the
[deployment document](../phases/RouteMates%20Phase%208%20Deployment.md). They need Luqman's own permission and his Railway account.

| Point | State | Checked with |
| --- | --- | --- |
| Installs from `requirements.txt` in an empty folder, Python 3.14.11 | Yes | [clean-setup.txt](evidence/clean-setup.txt) |
| All settings come from environment variables; wrong ones are refused with one line | Yes | Y-013 to Y-016 |
| An empty database gets its tables at the first start; a second start changes nothing | Yes | R-001, R-002 |
| `/health` answers without the database | Yes | Y-009, V-004 |
| No debug mode, no automatic restart, no Python error for visitors | Yes | Y-020, S-039 |
| No secret in the files or in the Git history | Yes | [secrets.txt](evidence/secrets.txt) |
| `/.env`, `/main.py` and other files cannot be opened in the browser | Yes, 404 | By hand on 26 December 2026 |
| Runs as a MySQL user with few rights | Yes | R-029 |
| Memory | See [PERFORMANCE_REPORT.md](PERFORMANCE_REPORT.md) | W-005, W-009 |
| Restart: people stay signed in, bookings stay | Yes | V-018 |
| https, the `Secure` cookie, the address behind the proxy, Python 3.14.11 on Railway, sleeping and waking | **Not tested** | Only possible online |
| Backup and restore of the online database | **Not tested** | Locally yes, R-026 |

Before a deployment: push the branch (needs permission), check the free plan again, and run the online tests of the deployment document.
