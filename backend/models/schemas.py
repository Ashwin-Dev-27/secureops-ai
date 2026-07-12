"""
Pydantic schemas for SecureOps AI API.
"""

from __future__ import annotations
from pydantic import BaseModel, Field
from typing import Literal, Optional
from datetime import datetime
import uuid


# ── Severity ───────────────────────────────────────────────────────────────────
SeverityLevel = Literal["critical", "high", "medium", "low", "info"]


# ── Vulnerability ──────────────────────────────────────────────────────────────
class Vulnerability(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4())[:8])
    title: str
    description: str
    severity: SeverityLevel
    category: str  # e.g. "SQL Injection", "XSS", "SSRF"
    line_start: Optional[int] = None
    line_end: Optional[int] = None
    code_snippet: Optional[str] = None
    cve_id: Optional[str] = None
    remediation_hint: str
    confidence: float = Field(ge=0.0, le=1.0)
    detected_at: datetime = Field(default_factory=datetime.utcnow)


# ── Severity Summary ───────────────────────────────────────────────────────────
class SeveritySummary(BaseModel):
    critical: int = 0
    high: int = 0
    medium: int = 0
    low: int = 0
    info: int = 0
    total: int = 0
    risk_score: float = Field(ge=0.0, le=100.0, default=0.0)


# ── Scan ───────────────────────────────────────────────────────────────────────
class ScanRequest(BaseModel):
    code: str = Field(..., description="Source code to scan")
    language: str = Field(default="python", description="Programming language")
    context: Optional[str] = Field(None, description="Additional context (e.g. file path, repo name)")

    model_config = {"json_schema_extra": {"example": {
        "code": "query = f\"SELECT * FROM users WHERE id = {user_id}\"",
        "language": "python",
        "context": "app/database/users.py",
    }}}


class ScanAnalysis(BaseModel):
    scan_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    vulnerabilities: list[Vulnerability]
    severity_summary: SeveritySummary
    model_used: str
    tokens_used: int
    scanned_at: datetime = Field(default_factory=datetime.utcnow)


class ScanResponse(BaseModel):
    scan_id: str
    vulnerabilities: list[Vulnerability]
    severity_summary: SeveritySummary
    model_used: str
    tokens_used: int


# ── Fix ────────────────────────────────────────────────────────────────────────
class FixRequest(BaseModel):
    vuln_id: str
    original_code: str
    vulnerability_description: str
    language: str = "python"
    severity: SeverityLevel = "high"


class FixResponse(BaseModel):
    vuln_id: str
    original_code: str
    fixed_code: str
    explanation: str
    diff: str
    model_used: str
    tokens_used: int
    generated_at: datetime = Field(default_factory=datetime.utcnow)


# ── Chat ───────────────────────────────────────────────────────────────────────
class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class ChatRequest(BaseModel):
    message: str
    history: list[ChatMessage] = Field(default_factory=list)
    code_context: Optional[str] = None


class ChatResponse(BaseModel):
    reply: str
    model_used: str
    tokens_used: int


# ── Container Scan ─────────────────────────────────────────────────────────────
class ContainerScanRequest(BaseModel):
    target: str = Field(..., description="Image name, filesystem path, or Dockerfile path")
    scan_type: Literal["image", "filesystem", "dockerfile"] = Field(
        default="image",
        description="Type of scan to perform",
    )

    model_config = {"json_schema_extra": {"example": {
        "target": "node:20-alpine",
        "scan_type": "image",
    }}}


class TrivyVulnerability(BaseModel):
    id: str
    severity: SeverityLevel
    title: str
    pkg_name: str
    installed_version: str
    fixed_version: str
    target: str


class ContainerScanResponse(BaseModel):
    scan_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    scan_type: str
    target: str
    total_vulns: int
    critical: int
    high: int
    medium: int
    low: int
    unknown: int
    vulnerabilities: list[TrivyVulnerability]
    error: Optional[str] = None
    scanned_at: datetime = Field(default_factory=datetime.utcnow)


# ── Health ─────────────────────────────────────────────────────────────────────
class HealthResponse(BaseModel):
    status: Literal["ok", "degraded", "error"]
    gpu_available: bool
    model_router: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
