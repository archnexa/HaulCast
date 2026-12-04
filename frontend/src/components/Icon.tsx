import type { ReactNode } from 'react'

const shapes = {
  route: <><circle cx="6" cy="18" r="2.5" /><path d="M8.5 18H16a3 3 0 0 0 0-6H8a3 3 0 0 1 0-6h7.5" /><circle cx="18" cy="6" r="2.5" /></>,
  origin: <><circle cx="12" cy="12" r="7.5" /><circle cx="12" cy="12" r="2.25" /></>,
  pin: <><path d="M19 10c0 5-7 10-7 10s-7-5-7-10a7 7 0 1 1 14 0Z" /><circle cx="12" cy="10" r="2.25" /></>,
  swap: <><path d="M8 19V5m-4 4 4-4 4 4m4-4v14m-4-4 4 4 4-4" /></>,
  chevron: <path d="m6 9 6 6 6-6" />,
  sun: <><circle cx="12" cy="12" r="4" /><path d="M12 2v2m0 16v2m10-10h-2M4 12H2m17-7-1.4 1.4M6.4 17.6 5 19m14 0-1.4-1.4M6.4 6.4 5 5" /></>,
  moon: <path d="M20.9 13.4A9 9 0 0 1 10.6 3.1 9 9 0 1 0 20.9 13.4Z" />,
  palette: <><path d="M12 3a9 9 0 1 0 0 18h1.3a1.8 1.8 0 0 0 .9-3.4 1 1 0 0 1 .5-1.9H17a4 4 0 0 0 4-4C21 6.8 17 3 12 3Z" /><path d="M7.5 12h.01M10 7.5h.01m5 0h.01m2.5 4h.01" strokeWidth="2.7" /></>,
  layers: <><path d="m12 3 9 5-9 5-9-5 9-5ZM3 12l9 5 9-5M3 16l9 5 9-5" /></>,
  scan: <><path d="M8 4H4v4m12-4h4v4M4 16v4h4m12-4v4h-4" /><circle cx="12" cy="12" r="2.5" /></>,
  plus: <path d="M12 5v14M5 12h14" />,
  minus: <path d="M5 12h14" />,
  cloud: <path d="M7.5 18a4.5 4.5 0 1 1 1-8.9 5.5 5.5 0 0 1 10.6 1.8 3.6 3.6 0 0 1-.6 7.1H7.5Z" />,
  shield: <><path d="M12 22s7-3.5 7-10V5l-7-3-7 3v7c0 6.5 7 10 7 10Z" /><path d="m9 12 2 2 4-4" /></>,
  flask: <><path d="M9 3h6m-5 0v6l-5 8a2 2 0 0 0 1.7 3h10.6a2 2 0 0 0 1.7-3l-5-8V3m-6 12h8" /></>,
  alert: <><circle cx="12" cy="12" r="9" /><path d="M12 8v4m0 4h.01" /></>,
  check: <path d="m5 12 4 4L19 6" />,
  clock: <><circle cx="12" cy="12" r="9" /><path d="M12 7v5l3 2" /></>,
  map: <><path d="m3 5 6-2 6 2 6-2v16l-6 2-6-2-6 2zM9 3v16m6-14v16" /></>,
} satisfies Record<string, ReactNode>

export default function Icon({ name, size = 20, className }: { name: keyof typeof shapes; size?: number; className?: string }) {
  return (
    <svg className={className} width={size} height={size} viewBox="0 0 24 24" fill="none"
      stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      {shapes[name]}
    </svg>
  )
}
