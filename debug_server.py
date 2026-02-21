import os
import sys
import subprocess
from notion_client import Client

def check_env():
    print("--- ENV CHECK ---")
    keys = [
        "NOTION_API_KEY_IDEEN", "NOTION_PAGE_IDEEN",
        "NOTION_API_KEY_MITTEILUNGEN", "NOTION_PAGE_MITTEILUNGEN",
        "DATABASE_URL"
    ]
    for k in keys:
        val = os.getenv(k)
        if val:
            print(f"{k}: FOUND (Length: {len(val)})")
        else:
            print(f"{k}: MISSING")

def check_docker():
    print("\n--- DOCKER CHECK ---")
    try:
        # Check standard socket location
        if os.path.exists("/var/run/docker.sock"):
            print("Socket /var/run/docker.sock exists.")
        else:
            print("Socket /var/run/docker.sock MISSING.")
        
        # Check socket access
        if os.access("/var/run/docker.sock", os.R_OK | os.W_OK):
            print("Socket R/W access: OK")
        else:
            print("Socket R/W access: DENIED")

        # Try listing containers
        res = subprocess.run(["docker", "ps", "--format", "{{.Names}}"], capture_output=True, text=True)
        if res.returncode == 0:
            print("Docker PS success. Containers found:")
            print(res.stdout)
        else:
            print(f"Docker PS failed: {res.stderr}")
    except Exception as e:
        print(f"Docker check error: {e}")

if __name__ == "__main__":
    check_env()
    check_docker()
