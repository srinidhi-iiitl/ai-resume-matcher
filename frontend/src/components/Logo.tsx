import React from 'react'

/** Distinctive geometric ResAi SVG logo mark (document + neural spark). */
export function ResAiLogo({ size = 32 }: { size?: number }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 36 36"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      role="img"
      aria-label="ResAi 2.0 logo"
      className="shrink-0"
    >
      <rect width="36" height="36" rx="9" fill="#2563EB" />
      <path
        d="M11 9.5C11 8.67157 11.6716 8 12.5 8H20.2C20.6 8 20.98 8.16 21.26 8.44L24.56 11.74C24.84 12.02 25 12.4 25 12.8V26.5C25 27.3284 24.3284 28 23.5 28H12.5C11.6716 28 11 27.3284 11 26.5V9.5Z"
        fill="white"
        fillOpacity="0.96"
      />
      <path d="M20 8V12.2C20 12.6418 20.3582 13 20.8 13H25" fill="#BFDBFE" />
      <rect x="14" y="15.5" width="7" height="1.8" rx="0.9" fill="#2563EB" />
      <rect x="14" y="19" width="8.5" height="1.8" rx="0.9" fill="#93C5FD" />
      <path
        d="M16.5 23.4L17.45 21.8L18.4 23.4L20 24.35L18.4 25.3L17.45 26.9L16.5 25.3L14.9 24.35L16.5 23.4Z"
        fill="#1D4ED8"
      />
    </svg>
  )
}
