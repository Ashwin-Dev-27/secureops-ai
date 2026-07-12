'use client'

import { FixResult } from '../types'

interface CodeDiffViewerProps {
  fixResult: FixResult
}

export function CodeDiffViewer({ fixResult }: CodeDiffViewerProps) {
  return (
    <div style={{ animation: 'fadeInUp 0.3s ease' }}>
      <div className="card" style={{ padding: 16, marginBottom: 12, borderColor: 'rgba(48,209,88,0.2)' }}>
        <div style={{ fontSize: 11, color: '#30d158', marginBottom: 8, textTransform: 'uppercase', letterSpacing: '0.5px' }}>Fixed Code</div>
        <pre style={{
          background: 'var(--amd-darker)', borderRadius: 6, padding: 12,
          overflow: 'auto', fontSize: 12, lineHeight: 1.6, color: '#30d158',
          border: '1px solid rgba(48,209,88,0.2)',
        }}>{fixResult.fixed_code}</pre>
      </div>

      {fixResult.diff && (
        <div className="card" style={{ padding: 16, marginBottom: 12 }}>
          <div style={{ fontSize: 11, color: 'var(--text-muted)', marginBottom: 8, textTransform: 'uppercase', letterSpacing: '0.5px' }}>Diff</div>
          <pre style={{
            background: 'var(--amd-darker)', borderRadius: 6, padding: 12,
            overflow: 'auto', fontSize: 11, lineHeight: 1.6,
            fontFamily: 'JetBrains Mono, monospace',
          }}>
            {fixResult.diff.split('\n').map((line, i) => (
              <div key={i} style={{
                color: line.startsWith('+') ? '#30d158' : line.startsWith('-') ? '#ff2d55' : 'var(--text-muted)',
              }}>{line}</div>
            ))}
          </pre>
        </div>
      )}

      <div className="card" style={{ padding: 16 }}>
        <div style={{ fontSize: 11, color: 'var(--text-muted)', marginBottom: 8, textTransform: 'uppercase', letterSpacing: '0.5px' }}>Explanation</div>
        <div style={{ fontSize: 13, lineHeight: 1.7 }}>{fixResult.explanation}</div>
        <div style={{ marginTop: 10, fontSize: 11, color: 'var(--text-muted)', display: 'flex', gap: 16 }}>
          <span>Model: {fixResult.model_used}</span>
          <span>{fixResult.tokens_used.toLocaleString()} tokens</span>
        </div>
      </div>
    </div>
  )
}
