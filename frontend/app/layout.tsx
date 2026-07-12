import type { Metadata } from 'next'
import './globals.css'

export const metadata: Metadata = {
  title: 'SecureOps AI — DevSecOps Copilot on AMD GPUs',
  description:
    'AI-powered code vulnerability scanner and autonomous fix generator running on AMD GPUs via ROCm and Fireworks AI. Detect SQL Injection, XSS, Command Injection, and more in real-time.',
  keywords: ['security', 'devsecops', 'AMD', 'ROCm', 'AI', 'vulnerability scanner', 'Gemma', 'Fireworks AI'],
  openGraph: {
    title: 'SecureOps AI',
    description: 'AI-powered DevSecOps Copilot on AMD GPUs',
    type: 'website',
  },
}

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  )
}
