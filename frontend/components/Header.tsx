import { Bell, LogOut, Menu, Moon, Search, Shield, Sun } from "lucide-react";
import { formatDate } from "../utils/formatDate";

interface HeaderProps {
  pageTitle: string;
  onMenuClick: () => void;
  onLogout?: () => void;
  theme: "light" | "dark";
  onToggleTheme: () => void;
}

export default function Header({ pageTitle, onMenuClick, onLogout, theme, onToggleTheme }: HeaderProps) {
  return (
    <header className="flex flex-wrap items-center justify-between gap-3 border-b border-white/10 px-4 py-4 md:px-6">
      <div className="flex items-center gap-3">
        <button
          type="button"
          onClick={onMenuClick}
          className="rounded-lg border border-white/10 p-2 text-muted lg:hidden"
          aria-label="Open navigation"
        >
          <Menu className="h-4 w-4" />
        </button>
        <div>
          <p className="hud-label">R.O.B.I.N. Dashboard</p>
          <h1 className="display-font text-xl font-bold md:text-2xl">{pageTitle}</h1>
        </div>
      </div>

      <div className="flex items-center gap-2 md:gap-3">
        <div className="hidden items-center gap-2 rounded-xl border border-cyan-300/20 bg-cyan-300/5 px-3 py-2 text-xs text-cyan-100 md:flex">
          <Shield className="h-3.5 w-3.5 text-cyan-200" />
          Protection active · {formatDate(new Date())}
        </div>
        <button type="button" className="rounded-xl border border-white/10 p-2 text-muted transition hover:text-white">
          <Search className="h-4 w-4" />
        </button>
        <button type="button" className="rounded-xl border border-white/10 p-2 text-muted transition hover:text-white">
          <Bell className="h-4 w-4" />
        </button>
        <button
          type="button"
          className="rounded-xl bg-accent px-3 py-2 text-xs font-semibold text-zinc-950 shadow-[0_0_22px_rgba(184,255,108,.4)] transition hover:bg-accentSoft"
        >
          Check Alerts
        </button>
        <button
          type="button"
          onClick={onToggleTheme}
          className="inline-flex items-center gap-1 rounded-xl border border-cyan-200/25 bg-cyan-300/10 px-3 py-2 text-xs font-semibold text-cyan-100"
        >
          {theme === "dark" ? <Sun className="h-3.5 w-3.5" /> : <Moon className="h-3.5 w-3.5" />}
          {theme === "dark" ? "Normal mode" : "Dark mode"}
        </button>
        {onLogout ? (
          <button
            type="button"
            onClick={onLogout}
            className="inline-flex items-center gap-1 rounded-xl border border-rose-300/20 bg-rose-300/5 px-3 py-2 text-xs font-semibold text-rose-100 transition hover:border-rose-300/40"
          >
            <LogOut className="h-3.5 w-3.5" />
            Logout
          </button>
        ) : null}
      </div>
    </header>
  );
}
