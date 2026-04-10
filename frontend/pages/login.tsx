import { FormEvent, useState } from "react";
import { motion } from "framer-motion";
import { useRouter } from "next/router";
import { Lock, ShieldCheck } from "lucide-react";
import { loginSession } from "../utils/auth";

function LoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!email.trim() || !password.trim()) {
      setError("Please enter your work email and password.");
      return;
    }
    setError("");
    setLoading(true);
    setTimeout(() => {
      loginSession();
      router.push("/dashboard");
    }, 700);
  };

  return (
    <div className="cyber-shell relative flex min-h-screen items-center justify-center p-4">
        <div className="pointer-events-none absolute inset-0">
          <div className="absolute left-1/2 top-[14%] h-72 w-72 -translate-x-1/2 rounded-full bg-cyan-300/10 blur-3xl" />
          <div className="absolute bottom-[10%] left-[20%] h-64 w-64 rounded-full bg-lime-300/10 blur-3xl" />
        </div>

      <motion.div
        initial={{ opacity: 0, y: 18, scale: 0.98 }}
        animate={{ opacity: 1, y: 0, scale: 1 }}
        transition={{ duration: 0.35, ease: "easeOut" }}
        className="scanlines relative w-full max-w-md overflow-hidden rounded-3xl border border-cyan-200/25 bg-[var(--bg-panel)] p-6 shadow-[0_25px_90px_rgba(0,0,0,.55)]"
      >
        <div className="mb-6">
          <p className="display-font inline-flex items-center gap-2 rounded-full border border-cyan-200/30 bg-cyan-200/5 px-3 py-1 text-xs font-semibold text-cyan-100">
            <ShieldCheck className="h-4 w-4" />
            R.O.B.I.N. Security Console
          </p>
          <h1 className="display-font mt-3 text-3xl font-extrabold text-white">Secure Login</h1>
          <p className="mt-1 text-sm text-muted">
            Sign in to view live protection status for your business.
          </p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <label className="block space-y-2">
            <span className="text-xs uppercase tracking-wide text-muted">Work email</span>
            <input
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              type="email"
              placeholder="owner@business.com"
              className="w-full rounded-xl border border-cyan-200/20 bg-white/5 px-3 py-2.5 text-sm text-white outline-none ring-accent/40 placeholder:text-muted focus:ring-2"
            />
          </label>
          <label className="block space-y-2">
            <span className="text-xs uppercase tracking-wide text-muted">Password</span>
            <input
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              type="password"
              placeholder="Enter password"
              className="w-full rounded-xl border border-cyan-200/20 bg-white/5 px-3 py-2.5 text-sm text-white outline-none ring-accent/40 placeholder:text-muted focus:ring-2"
            />
          </label>

          {error ? <p className="text-sm text-rose-300">{error}</p> : null}

          <motion.button
            whileHover={{ scale: 1.01 }}
            whileTap={{ scale: 0.98 }}
            type="submit"
            className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-accent to-cyan-300 px-4 py-2.5 text-sm font-bold text-zinc-950 shadow-[0_0_26px_rgba(126,244,255,.35)]"
          >
            <Lock className="h-4 w-4" />
            {loading ? "Securing Access..." : "Login to Dashboard"}
          </motion.button>
        </form>

        <p className="mt-4 text-xs text-muted">
          Demo mode: enter any email/password to continue.
        </p>
      </motion.div>
    </div>
  );
}

(LoginPage as typeof LoginPage & { pageTitle?: string; disableLayout?: boolean }).pageTitle = "Login";
(LoginPage as typeof LoginPage & { pageTitle?: string; disableLayout?: boolean }).disableLayout = true;

export default LoginPage;
