import type { Metadata } from "next";

import { AppSidebar } from "@/components/AppSidebar";
import "./globals.css";

export const metadata: Metadata = {
  title: "AI Deal Intelligence Platform",
  description: "Phase 1 MVP for deal management and dashboard analytics"
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>
        <div className="min-h-screen bg-cloud text-ink">
          <AppSidebar />
          <main className="lg:pl-72">{children}</main>
        </div>
      </body>
    </html>
  );
}
