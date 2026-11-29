# PostgreSQL schema and data dictionary

The checked-in Django migrations define the physical schema. Business tables use generated bigint IDs. Timestamps are timezone-aware. User and request relationships that retain historical transactions use protected deletion.

| Django model and table | Fields and meaning |
|---|---|
| User · accounts_user | id, username (unique), email (unique), password (Django hash), first_name, last_name, contact_number, role (admin/staff/student), is_active, is_staff, is_superuser, date_joined, last_login. Django manages group and permission join tables. |
| StudentProfile · accounts_studentprofile | id, user_id (unique FK), student_id (unique institutional identifier), program, year_level. Name and communication fields come from User. |
| DocumentType · documents_documenttype | id, name, code (unique), description, guidelines, processing_days, active, available. |
| DocumentRequirement · documents_documentrequirement | id, document_id (FK), name, instructions, mandatory, active. |
| DocumentRequest · requests_management_documentrequest | id, number (unique, assigned within creation transaction), student_id, document_id, copies (1–30), purpose, remarks, status, assigned_to_id (nullable), submitted_at, release_instructions, rejection_reason. Status and submission time are indexed. |
| RequestAttachment · requests_management_requestattachment | id, request_id, requirement_id, file (private randomized storage key), original_name, created_at. |
| RequestVerification · requests_management_requestverification | id, request_id, requirement_id (unique pair), name, instructions, mandatory (snapshots), reviewer_id (nullable), verified (true, false or pending), remarks (internal), reviewed_at (nullable). |
| StaffAssignment · requests_management_staffassignment | id, request_id, personnel_id, assigned_by_id, assigned_at, remarks. Each assignment creates a history row. |
| RequestHistory · requests_management_requesthistory | id, request_id, actor_id, previous (blank for intake), status, remarks (student-visible), internal_remarks, created_at. |
| Notification · notifications_notification | id, recipient_id, request_id, title, message, read, created_at. Recipient/read index serves unread queries. |
| ReleaseRecord · requests_management_releaserecord | id, request_id (unique FK), recipient, released_at, method, remarks, personnel_id. |
| AuditLog · requests_management_auditlog | id, actor_id, request_id (optional), action, details, created_at (indexed). |

Django also manages content types, migrations, sessions, and Simple JWT outstanding and blacklisted refresh token tables. To inspect a migration’s SQL, run `python manage.py sqlmigrate requests_management 0001` from the backend directory.
