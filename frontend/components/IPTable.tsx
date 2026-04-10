import { useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { ShieldBan, ShieldCheck } from "lucide-react";
import { backdropVariants, modalVariants } from "../animations/modalAnimations";
import { BlockedIPEntry } from "../utils/mockData";
import { formatDate } from "../utils/formatDate";

interface IPTableProps {
  rows: BlockedIPEntry[];
}

export default function IPTable({ rows }: IPTableProps) {
  const [ipRows, setIpRows] = useState(rows);
  const [pendingRemove, setPendingRemove] = useState<BlockedIPEntry | null>(null);

  const confirmUnblock = () => {
    if (!pendingRemove) return;
    setIpRows((current) => current.filter((row) => row.id !== pendingRemove.id));
    setPendingRemove(null);
  };

  return (
    <>
      <div className="glass-card cyber-border overflow-hidden rounded-2xl">
        <div className="overflow-x-auto">
          <table className="min-w-full text-left text-sm">
            <thead className="border-b border-cyan-200/15 text-xs uppercase text-cyan-100/80">
              <tr>
                <th className="px-4 py-3">IP address</th>
                <th className="px-4 py-3">Reason blocked</th>
                <th className="px-4 py-3">Time detected</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3 text-right">Action</th>
              </tr>
            </thead>
            <tbody>
              {ipRows.length === 0 ? (
                <tr>
                  <td colSpan={5} className="px-4 py-8 text-center text-sm text-muted">
                    No data available yet. Blocked IP records will appear once your backend is connected.
                  </td>
                </tr>
              ) : (
                ipRows.map((row) => (
                  <tr key={row.id} className="border-b border-cyan-200/10 last:border-none">
                    <td className="px-4 py-3 font-semibold text-white">{row.ip}</td>
                    <td className="px-4 py-3 text-muted">{row.reasonBlocked}</td>
                    <td className="px-4 py-3 text-muted">{formatDate(row.timeDetected)}</td>
                    <td className="px-4 py-3">
                      <span
                        className={`inline-flex rounded-full px-2 py-1 text-xs font-semibold ${
                          row.status === "Blocked" ? "bg-danger/20 text-danger" : "bg-warning/20 text-warning"
                        }`}
                      >
                        {row.status}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-right">
                      <button
                        type="button"
                        onClick={() => setPendingRemove(row)}
                        className="rounded-lg border border-cyan-200/25 px-3 py-1.5 text-xs font-semibold text-white transition hover:border-accent hover:text-accent"
                      >
                        Unblock
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      <AnimatePresence>
        {pendingRemove ? (
          <motion.div
            initial="hidden"
            animate="visible"
            exit="hidden"
            variants={backdropVariants}
            className="fixed inset-0 z-50 flex items-center justify-center bg-[#02050b]/80 px-4"
          >
            <motion.div variants={modalVariants} className="glass-card cyber-border w-full max-w-md rounded-2xl p-5">
              <div className="flex items-start gap-3">
                <ShieldBan className="mt-1 h-5 w-5 text-warning" />
                <div className="space-y-2">
                  <h3 className="text-lg font-semibold text-white">Unblock this address?</h3>
                  <p className="text-sm text-muted">
                    {pendingRemove.ip} will be allowed to connect again. Continue only if you trust this source.
                  </p>
                </div>
              </div>
              <div className="mt-5 flex justify-end gap-2">
                <button
                  type="button"
                  onClick={() => setPendingRemove(null)}
                  className="rounded-lg border border-white/15 px-4 py-2 text-sm text-white"
                >
                  Cancel
                </button>
                <button
                  type="button"
                  onClick={confirmUnblock}
                  className="inline-flex items-center gap-2 rounded-lg bg-accent px-4 py-2 text-sm font-semibold text-zinc-950"
                >
                  <ShieldCheck className="h-4 w-4" />
                  Confirm Unblock
                </button>
              </div>
            </motion.div>
          </motion.div>
        ) : null}
      </AnimatePresence>
    </>
  );
}
