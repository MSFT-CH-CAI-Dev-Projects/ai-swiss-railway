import os
import subprocess
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from dev import local_app


@pytest.mark.parametrize(
    ("enabled", "peer", "expected"),
    [(False, "127.0.0.1", 401), (True, "127.0.0.1", 200), (True, "192.0.2.1", 401)],
)
def test_local_presenter_requires_opt_in_and_loopback(
    monkeypatch: pytest.MonkeyPatch, enabled: bool, peer: str, expected: int
) -> None:
    monkeypatch.delenv("CONTAINER_APP_NAME", raising=False)
    with TestClient(
        local_app(presenter=enabled),
        base_url="http://127.0.0.1",
        client=(peer, 1234),
    ) as client:
        assert client.get("/api/demos").status_code == expected


def test_local_entry_point_refuses_container_apps(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("CONTAINER_APP_NAME", "hub")
    with pytest.raises(RuntimeError, match="LOCAL_ENTRY_POINT_DISABLED"):
        local_app(presenter=True)


@pytest.mark.parametrize(
    ("published", "preview", "listed"),
    [
        (frozenset({"uc-001"}), False, ["uc-001"]),
        (frozenset(), False, []),
        (frozenset(), True, ["uc-001"]),
    ],
)
def test_demos_in_progress_are_listed_only_in_the_preview(
    monkeypatch: pytest.MonkeyPatch,
    published: frozenset[str],
    preview: bool,
    listed: list[str],
) -> None:
    monkeypatch.delenv("CONTAINER_APP_NAME", raising=False)
    monkeypatch.setattr("hub_api.main.PUBLISHED", published)
    with TestClient(
        local_app(presenter=True, preview=preview),
        base_url="http://127.0.0.1",
        client=("127.0.0.1", 1234),
    ) as client:
        demos = client.get("/api/demos").json()
    assert [d["id"] for d in demos] == listed
    for demo in demos:
        assert sorted(demo["perspectives"]) == ["infrastructure", "transport"]


def test_backend_codes_reach_the_server_log() -> None:
    # The release gate reads MODEL_BINDING_VERIFIED from a new revision's startup.
    probe = (
        "import logging, hub_api.main; "
        "logging.getLogger('hub_api.model').info('MODEL_BINDING_VERIFIED')"
    )
    env = {k: v for k, v in os.environ.items() if k != "CONTAINER_APP_NAME"}
    result = subprocess.run(
        [sys.executable, "-c", probe],
        capture_output=True,
        text=True,
        check=True,
        env=env,
        cwd=Path(__file__).parents[1],
    )
    assert result.stderr.splitlines() == ["INFO:     MODEL_BINDING_VERIFIED"]
