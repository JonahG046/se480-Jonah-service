"""Lab 7 safety test for assignment authorization.

Hazard H3: Assignment information can be changed
by someone who should not have access.

The current API does not implement authentication
or assignment ownership checks.
"""

import pytest


@pytest.mark.xfail(
    strict=True,
    reason=("H3: Assignment updates are not protected by authentication or authorization."),
)
def test_unauthenticated_client_cannot_update_assignment(client):
    """An unauthenticated client must not modify an assignment."""

    # Set up a test assignment.
    created = client.post(
        "/v1/assignments",
        json={
            "student_id": "stu_a7k92",
            "course_id": "crs_b8m21",
            "title": "Original Assignment",
            "due_at": "2026-12-10T23:59:00-06:00",
        },
    )

    assert created.status_code == 201

    assignment_id = created.json()["id"]
    path = f"/v1/assignments/{assignment_id}"

    # Attempt to modify it without any credentials.
    response = client.patch(
        path,
        json={"title": "Changed Without Permission"},
    )

    # Check the resulting assignment.
    current = client.get(path)
    assert current.status_code == 200

    # A properly protected API should reject the update
    # and preserve the original assignment.
    assert response.status_code in (401, 403)
    assert current.json()["title"] == "Original Assignment"
