# Digital Twin Self-Healing Web Application

This project demonstrates a **Digital Twin-based self-healing architecture** for web applications. It simulates a web system that is continuously monitored by a "Digital Twin," which detects anomalies and automatically triggers recovery actions.

## Architecture

1.  **Web Application Layer**: A Flask app simulating a real-world service. It exposes:
    *   `/`: Main application.
    *   `/metrics`: Telemetry data (CPU, Memory, Connections).
    *   `/control`: Actuator endpoints for the Twin to modify the system.
2.  **Digital Twin**: A Python process that:
    *   **Monitors** the app via `/metrics`.
    *   **Detects Anomalies** (e.g., CPU > 80%, Memory Leaks).
    *   **Heals** the system via `/control` (e.g., Scaling up, Restarting).

## Project Structure

*   `app/main.py`: The simulated web application.
*   `twin/main.py`: The Digital Twin monitor and healer.
*   `run_demo.py`: A CLI tool to run the demo and inject faults.

## How to Run

1.  **Install Dependencies**:
    ```bash
    pip install -r requirements.txt
    ```

2.  **Run the Demo**:
    ```bash
    python run_demo.py
    ```

3.  **Interact**:
    *   Choose **Option 1** to simulate a **Traffic Spike**. Watch the Twin detect high CPU and "Scale Up" the workers.
    *   Choose **Option 2** to simulate a **Memory Leak**. Watch the Twin detect the leak and "Restart" the service.
