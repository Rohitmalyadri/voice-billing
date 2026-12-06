import pytest
from fastapi import HTTPException

from app.db import initialize_database
from app.main import health, parse_api, save_bill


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
