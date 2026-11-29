# System diagrams

## Architecture

```mermaid
flowchart LR
  Mobile["Flutter Android"] -->|"JWT / HTTPS"| API["Django REST Framework"]
  Browser["Office browser"] -->|"Session and CSRF / HTTPS"| Web["Django templates"]
  API --> Services["Shared request workflow"]
  Web --> Services
  Services --> DB[("PostgreSQL")]
  Services --> Media[("Private attachment volume")]
```

## Entity relationship diagram

```mermaid
erDiagram
  USER ||--o| STUDENT_PROFILE : has
  USER ||--o{ DOCUMENT_REQUEST : submits
  USER o|--o{ DOCUMENT_REQUEST : assigned
  DOCUMENT_TYPE ||--o{ DOCUMENT_REQUIREMENT : defines
  DOCUMENT_TYPE ||--o{ DOCUMENT_REQUEST : requested
  DOCUMENT_REQUEST ||--o{ REQUEST_ATTACHMENT : contains
  DOCUMENT_REQUIREMENT ||--o{ REQUEST_ATTACHMENT : supports
  DOCUMENT_REQUEST ||--o{ REQUEST_VERIFICATION : snapshots
  DOCUMENT_REQUIREMENT ||--o{ REQUEST_VERIFICATION : sourced_from
  USER o|--o{ REQUEST_VERIFICATION : reviews
  DOCUMENT_REQUEST ||--o{ STAFF_ASSIGNMENT : routes
  USER ||--o{ STAFF_ASSIGNMENT : participates
  DOCUMENT_REQUEST ||--o{ REQUEST_HISTORY : tracks
  USER ||--o{ REQUEST_HISTORY : acts
  USER ||--o{ NOTIFICATION : receives
  DOCUMENT_REQUEST ||--o{ NOTIFICATION : concerns
  DOCUMENT_REQUEST ||--o| RELEASE_RECORD : closes
  USER ||--o{ RELEASE_RECORD : records
  USER ||--o{ AUDIT_LOG : performs
  DOCUMENT_REQUEST o|--o{ AUDIT_LOG : concerns
```

## Use cases

```mermaid
flowchart LR
  Student([Student]) --> Register([Register and sign in])
  Student --> Submit([Browse catalog and submit])
  Student --> Track([Track and read notifications])
  Admin([Administrator]) --> Catalog([Manage catalog and accounts])
  Admin --> Assign([Assign and reassign])
  Admin --> Reports([Review dashboard and export reports])
  Staff([Records personnel]) --> Verify([Inspect files and verify])
  Staff --> Process([Approve, reject or mark ready])
  Staff --> Release([Record release])
```

## Workflow and activity

```mermaid
stateDiagram-v2
  [*] --> Submitted
  Submitted --> UnderVerification: Assigned staff begins review
  UnderVerification --> ForProcessing: Verify all mandatory requirements
  UnderVerification --> Rejected: Record reason
  ForProcessing --> ReadyForRelease: Add instructions
  ReadyForRelease --> Released: Record one release
  Rejected --> [*]
  Released --> [*]
```

```mermaid
flowchart TD
  A[Student chooses a document and attaches required files]
  A --> B{Valid fields and file content?}
  B -->|No| A
  B -->|Yes| C[Store request, files, history and notification]
  C --> D[Administrator assigns active staff]
  D --> E[Staff reviews and verifies supporting requirements]
  E --> F{Requirements complete?}
  F -->|No| G[Reject with a reason and notify]
  F -->|Yes| H[Approve and process]
  H --> I[Record release instructions and notify]
  I --> J[Record release and notify]
```

## Sequence

```mermaid
sequenceDiagram
  actor S as Student
  participant F as Flutter
  participant D as Django
  participant P as PostgreSQL
  actor W as Office users
  S->>F: Choose document and attachments
  F->>D: POST multipart request with JWT
  D->>P: Store request, requirement snapshots and initial history
  D-->>F: 201 and request number
  W->>D: Assign, verify and approve
  D->>P: Record workflow and audit events
  W->>D: Mark ready and record release
  D->>P: Save release and notifications
  F->>D: Refresh notifications and request detail
  D-->>F: Release record and timeline
```

## Interface wireframes

```text
OFFICE DESKTOP
┌──────────────────┬─────────────────────────────────────────┐
│ Student Records  │ Role                 User     Sign out  │
│ Dashboard        ├─────────────────────────────────────────┤
│ Requests         │ Page title                              │
│ Catalog          │ Summary cards or validated forms        │
│ Reports          │ Recent requests / filters / chart grid  │
│ Notifications    │ Request details and tracking timeline  │
└──────────────────┴─────────────────────────────────────────┘

ANDROID
┌──────────────────────────────────────────┐
│ Student Records                          │
├──────────────────────────────────────────┤
│ Dashboard or list                        │
│ Request status, files and timeline       │
│ Contextual action                        │
├──────────────────────────────────────────┤
│ Home | Documents | Requests | Alerts | Me│
└──────────────────────────────────────────┘
```
