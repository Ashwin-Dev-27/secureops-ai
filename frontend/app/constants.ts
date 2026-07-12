import { Severity, SeverityConfig } from './types'

export const API = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

export const LANGUAGE_OPTIONS = ['python', 'javascript', 'typescript', 'sql', 'java', 'go', 'rust', 'php']

export const DEMO_CODE: Record<string, string> = {
  python: `# Demo: Multiple vulnerabilities
import subprocess
import pickle

def login(username, password):
    # SQL Injection
    query = f"SELECT * FROM users WHERE username='{username}' AND password='{password}'"

    # Hardcoded secret
    api_key = "sk-live-abc123supersecret"

    # Command injection
    result = subprocess.run(f"echo {username}", shell=True)

    return query`,

  javascript: `// Demo: XSS vulnerabilities
function renderProfile(userData) {
    // XSS via innerHTML
    document.getElementById('profile').innerHTML = '<h1>' + userData.name + '</h1>';

    // Storing sensitive data
    localStorage.setItem('password', userData.password);

    // Insecure randomness
    const token = Math.random().toString(36);
    return token;
}`,
}

export const SEVERITY_CONFIG: Record<Severity, SeverityConfig> = {
  critical: { color: '#ff2d55', bg: 'rgba(255,45,85,0.12)', icon: '🔴', label: 'Critical' },
  high:     { color: '#ff6b35', bg: 'rgba(255,107,53,0.12)', icon: '🟠', label: 'High' },
  medium:   { color: '#ffd60a', bg: 'rgba(255,214,10,0.1)',  icon: '🟡', label: 'Medium' },
  low:      { color: '#30d158', bg: 'rgba(48,209,88,0.1)',   icon: '🟢', label: 'Low' },
  info:     { color: '#0a84ff', bg: 'rgba(10,132,255,0.1)',  icon: '🔵', label: 'Info' },
}
