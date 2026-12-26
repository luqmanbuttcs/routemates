# Known issues

## Defects that the tests found, all corrected

Each one was reproduced first and has a test that fails without the correction.

| No. | Severity | Defect | Cause | Correction | Regression test |
| --- | --- | --- | --- | --- | --- |
| 1 | High | A browser could take a cookie from before the login, and the token of the session was readable in a file on the server | NiceGUI keeps the values of a visitor in `.nicegui` files, and the id did not change at the login | The token is only in the signed cookie. The login sets it through a one-time address | `test_s019_login_changes...`, browser check of the cookie |
| 2 | High | A damaged map file was accepted, or stopped the start with a Python error | The loader trusted its own files | Every value and the totals are checked. The application starts, says what is wrong and closes the portals that need the map | `test_broken_file_is_refused` |
| 3 | High | Pages of the portals failed when the map could not be loaded | They read the map before asking whether it exists | They lead to the dashboard, which explains the problem | `test_k_broken_map...` |
| 4 | Medium | A departure time with a time zone was saved without conversion | The zone was dropped | It is changed to Lahore time first | `test_t008_t009...` |
| 5 | Medium | Very large numbers gave a Python error | `int()` of infinity | They are refused with a message | `test_whole_number_is_refused` |
| 6 | Medium | A lost connection to MySQL gave a raw error | The rollback failed on the dead connection and hid the first error | The first error is reported, in plain words | `test_r019_r020...` |
| 7 | Medium | "Too many connections" failed at once | No second try | A short wait and new tries, then a clear message | `test_many_logins_at_once` |
| 8 | Medium | After an unexpected error a page showed the text of the internal error to the visitor | The standard error page of NiceGUI | An own page without details. The log of the server has them | `test_s039_an_error_inside_a_page...` |
| 9 | Medium | Actions and errors were not logged | No logging | A log with ids only, without emails, passwords or tokens | `test_s033_log...`, check of the log after the browser tests |
| 10 | Medium | The answers had no security headers | Not set | Headers against frames, wrong types and leaking addresses; portal pages are not stored by the browser | `test_s020_every...`, `test_v016_portal...` |
| 11 | Medium | Half a Unicode character in a text gave a Python error | It cannot be sent to MySQL | Such text is refused or cleaned | `test_half_characters...` |
| 12 | Low | A wrong setting or a damaged backup file gave a long Python error | Not checked | One clear line | `test_wrong_setting...`, `test_restore_of_a_damaged_file...` |
| 13 | Low | The page had no language, some links were too pale, and the bell was announced without its label | Standard values of NiceGUI | Language `en-US`, darker and underlined links, one name for the bell | axe-core in the browser tests |
| 14 | Low | Under many thousand short connections Windows had no free network port, and an action failed at once | Only "too many connections" was tried again | This case waits and tries again too | `test_connect_waits...` |
| 15 | Low | After MySQL had been away and came back, working pages still showed "Could not reach the MySQL server" until somebody pressed Try again | The old message was only cleared by the button | A signed-in page clears it as soon as MySQL answers. The first page keeps the button | `test_r020...`, [mysql-stop.txt](evidence/mysql-stop.txt) |
| 16 | Low | When a visitor left a page while a question was open, the server wrote an internal error into its log. Nothing was changed or booked | The question was taken off a page that no longer existed | The page looks first whether it is still there | `test_leaving_the_page_during_a_question_changes_nothing` |

## Open, documented

| Severity | Issue | Why it stays |
| --- | --- | --- |
| Low | Somebody who knows an email can block its login for 15 minutes with wrong passwords. Many tries at the same moment also block the right password | This is the price of the limit. Without it passwords could be guessed. The Admin's email is not shown anywhere |
| Low | When the Admin suspends a Driver, open offers whose departure has already passed are cancelled too, not completed | A suspended Driver cannot confirm that the ride took place |
| Low | A ride request cannot be edited. The Student cancels it and makes a new one | This was the decision of the specification |
| Low | In the Matching Lab variant A is left out above 60 requests | It would need several minutes and block the page |
| Low | The number of registrations is not limited | Every account waits for the Admin, so nobody gets in this way |
| Low | When a visitor leaves a page within a second, NiceGUI writes an error about its own menu into the log | The visitor sees nothing of it, and nothing is lost. This one message is now left out of the log |
| Low | `services.accounts` and `services.vehicles` import each other | It works in both orders. A change now would bring more risk than use |

## Not tested

- **Firefox**: not installed on the laptop.
- **Railway, https and the proxy header**: nothing is deployed. The settings were tested only by themselves.
- **create_local_database on the normal MySQL server of the laptop**: needs its root password. The same script was tested on the separate test server.
- **The map export from OpenStreetMap** (`export_map.py`): it ran once by hand on 26 December 2026. Its result is tested, the download is not repeated.
- A real screen reader, a real phone, many days of continuous use, an attack by somebody outside the project.

## Limits by design

The email format does not prove who somebody is; the Admin has to check that. The map has main roads only, no traffic and no closed roads.
Testing can show that defects exist, not that there are none.
