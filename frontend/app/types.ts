export interface Vulnerability {
  id: string
  title: string
  description: string
  severity: 'critical' | 'high' | 'medium' | 'low' | 'info'
  category: string
  line_start?: number
  line_end?: number
  code_snippet?: string
  cve_id?: string
  remediation_hint: string
  confidence: number
  detected_at: string
}

export interface SeveritySummary {
  critical: number
  high: number
  medium: number
  low: number
  info: number
  total: number
  risk_score: number
}

export interface ScanResult {
  scan_id: string
  vulnerabilities: Vulnerability[]
  severity_summary: SeveritySummary
  model_used: string
  tokens_used: number
}

export interface ChatMessage {
  role: 'user' | 'assistant'
  content: string
}

export interface FixResult {
  original_code: string
  fixed_code: string
  explanation: string
  diff: string
  model_used: string
  tokens_used: number
}

export type Severity = Vulnerability['severity']

export interface SeverityConfig {
  color: string
  bg: string
  icon: string
  label: string
}
