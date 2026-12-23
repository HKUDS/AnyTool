"""Verification checks need no desktop session."""

import subprocess
import sys
from unittest.mock import Mock, patch

import pytest

with patch.dict(
    sys.modules,
    {
        "pyautogui": Mock(),
        "anytool.local_server.platform_adapters": Mock(),
        "anytool.local_server.utils": Mock(),
    },
):
    from anytool.local_server import main as server


@pytest.mark.parametrize("path", ["/execute_with_verification", "/setup/execute_with_verification"])
@pytest.mark.parametrize(
    ("check", "expected"),
    [
        ('check "two words" "a|b"', ["check", "two words", "a|b"]),
        (["check", "|", "a b", ""], ["check", "|", "a b", ""]),
    ],
)
def test_verification_uses_literal_arguments(path, check, expected):
    payload = {
        "command": "start",
        "shell": True,
        "verification": {"command_success": check},
    }
    with patch.object(subprocess, "run", return_value=subprocess.CompletedProcess([], 0, "ok", "")) as run:
        response = server.app.test_client().post(path, json=payload)

    assert response.get_json()["verification"] == "passed"
    assert run.call_args_list[0].kwargs["shell"] is True
    run.assert_called_with(expected, shell=False, capture_output=True, text=True, timeout=5)


@pytest.mark.parametrize(
    "check",
    [
        None,
        "",
        "  ",
        'check "',
        [],
        [""],
        ["check", 1],
        ["check", "x\0y"],
        "printf ok | grep missing",
        "a|b",
        "a&&b",
        "a;b",
        "a > out",
        "a\nb",
    ],
)
def test_invalid_check_rejected_before_main_command(check):
    payload = {"command": ["start"], "verification": {"command_success": check}}
    with patch.object(subprocess, "run") as run:
        response = server.app.test_client().post("/execute_with_verification", json=payload)

    assert response.status_code == 400
    run.assert_not_called()


def test_failed_check_retries_without_repeating_main_command():
    payload = {"command": ["start"], "verification": {"command_success": "check"}}
    results = [subprocess.CompletedProcess([], code, "", "") for code in (0, 1, 0)]
    with (
        patch.object(subprocess, "run", side_effect=results) as run,
        patch.object(server.time, "sleep"),
    ):
        response = server.app.test_client().post("/execute_with_verification", json=payload)

    assert response.get_json()["verification"] == "passed"
    assert [call.args[0] for call in run.call_args_list] == [
        ["start"],
        ["check"],
        ["check"],
    ]


def test_windows_paths_keep_backslashes(monkeypatch):
    monkeypatch.setattr(server, "platform_name", "Windows")
    assert server._parse_verification_command(r'check C:\logs\app.txt "D:\My Docs"') == [
        "check",
        r"C:\logs\app.txt",
        r"D:\My Docs",
    ]


def test_missing_verification_runs_only_the_main_command():
    result = subprocess.CompletedProcess([], 0, "ok", "")
    with patch.object(subprocess, "run", return_value=result) as run:
        response = server.app.test_client().post("/execute_with_verification", json={"command": ["start"]})

    assert response.get_json() == {
        "status": "success",
        "returncode": 0,
        "output": "ok",
        "error": "",
    }
    run.assert_called_once()
