
# Lab 7 — Safety Analysis
## Student Assignment Tracker API

**Date:** December 7, 2026

## 1. Losses

These describe what students could lose because of
the service, rather than the technology involved.

- **L1:** A student misses coursework or a deadline
  because information they relied on was incorrect
  or unavailable.

- **L2:** A student loses privacy or control over
  their assignment information.

- **L3:** A student loses work they believed was
  successfully saved.

## 2. Hazards

A hazard is a state the service can be in that could
lead to a loss. It is not the event or cause itself.

- **H1 (L1, L3):** A saved assignment is missing
  information from an update reported as successful.

- **H2 (L1, L3):** An assignment a student believed
  was saved is no longer available.

- **H3 (L2, L3):** Assignment information is
  accessible or changeable by someone who should
  not have access.

- **H4 (L1):** A completed assignment contains a
  changed deadline even though it was not reopened
  first.

- **H5 (L1):** An assignment contains a deadline
  that is incorrect or misleading to the student.

- **H6 (L1):** An assignment is associated with a
  student or course that does not exist.

- **H7 (L1, L3):** Multiple assignment records
  represent one intended submission, leaving
  the student unsure which record is correct.

## 3. Hazard Analysis Table

The two main operations examined are:

1. `POST /v1/assignments` — Create an assignment.
2. `PATCH /v1/assignments/{assignment_id}` —
   Update an assignment.

Each operation is examined using four questions:

- **Q1:** What if it is not provided when needed?
- **Q2:** What if it is provided when it should not be?
- **Q3:** What if it happens too early, late, or out of order?
- **Q4:** What if it stops too soon or lasts too long?

The responses are Remove, Control, Detect, or
Accept in writing.

| ID | Question | Unsafe situation | Hazard | Possible cause | Controlled today by | Response |
|---|---|---|---|---|---|---|
| C1 | Q1 | POST is unavailable when a student needs to save coursework. | H2 | Service outage or failed deployment. | `/health`, Render monitoring and failure notifications can identify some outages. They do not prevent the failure or recover unsaved work. | Detect |
| C2 | Q2 | POST creates an assignment for someone who should not have permission. | H3 | No authentication or authorization. | Nothing. The lack of access controls is documented. | Accept in writing |
| C3 | Q2 | POST creates an assignment with an unknown student or course ID. | H6 | Invalid identifiers supplied by a client. | `student_exists()` and `course_exists()` return HTTP 404. Automated tests cover both. | Control |
| C4 [SAFE-1] | Q2 | POST receives a deadline without a timezone offset, preventing a client that only knows local time from saving. | H2, H5 | Client omits timezone information. | Pydantic `AwareDatetime` validation returns HTTP 422 with field information instead of guessing. | Control |
| C5 | Q4 | Previously saved assignments stop being available after a restart. | H2 | In-memory storage is cleared when the process restarts. | No persistence protection. `/health` exposes startup time and record counts, but does not automatically identify which records were lost. | Accept in writing |
| C6 [SAFE-2] | Q3 | POST is retried after a connection drops, potentially creating duplicate assignments. | H7 | Client does not know whether the first request succeeded and sends another. | No idempotency-key or duplicate-submission protection. | Accept in writing |
| U1 | Q1 | PATCH is unavailable when a student needs to correct an assignment. | H1 | Outage or interrupted request. | HTTP errors and request IDs can help investigate completed requests, but cannot always tell the student whether an interrupted update was applied. | Detect |
| U2 | Q2 | PATCH modifies an assignment belonging to someone else. | H3 | Assignment ID is sufficient to update a record; there are no ownership checks. | Nothing. The new Lab 7 safety test reproduces the authorization gap. | Accept in writing |
| U3 | Q3 | PATCH changes a completed assignment's deadline before the assignment is separately reopened. | H4 | Client changes the deadline too early or tries to reopen and reschedule in one request. | `rules.deadline_change_blocked()` returns HTTP 409. Regression tests cover the rule. | Control |
| U4 | Q3 | Two PATCH requests succeed but one overwrites the other's change. | H1 | Both requests read the same old record before either replacement is saved. | No locking or version checks. The strict XFAIL concurrency test reproduces the problem. | Accept in writing |
| U5 | Q2 | PATCH associates an assignment with a nonexistent course. | H6 | Unknown course ID supplied in an update. | `course_exists()` returns HTTP 404, with a regression test. | Control |
| U6 | Q4 | A PATCH remains in progress long enough for another request to change the record before it is saved. | H1 | The read-copy-replace sequence is not atomic across concurrent requests. | No synchronization. The existing concurrency test exposes the risk. | Accept in writing |
| P1 [SAFE-3] | Q2 | GET `/v1/assignments` returns assignments belonging to other students without checking who requested them. | H3 | The collection endpoint returns all assignments by default and has no ownership check. | Nothing prevents access. The project uses demonstration data, and the limitation is documented. | Accept in writing |
| M1 [MODEL — HYPOTHETICAL] | Q2, Q3 | A future model gives a confidently incorrect deadline, or answers too late, and a student relies on it. | H5 | A model may produce an incorrect answer or be slow, unavailable, or over budget. The student pays through missed coursework or lost time. | The deployed service makes no model calls and does not automatically generate deadlines using AI. | Remove |

