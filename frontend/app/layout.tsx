import type { Metadata } from "next";
import { BarChart3, Bot, BriefcaseBusiness, FileText, Gauge, Settings, ShieldAlert } from "lucide-react";

import "./globals.css";

export const metadata: Metadata = {
  title: "AI Deal Intelligence Platform",
  description: "Phase 1 MVP for deal management and dashboard analytics"
};

const navItems = [
  { label: "Dashboard", icon: Gauge, active: true },
  { label: "Deals", icon: BriefcaseBusiness, active: false },
  { label: "Documents", icon: FileText, active: false },
  { label: "AI Assistant", icon: Bot, active: false },
  { label: "Risks", icon: ShieldAlert, active: false },
  { label: "Financial Analytics", icon: BarChart3, active: false },
  { label: "Settings", icon: Settings, active: false }
];

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>
        <div className="min-h-screen bg-cloud text-ink">
          <aside className="fixed inset-y-0 left-0 hidden w-72 border-r border-line bg-white px-5 py-6 lg:block">
            <div className="mb-8">
              <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">MVP Track</p>
              <h1 className="mt-2 text-xl font-semibold text-ink">AI Deal Intelligence</h1>
            </div>
            <nav className="space-y-1">
              {navItems.map((item) => {
                const Icon = item.icon;
                return (
                  <div
                    className={`flex h-11 items-center gap-3 rounded-md px-3 text-sm font-medium ${
                      item.active ? "bg-blue-50 text-signal" : "text-slate-600"
                    }`}
                    key={item.label}
                  >
                    <Icon className="h-4 w-4" />
                    <span>{item.label}</span>
                  </div>
                );
              })}
            </nav>
          </aside>
          <main className="lg:pl-72">{children}</main>
        </div>
      </body>
    </html>
  );
}
