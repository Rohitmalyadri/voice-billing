import pytest
from fastapi import HTTPException

from app.config import settings
from app.db import initialize_database, verify_pin
from app.main import change_pin, health, parse_api, save_bill, settings_put


class RequestStub:
    def __init__(self, body: dict, authenticated: bool = True):
        self._body = body
        self.session = {"authenticated": authenticated} if authenticated else {}

    async def json(self) -> dict:
        return self._body


def resolve(coroutine):
    """Run the simple endpoint coroutines without requiring an event loop."""
    with pytest.raises(StopIteration) as result:
        coroutine.send(None)
    return result.value.value


def test_health_is_public():
    assert resolve(health()) == {"ok": True}


def test_parse_rejects_anonymous_request():
    with pytest.raises(HTTPException) as error:
        resolve(parse_api(RequestStub({"text": "sugar 1 kg 50 rupees"}, authenticated=False)))
    assert error.value.status_code == 401


def test_parsing_and_total_only_bill_flow():
    initialize_database()
    parsed = resolve(parse_api(RequestStub({"text": "sugar 1 kg 50 rupees"})))
    assert parsed["lines"][0]["line_total"] == "50"
    saved = resolve(save_bill(RequestStub({"total": "50.00"})))
    assert saved["bill_no"] >= 1


def test_change_pin_validates_previous_and_confirmation():
    initialize_database()
    with pytest.raises(HTTPException) as mismatch:
        resolve(
            change_pin(
                RequestStub(
                    {
                        "previous_pin": settings.app_pin,
                        "new_pin": "5678",
                        "confirm_pin": "9999",
                    }
                )
            )
        )
    assert mismatch.value.status_code == 422

    with pytest.raises(HTTPException) as wrong_prev:
        resolve(
            change_pin(
                RequestStub(
                    {
                        "previous_pin": "0000",
                        "new_pin": "5678",
                        "confirm_pin": "5678",
                    }
                )
            )
        )
    assert wrong_prev.value.status_code == 400


def test_settings_put_validates_paper_size():
    initialize_database()
    with pytest.raises(HTTPException) as bad_paper:
        resolve(settings_put(RequestStub({"paper_size": "invalid"})))
    assert bad_paper.value.status_code == 422


def test_verify_pin_uses_fallback_when_hash_empty():
    assert verify_pin("1234", "", "1234") is True
    assert verify_pin("9999", "", "1234") is False
