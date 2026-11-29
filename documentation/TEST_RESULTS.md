# Test cases and execution results

## Backend and web

Executed using Django 6.1.3, Django REST Framework 3.18.3, Python 3.13, and PostgreSQL 17 on an isolated local Docker network.

| Test case | Expected evidence | Observed result |
|---|---|---|
| Catalog and inactive document | Active document and requirements are returned. Unavailable documents cannot be requested. | Passed |
| Full release across web and API | Submission gets a unique number. Administrator assigns through the web console. Staff must verify mandatory requirements before approval. Release creates one record, history, notifications, and updated reports. | Passed |
| Registration and JWT | Registration ignores supplied elevated roles. Invalid credentials return 401. Valid JWT gets the user's profile. Logout revokes the refresh token. | Passed |
| Rejection and reassignment | Only newly assigned personnel can act. Blank rejection reasons fail. The student sees the recorded reason. | Passed |
| Role and file isolation | Ownership and assignment govern access. Direct status patches are denied. Authorized downloads use an attachment disposition. | Passed |
| Upload validation | Missing fields, zero copies, missing files, invalid content, unsupported types, and oversized uploads fail. | Passed |
| Concurrent release | Two simultaneous release attempts yield one committed release record. | Passed |
| Concurrent submissions | Two simultaneous valid submissions produce different tracking numbers. | Passed |
| CSRF on assignment | A session-authenticated POST without a CSRF token returns 403 and leaves the assignment untouched. | Passed |

All nine backend tests passed. Both seeded office accounts also signed in through the live Django form and reached their request queues. Django system checks passed, migrations applied to PostgreSQL, and no model changes were missing from migrations. The OpenAPI schema passed validation. The production Compose file passed configuration parsing.

## Flutter

Flutter 3.50.1 analysis reported no issues. All four Flutter unit and widget tests passed. These cover the login form, password visibility, rendered status labels, API response parsing, JWT authorization headers, and pagination.

The Android integration test passed on emulator-5556 against the live Django and PostgreSQL demo. It signed in through the Flutter screen, submitted a real multipart PNG, downloaded it as assigned staff, completed verification and release, checked student notifications and the administrator report, and recorded a second request with a rejection reason. The test is in `mobile/integration_test/workflow_test.dart`. The manual file-picker and office browser steps are described in the [defense walkthrough](USER_MANUAL.md).

## Android package

The demo release APK built successfully. Android SDK apksigner verified the v2 signature. ADB installed the package on emulator-5556 and the Android activity manager reported the app as the resumed activity. SHA-256 for the delivered APK is 6058AB3CD45E925B2F81FCB72E8F338E3FA26B10E189713402C61993D5650F1C.
