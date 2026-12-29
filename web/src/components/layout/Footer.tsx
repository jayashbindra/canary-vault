import Link from "next/link";
import { Lock } from "lucide-react";
import { CanaryLogo } from "@/components/brand/CanaryLogo";

export function Footer() {
  return (
    <footer className="no-print border-t border-white/[0.07] bg-[#060911]">
      <div className="mx-auto max-w-7xl px-4 py-12 sm:px-6 lg:px-8">
        <div className="flex flex-col gap-8 md:flex-row md:items-start md:justify-between">
          <div className="max-w-sm">
            <div className="flex items-center gap-2.5">
              <CanaryLogo size={26} />
              <span className="text-sm font-bold text-white">CanaryVault</span>
            </div>
            <p className="mt-3 text-sm leading-relaxed text-slate-400">
              Two-way banking defense combining citizen anti-scam tooling with
              self-defending Canary honeytokens for financial institutions.
            </p>
            <div className="mt-4 inline-flex items-center gap-2 rounded-lg border border-emerald-500/20 bg-emerald-500/10 px-3 py-1.5 text-xs font-medium text-emerald-300">
              <Lock className="h-3.5 w-3.5" />
              Zero-Credential Policy: No UPI PIN, OTP, or Aadhaar/PAN ever stored.
            </div>
          </div>

          <div className="grid grid-cols-2 gap-8 sm:grid-cols-3">
            <div>
              <h3 className="text-xs font-semibold uppercase tracking-widest text-slate-400">
                Public Shield
              </h3>
              <ul className="mt-3 space-y-2 text-sm text-slate-300">
                <li><Link href="/check" className="hover:text-white">Scam Checker</Link></li>
                <li><Link href="/radar" className="hover:text-white">India Scam Radar</Link></li>
                <li><Link href="/report" className="hover:text-white">1930 Evidence Builder</Link></li>
              </ul>
            </div>
            <div>
              <h3 className="text-xs font-semibold uppercase tracking-widest text-slate-400">
                Portals
              </h3>
              <ul className="mt-3 space-y-2 text-sm text-slate-300">
                <li><Link href="/vault" className="hover:text-white">User Vault</Link></li>
                <li><Link href="/bank" className="hover:text-white">Bank SOC Portal</Link></li>
                <li><Link href="/demo" className="hover:text-white">Demo Simulator</Link></li>
              </ul>
            </div>
            <div>
              <h3 className="text-xs font-semibold uppercase tracking-widest text-slate-400">
                Helplines (India)
              </h3>
              <ul className="mt-3 space-y-2 text-sm text-slate-300">
                <li>Cybercrime: <span className="font-mono text-white">1930</span></li>
                <li><a href="https://cybercrime.gov.in" target="_blank" rel="noreferrer" className="hover:text-white">cybercrime.gov.in</a></li>
                <li><a href="https://sancharsaathi.gov.in/sfc/" target="_blank" rel="noreferrer" className="hover:text-white">Sanchar Saathi Chakshu</a></li>
              </ul>
            </div>
          </div>
        </div>
        <div className="mt-10 border-t border-white/[0.06] pt-6 text-xs text-slate-500">
          CanaryVault Hackathon &amp; Engineering Platform. Demo identities and canary records are synthetic.
        </div>
      </div>
    </footer>
  );
}
