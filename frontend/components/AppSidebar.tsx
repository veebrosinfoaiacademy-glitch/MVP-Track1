"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { BarChart3, Bot, BriefcaseBusiness, FileText, Gauge, Settings, ShieldAlert } from "lucide-react";

const navItems = [
  { label: "Dashboard", icon: Gauge, href: "/" },
  { label: "Deals", icon: BriefcaseBusiness, href: "/deals" },
  { label: "Documents", icon: FileText, href: "/documents" },
  { label: "AI Assistant", icon: Bot, href: "/ai" },
  { label: "Risks", icon: ShieldAlert, href: "/risks" },
  { label: "Financial Analytics", icon: BarChart3, href: "/financials" },
  { label: "Settings", icon: Settings, href: "/settings" }
];

function isActive(pathname: string, href: string) {
  if (href === "/") return pathname === "/";
  return pathname === href || pathname.startsWith(`${href}/`);
}

export function AppSidebar() {
  const pathname = usePathname();

  return (
    <aside className="fixed inset-y-0 left-0 hidden w-72 border-r border-line bg-white px-5 py-6 lg:block">
      <div className="mb-8">
        <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">MVP Track</p>
        <h1 className="mt-2 text-xl font-semibold text-ink">AI Deal Intelligence</h1>
      </div>
      <nav className="space-y-1">
        {navItems.map((item) => {
          const Icon = item.icon;
          const active = isActive(pathname, item.href);
          return (
            <Link
              className={`flex h-11 items-center gap-3 rounded-md px-3 text-sm font-medium ${
                active ? "bg-blue-50 text-signal" : "text-slate-600 hover:bg-slate-50 hover:text-signal"
              }`}
              href={item.href}
              key={item.label}
            >
              <Icon className="h-4 w-4" />
              <span>{item.label}</span>
            </Link>
          );
        })}
      </nav>
    </aside>
  );
}
