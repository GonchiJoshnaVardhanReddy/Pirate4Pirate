import { motion } from "framer-motion";
import { ShieldBan, Globe, Clock4 } from "lucide-react";
import { slideInCard } from "../animations/cardAnimations";
import { ThreatEntry } from "../utils/mockData";
import { formatDate } from "../utils/formatDate";

interface ThreatFeedProps {
  threats: ThreatEntry[];
}

export default function ThreatFeed({ threats }: ThreatFeedProps) {
  if (threats.length === 0) {
    return (
      <div className="glass-card cyber-border rounded-2xl p-5">
        <p className="hud-label">No live threats yet</p>
        <p className="mt-2 text-sm text-muted">
          No data available yet. Connect your backend to stream real-time threat activity.
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-3">
      {threats.map((threat, index) => (
        <motion.article
          key={threat.id}
          custom={index}
          variants={slideInCard}
          initial="hidden"
          animate="visible"
          className="glass-card cyber-border relative overflow-hidden rounded-2xl p-4"
        >
          <div className="pointer-events-none absolute left-0 top-0 h-full w-1 bg-gradient-to-b from-cyan-300 via-accent to-cyan-300" />
          <div className="flex flex-col gap-3 md:flex-row md:items-start md:justify-between">
            <div className="space-y-2">
              <p className="inline-flex items-center gap-2 rounded-full border border-cyan-200/20 bg-zinc-900/80 px-3 py-1 text-xs text-cyan-100">
                <Globe className="h-3.5 w-3.5" />
                {threat.ip}
              </p>
              <p className="text-base font-semibold text-white">{threat.description}</p>
              <p className="text-sm text-muted">{threat.action}</p>
            </div>
            <div className="flex items-center gap-2 text-xs text-muted md:flex-col md:items-end">
              <ShieldBan className="h-4 w-4 text-danger" />
              Protected
              <Clock4 className="ml-3 h-4 w-4 text-accent" />
              {formatDate(threat.timestamp)}
            </div>
          </div>
        </motion.article>
      ))}
    </div>
  );
}
