
# SE 480 — Final Project Report
## Student Assignment Tracker API

**Date:** December 7, 2026

**Repository:** https://github.com/JonahG046/se480-Jonah-service

**Deployed API:** https://se480-jonah-service.onrender.com

**API Documentation:** https://se480-jonah-service.onrender.com/docs

## 1. What the Service Is

For my SE 480 project, I created a Student Assignment
Tracker API using Python and FastAPI. The goal was to
give students a way to manage assignments and deadlines
across multiple courses.

The service provides seven API operations. Students and
courses are read-only, while assignments can be created,
viewed, updated, and deleted.

The project focuses on the backend rather than a full
student-facing application. Someone could eventually
build a website or mobile app that communicates with
this API.

## 2. What Shipped

I completed all seven operations from my original
proposal and deployed the API to Render.

One of the main requirements was preventing someone
from changing the deadline of a completed assignment
without reopening it first. I implemented this rule
and added tests verifying that invalid changes
return HTTP 409.

Throughout the labs, I also added automated testing,
OpenAPI contract validation, ProblemDetails error
responses, GitHub Actions, Ruff, dependency auditing,
and code coverage checks.

In Lab 5, I added structured JSON logs, request IDs,
a health endpoint, Prometheus metrics, and a service
level objective. During testing, 250 requests were
sent to the deployed API and all completed within
500 milliseconds. This exceeded my 95% target for
that measurement.

I also intentionally triggered a failed Render
deployment. Render detected the failure, sent an
email notification, and the service recovered
after I removed the failure setting.

The latest local checks completed with 52 passing
tests, two expected failures, 99.37% coverage, and
no known dependency vulnerabilities.

### What Didn't Ship

The API still uses in-memory storage, so assignments
disappear whenever the application restarts.

I also did not implement authentication, authorization,
or a frontend interface. These were outside the
original required scope.

Another limitation is concurrent updates. In Lab 5,
I reproduced a situation where two updates both
returned HTTP 200, but one change was overwritten.

For Lab 7, I added another test showing that an
unauthenticated client can update an assignment.
Both issues are documented as strict expected
failures rather than being ignored.

These limitations mean the service is useful as a
course demonstration, but it is not ready to store
real student information.

## 3. How It Is Built and Run

The application uses FastAPI, with Pydantic models
for validation, routers for API operations, separate
business rules, and an in-memory assignment store.

The API contract is documented in
[openapi.yaml](../openapi.yaml).

The README explains how to install dependencies,
start the application, send requests, run tests,
and check the deployed service.

Operational behavior and performance measurements
are documented in [docs/slo.md](slo.md).

The concurrency failure and its causes are explained
in [docs/postmortem.md](postmortem.md).

My Lab 7 hazard analysis, safety requirements, and
risk decisions are documented in
[docs/hazards.md](hazards.md).

## 4. What Comes Next

If I continued developing this application, my
first priorities would be authentication and
authorization, followed by persistent database
storage and protection against concurrent updates.

I would also add support for preventing duplicate
assignments when a client retries a request after
losing its connection.

After those backend improvements, I could build
a frontend that students could actually use.

One thing I learned from this project is that
having a working API and passing tests does not
automatically mean the service is safe for real
users. Lab 7 made me look more closely at who
could be affected by the decisions I made.


## 5. Fresh-Clone Verification

**Verification date:** December 7, 2026

I created a completely new GitHub Codespace using
the `feat/lab7-final` branch and followed the
instructions in my README.

- **What worked:** Dependencies installed successfully.
  `make test` returned 52 passed and 2 expected
  failures. `make check` passed with 99.37% coverage
  and no known dependency vulnerabilities. FastAPI
  started successfully, the example POST returned
  HTTP 201 Created, and the deployed `/health`
  endpoint returned `status: "ok"`.

- **What I had to guess:** The README did not
  explicitly explain that I needed a second terminal
  to send requests while the FastAPI server was running.

- **What failed:** Nothing failed during the fresh
  Codespace verification. Both expected test failures
  were already documented.

- **Fix I made:** I updated the README to explain
  that the server should remain running in one
  terminal while requests are sent from another.

The deployed health check also returned a valid
startup time, uptime, and commit identifier.

This confirmed that someone using a new Codespace
could run and test the service using the repository's
documented instructions.


## 6. Safety Case — H3: Unauthorized Assignment Changes

### Claim

The current Student Assignment Tracker does not
prevent unauthorized assignment changes. This
limitation is documented and demonstrated by an
automated safety test.

I am not claiming the service is safe for real
student information.

### Argument

The PATCH endpoint uses the assignment ID to
locate and update an assignment.

It does not verify the identity of the person
making the request or check whether they own
the assignment.

Because of this, someone who knows an assignment
ID can modify that assignment without credentials.

I chose H3 as my highest-priority hazard because
unauthorized changes could cause students to lose
control of their coursework, and public read
access could expose private assignment details.

For the course version, I accepted this limitation
in writing. A real deployment would require
authentication and authorization before students
could safely use it.

### Evidence

The implementation in
`app/routers/assignments.py` contains no
authentication or ownership checks.

I added
`tests/test_lab7_safety.py::test_unauthenticated_client_cannot_update_assignment`
to verify the safety requirement.

The test sends an unauthenticated PATCH request
and expects HTTP 401 or 403.

The actual response was HTTP 200, allowing the
assignment to be modified.

I temporarily removed the test's XFAIL marker,
confirmed it failed normally, then restored
strict XFAIL.

The complete test suite returned 52 passed
and 2 xfailed.

The hazard and the decision to accept it for
this course version are also recorded in
`docs/hazards.md`.

### What Would Make This Claim False

This claim would no longer describe the service
if authentication and ownership checks were
implemented and unauthenticated updates were
rejected without changing the assignment.

At that point, the XFAIL test would need to
be updated into a passing regression test.

Authorization would also need to be tested
against different users and assignments.
Simply adding a login screen would not prove
that the underlying hazard had been controlled.
