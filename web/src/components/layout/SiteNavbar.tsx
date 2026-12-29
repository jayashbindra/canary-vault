"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Menu, Play, ShieldAlert, X } from "lucide-react";
import { useState } from "react";
import { CanaryLogo } from "@/components/brand/CanaryLogo";

const NAV_LINKS = [
  { href: "/check", label: "Scam Checker" },
  { href: "/radar", label: "India Radar" },
  { href: "/report", label: "Report & 1930" },
  { href: "/vault", label: "User Vault" },
  { href: "/bank", label: "Bank SOC" },
];

export function SiteNavbar() {
  const pathname = usePathname();
  const [open, setOpen] = useState(false);

  return (
    <header className="no-print sticky top-0 z-40 border-b border-white/[0.07] bg-[#070B14]/80 backdrop-blur-md">
      <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8">
        <Link href="/" className="flex items-center gap-2.5">
          <CanaryLogo size={32} />
          <div className="flex flex-col leading-none">
            <span className="text-[15px] font-bold tracking-tight text-white">
              CanaryVault
            </span>
            <span className="mt-0.5 text-[10px] font-medium uppercase tracking-widest text-slate-400">
              Two-Way Defense
            </span>
          </div>
        </Link>

        <nav className="hidden items-center gap-1 md:flex" aria-label="Primary navigation">
          {NAV_LINKS.map((item) => {
            const active = pathname === item.href || pathname.startsWith(`${item.href}/`);
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`rounded-lg px-3 py-2 text-sm font-medium transition-colors ${
                  active
                    ? "bg-white/[0.08] text-white"
                    : "text-slate-300 hover:bg-white/[0.04] hover:text-white"
                }`}
              >
                {item.label}
              </Link>
            );
          })}
        </nav>

        <div className="hidden items-center gap-2.5 md:flex">
          <Link
            href="/demo"
            id="nav-demo-btn"
            className="inline-flex items-center gap-1.5 rounded-lg border border-cyan-500/35 bg-cyan-500/12 px-3.5 py-2 text-sm font-semibold text-cyan-200 transition hover:bg-cyan-500/20"
          >
            <Play className="h-3.5 w-3.5 fill-current" />
            Live Demo
          </Link>
        </div>

        <button
          type="button"
          className="inline-flex items-center justify-center rounded-lg border border-white/10 p-2 text-slate-200 md:hidden"
          aria-label="Toggle menu"
          onClick={() => setOpen((v) => !v)}
        >
          {open ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
        </button>
      </div>

      {open && (
        <div className="border-t border-white/[0.07] bg-[#070B14]/95 px-4 py-4 md:hidden">
          <div className="flex flex-col gap-1">
            {NAV_LINKS.map((item) => (
              <Link
                key={item.href}
                href={item.href}
                onClick={() => setOpen(false)}
                className={`rounded-lg px-3 py-2.5 text-sm font-medium ${
                  pathname === item.href
                    ? "bg-white/[0.09] text-white"
                    : "text-slate-300"
                }`}
              >
                {item.label}
              </Link>
            ))}
            <Link
              href="/demo"
              onClick={() => setOpen(false)}
              className="mt-2 inline-flex items-center justify-center gap-2 rounded-lg border border-cyan-500/35 bg-cyan-500/15 px-3 py-2.5 text-sm font-semibold text-cyan-200"
            >
              <Play className="h-4 w-4 fill-current" />
              Live Demo Simulator
            </Link>
          </div>
          <div className="mt-4 flex items-center gap-2 rounded-lg bg-emerald-500/10 px-3 py-2 text-xs text-emerald-200">
            <ShieldAlert className="h-4 w-4 shrink-0" />
            Never asks for UPI PIN, OTP, net-banking password, or Aadhaar/PAN files.
          </div>
        </div>
      )}
    </header>
  );
}
