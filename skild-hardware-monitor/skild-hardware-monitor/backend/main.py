
import json
import time
import asyncio

from pathlib import Path
from datetime import datetime, timezone

import psutil
from fastapi import (
    FastAPI,
    HTTPException,
    WebSocket,
    WebSocketDisconnect
)
from pydantic import BaseModel
from fastapi.responses import HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from simulators.device_simulator import DeviceSimulator
from database.incident_repository import (
    initialize_database,
    create_incident,
    get_open_incidents,
    resolve_incident,
    get_all_incidents,
    get_device_failure_stats
)


# CONFIGURATION    

BASE_DIR = Path(__file__).resolve().parent.parent
CONFIG_FILE = BASE_DIR / "config" / "devices.json"

app = FastAPI(
    title="Skild Hardware Monitoring",
    version="0.1.0"
)

# WEBSOCKET CONNECTION MANAGER

class ConnectionManager:

    def __init__(self):
        self.active_connections = set()

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.add(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.discard(websocket)

    async def broadcast(self, message: dict):

        disconnected = []

        for connection in list(self.active_connections):
            try:
                await connection.send_json(message)

            except Exception:
                disconnected.append(connection)

        for connection in disconnected:
            self.disconnect(connection)


manager = ConnectionManager()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"]
)

with open(CONFIG_FILE, "r", encoding="utf-8") as file:
    devices = json.load(file)["devices"]

simulator = DeviceSimulator(devices)
class FailureRequest(BaseModel):
    failure_mode: str
start_time = time.time()
latest_telemetry = []
monitoring_task = None

# SYSTEM MONITORING

def get_system_metrics():
    return {
        "cpu_usage": psutil.cpu_percent(interval=None),
        "memory_usage": psutil.virtual_memory().percent,
        "disk_usage": psutil.disk_usage(
            Path.home().anchor
        ).percent
    }


# SIMULATED HARDWARE TELEMETRY


# INCIDENT DETECTION


def detect_incidents(telemetry):

    now = datetime.now(timezone.utc)
    events = []

    # Load currently open incidents from SQLite
    open_incidents = get_open_incidents()

    for device in telemetry:

        active_conditions = {}

        if device["status"] == "offline":
            active_conditions["Device disconnected"] = "critical"

        if device["temperature"] >= 75:
            active_conditions["High device temperature"] = "warning"

        # Check for recovered incidents
        for incident in open_incidents:

            if (
                incident["device_id"] == device["id"]
                and incident["message"] not in active_conditions
            ):

                started_at = datetime.fromisoformat(
                    incident["timestamp"]
                )

                duration = round(
                    (now - started_at).total_seconds(), 2
                )

                resolve_incident(
                    device["id"],
                    incident["message"],
                    now.isoformat(),
                    duration
                )

                events.append({
                    "event": "incident_resolved",
                    "incident_id": incident["id"],
                    "device_id": device["id"],
                    "device_name": device["name"],
                    "message": incident["message"],
                    "severity": incident["severity"],
                    "status": "resolved",
                    "resolved_at": now.isoformat(),
                    "duration_seconds": duration
                })

        # Create incidents for active conditions
        for message, severity in active_conditions.items():

            created = create_incident(
                device["id"],
                device["name"],
                message,
                severity,
                now.isoformat()
            )

            # Broadcast only when a new incident is created
            if created:

                events.append({
                    "event": "incident_created",
                    "device_id": device["id"],
                    "device_name": device["name"],
                    "message": message,
                    "severity": severity,
                    "status": "open",
                    "timestamp": now.isoformat()
                })

    return events

# API ENDPOINTS
# LIVE ALERT WEBSOCKET

@app.websocket("/ws/alerts")
async def websocket_alerts(websocket: WebSocket):

    await manager.connect(websocket)

    print("Dashboard connected to live alerts")

    try:
        while True:
            await asyncio.sleep(30)
            await websocket.send_json({
                "event": "heartbeat"
            })

    except WebSocketDisconnect:
        manager.disconnect(websocket)
        print("Dashboard disconnected from live alerts")

    except Exception as error:
        manager.disconnect(websocket)
        print(f"WebSocket error: {error}")
