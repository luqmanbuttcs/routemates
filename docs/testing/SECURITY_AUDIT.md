# Security audit

Date: 26 December 2026. Done with own tests and free tools on the laptop, not by an outside expert. It does not show that the
application cannot be attacked.

## What was tried

| Attack | What happened | Tests |
| --- | --- | --- |
| Every service function called by every wrong role, by nobody, and by a suspended account | Refused, and all tables stayed the same | `test_action_refuses_every_wrong_caller` |
| Every action on a record of another person | "Does not exist", nothing changed | `test_action_refuses_another_person...`, `test_nobody_can_touch...` |
| Every portal page without login and with each wrong role | Sent to the login or the own dashboard | `test_a_role_opens_only...`, browser: typed addresses |
| Changed, invented and old session cookies; cookie from before the login | Not accepted | `test_s019...`, `test_s021...` |
| Password guessing, one after the other and at the same moment | Stops after 5 tries for each email and 30 for each address | `test_a014_a024...`, `test_many_logins_at_once` |
| SQL in emails, names, places, vehicles and search fields | Stays text | `test_r022...`, `test_sql_in_text...` |
| HTML and scripts in names and places | Shown as text, nothing runs | `test_typed_html...`, browser: a name with HTML |
| Another website as the return address after the login | Not used | browser: after the login the wanted page opens |
| Rubbish: 1 million characters, half characters, infinite numbers, wrong types | A message, no Python error for the visitor | `test_inputs.py` |
| Second Admin through the script, the role change and SQL | Refused by the code and by a UNIQUE rule in MySQL | `test_only_one_admin...`, `test_r011_r012_r015...` |

## Protection in use

- Passwords: Argon2id with an own salt for each. Plain passwords are in no table and no log.
- Sessions: 256 random bits. MySQL has only the SHA-256 value. End after 60 minutes without use, after 8 hours, at the logout, after a new
  password for the other devices, and at a suspension.
- Cookie: signed, `HttpOnly`, `SameSite=Lax`, and `Secure` when `COOKIE_SECURE=yes` (needed online).
- MySQL user `routemates` has rights for its own databases only and is not root.

## Static checks

| Tool | Result |
| --- | --- |
| pip-audit | No known vulnerability in the installed packages |
| bandit | No high finding. 8 of low confidence about SQL text made with f-strings: only fixed table and column names of the code are put in, values are `%s` parameters. 1 low: `random` in the benchmark, which protects nothing |
| detect-secrets | One finding: the made-up password of the tests |
| Search for secrets | See [secrets.txt](evidence/secrets.txt): files and Git history |

## What stays

Somebody who controls the server or the MySQL account can change everything. The Admin is one person with much power, so the audit log records
each action, but the Admin's own computer is outside this protection. Open points are in [KNOWN_ISSUES.md](KNOWN_ISSUES.md).
