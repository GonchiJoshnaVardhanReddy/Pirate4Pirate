import { motion } from "framer-motion";
import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis } from "recharts";
import { cardHover } from "../animations/cardAnimations";
import StatusCard from "../components/StatusCard";
import { useSecurityStatus } from "../hooks/useSecurityStatus";

function DashboardPage() {
  const { overview, isScanning, runSecurityScan, statusNote, scanMessage } = useSecurityStatus();
  const hasChartData = overview.activitySeries.length > 0;

  return (
    <div className="space-y-5">
      <section className="glass-card cyber-border rounded-2xl px-4 py-3">
        <p className="hud-label">R.O.B.I.N. / Live posture</p>
        <p className="mt-1 text-sm text-muted">
          This dashboard is ready to show live protection status once your security backend is connected.
        </p>
      </section>

      <StatusCard
        data={overview}
        statusNote={statusNote}
        scanMessage={scanMessage}
        isScanning={isScanning}
        onRunSecurityScan={runSecurityScan}
      />

      <section className="grid gap-4 md:grid-cols-3">
        {[
          { label: "Threats blocked today", value: overview.threatsBlockedToday },
          { label: "Protection status", value: overview.firewallStatus ? "Active" : "No data yet" },
          {
            label: "Last scan",
            value: overview.lastScan
              ? new Date(overview.lastScan).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })
              : "—"
          }
        ].map((item) => (
          <motion.article
            key={item.label}
            initial="rest"
            whileHover="hover"
            variants={cardHover}
            className="glass-card rounded-2xl p-4"
          >
            <p className="hud-label">{item.label}</p>
            <p className="display-font mt-2 text-3xl font-bold text-accent">{item.value ?? "—"}</p>
          </motion.article>
        ))}
      </section>

      <section className="grid gap-4 xl:grid-cols-3">
        <article className="glass-card rounded-2xl p-4 xl:col-span-2">
          <p className="hud-label">Firewall activity</p>
          <h3 className="display-font mb-3 mt-1 text-lg font-semibold">Protection trend today</h3>
          {hasChartData ? (
            <div className="h-72 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={overview.activitySeries}>
                  <defs>
                    <linearGradient id="dashboardFill" x1="0" x2="0" y1="0" y2="1">
                      <stop offset="0%" stopColor="#d6ff66" stopOpacity={0.6} />
                      <stop offset="100%" stopColor="#d6ff66" stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(126,244,255,.15)" />
                  <XAxis dataKey="time" stroke="rgba(190,220,255,.55)" />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: "#111826",
                      border: "1px solid rgba(126,244,255,.25)",
                      borderRadius: 12
                    }}
                  />
                  <Area
                    type="monotone"
                    dataKey="blocked"
                    stroke="#7ef4ff"
                    strokeWidth={2}
                    fill="url(#dashboardFill)"
                  />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <div className="glass-card mt-2 rounded-xl border border-cyan-200/15 bg-cyan-300/5 p-4 text-sm text-muted">
              No data available yet. Connect your security backend to visualize protection trends.
            </div>
          )}
        </article>

        <article className="glass-card rounded-2xl p-4">
          <p className="hud-label">Threat radar</p>
          <h3 className="display-font mt-1 text-lg font-semibold">Active perimeter watch</h3>
          <div className="relative mt-4 h-32 overflow-hidden rounded-xl border border-cyan-200/20 bg-[#090f1b]">
            <motion.div
              animate={{ rotate: 360 }}
              transition={{ duration: 7, repeat: Infinity, ease: "linear" }}
              className="absolute left-1/2 top-1/2 h-[230px] w-[230px] -translate-x-1/2 -translate-y-1/2 rounded-full border border-cyan-200/25"
            >
              <div className="absolute left-1/2 top-1/2 h-1/2 w-[2px] -translate-x-1/2 -translate-y-full origin-bottom bg-gradient-to-t from-cyan-200/60 to-transparent" />
            </motion.div>
            <div className="absolute inset-0 bg-[radial-gradient(circle_at_center,rgba(126,244,255,.1)_0,transparent_62%)]" />
          </div>
          <div className="mt-4 rounded-xl border border-cyan-200/20 bg-cyan-300/5 p-4 text-sm text-muted">
            No live threat highlights yet. This panel will summarize important events once a data source is connected.
          </div>
        </article>
      </section>
    </div>
  );
}

(DashboardPage as typeof DashboardPage & { pageTitle?: string }).pageTitle = "Dashboard";

export default DashboardPage;
