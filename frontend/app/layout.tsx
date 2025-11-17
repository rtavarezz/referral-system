import type { Metadata } from 'next'
import './globals.css'

export const metadata: Metadata = {
  title: 'Referral System',
  description: 'Track your referral earnings and network',
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="en">
      <body>
        <nav className="bg-gray-800 text-white p-4">
          <div className="container mx-auto flex gap-6">
            <a href="/" className="hover:text-gray-300">Dashboard</a>
            <a href="/network" className="hover:text-gray-300">Network</a>
          </div>
        </nav>
        <main className="container mx-auto p-6">
          {children}
        </main>
      </body>
    </html>
  )
}
