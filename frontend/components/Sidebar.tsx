import Link from "next/link";
import { useRouter } from "next/router";
import { motion } from "framer-motion";
import {
  Activity,
  Ban,
  BellRing,
  BrainCog,
  Home,
  LayoutPanelLeft,
  PanelLeftClose,
  PanelLeftOpen
} from "lucide-react";
import { useEffect, useState } from "react";

interface SidebarProps {
  mobileOpen: boolean;
  onCloseMobile: () => void;
}

const navItems = [
  { label: "Dashboard", href: "/dashboard", icon: Home },
  { label: "Live Threats", href: "/live-threats", icon: Activity },
  { label: "Alerts & Fixes", href: "/alerts", icon: BellRing },
  { label: "Blocked IPs", href: "/blocked-ips", icon: Ban },
  { label: "Reports", href: "/reports", icon: LayoutPanelLeft },
  { label: "Skills", href: "/skills", icon: BrainCog }
];

export default function Sidebar({ mobileOpen, onCloseMobile }: SidebarProps) {
  const router = useRouter();
  const [collapsed, setCollapsed] = useState(true);
  const [hovered, setHovered] = useState(false);
  const [isMobile, setIsMobile] = useState(false);
  const expanded = !isMobile && (!collapsed || hovered);

  useEffect(() => {
    const updateViewport = () => {
      const mobile = window.innerWidth < 1024;
      setIsMobile(mobile);
      if (mobile) {
        setCollapsed(true);
      }
    };

    updateViewport();
    window.addEventListener("resize", updateViewport);
    return () => window.removeEventListener("resize", updateViewport);
  }, []);

  return (
    <>
      {isMobile && mobileOpen ? <div className="fixed inset-0 z-30 bg-black/55 lg:hidden" onClick={onCloseMobile} /> : null}
      <motion.aside
        initial={false}
        animate={
          isMobile
            ? { x: mobileOpen ? 0 : -320 }
            : { width: expanded ? 240 : 84 }
        }
        transition={{ duration: 0.24, ease: "easeOut" }}
        onMouseEnter={() => !isMobile && setHovered(true)}
        onMouseLeave={() => !isMobile && setHovered(false)}
        className="fixed left-0 top-0 z-40 h-full w-64 border-r border-cyan-300/15 bg-[var(--bg-panel)] p-3 lg:static lg:w-auto"
      >
        <div className="flex h-full flex-col">
          <div className="mb-6 flex items-center justify-between px-2 pt-2">
            <div className="inline-flex items-center gap-2">
              <span className="rounded-xl bg-accent p-2 text-zinc-900">
                <ShieldMark />
              </span>
              {expanded ? <p className="display-font text-sm font-semibold">R.O.B.I.N.</p> : null}
            </div>
            {!isMobile ? (
              <button
                type="button"
                onClick={() => setCollapsed((state) => !state)}
                className="rounded-lg border border-white/10 p-1.5 text-muted transition hover:text-white"
              >
                {collapsed ? <PanelLeftOpen className="h-4 w-4" /> : <PanelLeftClose className="h-4 w-4" />}
              </button>
            ) : null}
          </div>

          <nav className="space-y-1">
            {navItems.map((item) => {
              const Icon = item.icon;
              const active = router.pathname === item.href;
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  onClick={onCloseMobile}
                  className={`group flex items-center gap-3 rounded-xl px-3 py-3 text-sm transition ${
                    active
                      ? "bg-gradient-to-r from-accent to-cyan-300 text-zinc-900"
                      : "text-muted hover:border hover:border-cyan-200/25 hover:bg-cyan-300/5 hover:text-white"
                  }`}
                >
                  <Icon className="h-4 w-4" />
                  {expanded ? <span className="font-semibold">{item.label}</span> : null}
                </Link>
              );
            })}
          </nav>
        </div>
      </motion.aside>
    </>
  );
}

function ShieldMark() {
  return (
    <svg viewBox="0 0 24 24" fill="none" className="h-4 w-4">
      <path
        d="M6.5 4.8L12 2.5l5.5 2.3v6.9c0 4.4-2.7 8.4-5.5 9.8-2.8-1.4-5.5-5.4-5.5-9.8V4.8z"
        stroke="currentColor"
        strokeWidth="1.8"
      />
      <path d="M8.8 12.1l2 2 4.5-4.5" stroke="currentColor" strokeWidth="1.8" />
    </svg>
  );
}
