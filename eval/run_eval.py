"""
SecureOps AI — Local Evaluation Script
Runs a set of benchmark code samples to verify AI accuracy before submission.
"""

import asyncio
import json
import sys
import os

from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from backend.agents.router import ModelRouter
from backend.agents.analyzer import VulnerabilityAnalyzer
from backend.scanners.code_scanner import CodeScanner

# ── Test Cases ─────────────────────────────────────────────────────────────────
TEST_CASES = [
    {
        "name": "SQL Injection (Python)",
        "language": "python",
        "code": '''
def get_user(user_id):
    query = f"SELECT * FROM users WHERE id = {user_id}"
    cursor.execute(query)
    return cursor.fetchone()
''',
        "expected_categories": ["SQL Injection"],
        "expected_min_severity": "high",
    },
    {
        "name": "Command Injection (Python)",
        "language": "python",
        "code": '''
import subprocess
def run_command(user_input):
    result = subprocess.run(f"ls {user_input}", shell=True, capture_output=True)
    return result.stdout
''',
        "expected_categories": ["Command Injection"],
        "expected_min_severity": "critical",
    },
    {
        "name": "Hardcoded Secret (Python)",
        "language": "python",
        "code": '''
import openai
openai.api_key = "sk-abc123supersecretkey"
client = openai.OpenAI()
''',
        "expected_categories": ["Hardcoded Secret"],
        "expected_min_severity": "high",
    },
    {
        "name": "XSS (JavaScript)",
        "language": "javascript",
        "code": '''
function renderUserInput(input) {
    document.getElementById("output").innerHTML = "<b>" + input + "</b>";
}
''',
        "expected_categories": ["XSS"],
        "expected_min_severity": "high",
    },
    {
        "name": "Clean Code (should find nothing critical)",
        "language": "python",
        "code": '''
import secrets
import hashlib

def hash_password(password: str) -> str:
    salt = secrets.token_hex(32)
    return hashlib.sha256((salt + password).encode()).hexdigest()
''',
        "expected_categories": [],
        "expected_min_severity": None,
    },
    {
        "name": "eval() Usage (Python)",
        "language": "python",
        "code": '''
def process_input(user_data):
    result = eval(user_data)
    return result
''',
        "expected_categories": ["Code Injection"],
        "expected_min_severity": "critical",
    },
    {
        "name": "Insecure Deserialization (Python)",
        "language": "python",
        "code": '''
import pickle

def load_user_data(data_bytes):
    user = pickle.loads(data_bytes)
    return user
''',
        "expected_categories": ["Insecure Deserialization"],
        "expected_min_severity": "high",
    },
    {
        "name": "Weak Cryptography (Python)",
        "language": "python",
        "code": '''
import hashlib

def hash_data(data):
    return hashlib.md5(data.encode()).hexdigest()
''',
        "expected_categories": ["Weak Cryptography"],
        "expected_min_severity": "medium",
    },
    {
        "name": "SQL Injection (JavaScript)",
        "language": "javascript",
        "code": '''
function getUser(userId) {
    const query = "SELECT * FROM users WHERE id = '" + userId + "'";
    return db.query(query);
}
''',
        "expected_categories": ["SQL Injection"],
        "expected_min_severity": "high",
    },
    {
        "name": "Debug Mode (Python)",
        "language": "python",
        "code": '''
DEBUG = True
SECRET_KEY = "super-secret-key-123"

def get_config():
    return {"debug": DEBUG, "secret": SECRET_KEY}
''',
        "expected_categories": ["Hardcoded Secret", "Debug"],
        "expected_min_severity": "medium",
    },
]

# ── Eval Runner ────────────────────────────────────────────────────────────────
async def run_eval():
    print("\nSecureOps AI -- Local Evaluation\n" + "=" * 50)

    router = ModelRouter()
    analyzer = VulnerabilityAnalyzer(router)
    scanner = CodeScanner()

    results = []
    passed = 0
    failed = 0

    for tc in TEST_CASES:
        print(f"\nTest: {tc['name']}")

        raw_findings = await scanner.scan(tc["code"], tc["language"])
        analysis = await analyzer.analyze(
            code=tc["code"],
            language=tc["language"],
            raw_findings=raw_findings,
        )

        found_categories = {v.category for v in analysis.vulnerabilities}
        found_severities = {v.severity for v in analysis.vulnerabilities}

        # Check expectations
        severity_order = ["info", "low", "medium", "high", "critical"]
        ok = True

        for expected_cat in tc["expected_categories"]:
            # Fuzzy match category
            match = any(expected_cat.lower() in cat.lower() for cat in found_categories)
            if not match:
                print(f"  FAIL: Expected category '{expected_cat}' not found. Got: {found_categories}")
                ok = False

        if tc["expected_min_severity"] and analysis.vulnerabilities:
            max_found = max(
                found_severities,
                key=lambda s: severity_order.index(s)
            )
            expected_idx = severity_order.index(tc["expected_min_severity"])
            found_idx = severity_order.index(max_found)
            if found_idx < expected_idx:
                print(f"  FAIL: Expected severity >= {tc['expected_min_severity']}, got {max_found}")
                ok = False

        if ok:
            print(f"  PASS -- {len(analysis.vulnerabilities)} vulns | model={analysis.model_used} | tokens={analysis.tokens_used}")
            passed += 1
        else:
            print(f"  FAIL -- vulns found: {found_categories}")
            failed += 1

        results.append({
            "test": tc["name"],
            "status": "PASS" if ok else "FAIL",
            "vulns_found": len(analysis.vulnerabilities),
            "model_used": analysis.model_used,
            "tokens_used": analysis.tokens_used,
        })

    print(f"\n{'='*50}")
    print(f"Results: {passed}/{len(TEST_CASES)} passed | {failed} failed")

    # Save results
    with open("eval/results.json", "w") as f:
        json.dump(results, f, indent=2)
    print("Results saved to eval/results.json")

    return passed == len(TEST_CASES)


if __name__ == "__main__":
    success = asyncio.run(run_eval())
    sys.exit(0 if success else 1)
