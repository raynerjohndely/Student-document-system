# Project progress

| Phase | Implementation and verification |
|---|---|
| 1 · Initialization | Created the workspace structure and a local Git repository. Installed Django and Flutter dependencies. |
| 2 · PostgreSQL models | Created all 12 business models and applied their migrations on PostgreSQL 17. |
| 3 · Authentication | Tested student-only registration, JWT login, rotation and revocation, role restrictions, and session CSRF. |
| 4 · Catalog and intake | Tested active catalog retrieval, required-field validation, and unique numbers for simultaneous submissions. |
| 5 · Attachments and verification | Tested size and content checks, protected downloads, and mandatory verification before approval. |
| 6 · Staff assignment and workflow | Tested administrative assignment and reassignment, assigned-only access, and valid stages. |
| 7 · Notifications and release | Tested notification counts, rejection reasons, release history, and concurrent duplicate prevention. |
| 8 · Office web console | Implemented account, catalog, request, attachment, notification, release, profile, and activity pages. Tested the assignment path and the dashboard over Django's HTTP entry points. |
| 9 · Reporting | Tested PostgreSQL dashboard counts, report filtering, completion rate for empty cohorts, and CSV export. |
| 10 · Flutter student | Implemented registration, login, catalog, multipart intake, timeline, notifications, and profile. Flutter unit and widget tests passed. |
| 11 · Flutter personnel | Implemented assigned and completed queues, authorized attachment opening, requirement review, rejection and release forms. Staff API scenarios passed on PostgreSQL. |
| 12 · Integration | Django web-to-API workflow and Android emulator integration both passed against the PostgreSQL backend. |
| 13 · Testing | Nine backend tests, four Flutter unit/widget tests, and one Android integration test passed. Django and Flutter checks passed. |
| 14 · Documentation and Android package | Added setup, deployment, manuals, SRS, manuscript draft, diagrams, data dictionary, Postman, and OpenAPI. Built the demo release APK and verified its signature. |

## Final deliverables

- [x] Django source, templates, static assets, migrations and PostgreSQL configuration
- [x] REST API, validated OpenAPI and Postman requests with examples
- [x] Flutter and Android source
- [x] Local demo release APK
- [x] User, administrator, and demonstration guides
- [x] Data dictionary, diagrams, test cases, and capstone manuscript draft
- [x] Production HTTPS configuration and Android signing template
- [ ] Institution-facing deployment and production-signed APK require a domain, production credentials, and an institutional signing key
- [ ] GitHub publication requires the intended repository and account access

The demo package uses the Android debug signing key and the development API address. See [test results](documentation/TEST_RESULTS.md) for the execution scope.
