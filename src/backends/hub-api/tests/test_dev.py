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


@pytest.mark.parametrize(("preview", "listed"), [(False, []), (True, ["uc-001"])])
def test_demos_in_progress_are_listed_only_in_the_preview(
    monkeypatch: pytest.MonkeyPatch, preview: bool, listed: list[str]
) -> None:
    monkeypatch.delenv("CONTAINER_APP_NAME", raising=False)
    with TestClient(
        local_app(presenter=True, preview=preview),
        base_url="http://127.0.0.1",
        client=("127.0.0.1", 1234),
    ) as client:
        demos = client.get("/api/demos").json()
    assert [d["id"] for d in demos] == listed
    for demo in demos:
        assert sorted(demo["perspectives"]) == ["infrastructure", "transport"]
