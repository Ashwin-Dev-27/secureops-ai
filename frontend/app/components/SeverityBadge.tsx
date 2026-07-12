import { Severity, SeverityConfig } from '../types'
import { SEVERITY_CONFIG } from '../constants'

interface SeverityBadgeProps {
  severity: Severity
  showIcon?: boolean
}

export function SeverityBadge({ severity, showIcon = true }: SeverityBadgeProps) {
  const cfg = SEVERITY_CONFIG[severity]
  return (
    <span className={`badge badge-${severity}`}>
      {showIcon && `${cfg.icon} `}{severity}
    </span>
  )
}

interface StatsBarProps {
  summary: {
    critical: number
    high: number
    medium: number
    low: number
    risk_score: number
  }
}

export function StatsBar({ summary }: StatsBarProps) {
  const riskScore = summary.risk_score
  const riskColor = riskScore >= 70 ? '#ff2d55' : riskScore >= 40 ? '#ff6b35' : riskScore >= 20 ? '#ffd60a' : '#30d158'

  return (
    <div style={{ display: 'flex', gap: 10, animation: 'fadeInUp 0.3s ease' }}>
      {(['critical', 'high', 'medium', 'low'] as const).map(s => (
        <div key={s} style={{
          flex: 1, padding: '10px 12px', borderRadius: 8,
          background: SEVERITY_CONFIG[s].bg,
          border: `1px solid ${SEVERITY_CONFIG[s].color}30`,
          textAlign: 'center',
        }}>
          <div style={{ fontSize: 20, fontWeight: 800, color: SEVERITY_CONFIG[s].color }}>
            {summary[s]}
          </div>
          <div style={{ fontSize: 10, color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.5px' }}>{s}</div>
        </div>
      ))}
      <div style={{
        flex: 1, padding: '10px 12px', borderRadius: 8,
        background: `${riskColor}15`,
        border: `1px solid ${riskColor}30`,
        textAlign: 'center',
      }}>
        <div style={{ fontSize: 20, fontWeight: 800, color: riskColor }}>{riskScore}</div>
        <div style={{ fontSize: 10, color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.5px' }}>Risk</div>
      </div>
    </div>
  )
}