P1 is an additional finding from the second review.
The eight-row minimum is already exceeded by POST
and PATCH without counting P1 or the model row.

### Duration and timing notes

POST and PATCH are individual HTTP operations,
rather than activities that remain active for hours.

For POST, the duration-related issue is how long
the saved record remains available after creation.
This is covered by C5.

For PATCH, the important duration is the time
between reading the record and saving its replacement.
An overlapping request can change the record during
that window. This is covered by U4 and U6.

### Safe for whom?

**C4 — Students using different timezones**

The API requires an explicit timezone offset.
This prevents the server from silently guessing
the intended deadline.

A client that only provides local time receives
HTTP 422 and cannot save until it supplies the
missing information. The error identifies the
field that needs correction.

The current API does not provide a user interface
that helps a student choose their timezone.

**C6 — Students with unreliable internet connections**

A student whose connection drops after pressing
save may not know whether POST succeeded.

If the client retries, a duplicate assignment
could be created because the service does not
support idempotency keys.

There is no specific duplicate warning. The
student may have to inspect their assignments
to determine which record to keep.

**P1 — Students expecting their information to be private**

The collection endpoint returns all saved
assignments without authentication or ownership
checks.

This means a caller can retrieve assignments
belonging to other students without receiving
an access-denied response.

The existing records are demonstration data.
A real version storing student information would
need authentication and ownership checks before
students could safely rely on it.

### Hypothetical model call

The current Student Assignment Tracker does not
call a language model.

If AI were later added to suggest deadlines,
it could give a wrong answer that sounds correct.
It could also be unavailable, slow, or too costly
to use reliably.

A student who trusted an incorrect deadline could
miss an assignment.

For the current version, the response is to keep
model-generated deadline decisions out of the
service. A future implementation would require
student confirmation and additional validation.

## 4. Risk Ranking

The Week 7 slides recommend considering both
severity and likelihood before choosing the
most important hazard.

These are qualitative estimates for the current
design, not measured rates of real student harm.

| Hazard | Severity | Likelihood | Current situation |
|---|---|---|---|
| H3 — Unauthorized access or changes | High if real student information were stored | Likely whenever an unauthenticated caller attempts access | No authorization protection |
| H2 — Saved information disappears | Medium | Likely whenever the process restarts | In-memory data only |
| H1 — Successful update is overwritten | Medium | Possible under overlapping requests; reproduced locally | Known concurrency limitation |
| H7 — Duplicate assignment records | Medium | Possible when a client retries POST | No idempotency protection |
| H5 — Incorrect deadline | Medium | Unknown | Format is validated, but correctness against actual coursework is not |
| H6 — Invalid student or course association | Medium | Unlikely through validated API operations | Existing validation and tests |
| H4 — Completed deadline changed without reopening | Medium | Unlikely through the documented API | Existing business rule and tests |

