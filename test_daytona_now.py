#!/usr/bin/env python3
"""
Test Daytona sandbox creation after clearing quota.
"""

import os
from dotenv import load_dotenv
from daytona_sdk import Daytona, DaytonaConfig

load_dotenv()

def test_daytona():
    print("=" * 70)
    print("TESTING DAYTONA SANDBOX CREATION")
    print("=" * 70)

    api_key = os.getenv("DAYTONA_API_KEY")
    api_url = os.getenv("DAYTONA_API_URL", "https://app.daytona.io/api")

    if not api_key:
        print("\n[ERROR] DAYTONA_API_KEY not set")
        return

    print(f"\n[INFO] API URL: {api_url}")
    print(f"[INFO] API Key: {api_key[:20]}...")

    # Initialize client
    config = DaytonaConfig(api_key=api_key, api_url=api_url)
    daytona = Daytona(config=config)

    print("\n[STEP 1] Creating sandbox...")
    try:
        sandbox = daytona.create()
        print(f"[SUCCESS] Sandbox created: {sandbox.id}")

        print("\n[STEP 2] Testing file operations...")
        # Create a temp file to upload
        import tempfile
        test_content = "Hello from Daytona!"
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.txt') as f:
            f.write(test_content)
            temp_path = f.name

        sandbox.fs.upload_file(temp_path, "/workspace/test.txt")
        print("[OK] File uploaded")
        os.unlink(temp_path)

        content = sandbox.fs.download_file("/workspace/test.txt")
        print(f"[OK] File read: {content}")

        print("\n[STEP 3] Testing code execution...")
        code = """
import sys
print(f"Python {sys.version}")
print("Daytona sandbox is working!")
"""
        result = sandbox.process.code_run(code)
        print(f"[OK] Exit code: {result.exit_code}")
        print(f"[OK] Output:\n{result.result}")

        print("\n[STEP 4] Listing files...")
        files = sandbox.fs.list_files("/workspace")
        print(f"[OK] Found {len(files)} files/directories")

        print("\n[STEP 5] Cleaning up...")
        sandbox.delete()
        print(f"[OK] Sandbox deleted: {sandbox.id}")

        print("\n" + "=" * 70)
        print("[SUCCESS] ALL DAYTONA TESTS PASSED!")
        print("=" * 70)
        print("\nDaytona is now working and ready for PitStop!")

        return True

    except Exception as e:
        print(f"\n[ERROR] {str(e)}")
        print("\nFull error details:")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_daytona()
    exit(0 if success else 1)
