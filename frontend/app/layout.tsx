import type { Metadata } from 'next'
import './globals.css'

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
      <body>{children}</body>
    </html>
  )
}
