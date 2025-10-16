import './globals.css'
import type { Metadata } from 'next'

export const metadata: Metadata = {
  title: 'CASA ROM - Product Search Assistant',
  description: 'AI-powered product search for plumbing materials',
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="en">
      <body className="bg-gray-50 min-h-screen">
        {children}
      </body>
    </html>
  )
}