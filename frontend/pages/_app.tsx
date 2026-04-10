import type { AppProps } from "next/app";
import { AnimatePresence, motion } from "framer-motion";
import { useRouter } from "next/router";
import { useEffect, useState } from "react";
import MainLayout from "../layouts/MainLayout";
import { pageTransition, pageVariants } from "../animations/pageTransitions";
import { isAuthenticated, logoutSession } from "../utils/auth";
import "../styles/globals.css";

type AppPageProps = AppProps["Component"] & {
  pageTitle?: string;
  disableLayout?: boolean;
};
type ThemeMode = "light" | "dark";

export default function App({ Component, pageProps }: AppProps) {
  const router = useRouter();
  const CurrentComponent = Component as AppPageProps;
  const pageTitle = CurrentComponent.pageTitle ?? "Dashboard";
  const [authChecked, setAuthChecked] = useState(false);
  const [authed, setAuthed] = useState(false);
  const [theme, setTheme] = useState<ThemeMode>("light");
  const isLoginRoute = router.pathname === "/login";
  const disableLayout = CurrentComponent.disableLayout || isLoginRoute;

  useEffect(() => {
    const authenticated = isAuthenticated();
    setAuthed(authenticated);
    setAuthChecked(true);
  }, [router.pathname]);

  useEffect(() => {
    const storedTheme = window.localStorage.getItem("ui-theme");
    const initialTheme: ThemeMode = storedTheme === "dark" ? "dark" : "light";
    setTheme(initialTheme);
  }, []);

  useEffect(() => {
    document.documentElement.classList.remove("theme-light", "theme-dark");
    document.documentElement.classList.add(theme === "dark" ? "theme-dark" : "theme-light");
  }, [theme]);

  useEffect(() => {
    if (!authChecked) return;

    if (!isLoginRoute && !authed) {
      router.replace("/login");
      return;
    }

    if (isLoginRoute && authed) {
      router.replace("/dashboard");
    }
  }, [authChecked, authed, isLoginRoute, router]);

  const handleLogout = () => {
    logoutSession();
    setAuthed(false);
    router.push("/login");
  };

  const toggleTheme = () => {
    setTheme((current) => {
      const next: ThemeMode = current === "light" ? "dark" : "light";
      window.localStorage.setItem("ui-theme", next);
      return next;
    });
  };

  if (!authChecked || (!isLoginRoute && !authed) || (isLoginRoute && authed)) {
    return (
      <div className="cyber-shell flex min-h-screen items-center justify-center">
        <div className="glass-card rounded-2xl px-5 py-4 text-sm text-muted">Preparing secure workspace...</div>
      </div>
    );
  }

  const pageContent = (
    <AnimatePresence mode="wait">
      <motion.div
        key={router.asPath}
        variants={pageVariants}
        initial="initial"
        animate="enter"
        exit="exit"
        transition={pageTransition}
      >
        <Component {...pageProps} />
      </motion.div>
    </AnimatePresence>
  );

  if (disableLayout) {
    return pageContent;
  }

  return (
    <MainLayout pageTitle={pageTitle} onLogout={handleLogout} theme={theme} onToggleTheme={toggleTheme}>
      {pageContent}
    </MainLayout>
  );
}
