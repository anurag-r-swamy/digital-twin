import time
import threading
import random
from flask import Flask, jsonify, request, render_template

app = Flask(__name__)

# --- System State (The "Real" System) ---
system_state = {
    "cpu_usage": 15.0,       # Percentage
    "memory_usage": 200,     # MB
    "database_latency": 20,  # ms
    "active_connections": 50,
    "status": "HEALTHY",     # HEALTHY, DEGRADED, CRITICAL
    "workers": 2             # Number of simulated worker nodes
}

# --- Twin Communication ---
# Store logs from the Twin to display on the frontend
twin_logs = []

# --- Recovery Metrics Tracking ---
recovery_metrics = {
    "incidents": [],           # List of incident records
    "current_incident": None,  # Tracks ongoing incident
    "total_incidents": 0,
    "total_recovery_time": 0,  # Total recovery time in seconds
    "avg_recovery_time": 0,    # Average recovery time
    "min_recovery_time": None,
    "max_recovery_time": None,
    "last_recovery_time": None
}

# --- Simulation Logic ---
def update_metrics():
    """Simulates natural fluctuation and load effects.
    
    IMPORTANT: Injected faults persist until the Digital Twin heals them.
    This simulation only adds small fluctuations - it does NOT auto-heal.
    """
    while True:
        time.sleep(2)
        
        # Very small fluctuation for realism (doesn't cause false triggers)
        fluctuation = random.uniform(-1.0, 1.0)
        
        # Load effect: More connections = Higher CPU (0.5 factor means 200 extra connections = +100 CPU before mitigation)
        load_factor = system_state["active_connections"] * 0.5
        
        # Worker mitigation: More workers = Lower CPU per worker
        # With 2 workers and 250 connections: (250*0.5)/2 = 62.5 → needs 3+ workers to go below 80%
        mitigated_load = load_factor / system_state["workers"]
        
        target_cpu = 15.0 + mitigated_load + fluctuation
        
        # Apply drift if status is not healthy
        if system_state["status"] == "DEGRADED":
            target_cpu += 25
        elif system_state["status"] == "CRITICAL":
            target_cpu = 95.0

        # Update CPU smoothly
        system_state["cpu_usage"] = max(0, min(100, target_cpu))
        
        # Memory simulation - only grows if DEGRADED, otherwise stays stable
        if system_state["status"] == "DEGRADED":
            system_state["memory_usage"] += 30  # Memory leak grows
        else:
            # Small fluctuation when healthy, no auto-decrease
            system_state["memory_usage"] += random.randint(-2, 2)
            system_state["memory_usage"] = max(150, system_state["memory_usage"])
        
        # Database Latency - NO auto-healing! Only Twin can fix it
        # High latency persists until optimize_db is called
        if system_state["database_latency"] > 200:
            # Add slight jitter to high latency, but don't auto-fix
            system_state["database_latency"] += random.randint(-5, 10)
        
        # Traffic naturally decreases over time (users leave the site)
        # When system is healthy and has enough capacity, traffic gradually returns to normal
        baseline_connections = 50
        if system_state["active_connections"] > baseline_connections:
            # Gradual decay: lose 10-20 connections every cycle as users complete their sessions
            decay = random.randint(10, 20)
            system_state["active_connections"] = max(baseline_connections, 
                                                      system_state["active_connections"] - decay)

# Start simulation thread
threading.Thread(target=update_metrics, daemon=True).start()

# --- Endpoints ---

@app.route('/')
def store():
    return render_template('store.html')

@app.route('/dashboard')
def dashboard():
    return render_template('dashboard.html')

@app.route('/metrics')
def metrics():
    """Telemetry endpoint for the Digital Twin."""
    return jsonify(system_state)

@app.route('/twin_logs', methods=['GET'])
def get_twin_logs():
    """Frontend polls this to get logs from the Twin."""
    global twin_logs
    logs = list(twin_logs)
    twin_logs.clear() # Clear after reading so we don't duplicate
    return jsonify(logs)

@app.route('/log_activity', methods=['POST'])
def log_activity():
    """Twin posts its actions here."""
    data = request.json
    twin_logs.append(data)
    return jsonify({"status": "ok"})

@app.route('/incident_start', methods=['POST'])
def incident_start():
    """Called when an anomaly is detected - starts recovery timer."""
    global recovery_metrics
    if recovery_metrics["current_incident"] is None:
        recovery_metrics["current_incident"] = {
            "start_time": time.time(),
            "anomaly_type": request.json.get("anomaly_type", "UNKNOWN")
        }
        twin_logs.append({
            "message": f"⏱️ Recovery timer started for: {request.json.get('anomaly_type', 'UNKNOWN')}",
            "type": "timer"
        })
    return jsonify({"status": "ok"})

