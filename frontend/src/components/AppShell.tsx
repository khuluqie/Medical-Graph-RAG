import type { ReactNode } from 'react'

interface Props {
  children: ReactNode
}

/** Kerangka aplikasi: header di atas, dua panel di bawah. */
export default function AppShell({ children }: Props) {
  return (
    <div className="flex h-full min-h-screen flex-col bg-slate-100">
      {children}
    </div>
  )
}
