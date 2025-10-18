#!/usr/bin/env python3
"""
Add Docker Hub container registry to Daytona.
"""

import os
import requests
from dotenv import load_dotenv

load_dotenv()

def add_container_registry():
    """Add Docker Hub as a container registry."""

    api_key = os.getenv("DAYTONA_API_KEY")
    api_url = os.getenv("DAYTONA_API_URL", "https://app.daytona.io/api")

    if not api_key:
        print("ERROR: DAYTONA_API_KEY not set")
        return

    print("=" * 70)
    print("ADDING DOCKER HUB CONTAINER REGISTRY TO DAYTONA")
    print("=" * 70)

    # Prompt for Docker Hub credentials
    print("\nDocker Hub Credentials:")
    docker_username = input("Docker Hub Username: ").strip()
    docker_password = input("Docker Hub Password/Token: ").strip()

    if not docker_username or not docker_password:
        print("\n[ERROR] Username and password are required")
        return

    # Try different API endpoints that might exist
    endpoints = [
        f"{api_url}/container-registry",
        f"{api_url}/registries",
        f"{api_url}/v1/container-registry",
        f"{api_url}/v1/registries",
    ]

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    registry_data = {
        "name": "Docker Hub",
        "url": "https://index.docker.io/v1/",
        "username": docker_username,
        "password": docker_password,
        "project": "",  # Optional, can be empty for Docker Hub
    }

    print("\n[INFO] Attempting to add registry...")

    for endpoint in endpoints:
        print(f"\n[TRY] POST {endpoint}")
        try:
            response = requests.post(
                endpoint,
                headers=headers,
                json=registry_data,
                timeout=10
            )

            print(f"[RESPONSE] Status: {response.status_code}")

            if response.status_code in [200, 201]:
                print(f"[SUCCESS] Registry added!")
                print(f"Response: {response.json()}")
                return
            elif response.status_code == 404:
                print(f"[NOT FOUND] Endpoint doesn't exist")
            else:
                print(f"[ERROR] {response.text}")
        except Exception as e:
            print(f"[ERROR] {str(e)}")

    print("\n" + "=" * 70)
    print("COULD NOT FIND REGISTRY API ENDPOINT")
    print("=" * 70)
    print("\nThis feature might need to be configured via the Daytona web UI:")
    print("https://app.daytona.io/dashboard/registries")
    print("\nAlternatively, check Daytona API documentation:")
    print("https://docs.daytona.io/")

if __name__ == "__main__":
    add_container_registry()
