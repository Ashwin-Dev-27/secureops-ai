# SecureOps AI 🛡️

> **AMD Developer Hackathon: ACT II** | Track 3 — Unicorn Track

An AI-powered **DevSecOps Copilot** that scans your code for vulnerabilities in real-time and autonomously generates secure fixes — running on AMD GPUs via ROCm and Fireworks AI.

![SecureOps AI Dashboard](./docs/dashboard.png)

---

## 🚀 Features

| Feature | Description |
|---------|-------------|
| **AI Vulnerability Scanner** | Detects SQL Injection, XSS, Command Injection, SSRF, hardcoded secrets & more |
| **Autonomous Fix Generator** | Produces production-ready patched code with unified diffs |
| **Live Threat Feed** | WebSocket-powered real-time security event stream |
| **AI Copilot Chat** | Ask questions about your codebase security in plain English |
| **Risk Scoring** | Weighted severity scoring (Critical→10, High→7, Medium→4, Low→1) |
| **AMD GPU Accelerated** | Runs on AMD Developer Cloud with ROCm — zero CUDA dependency |

---

## 🛠️ Tech Stack

| Layer | Technology |
|-------|-----------|
| **Container** | `rocm/pytorch:rocm6.2_ubuntu22.04_py3.11` |
| **Backend** | Python 3.11 + FastAPI + WebSockets |
| **AI Models** | DeepSeek V4 Pro-IT (analysis) + DeepSeek V4 Pro (fixes) via Fireworks AI |
| **Frontend** | Next.js 14 + TypeScript + Tailwind CSS |
| **Static Analysis** | Semgrep + custom pattern rules |
| **AMD Platform** | ROCm, AMD Developer Cloud GPU pods |

---

## ⚡ Quick Start

### Prerequisites
- Docker + Docker Compose
- Fireworks AI API key ([get one here](https://fireworks.ai))
- AMD GPU (optional for local, required on AMD Developer Cloud)

### 1. Clone & Configure

```bash
git clone https://github.com/YOUR_USERNAME/secureops-ai.git
cd secureops-ai
cp .env.example .env
# Edit .env and add your FIREWORKS_API_KEY
```

### 2. Run with Docker Compose

```bash
docker-compose up --build
```

App will be available at:
- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Docs**: http://localhost:8000/api/docs

### 3. Run Local Evaluation

```bash
# Verify AI accuracy before submitting
pip install -r backend/requirements.txt
python eval/run_eval.py
```

---

## 📡 API Reference

### `POST /api/scan`
Scan code for vulnerabilities.

```json
{
  "code": "query = f\"SELECT * FROM users WHERE id = {user_id}\"",
  "language": "python",
  "context": "app/database/users.py"
}
```

### `POST /api/fix`
Generate a secure fix for a vulnerability.

```json
{
  "vuln_id": "abc123",
  "original_code": "...",
  "vulnerability_description": "SQL Injection via f-string",
  "language": "python",
  "severity": "critical"
}
```

### `POST /api/scan-container`
Scan a container image, filesystem, or Dockerfile for CVEs using Trivy.

```json
{
  "target": "node:20-alpine",
  "scan_type": "image"
}
```

**Scan types:** `image` | `filesystem` | `dockerfile`

### `POST /api/chat`
Ask the AI Copilot security questions.

```json
{
  "message": "How do I prevent SQL injection in this code?",
  "code_context": "...",
  "history": []
}
```

### `WS /ws/feed`
WebSocket live threat feed — subscribe to real-time scan events.

---

## 🏗️ Architecture

```
Browser ─────────────────────────────────────────────────
    │                              ▲
    │ HTTP / WS                    │ JSON Events
    ▼                              │
FastAPI Backend ──────────────────┘
    │
    ├── CodeScanner (Semgrep + patterns)   → pre-filter
    ├── VulnerabilityAnalyzer              → DeepSeek V4 Pro (Fireworks AI)
    ├── FixGenerator                       → DeepSeek V4 Pro (Fireworks AI)
    └── ModelRouter (cost-aware routing)
                │
                └── AMD Developer Cloud (ROCm GPU pod)
```

---

## 🎯 AMD Platform Usage

- **AMD Developer Cloud**: All inference routed through Fireworks AI, hosted on AMD GPU infrastructure
- **ROCm base image**: Container uses `rocm/pytorch` official base image
- **Docker GPU reservation**: `docker-compose.yml` includes `amdgpu` device reservation
- **Fireworks AI**: Gemma 3 and DeepSeek V4 Pro accessed via AMD-partnered Fireworks platform

---

## 🏆 Hackathon Details

- **Event**: AMD Developer Hackathon: ACT II
- **Track**: Track 3 — Unicorn Track 🦄
- **Platform**: lablab.ai
- **Models**: Gemma 3 (Google DeepMind) via Fireworks AI

---

## 📄 License

MIT License — see [LICENSE](LICENSE)
