import { NavLink, Outlet } from "react-router-dom";

import { HealthBadge } from "../common/HealthBadge";
import { navItems } from "./navItems";

function Logo() {
  return (
    <div className="flex items-center gap-2">
      <img src="/favicon.svg" alt="" className="h-8 w-8" />
      <div className="leading-tight">
        <p className="text-base font-semibold tracking-tight text-ink">Vyapnexa AI</p>
        <p className="text-[11px] text-muted">Verified business insights</p>
      </div>
    </div>
  );
}

export function AppLayout() {
  return (
    <div className="flex h-full">
      {/* Laptop: sidebar */}
      <aside className="hidden w-60 shrink-0 flex-col border-r border-line bg-card px-4 py-5 md:flex">
        <Logo />
        <nav aria-label="Main" className="mt-8 flex flex-col gap-1">
          {navItems.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === "/"}
              className={({ isActive }) =>
                `flex items-center gap-3 rounded-lg px-3 py-2 text-sm transition-colors ${
                  isActive
                    ? "bg-brand-soft font-medium text-brand"
                    : "text-muted hover:bg-paper hover:text-ink"
                }`
              }
            >
              <Icon size={18} aria-hidden="true" />
              {label}
            </NavLink>
          ))}
        </nav>
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex items-center justify-between gap-3 border-b border-line bg-card px-4 py-3 md:px-8">
          <div className="md:hidden">
            <Logo />
          </div>
          <div className="ml-auto">
            <HealthBadge />
          </div>
        </header>

        <main className="flex-1 overflow-y-auto px-4 pt-6 pb-24 md:px-8 md:pb-10">
          <Outlet />
        </main>
      </div>

      {/* Mobile: bottom navigation */}
      <nav
        aria-label="Main mobile"
        className="fixed inset-x-0 bottom-0 z-10 grid grid-cols-5 border-t border-line bg-card pb-[env(safe-area-inset-bottom)] md:hidden"
      >
        {navItems.map(({ to, shortLabel, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            end={to === "/"}
            className={({ isActive }) =>
              `flex flex-col items-center gap-1 py-2 text-[11px] ${
                isActive ? "font-medium text-brand" : "text-muted"
              }`
            }
          >
            <Icon size={20} aria-hidden="true" />
            {shortLabel}
          </NavLink>
        ))}
      </nav>
    </div>
  );
}
