#!/usr/bin/env python3
"""
Simple Daytona test - just create sandbox and run code.
"""

import os
from dotenv import load_dotenv
from daytona_sdk import Daytona, DaytonaConfig

load_dotenv()

print("=" * 70)
print("DAYTONA SANDBOX TEST")
print("=" * 70)

api_key = os.getenv("DAYTONA_API_KEY")
api_url = os.getenv("DAYTONA_API_URL", "https://app.daytona.io/api")

config = DaytonaConfig(api_key=api_key, api_url=api_url)
daytona = Daytona(config=config)

print("\n[1/4] Creating sandbox...")
sandbox = daytona.create()
print(f"[OK] Sandbox created: {sandbox.id}")

print("\n[2/4] Running Python code...")
code = """
import sys
import os
print(f"Python version: {sys.version}")
print("Hello from Daytona sandbox!")

# Show current directory
cwd = os.getcwd()
print(f"Current directory: {cwd}")

# Test file creation in current directory
with open('test.txt', 'w') as f:
    f.write('Created from within sandbox')

print("File created successfully!")

# List files
files = os.listdir('.')
print(f"Files in current directory: {files}")
"""

result = sandbox.process.code_run(code)
print(f"[OK] Exit code: {result.exit_code}")
print(f"\nOutput:\n{result.result}")

print("\n[3/4] Listing files in home directory...")
files = sandbox.fs.list_files(".")
print(f"[OK] Found {len(files)} items:")
for f in files[:10]:  # Show first 10
    print(f"  - {f.name} ({'dir' if f.is_dir else 'file'})")

print("\n[4/4] Cleaning up...")
sandbox.delete()
print(f"[OK] Sandbox deleted")

print("\n" + "=" * 70)
print("[SUCCESS] DAYTONA IS WORKING!")
print("=" * 70)
print("\nYou can now use Daytona sandboxes in PitStop!")
