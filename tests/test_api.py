"""Testes da API (TestClient, sem rede)."""
import os

os.environ["DATABASE_PATH"] = ":memory:"

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402

client = TestClient(app)


def test_health():
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_verificacao_webhook():
    ok = client.get("/webhook", params={
        "hub.mode": "subscribe",
        "hub.verify_token": "netfibra-verify-token",
        "hub.challenge": "12345",
    })
    assert ok.status_code == 200 and ok.text == "12345"

    negado = client.get("/webhook", params={
        "hub.mode": "subscribe", "hub.verify_token": "errado",
        "hub.challenge": "12345",
    })
    assert negado.status_code == 403


def test_demo_conversa():
    resp = client.post("/demo/mensagem",
                       json={"telefone": "5548988887777", "texto": "oi"})
    assert resp.status_code == 200
    assert "NetFibra" in resp.json()["resposta"]


def test_webhook_recebe_mensagem():
    payload = {"entry": [{"changes": [{"value": {
        "messages": [{"from": "5548977776666", "type": "text",
                      "text": {"body": "oi"}}],
    }}]}]}
    resp = client.post("/webhook", json=payload)
    assert resp.status_code == 200
