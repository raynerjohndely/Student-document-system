# Software requirements specification and manuscript draft

## Introduction

Academic records offices receive requests for enrollment certificates, grades, transcripts, graduation certificates, and other supporting documents. A manual intake process can make it difficult for students to track progress and for staff to reconstruct the sequence of assignments, reviews, and releases. This study proposes a centralized request workflow. The extent of those problems at any participating institution remains to be established through local research.

## Objectives

The general objective is to centralize student document requests and office processing. Specific objectives are to provide mobile intake, validate supporting attachments, enforce consistent processing stages, create an auditable release record, notify users through the app, and produce reports from recorded transactions.

## Scope

The system covers request intake, requirements, staff assignment, review, processing status, notifications, and release tracking in one institutional office. Official document preparation stays in the institution’s existing system. Notifications are retrieved through the API. Catalog examples and turnaround estimates remain editable.

## Functional requirements

| Requirement | Acceptance evidence |
|---|---|
| Role-based access | Public registration produces student accounts. Office sign-in permits authorized staff and administrators. Every request and file read is scoped by its relationship to the caller. |
| Document intake | Available catalog entries expose active requirements. Multipart intake validates copies and required files, assigns a unique number, and persists the request, timeline, and notification. |
| Staff review | Administrator assigns active staff. Assigned staff records verification and advances only permitted states. Mandatory requirements gate approval. |
| Rejection and release | Rejection requires a reason during verification. Release requires Ready for Release and stores a single transaction. Both states close the request. |
| Visibility and reporting | Students see timeline, instructions, rejection and release details. Administrators see assignments, activity, filtered statistics and CSV. |

## Non-functional requirements

The application uses authenticated downloads, CSRF-protected web forms, password hashing, expiring JWTs, PostgreSQL constraints, and production HTTPS. Web pages adapt to smaller screens, and the mobile UI uses labeled forms and loading, empty, and error states. PostgreSQL and media storage need routine backups. Hosting throughput and accessibility acceptance require local testing.

## Use cases

| Actor | Goal | Main flow | Alternate flow |
|---|---|---|---|
| Student | Request a document | Sign in, select a document, attach supporting files, submit, track | Fix invalid input or submit anew after rejection |
| Administrator | Route a request | Locate request, select active staff, assign, review history | Reassign a pending request |
| Staff | Verify and process | Start review, check each file, approve, prepare, record instructions | Reject with the reason during verification |
| Staff | Record release | Select ready request, enter recipient and method, submit | Server blocks duplicate or out-of-stage release |
| Administrator | Report activity | Pick cohort filters, inspect metrics, print or export | Empty cohort reports zero completion and no averages |

## Manuscript sections for defense

**Chapter 1 — Introduction.** Adapt the problem and objectives above to the participating institution. Add the approved setting and stakeholder descriptions.

**Chapter 2 — Related literature.** Insert reviewed sources about document request digitization, service turnaround, and information privacy. Cite only works actually consulted.

**Chapter 3 — Methodology.** Document participant selection, approval and consent, interview instruments, application development, environment, and acceptance procedures. Architecture and use cases are in the companion diagrams.

**Chapter 4 — Results.** Insert measured workflows, baseline turnaround, respondent counts, usability scores, and supporting evidence. See the test results file for engineering checks.

**Chapter 5 — Conclusion.** Derive conclusions from the institution’s completed evaluation. Record limitations and follow-on improvements based on actual findings.