# CONTINUOUS BACKGROUND MONITORING


def run_monitoring_cycle():

    global latest_telemetry

    telemetry = simulator.get_telemetry()

    events = detect_incidents(telemetry)

    latest_telemetry = telemetry

    return events


async def monitoring_loop():

    print("Background monitoring started")

    while True:

        try:
            events = run_monitoring_cycle()

            # Push new incidents and recoveries to connected dashboards
            for event in events:
                await manager.broadcast(event)

        except Exception as error:
            print(f"Monitoring error: {error}")

        await asyncio.sleep(2)


@app.get("/api/health")
def health():
    return {
        "status": "running",
        "mode": "simulation",
        "uptime": round(time.time() - start_time, 2)
    }


@app.get("/api/status")
def get_status():

    telemetry = latest_telemetry

    incident_history = get_all_incidents()

    return {
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),
        "system": get_system_metrics(),
        "devices": telemetry,
        "incidents": incident_history,
        "summary": {
            "total": len(telemetry),
            "online": sum(
                d["status"] == "online"
                for d in telemetry
            ),
            "warning": sum(
                d["status"] == "warning"
                for d in telemetry
            ),
            "offline": sum(
                d["status"] == "offline"
                for d in telemetry
            ),
            "open_incidents": sum(
                i["status"] == "open"
                for i in incident_history
            )
        }
    }

@app.get("/api/devices")
def get_devices():
    return {"devices": devices}


@app.get("/api/devices/{device_id}")
def get_device(device_id: str):

    device = next(
        (d for d in devices if d["id"] == device_id),
        None
    )

    if not device:
        raise HTTPException(
            status_code=404,
            detail="Device not found"
        )

    return device

@app.get("/api/incidents")
def get_incidents():
    return {"incidents": get_all_incidents()}

@app.get("/api/analytics/device-failures")
async def device_failure_analytics():

    stats = get_device_failure_stats()

    return {
        "device_failures": stats,
        "total_failure_events": sum(
            item["failure_count"] for item in stats
        ),
        "most_failing_device": stats[0] if stats else None
    }

# SIMULATOR TESTING ENDPOINTS

@app.post("/api/simulator/{device_id}/failure")
def simulate_failure(device_id: str, request: FailureRequest):

    if device_id not in simulator.devices:
        raise HTTPException(
            status_code=404,
            detail="Device not found"
        )

    success = simulator.set_failure(
        device_id,
        request.failure_mode
    )

    if not success:
        raise HTTPException(
            status_code=400,
            detail="Invalid failure mode. Use offline or overheating."
        )

    return {
        "message": "Simulated failure activated",
        "device_id": device_id,
        "failure_mode": request.failure_mode
    }


@app.post("/api/simulator/{device_id}/recover")
def recover_device(device_id: str):

    success = simulator.set_failure(device_id, None)

    if not success:
        raise HTTPException(
            status_code=404,
            detail="Device not found"
        )

    return {
        "message": "Device recovery triggered",
        "device_id": device_id
    }  


# DASHBOARD