@app.route('/incident_resolved', methods=['POST'])
def incident_resolved():
    """Called when system recovers - stops recovery timer and calculates metrics."""
    global recovery_metrics
    if recovery_metrics["current_incident"] is not None:
        end_time = time.time()
        start_time = recovery_metrics["current_incident"]["start_time"]
        recovery_time = end_time - start_time
        anomaly_type = recovery_metrics["current_incident"]["anomaly_type"]
        
        # Record the incident
        incident_record = {
            "anomaly_type": anomaly_type,
            "start_time": start_time,
            "end_time": end_time,
            "recovery_time": recovery_time,
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
        }
        recovery_metrics["incidents"].append(incident_record)
        
        # Update statistics
        recovery_metrics["total_incidents"] += 1
        recovery_metrics["total_recovery_time"] += recovery_time
        recovery_metrics["avg_recovery_time"] = recovery_metrics["total_recovery_time"] / recovery_metrics["total_incidents"]
        recovery_metrics["last_recovery_time"] = recovery_time
        
        if recovery_metrics["min_recovery_time"] is None or recovery_time < recovery_metrics["min_recovery_time"]:
            recovery_metrics["min_recovery_time"] = recovery_time
        if recovery_metrics["max_recovery_time"] is None or recovery_time > recovery_metrics["max_recovery_time"]:
            recovery_metrics["max_recovery_time"] = recovery_time
        
        # Clear current incident
        recovery_metrics["current_incident"] = None
        
        twin_logs.append({
            "message": f"✅ System recovered in {recovery_time:.2f}s (Avg: {recovery_metrics['avg_recovery_time']:.2f}s)",
            "type": "recovery"
        })
    return jsonify({"status": "ok"})

@app.route('/recovery_metrics', methods=['GET'])
def get_recovery_metrics():
    """Returns recovery time metrics for the dashboard."""
    current_duration = None
    if recovery_metrics["current_incident"] is not None:
        current_duration = time.time() - recovery_metrics["current_incident"]["start_time"]
    
    return jsonify({
        "total_incidents": recovery_metrics["total_incidents"],
        "avg_recovery_time": recovery_metrics["avg_recovery_time"],
        "min_recovery_time": recovery_metrics["min_recovery_time"],
        "max_recovery_time": recovery_metrics["max_recovery_time"],
        "last_recovery_time": recovery_metrics["last_recovery_time"],
        "current_incident_duration": current_duration,
        "is_recovering": recovery_metrics["current_incident"] is not None,
        "recent_incidents": recovery_metrics["incidents"][-10:]  # Last 10 incidents
    })

@app.route('/simulate', methods=['POST'])
def simulate_fault():
    """Inject faults to test the Twin."""
    data = request.json
    action = data.get("action")
    
    if action == "spike_traffic":
        system_state["active_connections"] += 200
        return jsonify({"message": "Traffic spiked! Connections increased."})
    
    elif action == "memory_leak":
        system_state["status"] = "DEGRADED"
        return jsonify({"message": "Memory leak injected! System degrading."})
    
    elif action == "db_lag":
        system_state["database_latency"] = 500
        return jsonify({"message": "Database query stuck! Latency high."})
        
    return jsonify({"error": "Unknown action"}), 400

@app.route('/control', methods=['POST'])
def control_system():
    """Actuator endpoint for the Self-Healing Engine."""
    data = request.json
    action = data.get("action")
    
    if action == "scale_up":
        system_state["workers"] += 1
        # More workers can handle more connections efficiently, reducing CPU load
        # Also drain some connections to the new worker
        system_state["active_connections"] = max(50, system_state["active_connections"] - 100)
        return jsonify({"message": f"Scaled up. Workers: {system_state['workers']}"})
    
    elif action == "restart_service":
        system_state["status"] = "HEALTHY"
        system_state["memory_usage"] = 200
        system_state["cpu_usage"] = 15.0
        system_state["active_connections"] = 50
        return jsonify({"message": "Service restarted. State reset."})
    
    elif action == "optimize_db":
        system_state["database_latency"] = 20
        return jsonify({"message": "Database optimized. Cache cleared."})
        
    return jsonify({"error": "Unknown action"}), 400

if __name__ == '__main__':
    print("Starting Web Application on port 5000...")
    app.run(port=5000)
