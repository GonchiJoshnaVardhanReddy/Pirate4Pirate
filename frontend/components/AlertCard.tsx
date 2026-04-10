import { AnimatePresence, motion } from "framer-motion";
import { ChevronDown, ShieldAlert } from "lucide-react";
import { AlertItem } from "../utils/mockData";

interface AlertCardProps {
  alert: AlertItem;
  isOpen: boolean;
  onToggle: () => void;
}

export default function AlertCard({ alert, isOpen, onToggle }: AlertCardProps) {
  const severityTone = alert.severity === "high" ? "text-danger" : "text-warning";

  return (
    <motion.article layout className="glass-card cyber-border overflow-hidden rounded-2xl">
      <button
        type="button"
        onClick={onToggle}
        className="flex w-full items-center justify-between gap-4 px-4 py-4 text-left md:px-5"
      >
        <div className="space-y-1">
          <p className={`inline-flex items-center gap-2 text-xs font-semibold uppercase tracking-wide ${severityTone}`}>
            <ShieldAlert className="h-3.5 w-3.5" />
            {alert.severity === "high" ? "High priority" : "Needs attention"}
          </p>
          <h3 className="display-font text-base font-semibold text-white md:text-lg">{alert.riskDetected}</h3>
        </div>
        <motion.div animate={{ rotate: isOpen ? 180 : 0 }} transition={{ duration: 0.25 }}>
          <ChevronDown className="h-5 w-5 text-muted" />
        </motion.div>
      </button>

      <AnimatePresence initial={false}>
        {isOpen ? (
          <motion.div
            key="content"
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: "auto" }}
            exit={{ opacity: 0, height: 0 }}
            transition={{ duration: 0.3, ease: "easeOut" }}
            className="border-t border-cyan-200/15 bg-cyan-300/5 px-4 py-4 md:px-5"
          >
            <div className="space-y-4 text-sm">
              <div>
                <p className="mb-1 text-xs uppercase tracking-wide text-accent">Why this matters</p>
                <p className="text-muted">{alert.whyItMatters}</p>
              </div>
              <div>
                <p className="mb-1 text-xs uppercase tracking-wide text-accent">Suggested fix</p>
                <p className="text-white">{alert.suggestedFix}</p>
              </div>
            </div>
          </motion.div>
        ) : null}
      </AnimatePresence>
    </motion.article>
  );
}
