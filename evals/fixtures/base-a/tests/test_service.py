from datetime import date

import pytest

from holds import service
from tests.helpers import make_app

MONDAY = date(2026, 11, 2)


def test_ready_hold_waits_seven_days(tmp_path):
    with make_app(tmp_path).app_context():
        hold_id = service.place_hold(1, "The Salt Path", "Millbrook", today=MONDAY)
        assert service.mark_ready(hold_id, today=MONDAY) == date(2026, 11, 9)


def test_hold_lapses_the_day_after_pickup_until(tmp_path):
    with make_app(tmp_path).app_context():
        hold_id = service.place_hold(1, "The Salt Path", "Millbrook", today=MONDAY)
        service.mark_ready(hold_id, today=MONDAY)
        assert service.lapse_expired(today=date(2026, 11, 9)) == []
        assert service.lapse_expired(today=date(2026, 11, 10)) == [hold_id]
        assert service.get_hold(hold_id)["status"] == "lapsed"


def test_staff_extend_once(tmp_path):
    with make_app(tmp_path).app_context():
        hold_id = service.place_hold(1, "Small Island", "Eastgate", today=MONDAY)
        service.mark_ready(hold_id, today=MONDAY)
        assert service.staff_extend(hold_id, "eastgate-desk-2") == date(2026, 11, 16)
        with pytest.raises(service.HoldError):
            service.staff_extend(hold_id, "eastgate-desk-2", days=3)


def test_staff_extend_needs_a_ready_hold(tmp_path):
    with make_app(tmp_path).app_context():
        hold_id = service.place_hold(1, "Small Island", "Eastgate", today=MONDAY)
        with pytest.raises(service.HoldError):
            service.staff_extend(hold_id, "eastgate-desk-2")


def test_active_hold_limit(tmp_path):
    with make_app(tmp_path).app_context():
        for n in range(service.MAX_ACTIVE_HOLDS):
            service.place_hold(1, f"Book {n}", "Central")
        with pytest.raises(service.HoldError):
            service.place_hold(1, "One too many", "Central")

