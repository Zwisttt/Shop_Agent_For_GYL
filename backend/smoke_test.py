"""Run a small end-to-end API check against a local server."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request


BASE_URL = os.getenv("GYL_TEST_BASE_URL", "http://127.0.0.1:8000")


def request(path: str, method: str = "GET", body=None, token: str | None = None):
    data = json.dumps(body).encode() if body is not None else None
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    call = urllib.request.Request(
        f"{BASE_URL}{path}",
        data=data,
        headers=headers,
        method=method,
    )
    with urllib.request.urlopen(call, timeout=5) as response:
        return response.status, json.loads(response.read())


def login(username: str) -> tuple[str, dict]:
    status, result = request(
        "/api/auth/login",
        "POST",
        {"username": username, "password": "123456"},
    )
    assert status == 200
    return result["token"], result["user"]


def main() -> None:
    status, health = request("/api/health")
    assert status == 200 and health["status"] == "ok"

    employee_token, employee = login("emp001")
    assert employee["role_level"] == 1
    manager_token, manager = login("manager")
    assert manager["role_level"] == 2
    small_leader_token, small_leader = login("smallleader")
    assert small_leader["role_level"] == 3
    team_leader_token, team_leader = login("leader")
    assert team_leader["role_level"] == 4
    shareholder_token, shareholder = login("shareholder")
    assert shareholder["role_level"] == 5
    boss_token, boss = login("boss")
    assert boss["role_level"] == 6
    admin_token, admin = login("admin")
    assert admin["role_level"] == 7

    checks = [
        ("/api/dashboard/overview?period=week", employee_token),
        ("/api/dashboard/scopes", manager_token),
        ("/api/dashboard/scopes", small_leader_token),
        ("/api/dashboard/scopes", team_leader_token),
        ("/api/dashboard/scopes", shareholder_token),
        ("/api/dashboard/scopes", boss_token),
        ("/api/dashboard/scopes", admin_token),
        ("/api/daily-reports", employee_token),
        ("/api/customers", employee_token),
        ("/api/customers/1", employee_token),
        ("/api/customers/1/ai-script", employee_token),
        ("/api/cases", employee_token),
        ("/api/rankings?period=week&metric=revenue", employee_token),
        ("/api/notifications", employee_token),
        ("/api/daily-reports/missing", manager_token),
        ("/api/ai/diagnosis", manager_token),
        ("/api/ai/plans", manager_token),
        ("/api/admin/users", admin_token),
        ("/api/admin/stores", admin_token),
        ("/api/admin/teams", admin_token),
        ("/api/admin/config", admin_token),
    ]
    for path, token in checks:
        result_status, _ = request(path, token=token)
        assert result_status == 200, path

    try:
        request("/api/admin/users", token=employee_token)
    except urllib.error.HTTPError as error:
        assert error.code == 403
    else:
        raise AssertionError("employee unexpectedly accessed admin endpoint")

    expected_scope_counts = [
        (manager_token, 1),
        (small_leader_token, 2),
        (team_leader_token, 3),
        (shareholder_token, 4),
        (boss_token, 5),
        (admin_token, 5),
    ]
    for token, expected_count in expected_scope_counts:
        _, result = request("/api/dashboard/scopes", token=token)
        assert len(result["levels"]) == expected_count

    _, teams = request("/api/admin/teams", token=admin_token)
    assert teams and teams[0]["name"]
    team_name = teams[0]["name"]
    patch_status, patched = request(
        f"/api/admin/teams/{teams[0]['id']}",
        "PATCH",
        {"name": team_name},
        admin_token,
    )
    assert patch_status == 200 and patched["name"] == team_name

    print(f"API smoke test passed: {len(checks) + 19} checks")


if __name__ == "__main__":
    main()
