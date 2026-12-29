"use client";

export function CanaryLogo({ size = 32, className = "" }: { size?: number; className?: string }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 64 64"
      fill="none"
      className={className}
      aria-label="CanaryVault Shield Logo"
    >
      <defs>
        <linearGradient id="cv-logo-grad" x1="12" y1="6" x2="52" y2="58" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="#06B6D4" />
          <stop offset="55%" stopColor="#6366F1" />
          <stop offset="100%" stopColor="#10B981" />
        </linearGradient>
      </defs>
      <path
        d="M32 5L52 13V29.5C52 43 43.3 53.7 32 58.5C20.7 53.7 12 43 12 29.5V13L32 5Z"
        fill="#0D1424"
        stroke="url(#cv-logo-grad)"
        strokeWidth="3"
        strokeLinejoin="round"
      />
      <path
        d="M23 31.5C23 25.8 27.4 21.5 33.2 21.5C36.9 21.5 39.7 23.2 41.3 25.5L45 26.8L40.9 29.4C40.1 35 35.8 39.2 30.1 39.2C26.9 39.2 24 37.8 22 35.5L26.8 33.6C24.8 32.9 23 32.2 23 31.5Z"
        fill="#06B6D4"
      />
      <circle cx="36" cy="26.2" r="1.5" fill="#070B14" />
      <path d="M32 41.5V47.5" stroke="#10B981" strokeWidth="2.8" strokeLinecap="round" />
    </svg>
  );
}
