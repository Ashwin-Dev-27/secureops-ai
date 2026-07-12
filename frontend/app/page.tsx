'use client'

import { useState, useEffect, useCallback } from 'react'
import { Vulnerability, ScanResult, ChatMessage, FixResult } from './types'
import { API, LANGUAGE_OPTIONS, DEMO_CODE } from './constants'
import { StatsBar } from './components/SeverityBadge'
import { VulnerabilityList } from './components/VulnerabilityList'
import { VulnerabilityDetail } from './components/VulnerabilityDetail'
import { ChatCopilot } from './components/ChatCopilot'
import { ThreatFeed } from './components/ThreatFeed'

export default function Home() {
  const [activeTab, setActiveTab] = useState<'scanner' | 'chat'>('scanner')
  const [code, setCode] = useState(DEMO_CODE.python)
  const [language, setLanguage] = useState('python')
  const [scanning, setScanning] = useState(false)
  const [scanResult, setScanResult] = useState<ScanResult | null>(null)
  const [selectedVuln, setSelectedVuln] = useState<Vulnerability | null>(null)
  const [fixResult, setFixResult] = useState<FixResult | null>(null)
  const [fixing, setFixing] = useState(false)
  const [liveFeed, setLiveFeed] = useState<{ type: string; data: ScanResult; ts: string }[]>([])
  const [error, setError] = useState<string | null>(null)

  const [chatMessages, setChatMessages] = useState<ChatMessage[]>([
    { role: 'assistant', content: 'Hi! I\'m SecureOps AI. Paste some code and ask me about its security, or scan first and I\'ll help explain findings.' }
  ])
  const [chatInput, setChatInput] = useState('')
  const [chatLoading, setChatLoading] = useState(false)

  useEffect(() => {
    const ws = new WebSocket(`${API.replace('http', 'ws')}/ws/feed`)
    ws.onmessage = (e) => {
      const msg = JSON.parse(e.data)
      if (msg.type === 'new_scan' && msg.data) {
        setLiveFeed(prev => [{ type: 'scan', data: msg.data, ts: new Date().toLocaleTimeString() }, ...prev].slice(0, 20))
      }
    }
    return () => ws.close()
  }, [])

  const handleScan = useCallback(async () => {
    if (!code.trim()) return
    setScanning(true)
    setScanResult(null)
    setSelectedVuln(null)
    setFixResult(null)
    setError(null)

    try {
      const res = await fetch(`${API}/api/scan`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ code, language }),
      })
      if (!res.ok) {
        const err = await res.json().catch(() => ({ detail: 'Scan request failed' }))
        throw new Error(err.detail || `HTTP ${res.status}`)
      }
      const data: ScanResult = await res.json()
      setScanResult(data)
      if (data.vulnerabilities.length > 0) {
        setSelectedVuln(data.vulnerabilities[0])
      }
    } catch (e) {
      const msg = e instanceof Error ? e.message : 'Scan failed'
      setError(msg)
      console.error(e)
    } finally {
      setScanning(false)
    }
  }, [code, language])

  const handleFix = useCallback(async (vuln: Vulnerability) => {
    setFixing(true)
    setFixResult(null)
    setError(null)
    try {
      const res = await fetch(`${API}/api/fix`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          vuln_id: vuln.id,
          original_code: vuln.code_snippet || code,
          vulnerability_description: `${vuln.title}: ${vuln.description}`,
          language,
          severity: vuln.severity,
        }),
      })
      if (!res.ok) {
        const err = await res.json().catch(() => ({ detail: 'Fix generation failed' }))
        throw new Error(err.detail || `HTTP ${res.status}`)
      }
      const data: FixResult = await res.json()
      setFixResult(data)
    } catch (e) {
      const msg = e instanceof Error ? e.message : 'Fix generation failed'
      setError(msg)
      console.error(e)
    } finally {
      setFixing(false)
    }
  }, [code, language])

  const handleChat = useCallback(async () => {
    if (!chatInput.trim()) return
    const userMsg = chatInput.trim()
    setChatInput('')
    setChatMessages(prev => [...prev, { role: 'user', content: userMsg }])
    setChatLoading(true)

    try {
      const res = await fetch(`${API}/api/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          message: userMsg,
          history: chatMessages.slice(-8),
          code_context: code || undefined,
        }),
      })
      const data = await res.json()
      setChatMessages(prev => [...prev, { role: 'assistant', content: data.reply }])
    } catch (e) {
      setChatMessages(prev => [...prev, { role: 'assistant', content: 'Connection error. Check if the backend is running.' }])
    } finally {
      setChatLoading(false)
    }
  }, [chatInput, chatMessages, code])

  const handleSelectVuln = useCallback((vuln: Vulnerability) => {
    setSelectedVuln(vuln)
    setFixResult(null)
  }, [])

  return (
    <div style={{ display: 'flex', flexDirection: 'column', minHeight: '100vh', background: 'var(--amd-darker)' }}>

      {/* Header */}
      <header style={{
        display: 'flex', alignItems: 'center', justifyContent: 'space-between',
        padding: '14px 28px',
        background: 'rgba(10,10,15,0.95)',
        borderBottom: '1px solid var(--amd-border)',
        backdropFilter: 'blur(20px)',
        position: 'sticky', top: 0, zIndex: 100,
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
          <div style={{
            width: 36, height: 36, borderRadius: 8,
            background: 'linear-gradient(135deg, var(--amd-red), #8b0000)',
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            fontSize: 18, boxShadow: '0 0 20px rgba(232,0,45,0.4)',
          }}>S</div>
          <div>
            <div style={{ fontWeight: 800, fontSize: 16, letterSpacing: '-0.3px' }}>SecureOps AI</div>
            <div style={{ fontSize: 11, color: 'var(--text-muted)', letterSpacing: '0.5px' }}>AMD GPU · ROCm · Fireworks AI</div>
          </div>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          {(['scanner', 'chat'] as const).map(tab => (
            <button
              key={tab}
              onClick={() => setActiveTab(tab)}
              style={{
                padding: '7px 16px',
                borderRadius: 8,
                border: activeTab === tab ? '1px solid rgba(232,0,45,0.5)' : '1px solid var(--amd-border)',
                background: activeTab === tab ? 'rgba(232,0,45,0.12)' : 'transparent',
                color: activeTab === tab ? '#ff2d55' : 'var(--text-secondary)',
                fontWeight: 600, fontSize: 13, cursor: 'pointer',
                transition: 'all 0.2s ease',
              }}
            >
              {tab === 'scanner' ? 'Scanner' : 'Copilot'}
            </button>
          ))}
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <div style={{
            padding: '4px 10px', borderRadius: 6,
            background: 'rgba(48,209,88,0.1)', border: '1px solid rgba(48,209,88,0.2)',
            fontSize: 11, color: '#30d158', fontWeight: 600,
          }}>LIVE</div>
          <div style={{ fontSize: 12, color: 'var(--text-muted)' }}>Gemma 3 27B · Llama 3.3 70B</div>
        </div>
      </header>

      {/* Main */}
      <main style={{ flex: 1, display: 'flex', gap: 0 }}>
        {activeTab === 'scanner' ? (
          <>
            {/* Left: Code Input */}
            <div style={{ flex: '0 0 42%', padding: 24, borderRight: '1px solid var(--amd-border)', display: 'flex', flexDirection: 'column', gap: 16 }}>
              {scanResult && <StatsBar summary={scanResult.severity_summary} />}

              <div style={{ display: 'flex', gap: 10 }}>
                <select
                  value={language}
                  onChange={e => { setLanguage(e.target.value); setCode(DEMO_CODE[e.target.value] || '') }}
                  style={{
                    background: 'var(--amd-surface)', border: '1px solid var(--amd-border)',
                    borderRadius: 8, padding: '8px 12px', color: 'var(--text-primary)',
                    fontSize: 13, cursor: 'pointer', outline: 'none',
                  }}
                >
                  {LANGUAGE_OPTIONS.map(l => <option key={l} value={l}>{l}</option>)}
                </select>
                <button className="btn-primary" onClick={handleScan} disabled={scanning} style={{ flex: 1 }}>
                  {scanning ? <><div className="spinner" /> Scanning...</> : 'Scan for Vulnerabilities'}
                </button>
              </div>

              {error && (
                <div style={{
                  padding: '10px 14px', borderRadius: 8,
                  background: 'rgba(255,45,85,0.1)', border: '1px solid rgba(255,45,85,0.3)',
                  fontSize: 12, color: '#ff2d55', display: 'flex', alignItems: 'center', gap: 8,
                }}>
                  <span>Error:</span> {error}
                  <span onClick={() => setError(null)} style={{ cursor: 'pointer', marginLeft: 'auto', opacity: 0.7 }}>x</span>
                </div>
              )}

              <textarea
                className="code-editor"
                value={code}
                onChange={e => setCode(e.target.value)}
                placeholder="Paste your code here..."
                style={{ flex: 1, minHeight: 320 }}
                spellCheck={false}
              />

              {scanResult && (
                <div style={{ fontSize: 11, color: 'var(--text-muted)', display: 'flex', gap: 16 }}>
                  <span>Model: {scanResult.model_used}</span>
                  <span>{scanResult.tokens_used.toLocaleString()} tokens</span>
                  <span>{scanResult.vulnerabilities.length} vulnerabilities</span>
                </div>
              )}
            </div>

            {/* Center + Right */}
            <VulnerabilityList
              vulnerabilities={scanResult?.vulnerabilities || []}
              selectedId={selectedVuln?.id || null}
              scanning={scanning}
              onSelect={handleSelectVuln}
            />
            <VulnerabilityDetail
              vulnerability={selectedVuln}
              scanning={scanning}
              fixing={fixing}
              fixResult={fixResult}
              onFix={handleFix}
            />
          </>
        ) : (
          <ChatCopilot
            messages={chatMessages}
            input={chatInput}
            loading={chatLoading}
            onInputChange={setChatInput}
            onSend={handleChat}
          />
        )}
      </main>

      <ThreatFeed eventCount={liveFeed.length} />
    </div>
  )
}
