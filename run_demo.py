import subprocess
import time
import sys
import os
import webbrowser

def start_process(script_path):
    # Use sys.executable to ensure we use the same python interpreter
    return subprocess.Popen([sys.executable, script_path], cwd=os.path.dirname(script_path))

def main():
    print("=== Digital Twin Self-Healing Demo ===")
    
    # Paths
    base_dir = os.path.dirname(os.path.abspath(__file__))
    app_script = os.path.join(base_dir, "app", "main.py")
    twin_script = os.path.join(base_dir, "twin", "main.py")

    # 1. Start Web App
    print(">>> Launching Web Application...")
    app_process = start_process(app_script)
    time.sleep(2) # Wait for startup

    # 2. Start Digital Twin
    print(">>> Launching Digital Twin Monitor...")
    twin_process = start_process(twin_script)
    time.sleep(2)

    print("\n=== System Running ===")
    print("Opening ShopStream Store...")
    webbrowser.open("http://localhost:5000")
    
    print("Opening Digital Twin Monitor...")
    webbrowser.open("http://localhost:5000/dashboard")
    
    print("Press Ctrl+C to stop the demo.")
    print("The Digital Twin is now monitoring the Web App.")
    print("You can inject faults via the Store page.")

    try:
        while True:
            time.sleep(1)

    except KeyboardInterrupt:
        pass
    finally:
        print("\nShutting down...")
        app_process.terminate()
        twin_process.terminate()
        print("Demo finished.")

if __name__ == "__main__":
    main()