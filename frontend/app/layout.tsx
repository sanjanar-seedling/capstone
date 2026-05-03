import type { Metadata } from 'next'
import './globals.css'
import Shell from '../components/Shell'

export const metadata: Metadata = {
  title: 'Founders Intelligence Agent',
  description: 'AI dashboard for prioritizing founder emails',
}

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode
}>) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-[color:var(--bg)]">
        <Shell>{children}</Shell>
      </body>
    </html>
  )
}
