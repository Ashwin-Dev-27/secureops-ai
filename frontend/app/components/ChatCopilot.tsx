'use client'

import { useRef, useEffect } from 'react'
import { ChatMessage } from '../types'

interface ChatCopilotProps {
  messages: ChatMessage[]
  input: string
  loading: boolean
  onInputChange: (value: string) => void
  onSend: () => void
}

export function ChatCopilot({ messages, input, loading, onInputChange, onSend }: ChatCopilotProps) {
  const chatEndRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  return (
    <div style={{ flex: 1, display: 'flex', flexDirection: 'column', maxWidth: 800, margin: '0 auto', width: '100%', padding: '0 24px' }}>
      <div style={{ flex: 1, overflowY: 'auto', padding: '24px 0', display: 'flex', flexDirection: 'column', gap: 16 }}>
        {messages.map((msg, i) => (
          <div
            key={i}
            style={{
              display: 'flex',
              justifyContent: msg.role === 'user' ? 'flex-end' : 'flex-start',
              animation: 'fadeInUp 0.2s ease',
            }}
          >
            <div style={{
              maxWidth: '78%',
              padding: '12px 16px',
              borderRadius: msg.role === 'user' ? '12px 12px 4px 12px' : '12px 12px 12px 4px',
              background: msg.role === 'user' ? 'rgba(232,0,45,0.15)' : 'var(--amd-surface)',
              border: msg.role === 'user' ? '1px solid rgba(232,0,45,0.3)' : '1px solid var(--amd-border)',
              fontSize: 13, lineHeight: 1.7,
              whiteSpace: 'pre-wrap',
            }}>
              {msg.content}
            </div>
          </div>
        ))}
        {loading && (
          <div style={{ display: 'flex', gap: 6, alignItems: 'center', padding: '8px 0' }}>
            <div className="spinner" />
            <span style={{ fontSize: 12, color: 'var(--text-muted)' }}>Thinking...</span>
          </div>
        )}
        <div ref={chatEndRef} />
      </div>

      <div style={{ padding: '16px 0 24px', display: 'flex', gap: 10 }}>
        <textarea
          value={input}
          onChange={e => onInputChange(e.target.value)}
          onKeyDown={e => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); onSend() } }}
          placeholder="Ask about security... (Enter to send, Shift+Enter for newline)"
          style={{
            flex: 1, background: 'var(--amd-surface)', border: '1px solid var(--amd-border)',
            borderRadius: 10, padding: '12px 16px', color: 'var(--text-primary)',
            fontSize: 13, resize: 'none', outline: 'none', minHeight: 52, maxHeight: 120,
            fontFamily: 'Inter, sans-serif', lineHeight: 1.5,
            transition: 'border-color 0.2s',
          }}
          rows={2}
        />
        <button className="btn-primary" onClick={onSend} disabled={loading || !input.trim()}>
          Send
        </button>
      </div>
    </div>
  )
}
