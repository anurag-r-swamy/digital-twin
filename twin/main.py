import time
import requests
import json

WEB_APP_URL = "http://localhost:5000"

# --- 1. Digital Twin Model (The "Ideal" State) ---
# This defines the thresholds and expected behaviors
TWIN_MODEL = {
    "max_cpu_threshold": 80.0,
    "max_memory_threshold": 1000,
    "max_db_latency": 200,
    "optimal_workers": 2
}

# Track current system state for recovery detection
previous_anomalies = set()

def log_to_dashboard(message, type="info"):
    """Send log to the Web App to display on the dashboard."""
    try:
        requests.post(f"{WEB_APP_URL}/log_activity", json={"message": message, "type": type})
    except:
        pass # If app is down, just ignore

def start_incident_timer(anomaly_type):
    """Notify the web app that an incident has started."""
    try:
        requests.post(f"{WEB_APP_URL}/incident_start", json={"anomaly_type": anomaly_type})
    except:
        pass

def resolve_incident():
    """Notify the web app that the system has recovered."""
    try:
        requests.post(f"{WEB_APP_URL}/incident_resolved", json={})
    except:
        pass

def get_telemetry():
    """Layer: Monitoring & Telemetry"""
    try:
        response = requests.get(f"{WEB_APP_URL}/metrics")
        if response.status_code == 200:
            return response.json()
    except requests.exceptions.ConnectionError:
        return None
    return None

def analyze_and_predict(telemetry):
    """Layer: Digital Twin (Anomaly Detection)"""
    global previous_anomalies
    anomalies = []
    
    # Rule 1: High CPU -> Prediction: Potential crash due to load
    if telemetry['cpu_usage'] > TWIN_MODEL['max_cpu_threshold']:
        anomalies.append("HIGH_CPU_LOAD")
        log_to_dashboard(f"Anomaly Detected: High CPU ({telemetry['cpu_usage']:.1f}%)", "alert")
        
    # Rule 2: High Memory -> Prediction: Memory leak
    if telemetry['memory_usage'] > TWIN_MODEL['max_memory_threshold']:
        anomalies.append("MEMORY_LEAK_DETECTED")
        log_to_dashboard(f"Anomaly Detected: High Memory ({telemetry['memory_usage']}MB)", "alert")

    # Rule 3: DB Latency -> Prediction: Database bottleneck
    if telemetry.get('database_latency', 0) > TWIN_MODEL['max_db_latency']:
        anomalies.append("DB_LATENCY_HIGH")
        log_to_dashboard(f"Anomaly Detected: DB Latency ({telemetry['database_latency']}ms)", "alert")
    
    # Track recovery: Start timer when new anomalies appear
    current_anomalies = set(anomalies)
    new_anomalies = current_anomalies - previous_anomalies
    if new_anomalies and not previous_anomalies:
        # First anomaly detected - start the recovery timer
        start_incident_timer(", ".join(new_anomalies))
    
    # Check if system has recovered (had anomalies, now none)
    if previous_anomalies and not current_anomalies:
        resolve_incident()
        log_to_dashboard("System recovered to healthy state", "info")
    
    previous_anomalies = current_anomalies
    return anomalies

def self_healing_engine(anomalies):
    """Layer: Self-Healing Engine
    
    Simulates realistic healing with delays for:
    - Analysis and decision making
    - Remediation execution
    """
    if not anomalies:
        return

    print(f"[Twin] !!! ANOMALIES DETECTED: {anomalies} !!!")
    
    for anomaly in anomalies:
        if anomaly == "HIGH_CPU_LOAD":
            log_to_dashboard("⏳ Analyzing CPU load pattern...", "action")
            time.sleep(2)  # Analysis delay
            log_to_dashboard("🔧 Preparing to scale up workers...", "action")
            time.sleep(3)  # Preparation delay
            print("[Twin] Action: Triggering Scale Up...")
            log_to_dashboard("⚡ Scaling Up: Adding new worker node...", "action")
            requests.post(f"{WEB_APP_URL}/control", json={"action": "scale_up"})
            
        elif anomaly == "MEMORY_LEAK_DETECTED":
            log_to_dashboard("⏳ Analyzing memory usage pattern...", "action")
            time.sleep(2)  # Analysis delay
            log_to_dashboard("🔧 Preparing graceful service restart...", "action")
            time.sleep(4)  # Restart preparation
            print("[Twin] Action: Triggering Service Restart...")
            log_to_dashboard("⚡ Restarting service to clear memory...", "action")
            requests.post(f"{WEB_APP_URL}/control", json={"action": "restart_service"})

        elif anomaly == "DB_LATENCY_HIGH":
            log_to_dashboard("⏳ Analyzing database query patterns...", "action")
            time.sleep(2)  # Analysis delay
            log_to_dashboard("🔧 Preparing database optimization...", "action")
            time.sleep(3)  # Optimization preparation
            print("[Twin] Action: Optimizing Database...")
            log_to_dashboard("⚡ Optimizing DB: Clearing cache, rebuilding indexes...", "action")
            requests.post(f"{WEB_APP_URL}/control", json={"action": "optimize_db"})

def run_digital_twin():
    print("Starting Digital Twin Monitor...")
    log_to_dashboard("Digital Twin Monitor Online", "info")
    print("Waiting for Web App to come online...")
    
    while True:
        telemetry = get_telemetry()
        
        if telemetry:
            anomalies = analyze_and_predict(telemetry)
            self_healing_engine(anomalies)
        else:
            print("[Twin] Connection lost to Web App...")
            
        time.sleep(3) # Feedback loop interval

if __name__ == "__main__":
    run_digital_twin()
