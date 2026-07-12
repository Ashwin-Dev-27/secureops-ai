# ── SecureOps AI — Docker Container ────────────────────────────────────────────
# Production image: python:3.11-slim (lightweight, fast builds)
#
# For AMD ROCm GPU-accelerated deployment, use:
#   FROM rocm/pytorch:rocm7.2.4_ubuntu24.04_py3.12_pytorch_release_2.10.0
# and uncomment the GPU section below.
#
# The ROCm base enables AMD Instinct MI-series GPU acceleration for
# on-device inference. Current build uses Fireworks AI cloud inference
# with deepseek-v4-pro model, falling back to ROCm for local GPU work.

FROM python:3.11-slim

LABEL maintainer="SecureOps AI"
LABEL description="AI-powered DevSecOps Copilot — AMD Hackathon ACT II Track 3"

# System deps (curl for healthcheck, wget/trivy for container scanning)
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    wget \
    git \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# ── Backend ────────────────────────────────────────────────────────────────────
COPY backend/requirements.txt ./backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt

COPY backend/ ./backend/

# ── Frontend (pre-built static export) ────────────────────────────────────────
COPY frontend/out/ ./static/

# ── Trivy vulnerability scanner ───────────────────────────────────────────────
RUN wget -qO- https://raw.githubusercontent.com/aquasecurity/trivy/main/contrib/install.sh | sh -s -- -b /usr/local/bin v0.50.4

# ── Ports ─────────────────────────────────────────────────────────────────────
EXPOSE 8000

# ── Healthcheck ───────────────────────────────────────────────────────────────
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# ── Entrypoint ────────────────────────────────────────────────────────────────
CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
