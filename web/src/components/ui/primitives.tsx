"use client";

import type { ReactNode } from "react";

export function GlassCard({
  children,
  className = "",
  hover = false,
}: {
  children: ReactNode;
  className?: string;
  hover?: boolean;
}) {
  return (
    <div
      className={`glass-panel rounded-2xl ${hover ? "glass-panel-hover" : ""} ${className}`}
    >
      {children}
    </div>
  );
}

export type BadgeTone = "emerald" | "amber" | "crimson" | "cyan" | "indigo" | "slate";

const BADGE_STYLES: Record<BadgeTone, string> = {
  emerald: "bg-emerald-500/12 text-emerald-300 border-emerald-500/25",
  amber: "bg-amber-500/12 text-amber-300 border-amber-500/25",
  crimson: "bg-red-500/15 text-red-300 border-red-500/35",
  cyan: "bg-cyan-500/12 text-cyan-300 border-cyan-500/25",
  indigo: "bg-indigo-500/14 text-indigo-300 border-indigo-500/25",
  slate: "bg-slate-700/40 text-slate-300 border-white/10",
};

export function StatusBadge({
  children,
  tone = "slate",
  className = "",
}: {
  children: ReactNode;
  tone?: BadgeTone;
  className?: string;
}) {
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium tracking-wide ${BADGE_STYLES[tone]} ${className}`}
    >
      {children}
    </span>
  );
}

export function SafetyGauge({
  score,
  size = 176,
  label = "Safety Score",
}: {
  score: number;
  size?: number;
  label?: string;
}) {
  const clamped = Math.max(0, Math.min(100, Math.round(score)));
  const stroke = 12;
  const radius = (size - stroke) / 2;
  const circumference = 2 * Math.PI * radius;
  const dashOffset = circumference - (clamped / 100) * circumference;

  const color =
    clamped >= 75 ? "#10B981" : clamped >= 45 ? "#F59E0B" : "#EF4444";

  return (
    <div className="relative inline-flex items-center justify-center" style={{ width: size, height: size }}>
      <svg width={size} height={size} className="-rotate-90">
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke="rgba(255,255,255,0.08)"
          strokeWidth={stroke}
        />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke={color}
          strokeWidth={stroke}
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={dashOffset}
          style={{
            transition: "stroke-dashoffset 650ms cubic-bezier(0.16,1,0.3,1), stroke 350ms ease",
          }}
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center text-center">
        <span className="font-mono text-4xl font-bold tracking-tight text-white">
          {clamped}
        </span>
        <span className="mt-0.5 text-[11px] font-medium uppercase tracking-widest text-slate-400">
          {label}
        </span>
      </div>
    </div>
  );
}

export function CountdownRing({
  secondsRemaining,
  totalSeconds = 30,
  size = 128,
}: {
  secondsRemaining: number;
  totalSeconds?: number;
  size?: number;
}) {
  const pct = Math.max(0, Math.min(1, secondsRemaining / totalSeconds));
  const stroke = 8;
  const radius = (size - stroke) / 2;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - pct * circumference;
  const color = secondsRemaining > 8 ? "#06B6D4" : "#F59E0B";

  return (
    <div className="relative inline-flex items-center justify-center" style={{ width: size, height: size }}>
      <svg width={size} height={size} className="-rotate-90">
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke="rgba(255,255,255,0.08)"
          strokeWidth={stroke}
        />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke={color}
          strokeWidth={stroke}
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          style={{ transition: "stroke-dashoffset 950ms linear, stroke 300ms ease" }}
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className="font-mono text-2xl font-semibold text-white">
          {secondsRemaining}s
        </span>
        <span className="text-[10px] uppercase tracking-widest text-slate-400">
          rotating
        </span>
      </div>
    </div>
  );
}

export function formatINR(value: number): string {
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 0,
  }).format(value);
}

export function timeAgo(iso: string): string {
  const deltaSec = Math.max(0, Math.floor((Date.now() - new Date(iso).getTime()) / 1000));
  if (deltaSec < 60) return `${deltaSec}s ago`;
  const min = Math.floor(deltaSec / 60);
  if (min < 60) return `${min}m ago`;
  const hr = Math.floor(min / 60);
  if (hr < 24) return `${hr}h ago`;
  return `${Math.floor(hr / 24)}d ago`;
}
