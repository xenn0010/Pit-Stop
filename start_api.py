#!/usr/bin/env python3
import os
import sys

os.environ["DEV_MODE"] = "true"

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "pitstop.api.app:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )
