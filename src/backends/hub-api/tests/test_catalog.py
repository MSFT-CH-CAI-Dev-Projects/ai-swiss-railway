import pytest
from pydantic import ValidationError

from hub_api.main import Demo


def test_demo_descriptors_use_the_railway_perspectives() -> None:
    demo = Demo(id="uc-001", perspectives={"infrastructure", "transport"})

    assert demo.perspectives == {"infrastructure", "transport"}


@pytest.mark.parametrize("perspectives", [set(), {"hospital"}, {"red"}, {"green"}])
def test_demo_descriptors_reject_other_perspectives_and_themes(
    perspectives: set[str],
) -> None:
    with pytest.raises(ValidationError):
        Demo(id="uc-001", perspectives=perspectives)
