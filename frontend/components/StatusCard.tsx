import { motion } from "framer-motion";
import { ShieldCheck, ShieldAlert, ShieldX, Clock3, Flame, Lock } from "lucide-react";
import { SecurityOverview } from "../utils/mockData";
import { formatDate } from "../utils/formatDate";

interface StatusCardProps {
  data: SecurityOverview;
  statusNote: string;
  scanMessage: string | null;
  isScanning: boolean;
  onRunSecurityScan: () => void;
}

const statusStyles = {
  SAFE: {
    icon: ShieldCheck,
    text: "text-safe",
    glow: "shadow-glowSafe",
    chip: "bg-safe/20 text-safe"
  },
  WARNING: {
    icon: ShieldAlert,
    text: "text-warning",
    glow: "shadow-glowWarning",
    chip: "bg-warning/20 text-warning"
  },
  "UNDER ATTACK": {
    icon: ShieldX,
    text: "text-danger",
    glow: "shadow-glowDanger",
    chip: "bg-danger/20 text-danger"
  },
  UNKNOWN: {
    icon: ShieldAlert,
    text: "text-cyan-200",
    glow: "shadow-[0_0_0_1px_rgba(126,244,255,.35),0_0_34px_rgba(126,244,255,.18)]",
    chip: "bg-cyan-300/20 text-cyan-100"
  }
};

export default function StatusCard({ data, statusNote, scanMessage, isScanning, onRunSecurityScan }: StatusCardProps) {
  const currentStyle = statusStyles[data.level];
  const StatusIcon = currentStyle.icon;

  return (
    <motion.section
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      className={`status-wave glass-card relative rounded-3xl p-5 md:p-6 ${currentStyle.glow}`}
    >
      <div className="pointer-events-none absolute inset-0">
        <div className="absolute right-8 top-7 h-24 w-24 rounded-full bg-cyan-200/10 blur-2xl" />
        <div className="absolute bottom-8 right-24 h-20 w-20 rounded-full bg-lime-300/10 blur-2xl" />
      </div>
      <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
        <div className="space-y-3">
          <div className={`inline-flex items-center gap-2 rounded-full px-3 py-1 text-xs font-semibold ${currentStyle.chip}`}>
            <StatusIcon className="h-4 w-4" />
            Security Status: {data.level}
          </div>
          <h2 className="display-font text-2xl font-bold tracking-tight md:text-3xl">Your business is being protected</h2>
          <p className="max-w-2xl text-sm text-muted md:text-base">{statusNote}</p>
          <div className="grid gap-2 text-sm text-muted md:grid-cols-2">
            <p className="flex items-center gap-2">
              <Flame className="h-4 w-4 text-accent" />
              Threats blocked today: <span className="font-semibold text-white">{data.threatsBlockedToday ?? "—"}</span>
            </p>
            <p className="flex items-center gap-2">
              <Lock className="h-4 w-4 text-accent" />
              Firewall protection: <span className="font-semibold text-white">{data.firewallStatus ?? "No data yet"}</span>
            </p>
            <p className="md:col-span-2">{data.suspiciousActivity ?? "No suspicious activity data is available yet."}</p>
            <p className="flex items-center gap-2 md:col-span-2">
              <Clock3 className="h-4 w-4 text-accent" />
              Last scan: <span className="font-semibold text-white">{data.lastScan ? formatDate(data.lastScan) : "Not available"}</span>
            </p>
            {scanMessage ? <p className="md:col-span-2 text-cyan-200">{scanMessage}</p> : null}
          </div>
        </div>

        <motion.button
          whileHover={{ scale: 1.03 }}
          whileTap={{ scale: 0.97 }}
          animate={isScanning ? { opacity: [1, 0.55, 1] } : { opacity: 1 }}
          transition={isScanning ? { repeat: Infinity, duration: 0.9 } : undefined}
          onClick={onRunSecurityScan}
          className="self-start rounded-xl bg-gradient-to-r from-accent to-cyan-300 px-4 py-2.5 text-sm font-bold text-zinc-950 shadow-[0_0_24px_rgba(126,244,255,.42)] transition hover:brightness-110"
        >
          {isScanning ? "Scanning..." : "Run Security Scan"}
        </motion.button>
      </div>
    </motion.section>
  );
}