### Highest-priority hazard: H3

I chose H3 because unauthorized access or changes
could expose private coursework and allow another
person to alter a student's records.

The current API does not contain real student
accounts, so this risk is limited to demonstration
data today. However, the missing authorization
control would be a serious problem if real students
used the service.

The likelihood is also important: the absence of
authentication is not an unusual race condition.
An unauthenticated caller can use these endpoints
during normal operation.

For that reason, H3 will be the focus of the
safety case fragment in `docs/final-report.md`.

## 5. Safety Requirements and Evidence

### SR1 — H4: Completed assignment deadlines

The service shall never change the deadline of a
completed assignment unless it was reopened in
a separate earlier request.

Evidence:
- `app/rules.py`: `deadline_change_blocked()`
- `tests/test_api.py::test_completed_deadline_conflict`
- `tests/test_api.py::test_reopen_before_changing_deadline`

Status: Controlled and tested.

### SR2 — H6: Valid identifiers

The service shall never create an assignment with
an unknown student or course, or update an
assignment to an unknown course.

Evidence:
- `app/routers/assignments.py`
- `tests/test_api.py::test_create_assignment_unknown_student`
- `tests/test_api.py::test_create_assignment_unknown_course`
- `tests/test_api.py::test_update_unknown_course`

Status: Controlled and tested.

### SR3 — H5: Timezone validation

The service shall always reject an assignment
deadline that does not contain explicit timezone
information.

Evidence:
- `app/models.py`: `AwareDatetime` and deadline validators
- `tests/test_api.py::test_create_assignment_without_timezone`

Status: Controlled. The named test directly verifies
creation; the update model also requires an aware
datetime but does not have a separate named timezone
regression test here.

### SR4 — H1: Concurrent update preservation

The service shall never report a successful
assignment update if that update can be silently
overwritten by another simultaneous update.

Evidence:
- `tests/test_concurrency.py::test_concurrent_updates_preserve_both_changes`
- `docs/postmortem.md`

Status: Not satisfied.

The concurrency test is marked strict XFAIL.
It reproduced two successful HTTP 200 responses
while one requested change was lost.

### SR5 — H3: Assignment authorization

The service shall never permit an unauthenticated
caller to modify an assignment.

Evidence:
- `tests/test_lab7_safety.py::test_unauthenticated_client_cannot_update_assignment`
- The test failed when its XFAIL marker was removed.
- The observed PATCH response was HTTP 200 instead
  of the expected HTTP 401 or 403.
- The restored test is marked strict XFAIL.

Status: Not satisfied.

Authentication and assignment ownership checks
are not implemented.

## 6. New Lab 7 Evidence

On December 7, 2026, I created
`tests/test_lab7_safety.py` for SR5 and H3.

The test creates an assignment and attempts to
change its title without providing credentials.

A properly protected service would reject
the modification with HTTP 401 or 403 and leave
the original title unchanged.

The current service returned HTTP 200.

I first ran the test with a strict XFAIL marker
and confirmed the expected failure.

I then temporarily removed the XFAIL marker
and ran the test again.

Result:

```text
FAILED tests/test_lab7_safety.py::test_unauthenticated_client_cannot_update_assignment
assert 200 in (401, 403)
1 failed in 0.13s
```

This demonstrated that the test can fail when
the safety requirement is not met.

I restored the strict XFAIL marker and reran
the tests.

Final local verification:

```text
52 passed, 2 xfailed
Total coverage: 99.37%
Ruff lint and format checks passed
pip-audit: No known vulnerabilities found
```

The two expected failures are:
- Lab 5: concurrent updates can lose changes.
- Lab 7: unauthenticated updates are accepted.

The Lab 7 failure remains visible without
preventing GitHub Actions from succeeding.

If authorization is eventually implemented,
an unexpected pass under strict XFAIL will
require removing the marker and updating
the evidence.

## 7. Traceability and Known Limits

The slides emphasize being able to follow a
hazard from what a person loses through to
a safety requirement and its evidence.

