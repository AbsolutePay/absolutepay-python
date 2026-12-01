"""payouts — fee mode on create, on-chain records."""

import json

import pytest

from absolutepay import AbsolutePayError
from tests.test_client import client, install

ITEM = {"recipientAddress": "0xabc", "chain": "MATIC", "amount": {"amount": "10", "currency": "USDT"}}


def test_create_omits_fee_mode_by_default(monkeypatch):
    cap = install(monkeypatch, 202, {"merchantBatchNo": "po_1", "status": "PENDING", "subOrders": []})
    client().payouts.create([ITEM])
    assert json.loads(cap["body"]) == {"items": [ITEM]}


@pytest.mark.parametrize("mode", ["sender", "recipient"])
def test_create_sends_fee_mode(monkeypatch, mode):
    cap = install(monkeypatch, 202, {"merchantBatchNo": "po_1", "status": "PENDING", "subOrders": []})
    client().payouts.create([ITEM], fee_mode=mode, idempotency_key="k1")
    assert json.loads(cap["body"]) == {"items": [ITEM], "feeMode": mode}
    assert cap["headers"]["idempotency-key"] == "k1"


@pytest.mark.parametrize(
    "status,code",
    [(400, "amount_below_fee"), (503, "fee_unavailable")],
)
def test_create_surfaces_fee_errors(monkeypatch, status, code):
    install(monkeypatch, status, {"code": code, "title": "payout refused"})
    with pytest.raises(AbsolutePayError) as ei:
        client().payouts.create([ITEM], fee_mode="recipient")
    assert ei.value.status == status
    assert ei.value.code == code


def test_records_query(monkeypatch):
    row = {"id": "r1", "currency": "USDT", "chain": "MATIC", "amount": "10", "address": "0xabc", "state": "done"}
    cap = install(monkeypatch, payload={"items": [row], "nextCursor": None})
    page = client().payouts.records(currency="USDT", from_=1, to=2, withdraw_order_id="po_1_0", limit=10, offset=20)
    assert cap["method"] == "GET"
    assert cap["url"] == (
        "https://api.test/v1/payouts/records?currency=USDT&from=1&to=2&withdrawOrderId=po_1_0&limit=10&offset=20"
    )
    assert "fee" not in page["items"][0]  # fee is optional on a record


def test_records_without_filters(monkeypatch):
    cap = install(monkeypatch, payload={"items": [], "nextCursor": None})
    client().payouts.records()
    assert cap["url"] == "https://api.test/v1/payouts/records"
