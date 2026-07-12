"""
SecureOps AI — FastAPI Application Entry Point
AMD Developer Hackathon: ACT II | Track 3 Unicorn
"""

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
from loguru import logger
import asyncio
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

from backend.models.schemas import (
    ScanRequest, ScanResponse,
    FixRequest, FixResponse,
    ChatRequest, ChatResponse,
    ContainerScanRequest, ContainerScanResponse,
    TrivyVulnerability,
    HealthResponse,
)
from backend.agents.analyzer import VulnerabilityAnalyzer
from backend.agents.fixer import FixGenerator
from backend.agents.router import ModelRouter
from backend.scanners.code_scanner import CodeScanner
from backend.scanners.container_scanner import ContainerScanner

# ── Limits ─────────────────────────────────────────────────────────────────────
MAX_CODE_LENGTH = 50_000   # 50KB max code input
MAX_CHAT_LENGTH = 5_000    # 5KB max chat message
MAX_HISTORY_TURNS = 20     # max conversation history turns

# ── App Init ──────────────────────────────────────────────────────────────────
app = FastAPI(
    title="SecureOps AI",
    description="AI-powered DevSecOps Copilot running on AMD GPUs via ROCm + Fireworks AI",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Agent singletons ──────────────────────────────────────────────────────────
router = ModelRouter()
analyzer = VulnerabilityAnalyzer(router)
fixer = FixGenerator(router)
code_scanner = CodeScanner()
container_scanner = ContainerScanner()

# ── WebSocket connection manager ───────────────────────────────────────────────
class ConnectionManager:
    def __init__(self):
        self.active: list[WebSocket] = []

    async def connect(self, ws: WebSocket):
        await ws.accept()
        self.active.append(ws)

    def disconnect(self, ws: WebSocket):
        self.active.remove(ws)

    async def broadcast(self, data: dict):
        for ws in self.active:
            try:
                await ws.send_json(data)
            except Exception:
                pass

manager = ConnectionManager()

# ── Routes ────────────────────────────────────────────────────────────────────

@app.get("/health", response_model=HealthResponse, tags=["System"])
async def health():
    """Health check endpoint."""
    return HealthResponse(
        status="ok",
        gpu_available=os.environ.get("AMD_GPU_ENABLED", "false").lower() == "true",
        model_router=router.primary_model,
    )


@app.post("/api/scan", response_model=ScanResponse, tags=["Security"])
async def scan_code(req: ScanRequest):
    """
    Scan a code snippet or repository for vulnerabilities.
    Returns AI-analyzed threats with severity scores.
    """
    # Input validation
    if not req.code or not req.code.strip():
        raise HTTPException(status_code=400, detail="Code cannot be empty")
    if len(req.code) > MAX_CODE_LENGTH:
        raise HTTPException(status_code=400, detail=f"Code exceeds maximum length of {MAX_CODE_LENGTH} characters")
    if req.language not in ['python', 'javascript', 'typescript', 'sql', 'java', 'go', 'rust', 'php']:
        logger.warning(f"Unsupported language requested: {req.language}")

    logger.info(f"Scan request: {len(req.code)} chars, lang={req.language}")

    try:
        # Step 1: Static scan (Semgrep rules)
        raw_findings = await code_scanner.scan(req.code, req.language)

        # Step 2: AI analysis via Fireworks AI (Gemma 3)
        analysis = await analyzer.analyze(
            code=req.code,
            language=req.language,
            raw_findings=raw_findings,
            context=req.context,
        )

        # Step 3: Broadcast to WebSocket listeners (live feed)
        await manager.broadcast({
            "type": "new_scan",
            "data": analysis.model_dump(),
        })

        logger.success(f"Scan complete: {len(analysis.vulnerabilities)} vulnerabilities found")
        return ScanResponse(
            scan_id=analysis.scan_id,
            vulnerabilities=analysis.vulnerabilities,
            severity_summary=analysis.severity_summary,
            model_used=analysis.model_used,
            tokens_used=analysis.tokens_used,
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Scan failed: {e}")
        raise HTTPException(status_code=500, detail=f"Scan failed: {str(e)}")


@app.post("/api/scan-container", response_model=ContainerScanResponse, tags=["Security"])
async def scan_container(req: ContainerScanRequest):
    """
    Scan a container image, filesystem, or Dockerfile for vulnerabilities using Trivy.
    Returns CVE findings with severity breakdown.
    """
    if not req.target or not req.target.strip():
        raise HTTPException(status_code=400, detail="Target cannot be empty")
    if len(req.target) > 500:
        raise HTTPException(status_code=400, detail="Target path/name too long")

    logger.info(f"Container scan request: type={req.scan_type}, target={req.target}")

    try:
        if req.scan_type == "image":
            result = await container_scanner.scan_image(req.target)
        elif req.scan_type == "filesystem":
            result = await container_scanner.scan_filesystem(req.target)
        elif req.scan_type == "dockerfile":
            result = await container_scanner.scan_dockerfile(req.target)
        else:
            return ContainerScanResponse(
                scan_type=req.scan_type,
                target=req.target,
                total_vulns=0,
                critical=0, high=0, medium=0, low=0, unknown=0,
                vulnerabilities=[],
                error=f"Unknown scan type: {req.scan_type}",
            )

        await manager.broadcast({
            "type": "container_scan",
            "data": {
                "scan_type": result.scan_type,
                "target": result.target,
                "total_vulns": result.total_vulns,
                "critical": result.critical,
                "high": result.high,
            },
        })

        logger.success(f"Container scan complete: {result.total_vulns} vulns found")
        return ContainerScanResponse(
            scan_type=result.scan_type,
            target=result.target,
            total_vulns=result.total_vulns,
            critical=result.critical,
            high=result.high,
            medium=result.medium,
            low=result.low,
            unknown=result.unknown,
            vulnerabilities=[
                TrivyVulnerability(
                    id=v.id,
                    severity=v.severity,
                    title=v.title,
                    pkg_name=v.pkg_name,
                    installed_version=v.installed_version,
                    fixed_version=v.fixed_version,
                    target=v.target,
                )
                for v in result.vulns
            ],
            error=result.error,
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Container scan failed: {e}")
        raise HTTPException(status_code=500, detail=f"Container scan failed: {str(e)}")


@app.post("/api/fix", response_model=FixResponse, tags=["Security"])
async def generate_fix(req: FixRequest):
    """
    Generate an AI-powered fix for a specific vulnerability.
    Returns patched code with explanation.
    """
    if not req.original_code or not req.original_code.strip():
        raise HTTPException(status_code=400, detail="Original code cannot be empty")
    if not req.vulnerability_description or not req.vulnerability_description.strip():
        raise HTTPException(status_code=400, detail="Vulnerability description cannot be empty")
    if len(req.original_code) > MAX_CODE_LENGTH:
        raise HTTPException(status_code=400, detail=f"Code exceeds maximum length of {MAX_CODE_LENGTH} characters")

    logger.info(f"Fix request for vulnerability: {req.vuln_id}")

    try:
        fix = await fixer.generate_fix(
            code=req.original_code,
            vulnerability=req.vulnerability_description,
            language=req.language,
            severity=req.severity,
        )

        await manager.broadcast({
            "type": "fix_generated",
            "data": fix.model_dump(),
        })

        return fix
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Fix generation failed: {e}")
        raise HTTPException(status_code=500, detail=f"Fix generation failed: {str(e)}")


@app.post("/api/chat", response_model=ChatResponse, tags=["Copilot"])
async def chat(req: ChatRequest):
    """
    AI Copilot chat — ask questions about your codebase security.
    """
    if not req.message or not req.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty")
    if len(req.message) > MAX_CHAT_LENGTH:
        raise HTTPException(status_code=400, detail=f"Message exceeds maximum length of {MAX_CHAT_LENGTH} characters")

    logger.info(f"Chat query: {req.message[:80]}...")

    try:
        # Trim history to prevent abuse
        trimmed_history = req.history[-MAX_HISTORY_TURNS:]

        response = await analyzer.chat(
            message=req.message,
            conversation_history=trimmed_history,
            code_context=req.code_context,
        )

        return response
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Chat failed: {e}")
        raise HTTPException(status_code=500, detail=f"Chat failed: {str(e)}")


@app.websocket("/ws/feed")
async def websocket_feed(websocket: WebSocket):
    """Live vulnerability feed via WebSocket."""
    await manager.connect(websocket)
    try:
        while True:
            # Keep connection alive; broadcast is handled by scan/fix endpoints
            await asyncio.sleep(30)
            await websocket.send_json({"type": "ping"})
    except WebSocketDisconnect:
        manager.disconnect(websocket)


# ── Serve frontend static files ────────────────────────────────────────────────
static_path = Path(__file__).parent.parent / "static"
if static_path.exists():
    app.mount("/", StaticFiles(directory=str(static_path), html=True), name="static")
