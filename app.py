import os, time, secrets, threading, uuid
from collections import deque
from typing import Literal
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

APP_TOKEN = os.environ["CART3R_APP_TOKEN"]
EA_TOKEN = os.environ["CART3R_EA_TOKEN"]
app = FastAPI(title="CART3R MT5 Bridge")
lock = threading.Lock()
commands = deque()
reports = []
kill_latched = False
paused = True
last_seen = None

class CommandIn(BaseModel):
    action: Literal["PAUSE","RESUME","KILL","CLOSE_ALL","BUY","SELL"]
    symbol: str = ""
    volume: float = Field(default=0, ge=0, le=100)
    sl_points: int = Field(default=0, ge=0, le=1000000)
    tp_points: int = Field(default=0, ge=0, le=1000000)

class ReportIn(BaseModel):
    command_id: str
    status: str
    message: str = ""

def auth(token, expected):
    if not token or not secrets.compare_digest(token, expected):
        raise HTTPException(401, "Unauthorized")

@app.get("/health")
def health():
    return {"ok": True}

@app.get("/api/status")
def api_status(authorization: str = Header(default="")):
    auth(authorization.removeprefix("Bearer "), APP_TOKEN)
    return {"paused": paused, "kill_latched": kill_latched,
            "ea_last_seen": last_seen, "recent_reports": list(reports)[-20:]}

@app.post("/api/command")
def api_command(cmd: CommandIn, authorization: str = Header(default="")):
    global paused, kill_latched
    auth(authorization.removeprefix("Bearer "), APP_TOKEN)
    with lock:
        if cmd.action == "RESUME" and kill_latched:
            raise HTTPException(409, "Kill switch latched; admin reset required")
        if cmd.action in ("BUY","SELL") and (paused or kill_latched):
            raise HTTPException(409, "Trading is paused or killed")
        if cmd.action == "KILL":
            kill_latched, paused = True, True
        elif cmd.action == "PAUSE":
            paused = True
        elif cmd.action == "RESUME":
            paused = False
        item = cmd.model_dump()
        item["id"] = uuid.uuid4().hex
        item["created_at"] = time.time()
        commands.append(item)
        return {"accepted": True, "command_id": item["id"]}

@app.get("/ea/next")
def ea_next(authorization: str = Header(default="")):
    global last_seen
    auth(authorization.removeprefix("Bearer "), EA_TOKEN)
    with lock:
        last_seen = time.time()
        if commands:
            return commands.popleft()
        return {}

@app.post("/ea/report")
def ea_report(report: ReportIn, authorization: str = Header(default="")):
    auth(authorization.removeprefix("Bearer "), EA_TOKEN)
    with lock:
        reports.append({"time": time.time(), **report.model_dump()})
        while len(reports) > 100:
            reports.pop(0)
    return {"ok": True}
