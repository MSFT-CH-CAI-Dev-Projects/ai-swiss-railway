import json
import shutil
from collections import Counter
from pathlib import Path

import pytest
from pydantic import ValidationError

from hub_api.uc001.fixtures import load_fixtures
from hub_api.uc001.image_set import ImageSet, load_image_set
from hub_api.uc001.modes import OfflineVision
from hub_api.uc001.vision import device_request, jpeg_size

ROOT = Path(__file__).resolve().parents[4]
UC001 = ROOT / "data" / "synthetic" / "uc-001"
RUNTIME = UC001 / "runtime"
SHARED_ROOT = ROOT / "data" / "synthetic" / "shared"
IMAGE_SET = UC001 / "evaluation" / "image-set"


@pytest.fixture(scope="module")
def image_set() -> ImageSet:
    return load_image_set(IMAGE_SET)


def test_case_stills_are_the_approved_jpegs() -> None:
    fixtures = load_fixtures(RUNTIME, SHARED_ROOT)
    for case in fixtures.cases.values():
        request = device_request(RUNTIME, case)
        assert (request.width, request.height) == (1280, 853)
        assert case.device.approved_still == case.alert.snapshot.file
    stills = {p.relative_to(RUNTIME).as_posix() for p in RUNTIME.rglob("*.jpg")}
    assert stills == {
        f"cases/{c.id}/{c.device.approved_still}" for c in fixtures.cases.values()
    }


def test_offline_regions_fit_case_a_still() -> None:
    data = json.loads((RUNTIME / "offline" / "vision.json").read_text("utf-8"))
    offline = OfflineVision.model_validate(data).cases["A"]
    regions = [o.region for o in offline.observations] + [
        u.region for u in offline.cannot_see
    ]
    assert sum(r is not None for r in regions) == 3
    width, height = 1280, 853
    for x, y, w, h in (r for r in regions if r):
        assert 0 <= x and 0 <= y and x + w <= width and y + h <= height


def test_image_set_covers_conditions_and_device_errors(image_set: ImageSet) -> None:
    stills = image_set.stills
    assert len(stills) == 20
    truth = Counter(s.ground_truth.obstruction for s in stills)
    assert truth == {True: 9, False: 8, None: 3}
    false_alarms = [s.id for s in stills if s.device_obstruction and truth_is(s, False)]
    misses = [s.id for s in stills if not s.device_obstruction and truth_is(s, True)]
    assert false_alarms == ["IS-02", "IS-11", "IS-13", "IS-16"]
    assert misses == ["IS-07", "IS-15"]
    light = {s.record.conditions.light for s in stills}
    weather = {s.record.conditions.precipitation for s in stills}
    assert light == {"day", "dusk", "night"}
    assert {"none", "rain", "snow", "heavy snow", "fog"} <= weather
    files = {p.name for p in IMAGE_SET.glob("*.jpg")}
    assert files == {s.file for s in stills}


def truth_is(still, value: bool) -> bool:
    return still.ground_truth.obstruction is value


def test_image_set_records_match_the_network(image_set: ImageSet) -> None:
    detectors = {d.id: d for d in load_fixtures(RUNTIME, SHARED_ROOT).network.detectors}
    for still in image_set.stills:
        record = still.record
        detector = detectors[record.detector]
        assert (record.location.km, record.location.access_point) == (
            detector.km,
            detector.access_point,
        )
        assert record.alert_id.startswith(record.detector)
        assert jpeg_size((IMAGE_SET / still.file).read_bytes()) == (1280, 853)


def manifest() -> dict:
    return json.loads((IMAGE_SET / "image-set.json").read_text("utf-8"))


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (lambda s: s["groundTruth"].update(obstruction=False), "Obstruction"),
        (lambda s: s["groundTruth"].update(expectedVerdict="cannotTell"), "cannotTell"),
        (lambda s: s.update(peopleVisible=True), "peopleVisible"),
    ],
)
def test_ground_truth_must_be_consistent(change, message: str) -> None:
    data = manifest()
    change(data["stills"][0])
    with pytest.raises(ValidationError, match=message):
        ImageSet.model_validate(data)


def test_regions_must_lie_inside_the_still(tmp_path: Path) -> None:
    data = manifest()
    data["stills"] = data["stills"][:1]
    data["stills"][0]["groundTruth"]["objects"][0]["region"] = [1200, 800, 100, 100]
    (tmp_path / "image-set.json").write_text(json.dumps(data), "utf-8")
    shutil.copy(IMAGE_SET / data["stills"][0]["record"]["snapshot"]["file"], tmp_path)
    with pytest.raises(ValueError, match="IS-01 has a region outside"):
        load_image_set(tmp_path)
