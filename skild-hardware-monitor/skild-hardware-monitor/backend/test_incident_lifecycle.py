
from fastapi.testclient import TestClient
import main

client = TestClient(main.app)

device_id = "CAM-001"

# Reset previous test state
main.simulator.set_failure(device_id, None)
main.incidents.clear()

print("\nStarting incident lifecycle test...\n")

# TEST 1: Trigger device failure
response = client.post(
    f"/api/simulator/{device_id}/failure",
    json={"failure_mode": "offline"}
)
assert response.status_code == 200

# TEST 2: Verify incident creation
response = client.get("/api/status")
data = response.json()

device = next(d for d in data["devices"] if d["id"] == device_id)
incident = next(i for i in data["incidents"] if i["device_id"] == device_id)

assert device["status"] == "offline"
assert incident["status"] == "open"

print("[PASS] Device failure detected")
print("[PASS] Critical incident created")

# TEST 3: Recover device
response = client.post(
    f"/api/simulator/{device_id}/recover"
)
assert response.status_code == 200

# TEST 4: Verify automatic incident resolution
response = client.get("/api/status")
data = response.json()

device = next(d for d in data["devices"] if d["id"] == device_id)
incident = next(i for i in data["incidents"] if i["device_id"] == device_id)

assert device["status"] == "online"
assert incident["status"] == "resolved"
assert "resolved_at" in incident
assert "duration_seconds" in incident

print("[PASS] Device recovered")
print("[PASS] Incident automatically resolved")
print("[PASS] Incident duration recorded")

print("\nALL TESTS PASSED")