@app.get("/", response_class=HTMLResponse)
def dashboard():

    return """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Skild Hardware Operations</title>

        <style>
            body {
                background: #0b1120;
                color: white;
                font-family: Arial;
                padding: 30px;
            }

            .grid {
                display: grid;
                grid-template-columns:
                    repeat(auto-fit, minmax(180px, 1fr));
                gap: 15px;
            }

            .card {
                background: #17243a;
                padding: 22px;
                border-radius: 10px;
            }

            .metric {
                font-size: 30px;
                margin-top: 10px;
            }

            table {
                width: 100%;
                margin-top: 25px;
                border-collapse: collapse;
                background: #17243a;
            }

            td, th {
                padding: 15px;
                text-align: left;
                border-bottom: 1px solid #334155;
            }

            .online { color: #4ade80; }
            .warning { color: #facc15; }
            .offline { color: #f87171; }

                        .incident {
                background: #17243a;
                padding: 15px;
                margin-top: 10px;
                border-left: 4px solid orange;
            }

            .toast-container {
                position: fixed;
                top: 20px;
                right: 20px;
                z-index: 9999;
                display: flex;
                flex-direction: column;
                gap: 10px;
                width: 340px;
            }

            .toast {
                background: #17243a;
                border-left: 5px solid #f87171;
                padding: 16px;
                border-radius: 8px;
                box-shadow: 0 5px 20px rgba(0,0,0,0.4);
            }

            .toast.resolved {
                border-left-color: #4ade80;
            }

            .toast-title {
                font-weight: bold;
                margin-bottom: 6px;
            }

            .toast-message {
                color: #cbd5e1;
                font-size: 14px;
            }
        </style>
    </head>

       <body>

        <h1>Hardware Operations Center</h1>
        <p>Skild Hardware Monitoring Platform</p>
        <p id="updated">Connecting...</p>

        <div id="toastContainer" class="toast-container"></div>

        <div class="grid">

            <div class="card">
                Total Devices
                <div class="metric" id="total">0</div>
            </div>

            <div class="card">
                Online
                <div class="metric online" id="online">0</div>
            </div>

            <div class="card">
                Warnings
                <div class="metric warning" id="warning">0</div>
            </div>

            <div class="card">
                Offline
                <div class="metric offline" id="offline">0</div>
            </div>

            <div class="card">
                Open Incidents
                <div class="metric" id="incidents">0</div>
            </div>

        </div>

        <h2>Workstation Health</h2>

        <div class="grid">

            <div class="card">
                CPU Usage
                <div class="metric" id="cpu">0%</div>
            </div>

            <div class="card">
                RAM Usage
                <div class="metric" id="ram">0%</div>
            </div>

            <div class="card">
                Disk Usage
                <div class="metric" id="disk">0%</div>
            </div>

        </div>

        <h2>Hardware Inventory</h2>

        <table>
            <thead>
                <tr>
                    <th>Device</th>
                    <th>Type</th>
                    <th>Status</th>
                    <th>Temperature</th>
                    <th>CPU</th>
                </tr>
            </thead>

            <tbody id="devices"></tbody>
        </table>

        <h2>Incident Management</h2>

<div id="incidentList"></div>

<div class="section">
    <h2>Device Reliability Analytics</h2>

    <div class="metrics">
        <div class="card">
            <h3>Total Failure Events</h3>
            <p id="failureTotal">0</p>
        </div>

        <div class="card">
            <h3>Affected Devices</h3>
            <p id="affectedDevices">0</p>
        </div>

        <div class="card">
            <h3>Most Failing Device</h3>
            <p id="mostFailingDevice">None</p>
        </div>
    </div>

    <h3>Device Failure Breakdown</h3>
    <div id="failureBreakdown">
        Loading failure statistics...
    </div>
</div>

<script>


        async function updateDashboard() {

            try {

                const response =
                    await fetch("/api/status");

                if (!response.ok) {
                    throw new Error("API request failed");
                }

                const data = await response.json();
                // FETCH DEVICE FAILURE ANALYTICS

try {
    const analyticsResponse =
        await fetch("/api/analytics/device-failures");

    if (!analyticsResponse.ok) {
        throw new Error("Analytics request failed");
    }

    const analytics = await analyticsResponse.json();

    document.getElementById("failureTotal").innerText =
        analytics.total_failure_events;

    document.getElementById("affectedDevices").innerText =
        analytics.device_failures.length;

    const mostFailing = analytics.most_failing_device;

    document.getElementById("mostFailingDevice").innerText =
        mostFailing
            ? mostFailing.device_name +
              " (" + mostFailing.failure_count + ")"
            : "None";

    const breakdown =
        document.getElementById("failureBreakdown");

    breakdown.innerHTML = "";

    if (analytics.device_failures.length === 0) {
        breakdown.textContent = "No failure history yet.";
    }

    analytics.device_failures.forEach(device => {
        const item = document.createElement("div");

        item.textContent =
            device.device_name + " (" + device.device_id +
            ") — " + device.failure_count + " failures";

        breakdown.appendChild(item);
    });

} catch (analyticsError) {
    console.error("Analytics loading error:", analyticsError);
}

                document.getElementById("total").innerText =
                    data.summary.total;

                document.getElementById("online").innerText =
                    data.summary.online;

                document.getElementById("warning").innerText =
                    data.summary.warning;

                document.getElementById("offline").innerText =
                    data.summary.offline;

                document.getElementById("incidents").innerText =
                    data.summary.open_incidents;

                document.getElementById("cpu").innerText =
                    data.system.cpu_usage + "%";

                document.getElementById("ram").innerText =
                    data.system.memory_usage + "%";

                document.getElementById("disk").innerText =
                    data.system.disk_usage + "%";

                document.getElementById("updated").innerText =
                    "Last updated: " +
                    new Date().toLocaleTimeString();

                const table =
                    document.getElementById("devices");

                table.innerHTML = "";

                data.devices.forEach(device => {

                    const row = document.createElement("tr");

                    const values = [
                        device.name,
                        device.type,
                        device.status.toUpperCase(),
                        device.temperature + " °C",
                        device.cpu_usage + "%"
                    ];

                    values.forEach((value, index) => {

                        const cell =
                            document.createElement("td");

                        cell.textContent = value;

                        if (index === 2) {
                            cell.className = device.status;
                        }

                        row.appendChild(cell);

                    });

                    table.appendChild(row);

                });

                                const list = document.getElementById("incidentList");
                list.innerHTML = "";

                const openIncidents = data.incidents.filter(
                    incident => incident.status === "open"
                );

                openIncidents.forEach(incident => {
                    const item = document.createElement("div");
                    item.className = "incident";
                    item.textContent =
                        incident.device_name + ": " + incident.message;

                    list.appendChild(item);
                });

                if (openIncidents.length === 0) {
                    list.textContent = "No open incidents.";
                }
            } catch (error) {

                document.getElementById("updated").innerText =
                    "Connection error: " + error.message;

            }

        }

        updateDashboard();

        setInterval(updateDashboard, 2000);


        // LIVE ALERT NOTIFICATIONS

        function showToast(title, message, resolved = false) {

            const container =
                document.getElementById("toastContainer");

            const toast = document.createElement("div");

            toast.className = resolved
                ? "toast resolved"
                : "toast";

            const heading = document.createElement("div");
            heading.className = "toast-title";
            heading.textContent = title;

            const description = document.createElement("div");
            description.className = "toast-message";
            description.textContent = message;

            toast.appendChild(heading);
            toast.appendChild(description);

            container.appendChild(toast);

            setTimeout(() => {
                toast.remove();
            }, 6000);
        }


        function connectWebSocket() {

            const protocol =
                window.location.protocol === "https:"
                ? "wss:"
                : "ws:";

            const ws = new WebSocket(
                `${protocol}//${window.location.host}/ws/alerts`
            );

            ws.onopen = () => {
                console.log("Live alert connection established");
            };

            ws.onmessage = (event) => {

                const data = JSON.parse(event.data);

                console.log("WebSocket event:", data);

                if (data.event === "incident_created") {

                    showToast(
                        "NEW INCIDENT",
                        data.device_name + ": " + data.message
                    );

                    updateDashboard();
                }

                if (data.event === "incident_resolved") {

                    showToast(
                        "INCIDENT RESOLVED",
                        data.device_name + ": " + data.message,
                        true
                    );

                    updateDashboard();
                }
            };

            ws.onerror = (error) => {
                console.error("WebSocket error:", error);
            };

            ws.onclose = () => {
                console.log("WebSocket disconnected. Reconnecting...");
                setTimeout(connectWebSocket, 3000);
            };
        }

        connectWebSocket();

        </script>

    </body>
    </html>
    """



@app.on_event("startup")
async def startup_event():

    global monitoring_task

    initialize_database()

    print("================================")
    print("SKILD HARDWARE MONITORING")
    print("Mode: SIMULATION")
    print("================================")

    run_monitoring_cycle()

    monitoring_task = asyncio.create_task(
        monitoring_loop()
    )