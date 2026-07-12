'use client'

interface ThreatFeedProps {
  eventCount: number
}

export function ThreatFeed({ eventCount }: ThreatFeedProps) {
  return (
    <footer style={{
      padding: '10px 28px', borderTop: '1px solid var(--amd-border)',
      display: 'flex', justifyContent: 'space-between', alignItems: 'center',
      background: 'rgba(10,10,15,0.8)',
    }}>
      <div style={{ fontSize: 11, color: 'var(--text-muted)' }}>
        SecureOps AI · AMD Developer Hackathon: ACT II · Track 3 Unicorn
      </div>
      <div style={{ display: 'flex', gap: 12, alignItems: 'center' }}>
        <span style={{ fontSize: 11, color: 'var(--text-muted)' }}>Live events: {eventCount}</span>
        <div style={{ width: 6, height: 6, borderRadius: '50%', background: '#30d158', boxShadow: '0 0 6px #30d158', animation: 'pulse-red 2s infinite' }} />
      </div>
    </footer>
  )
}
