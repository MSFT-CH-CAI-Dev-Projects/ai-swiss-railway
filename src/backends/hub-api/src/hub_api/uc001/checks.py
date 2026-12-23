"""Demo relief checks R1 to R7.

They are inspired by Swiss rules but are not a compliance determination:
no averaging, exceptions or company agreements. Missing data never passes.
"""

from datetime import datetime, timedelta
from typing import Literal

from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel

from .fixtures import Driver, DutyPart, Minute

CheckId = Literal["R1", "R2", "R3", "R4", "R5", "R6", "R7"]
Outcome = Literal["pass", "fail", "notVerified", "notApplicable"]
Availability = Literal["onDuty", "standby", "earlierSignOn", "offDuty", "busy"]

MIN_REST = 12 * 60
MAX_SHIFT = 12 * 60
MAX_WORK = 10 * 60
MIN_BREAK = 30
BREAK_WINDOW = (40, 60)


class Result(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel, frozen=True, validate_by_name=True
    )


class Check(Result):
    check: CheckId
    result: Outcome
    before_minutes: int | None = None
    after_minutes: int | None = None
    measured_to: Minute | None = None
    minutes: int | None = None
    percent: float | None = None
    missing: list[str] | None = None
    state: Availability | None = None
    place: str | None = None
    arrival: Minute | None = None
    takeover: Minute | None = None


def minutes(start: datetime, end: datetime) -> int:
    return int((end - start) / timedelta(minutes=1))


def _outcome(ok: bool) -> Outcome:
    return "pass" if ok else "fail"


def rest(driver: Driver, sign_on: datetime, sign_off: datetime | None) -> Check:
    """R1: rest before sign-on (or before travel) and after sign-off."""
    before = minutes(driver.last_sign_off, sign_on)
    after = minutes(sign_off, driver.next_sign_on) if sign_off else None
    ok = before >= MIN_REST and (after is None or after >= MIN_REST)
    return Check(
        check="R1",
        result=_outcome(ok),
        before_minutes=before,
        after_minutes=after,
        measured_to=sign_on,
    )


def shift(sign_on: datetime, sign_off: datetime) -> Check:
    """R2: sign-on to sign-off."""
    span = minutes(sign_on, sign_off)
    return Check(check="R2", result=_outcome(span <= MAX_SHIFT), minutes=span)


def working_time(
    sign_on: datetime, sign_off: datetime, parts: list[DutyPart] | None
) -> Check:
    """R3: duty shift minus breaks; standby and passenger travel count."""
    if parts is None:
        return Check(check="R3", result="notVerified")
    work = minutes(sign_on, sign_off) - sum(
        minutes(p.start, p.end) for p in parts if p.kind == "break"
    )
    return Check(check="R3", result=_outcome(work <= MAX_WORK), minutes=work)


def break_position(
    sign_on: datetime, sign_off: datetime, parts: list[DutyPart] | None
) -> Check:
    """R4: a break of at least 30 min starting at 40 % to 60 % of working time."""
    if parts is None:
        return Check(check="R4", result="notVerified")
    breaks = [p for p in parts if p.kind == "break"]
    work = minutes(sign_on, sign_off) - sum(minutes(p.start, p.end) for p in breaks)
    long_enough = [p for p in breaks if minutes(p.start, p.end) >= MIN_BREAK]
    low, high = BREAK_WINDOW
    for part in long_enough:
        offset = minutes(sign_on, part.start)
        if low * work <= 100 * offset <= high * work:
            return Check(check="R4", result="pass", percent=_percent(offset, work))
    if not long_enough:
        return Check(check="R4", result="fail", percent=None)
    offset = minutes(sign_on, long_enough[0].start)
    return Check(check="R4", result="fail", percent=_percent(offset, work))


def _percent(offset: int, work: int) -> float:
    return round(100 * offset / work, 2)


def qualification(driver: Driver, vehicle_type: str, route: str) -> Check:
    """R5: licence B, vehicle-type training and route knowledge."""
    quals = driver.qualifications
    missing = [f"vehicleType:{vehicle_type}"] * (
        vehicle_type not in quals.vehicle_types
    )
    missing += [f"route:{route}"] * (route not in quals.routes)
    missing += ["licence:B"] * (quals.licence != "B")
    return Check(check="R5", result=_outcome(not missing), missing=missing)


def availability(state: Availability) -> Check:
    """R6: on duty or standby when the required travel starts."""
    ok = state in {"onDuty", "standby", "earlierSignOn"}
    return Check(check="R6", result=_outcome(ok), state=state)


def position(place: str, takeover: datetime, arrival: datetime | None) -> Check:
    """R7: reaches the relief point by the takeover time."""
    if arrival is None:
        return Check(check="R7", result="notVerified", place=place, takeover=takeover)
    if arrival <= takeover:
        return Check(check="R7", result="pass", place=place)
    return Check(
        check="R7", result="fail", place=place, arrival=arrival, takeover=takeover
    )


def not_applicable(check: CheckId) -> Check:
    return Check(check=check, result="notApplicable")


def duty_checks(driver: Driver) -> dict[CheckId, Check]:
    """R1 to R4 for a driver's duty as planned."""
    duty = driver.duty
    if duty is None:
        raise ValueError(f"Driver {driver.id} has no duty.")
    on, off = duty.sign_on.time, duty.sign_off.time
    return {
        "R1": rest(driver, on, off),
        "R2": shift(on, off),
        "R3": working_time(on, off, duty.parts),
        "R4": break_position(on, off, duty.parts),
    }
