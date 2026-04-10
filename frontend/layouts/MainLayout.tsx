import { ReactNode, useState } from "react";
import Sidebar from "../components/Sidebar";
import Header from "../components/Header";
import ChatbotWidget from "../components/ChatbotWidget";

interface MainLayoutProps {
  pageTitle: string;
  children: ReactNode;
  onLogout?: () => void;
  theme: "light" | "dark";
  onToggleTheme: () => void;
}

export default function MainLayout({ pageTitle, children, onLogout, theme, onToggleTheme }: MainLayoutProps) {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  return (
    <div className="cyber-shell min-h-screen p-2 md:p-4">
      <div className="panel-dot-grid cyber-frame scanlines relative mx-auto flex min-h-[calc(100vh-1rem)] max-w-[1500px] overflow-hidden rounded-[30px] shadow-panel md:min-h-[calc(100vh-2rem)]">
        <div className="pointer-events-none absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-cyan-200/80 to-transparent" />
        <div className="pointer-events-none absolute -left-24 top-10 h-48 w-48 rounded-full bg-cyan-300/10 blur-3xl" />
        <div className="pointer-events-none absolute -right-20 bottom-12 h-56 w-56 rounded-full bg-lime-300/10 blur-3xl" />
        <Sidebar mobileOpen={mobileMenuOpen} onCloseMobile={() => setMobileMenuOpen(false)} />

        <main className="relative flex min-h-full flex-1 flex-col lg:ml-0">
          <div className="lg:hidden" />
          <Header
            pageTitle={pageTitle}
            onMenuClick={() => setMobileMenuOpen(true)}
            onLogout={onLogout}
            theme={theme}
            onToggleTheme={onToggleTheme}
          />
          <div className="flex-1 overflow-y-auto p-4 md:p-6">{children}</div>
        </main>
      </div>

      <ChatbotWidget />
    </div>
  );
}
