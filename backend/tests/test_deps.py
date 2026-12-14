from fastapi import HTTPException

from app.deps import get_project_or_404


def test_malformed_project_id_returns_not_found_without_database_access():
    try:
        get_project_or_404("not-a-uuid", None, None)
    except HTTPException as exc:
        assert exc.status_code == 404
    else:
        raise AssertionError("Expected a 404 for malformed project id")
