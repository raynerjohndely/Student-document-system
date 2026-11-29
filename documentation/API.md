# API guide

Open `/api/docs/` for the interactive Swagger UI or `/api/schema/` for OpenAPI. The Postman collection uses `baseUrl` including the `/api` segment and `accessToken` as a bearer token. Login populates the access and refresh variables. Change users between student, administrator, and assigned staff operations. List endpoints return `count`, `next`, `previous`, and `results`.

| Routes under /api | Contract |
|---|---|
| POST auth/register/ | Public student-only registration with nested student_profile containing student_id, program and year_level. |
| POST auth/login/, auth/token/refresh/, auth/logout/ | Login exchanges username/password for access and refresh. Refresh rotates tokens. Logout blacklists the caller's refresh token. |
| GET/PATCH auth/profile/ | Caller profile. Update contact and names, plus program and year_level for students. |
| GET documents/, documents/{id}/, documents/{id}/requirements/ | Available catalog and active requirements. The catalog accepts search. |
| GET/POST requests/, GET requests/{id}/ and requests/{id}/history/ | Role-scoped tracking and student multipart intake. List accepts search and status. |
| POST requests/{id}/attachments/, GET attachments/{id}/download/ | Upload more files before verification or download protected content. |
| GET staff/assigned-requests/ | Staff-only list scoped to assigned requests. |
| POST requests/{id}/assign/ | Administrator assigns an active staff account using personnel and optional remarks. |
| POST requests/{id}/start-verification/, verify/, approve/ | Assigned staff moves to verification, sets requirement and verified, then approves after verifying every mandatory requirement. |
| POST requests/{id}/reject/, ready/, release/ | Assigned staff supplies reason, instructions, or recipient and method respectively. For release, released_at and release_remarks are optional. |
| GET notifications/, notifications/unread-count/ | Current user's notification history and unread count. |
| PATCH notifications/{id}/read/, POST notifications/read-all/ | Update read status for the current user. |
| GET reports/dashboard/, requests/, processing-time/, staff-performance/ | Administrator only. Filters are start and end (YYYY-MM-DD), document, personnel and status. |

Use repeated multipart file fields named `requirement_<id>`. Send document, copies, purpose, and optional remarks as text fields. Use the live catalog response to look up IDs. A successful submission returns HTTP 201 with the number, status, attachments, and verification snapshot. A validation failure returns HTTP 400 with field errors or detail. Expired credentials return 401. Cross-account and unassigned object requests return 404. An unauthorized role action returns 403.
