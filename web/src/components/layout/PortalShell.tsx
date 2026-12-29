"use client";

import Link from "next/link";
import { useState, type ReactNode } from "react";
import {
  ChevronLeft,
  ChevronRight,
  Home,
  LogOut,
  Play,
  Radar,
  Search,
  ShieldCheck,
  Building2,
} from "lucide-react";
import { CanaryLogo } from "@/components/brand/CanaryLogo";
import { StatusBadge } from "@/components/ui/primitives";

export interface PortalNavItem {
  id: string;
  label: string;
  icon: ReactNode;
  badge?: string | number;
}

export function PortalShell({
  title,
  subtitle,
  items,
  activeId,
  onSelect,
  wsConnected,
  userLabel,
  userMeta,
  onLogout,
  children,
}: {
  title: string;
  subtitle: string;
  items: PortalNavItem[];
  activeId: string;
  onSelect: (id: string) => void;
  wsConnected: boolean;
  userLabel: string;
  userMeta: string;
  onLogout: () => void;
  children: ReactNode;
}) {
  const [collapsed, setCollapsed] = useState(false);

  return (
    <div className="flex min-h-screen bg-[#070B14]">
      {/* Collapsible Desktop Sidebar */}
      <aside
        className={`hidden shrink-0 flex-col border-r border-white/[0.07] bg-[#080D18]/95 transition-all duration-200 lg:flex ${
          collapsed ? "w-20" : "w-64"
        }`}
      >
        <div className="flex h-16 items-center justify-between border-b border-white/[0.07] px-4">
          <Link href="/" className="flex items-center gap-2.5 overflow-hidden">
            <CanaryLogo size={28} />
            {!collapsed && (
              <div className="leading-none">
                <div className="text-sm font-bold text-white">CanaryVault</div>
                <div className="mt-0.5 text-[10px] uppercase tracking-widest text-slate-400">
                  {title}
                </div>
              </div>
            )}
          </Link>
          <button
            type="button"
            onClick={() => setCollapsed((v) => !v)}
            aria-label="Collapse sidebar"
            className="rounded-lg p-1.5 text-slate-400 hover:bg-white/[0.06] hover:text-white"
          >
            {collapsed ? <ChevronRight className="h-4 w-4" /> : <ChevronLeft className="h-4 w-4" />}
          </button>
        </div>

        <nav className="flex-1 space-y-1 p-3">
          {items.map((item) => {
            const active = item.id === activeId;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => onSelect(item.id)}
                className={`flex w-full items-center justify-between rounded-xl px-3 py-2.5 text-sm font-medium transition ${
                  active
                    ? "bg-cyan-500/15 text-cyan-200"
                    : "text-slate-300 hover:bg-white/[0.05] hover:text-white"
                }`}
              >
                <span className="flex items-center gap-3 overflow-hidden">
                  <span className="shrink-0">{item.icon}</span>
                  {!collapsed && <span className="truncate">{item.label}</span>}
                </span>
                {!collapsed && item.badge !== undefined && Number(item.badge) > 0 && (
                  <span className="rounded-full bg-red-500/25 px-2 py-0.5 font-mono text-[11px] font-semibold text-red-200">
                    {item.badge}
                  </span>
                )}
              </button>
            );
          })}

          <div className="my-4 border-t border-white/[0.06]" />
          <Link
            href="/demo"
            className="flex items-center gap-3 rounded-xl px-3 py-2 text-sm font-medium text-cyan-300 hover:bg-cyan-500/10"
          >
            <Play className="h-4 w-4 shrink-0" />
            {!collapsed && <span>Demo Simulator</span>}
          </Link>
          <Link
            href="/vault"
            className="flex items-center gap-3 rounded-xl px-3 py-2 text-sm font-medium text-slate-400 hover:bg-white/[0.04] hover:text-white"
          >
            <ShieldCheck className="h-4 w-4 shrink-0" />
            {!collapsed && <span>Citizen Vault</span>}
          </Link>
          <Link
            href="/bank"
            className="flex items-center gap-3 rounded-xl px-3 py-2 text-sm font-medium text-slate-400 hover:bg-white/[0.04] hover:text-white"
          >
            <Building2 className="h-4 w-4 shrink-0" />
            {!collapsed && <span>Bank SOC</span>}
          </Link>
          <Link
            href="/"
            className="flex items-center gap-3 rounded-xl px-3 py-2 text-sm font-medium text-slate-400 hover:bg-white/[0.04] hover:text-white"
          >
            <Home className="h-4 w-4 shrink-0" />
            {!collapsed && <span>Public Home</span>}
          </Link>
        </nav>

        <div className="border-t border-white/[0.07] p-3">
          {!collapsed && (
            <div className="mb-2.5 rounded-xl bg-white/[0.03] p-2.5">
              <div className="truncate text-xs font-semibold text-white">{userLabel}</div>
              <div className="truncate font-mono text-[11px] text-slate-400">{userMeta}</div>
            </div>
          )}
          <button
            type="button"
            onClick={onLogout}
            className="flex w-full items-center justify-center gap-2 rounded-xl border border-white/[0.08] py-2 text-xs font-medium text-slate-300 transition hover:bg-white/[0.06] hover:text-white"
          >
            <LogOut className="h-3.5 w-3.5" />
            {!collapsed && <span>Sign Out</span>}
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex h-16 items-center justify-between border-b border-white/[0.07] bg-[#070B14]/85 px-4 backdrop-blur-md sm:px-6 lg:px-8">
          <div className="min-w-0">
            <h1 className="truncate text-lg font-bold tracking-tight text-white">{title}</h1>
            <p className="hidden truncate text-xs text-slate-400 sm:block">{subtitle}</p>
          </div>
          <div className="flex items-center gap-2.5">
            <StatusBadge tone={wsConnected ? "emerald" : "amber"}>
              <span
                className={`h-2 w-2 rounded-full ${
                  wsConnected ? "bg-emerald-400" : "bg-amber-400"
                }`}
              />
              {wsConnected ? "Live Stream" : "Syncing"}
            </StatusBadge>
            <Link
              href="/demo"
              className="hidden items-center gap-1.5 rounded-lg border border-cyan-500/30 bg-cyan-500/12 px-3 py-1.5 text-xs font-semibold text-cyan-200 hover:bg-cyan-500/20 sm:inline-flex"
            >
              <Play className="h-3 w-3 fill-current" />
              Demo
            </Link>
            <button
              type="button"
              onClick={onLogout}
              className="rounded-lg border border-white/10 p-2 text-slate-300 lg:hidden"
              aria-label="Sign out"
            >
              <LogOut className="h-4 w-4" />
            </button>
          </div>
        </header>

        {/* Mobile Tab Strip */}
        <div className="flex gap-1.5 overflow-x-auto border-b border-white/[0.07] bg-[#080D18] px-4 py-2 lg:hidden">
          {items.map((item) => (
            <button
              key={item.id}
              type="button"
              onClick={() => onSelect(item.id)}
              className={`inline-flex shrink-0 items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold ${
                item.id === activeId
                  ? "bg-cyan-500/18 text-cyan-200"
                  : "bg-white/[0.04] text-slate-300"
              }`}
            >
              {item.icon}
              {item.label}
            </button>
          ))}
        </div>

        <main className="obsidian-canvas flex-1 p-4 pb-20 sm:p-6 lg:p-8">{children}</main>

        {/* Mobile Quick Bottom Bar */}
        <nav className="fixed inset-x-0 bottom-0 z-30 flex items-center justify-around border-t border-white/[0.08] bg-[#070B14]/95 py-2 backdrop-blur-md lg:hidden">
          <Link href="/check" className="flex flex-col items-center gap-0.5 text-[10px] text-slate-400">
            <Search className="h-4 w-4" />
            Check
          </Link>
          <Link href="/radar" className="flex flex-col items-center gap-0.5 text-[10px] text-slate-400">
            <Radar className="h-4 w-4" />
            Radar
          </Link>
          <Link href="/vault" className="flex flex-col items-center gap-0.5 text-[10px] text-cyan-300">
            <ShieldCheck className="h-4 w-4" />
            Vault
          </Link>
          <Link href="/bank" className="flex flex-col items-center gap-0.5 text-[10px] text-slate-400">
            <Building2 className="h-4 w-4" />
            Bank
          </Link>
        </nav>
      </div>
    </div>
  );
}
