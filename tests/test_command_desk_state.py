"""Dashboard refreshes must preserve the actual wake-listening pause state."""
from types import SimpleNamespace
from fastapi.testclient import TestClient
from annie_core.config import load_config
from annie_core.events import ApprovalBroker, Controls, EventBus
from annie_core.server import Runtime, create_app


def test_pause_state_is_authoritative_after_refresh_and_controls():
    bus = EventBus()
    controls = Controls()
    ctx = SimpleNamespace(cfg=load_config(), reminders=None, browser=None, memory=None)
    app = create_app(Runtime(ctx, bus, ApprovalBroker(bus), lambda text: text, {}, controls))
    client = TestClient(app, client=("127.0.0.1", 50000))
    assert client.get("/api/state").json()["paused"] is False
    client.post("/api/control/pause")
    assert client.get("/api/state").json()["paused"] is True
    client.post("/api/control/resume")
    assert client.get("/api/state").json()["paused"] is False
    controls.paused.set()
    client.post("/api/control/listen")
    assert client.get("/api/state").json()["paused"] is False
    assert controls.listen_now.is_set()
