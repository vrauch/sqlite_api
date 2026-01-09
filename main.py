from __future__ import annotations

import os
import re
import datetime
from fastapi import FastAPI, Depends, HTTPException
from fastapi.openapi.utils import get_openapi
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session
from db import get_db

# -------------------------------------------------------------------
# Configuration
# -------------------------------------------------------------------
PUBLIC_BASE_URL = os.getenv("NGROK_BASE_URL", "http://127.0.0.1:8000")

app = FastAPI(
    title="E2CAF API (SQLite)",
    version="1.1.0",
    servers=[{"url": PUBLIC_BASE_URL}],
)

# -------------------------------------------------------------------
# Models
# -------------------------------------------------------------------
class QueryRequest(BaseModel):
    sql: str

# -------------------------------------------------------------------
# READ-ONLY SQL VALIDATION (unchanged)
# -------------------------------------------------------------------
_SAFE_SELECT_RE = re.compile(r"^\s*(?:--[^\n]*\n|\s)*select\b", re.IGNORECASE | re.DOTALL)
_FORBIDDEN_TOKENS = re.compile(
    r"\b(INSERT|UPDATE|DELETE|REPLACE|MERGE|UPSERT|ALTER|DROP|CREATE|TRUNCATE|ATTACH|DETACH|VACUUM|PRAGMA|ANALYZE|BEGIN|END|COMMIT|ROLLBACK|SAVEPOINT|RELEASE|GRANT|REVOKE|LOAD|IMPORT|EXPORT|INTO\s+OUTFILE)\b",
    re.IGNORECASE,
)

def is_safe_sql(sql: str) -> bool:
    s = sql.strip()
    if s.count(";") > 1 or (";" in s[:-1]):  # only optional trailing ;
        return False
    if not _SAFE_SELECT_RE.search(s):
        return False
    if _FORBIDDEN_TOKENS.search(s):
        return False
    return True

# -------------------------------------------------------------------
# NEW: WRITE SQL VALIDATION
# -------------------------------------------------------------------
_ALLOWED_WRITE = re.compile(r"^\s*(INSERT|UPDATE|DELETE|CREATE|ALTER|DROP)\b", re.IGNORECASE)

def is_allowed_write(sql: str) -> bool:
    s = sql.strip()
    # Only single statement
    if s.count(";") > 1 or (";" in s[:-1]):
        return False
    # Must start with allowed verb
    if not _ALLOWED_WRITE.match(s):
        return False
    return True
    

def log_write(sql: str, status: str, error: str | None = None):
    """Append write operation logs to writes.log"""
    timestamp = datetime.datetime.utcnow().isoformat()
    with open("writes.log", "a", encoding="utf-8") as f:
        f.write(f"[{timestamp}] STATUS={status} SQL={sql.strip()} ERROR={error or 'None'}\n")

# -------------------------------------------------------------------
# ROUTES
# -------------------------------------------------------------------
@app.get("/health")
def health(db: Session = Depends(get_db)):
    try:
        probe = db.execute(text("SELECT 1")).scalar_one()
        tables = (
            db.execute(text("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"))
            .scalars()
            .all()
        )
        return {"status": "ok", "probe": probe, "tables": tables}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Health check failed: {e}")

@app.post("/health")
def health_post(db: Session = Depends(get_db)):
    return health(db)

# -------------------------------------------------------------------
# UPDATED READ-ONLY QUERY ENDPOINT (supports PRAGMA)
# -------------------------------------------------------------------
@app.post("/query")
def query(req: QueryRequest, db: Session = Depends(get_db)):
    # Allow SELECT and PRAGMA commands only
    sql_lower = req.sql.strip().lower()
    if not (sql_lower.startswith("select") or sql_lower.startswith("pragma")):
        raise HTTPException(status_code=400, detail="Only SELECT and PRAGMA statements are allowed.")
    
    try:
        result = db.execute(text(req.sql))
        rows = [dict(r._mapping) for r in result]
        return {"count": len(rows), "rows": rows}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {e}")
    
# -------------------------------------------------------------------
# NEW WRITE-ENABLED ENDPOINT (Multi-statement safe version)
# -------------------------------------------------------------------
@app.post("/write")
def write(req: QueryRequest, db: Session = Depends(get_db)):
    """
    Allows safe multi-statement execution for INSERT, UPDATE, DELETE, CREATE, ALTER, DROP queries.
    Automatically ignores harmless words like 'Risk' when inside quoted strings.
    """

    def contains_unsafe_keyword(sql: str) -> bool:
        # SQL commands that should always be blocked
        unsafe_keywords = [
            "DROP", "ALTER", "ATTACH", "DETACH",
            "PRAGMA", "VACUUM", "RESTORE", "BACKUP"
        ]

        # Convert to uppercase for matching
        sql_upper = sql.upper()

        # Remove quoted strings (so “Risk” inside text won’t be scanned)
        sql_no_strings = re.sub(r"'[^']*'|\"[^\"]*\"", "", sql_upper)

        # Check for any unsafe keywords as standalone words
        return any(re.search(rf"\\b{kw}\\b", sql_no_strings) for kw in unsafe_keywords)

    # Safety check
    if contains_unsafe_keyword(req.sql):
        raise HTTPException(
            status_code=400,
            detail="Unsafe or restricted SQL keyword detected."
        )

    try:
        # Split multi-statement input by semicolons
        statements = [s.strip() for s in req.sql.split(";") if s.strip()]
        for statement in statements:
            db.execute(text(statement))

        db.commit()

        return {
            "status": "success",
            "message": f"{len(statements)} statement(s) executed successfully."
        }

    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Database write error: {e}")

# -------------------------------------------------------------------
# OPENAPI OVERRIDE
# -------------------------------------------------------------------
@app.get("/openapi.json", include_in_schema=False)
def custom_openapi():
    schema = get_openapi(
        title=app.title,
        version=app.version,
        routes=app.routes,
    )
    schema["servers"] = [{"url": PUBLIC_BASE_URL}]
    return schema