### Traceability example: authorization

| Link | Evidence or decision |
|---|---|
| Loss | L2 — Student loses privacy or control over assignment information |
| Hazard | H3 — Unauthorized access or changes |
| Requirement | SR5 — Unauthenticated callers shall not modify assignments |
| Current implementation | No authentication or ownership verification in `app/routers/assignments.py` |
| Test | `tests/test_lab7_safety.py` |
| Result | Strict XFAIL; unauthenticated PATCH returns HTTP 200 |
| Decision | Accept in writing for the course demonstration; do not use with real student data |

### Accepted risks

As the project maintainer, I am accepting
these limitations for this course version:

- **H1:** Concurrent updates can overwrite one another.
- **H2:** Assignment data disappears after a restart.
- **H3:** There is no authentication or ownership
  protection. The service must not be treated as
  safe for real student data.
- **H5:** The API validates date formats but cannot
  confirm that a student entered the correct
  deadline from their course.
- **H7:** Retried POST requests can create duplicates.

These are documented decisions, not evidence
that the hazards have been controlled.

### Existing controls

- **H4:** The completed-assignment deadline rule
  returns HTTP 409 and is covered by tests.
- **H6:** Unknown student and course IDs are
  rejected with HTTP 404 and covered by tests.
- **H5:** Missing timezone information is
  rejected with HTTP 422. This controls one
  cause of incorrect deadlines, not every cause.

Future improvements would include persistent
storage, authentication and authorization,
optimistic concurrency control, and idempotency
support for assignment creation.

## 8. Second Review

**Reviewer:** ChatGPT  
**Review date:** December 7, 2026

I completed the initial hazard table before
having ChatGPT review it against the three
questions from the Lab 7 handout.

### Question 1 — Safe for whom?

The review identified students who expect
their assignments to remain private.

The original table addressed unauthorized
updates but did not separately address the
fact that GET `/v1/assignments` returns all
assignments without checking ownership.

I checked this against the route implementation
and added P1 under H3.

### Question 2 — The four questions

The review examined POST and PATCH for actions
that were unavailable, incorrectly provided,
out of order, or affected by duration.

POST can lose saved information after a restart
or create duplicates after a retry.

PATCH can change another student's assignment
or overwrite another update during concurrent
execution.

These behaviors are supported by the code and
the existing tests.

### Question 3 — Evidence

The review checked whether each safety
requirement was supported by actual code,
tests, or a clearly documented gap.

For SR5, the new Lab 7 test proves the
authorization requirement is currently
not satisfied.

The test was also run without XFAIL and
failed normally, confirming that it can
detect the problem.

### Finding kept

**Kept: Missing privacy hazard for reads.**

I accepted the suggestion to add P1 because
GET `/v1/assignments` returns records without
verifying ownership.

This is a real limitation in the current API.

### Finding rejected

**Rejected: Automatically assuming the
server's timezone when the client omits one.**

I considered using a default timezone to
make assignment creation easier.

I rejected this approach because the server
does not know the student's actual timezone.
Guessing could silently create an incorrect
deadline.

Returning HTTP 422 and requiring explicit
timezone information is safer.

### Review decision

I kept the privacy finding and rejected the
automatic timezone assumption.

Both were evaluated against the actual API,
rather than accepted simply because an AI
assistant suggested or considered them.

## 9. Help Received and AI Tools Used

I used the SE 480 Lab 7 handout, the Week 7
slideshow, my Lab 5 postmortem, and the
README's known limitations.

I also reviewed the actual implementation
and existing tests to connect each hazard
to its current controls.

ChatGPT helped organize the initial draft,
review the hazard table, identify the missing
privacy case, and prepare the documentation.

I evaluated the review findings against my
service and documented what I kept and
what I rejected.

I ran the new Lab 7 safety test myself,
removed its XFAIL marker to verify the
failure, restored the marker, and ran
the complete test and quality checks.

I remain responsible for the risk decisions
and claims made in this analysis.

Signed Jonah W Green:)