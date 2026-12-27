from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from typing Any, Dict, List

import asyncio
import os
import httpx

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

# Rest of your imports and setup code

@asynccontextmanager
async def lifespan(_: FastAPI):
    await asyncio.create_task(auto_poller_loop())
    try:
        yield
    finally:
        task.cancel()

app = FastAPI(title="NEPSE Hub Auto-Poller API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET"],
    allow_headers=["*"],
)

@app.get("/")
def read_root():
    return FileResponse("index.html")

# Keep the rest of your existing endpoints below
