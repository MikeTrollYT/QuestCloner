import type { ReactNode } from 'react'

const paths: Record<string, ReactNode> = {
  download: <path d="M12 4v11m-4.5-4.5L12 15l4.5-4.5M5 19h14" />,
  arrow: <path d="M12 5v14m-5-5 5 5 5-5" />,
  up: <path d="M12 19V5m-5 5 5-5 5 5" />,
  external: <path d="M8 16 16 8m-6 0h6v6" />,
  clone: (
    <>
      <rect x="8" y="8" width="12" height="12" rx="3" />
      <path d="M16 5.5A2 2 0 0 0 14 4H6a2 2 0 0 0-2 2v8a2 2 0 0 0 1.5 1.94" />
    </>
  ),
  check: <path d="m5 12.5 4.5 4.5L19 7.5" />,
  trash: <path d="M4 7h16M9 7V4.5h6V7m-8.5 0 1 12.5h9L17.5 7M10 11v5m4-5v5" />,
  copy: (
    <>
      <path d="M7 4h7l4 4v12H7z" />
      <path d="M14 4v4h4M10 13h5m-5 3h5" />
    </>
  ),
  folder: <path d="M3.5 7.5a2 2 0 0 1 2-2H10l2 2h6.5a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2h-13a2 2 0 0 1-2-2z" />,
  undo: <path d="M9 14 4 9l5-5M4 9h10a6 6 0 0 1 0 12h-3" />,
  expand: <path d="M14 4h6v6M10 20H4v-6M20 4l-7 7M4 20l7-7" />,
}

export default function Icon({ name, className = 'size-5' }: { name: string; className?: string }) {
  return (
    <svg
      viewBox="0 0 24 24"
      aria-hidden="true"
      className={className}
      fill="none"
      stroke="currentColor"
      strokeWidth={1.75}
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      {paths[name]}
    </svg>
  )
}
