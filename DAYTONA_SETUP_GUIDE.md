# Daytona Container Registry Setup Guide

## Current Status

✅ **Daytona API Key Configured:** `DAYTONA_API_KEY` is set in `.env`
⚠️ **Disk Quota Exceeded:** 30GB limit reached, need to archive old sandboxes
❓ **Container Registries:** Not yet configured

## Why Add Container Registries?

Container registries let you:
- Pull custom Docker images for your sandboxes
- Use pre-built environments (e.g., with COBOL compilers installed)
- Speed up sandbox creation (no need to install dependencies each time)
- Use private images from your Docker Hub account

## Option 1: Add via Daytona Web UI (Recommended)

### Step 1: Access Daytona Dashboard
1. Go to: https://app.daytona.io/dashboard
2. Navigate to: **Settings** → **Container Registries**
3. Click: **"Add Registry"**

### Step 2: Configure Docker Hub

Fill in the form:

| Field | Value | Notes |
|-------|-------|-------|
| **Name** | `Docker Hub` | Display name |
| **URL** | `https://index.docker.io/v1/` | Docker Hub registry URL |
| **Username** | Your Docker Hub username | Required for private images |
| **Password** | Docker Hub access token | Create at hub.docker.com/settings/security |
| **Project** | (leave empty) | Optional namespace |

### Step 3: Test the Connection

After adding, you can test by creating a sandbox with a custom image:

```python
from daytona_sdk import Daytona, DaytonaConfig
import os

config = DaytonaConfig(
    api_key=os.getenv("DAYTONA_API_KEY"),
    api_url="https://app.daytona.io/api"
)
daytona = Daytona(config=config)

# Create sandbox with custom image from Docker Hub
sandbox = daytona.create(
    image="python:3.11-slim"  # Now pulls from Docker Hub
)
```

## Option 2: Other Popular Registries

### Google Container Registry (GCR)
- **URL:** `https://gcr.io`
- **Username:** `_json_key`
- **Password:** Contents of GCP service account JSON key

### Amazon ECR
- **URL:** `https://<account-id>.dkr.ecr.<region>.amazonaws.com`
- **Username:** `AWS`
- **Password:** ECR authorization token (generated via AWS CLI)

### GitHub Container Registry (GHCR)
- **URL:** `https://ghcr.io`
- **Username:** Your GitHub username
- **Password:** GitHub Personal Access Token with `read:packages` scope

### Private Registry
- **URL:** Your registry URL (e.g., `https://registry.mycompany.com`)
- **Username:** Registry username
- **Password:** Registry password/token

## Option 3: Use Public Images (No Setup Needed)

If you don't need private images, you can use public Docker images without adding a registry:

```python
# These work without registry configuration
sandbox = daytona.create(image="python:3.11")
sandbox = daytona.create(image="ubuntu:22.04")
sandbox = daytona.create(image="node:18")
```

## Useful Custom Images for PitStop

### 1. Python with COBOL Support
```dockerfile
FROM python:3.11-slim

# Install GnuCOBOL for legacy code testing
RUN apt-get update && \
    apt-get install -y gnucobol && \
    apt-get clean

# Install Python dependencies
RUN pip install --no-cache-dir \
    openai \
    anthropic \
    google-generativeai
```

Build and push:
```bash
docker build -t yourusername/pitstop-cobol:latest .
docker push yourusername/pitstop-cobol:latest
```

Then use in Daytona:
```python
sandbox = daytona.create(image="yourusername/pitstop-cobol:latest")
```

### 2. Full Migration Environment
```dockerfile
FROM python:3.11

# Install system dependencies
RUN apt-get update && \
    apt-get install -y \
    gnucobol \
    git \
    curl \
    && apt-get clean

# Install PitStop dependencies
WORKDIR /workspace
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Pre-install AI provider packages
RUN pip install --no-cache-dir \
    openai==2.5.0 \
    anthropic==0.71.0 \
    google-generativeai==0.8.5
```

## Current Daytona Usage in PitStop

### Where Daytona is Used:

1. **Parallel Deployment** (`src/pitstop/agents/parallel.py`)
   - Creates 2 sandboxes (legacy + modern)
   - Deploys COBOL to legacy sandbox
   - Deploys Python to modern sandbox

2. **Differential Testing** (`src/pitstop/agents/parallel.py`)
   - Runs same test in both sandboxes
   - Compares outputs for equivalence

3. **Tool Execution** (`src/pitstop/tools/builtin_tools.py`)
   - File operations (read, write, list)
   - Code execution (execute_code tool)
   - Code search

### Current Limitation:

```
ERROR: Total disk limit exceeded. Maximum allowed: 30GiB.
Consider archiving your unused Sandboxes to free up available storage.
```

**Solution:** Go to https://app.daytona.io/dashboard/sandboxes and delete/archive old sandboxes.

## Testing Your Setup

After adding a container registry, test it:

```python
# test_daytona_registry.py
import os
from dotenv import load_dotenv
from daytona_sdk import Daytona, DaytonaConfig

load_dotenv()

config = DaytonaConfig(
    api_key=os.getenv("DAYTONA_API_KEY"),
    api_url=os.getenv("DAYTONA_API_URL", "https://app.daytona.io/api")
)
daytona = Daytona(config=config)

print("Creating sandbox with custom image...")
sandbox = daytona.create(image="python:3.11-slim")

print(f"Sandbox created: {sandbox.id}")
print("Testing Python version...")

result = sandbox.process.code_run("import sys; print(sys.version)")
print(f"Python version: {result.result}")

print("Cleaning up...")
daytona.delete(sandbox.id)
print("Done!")
```

Run:
```bash
python test_daytona_registry.py
```

## Quick Wins

### 1. Archive Old Sandboxes (Priority)
https://app.daytona.io/dashboard/sandboxes
- Delete unused sandboxes to free up 30GB quota

### 2. Add Docker Hub Registry (Optional)
https://app.daytona.io/dashboard/registries
- Only needed if you want to use private images

### 3. Continue with Mock Mode (Current)
- AI providers work fine without Daytona
- Only sandbox execution is affected
- Can still develop and test locally

## Summary

| Feature | Status | Action Needed |
|---------|--------|---------------|
| Daytona API Key | ✅ Configured | None |
| AI Providers (OpenAI, Anthropic, Gemini) | ✅ Working | None |
| Container Registries | ❌ Not configured | Optional - add via web UI |
| Sandbox Quota | ⚠️ Exceeded (30GB) | Archive old sandboxes |
| Mock Fallback | ✅ Working | None (good for development) |

## Next Steps

**Immediate:**
1. Archive old sandboxes at https://app.daytona.io/dashboard/sandboxes
2. Test sandbox creation again

**Optional:**
1. Add Docker Hub registry via web UI
2. Create custom image with COBOL support
3. Update PitStop to use custom image

**No Action Needed:**
- Real AI is working perfectly ✅
- Can continue development in mock mode ✅
- Container registries only needed for custom images ✅

---

**Questions?**
- Daytona Docs: https://docs.daytona.io/
- Daytona Dashboard: https://app.daytona.io/dashboard
- PitStop AI Status: All 3 providers working with real APIs ✅
