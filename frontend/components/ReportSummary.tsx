import { Download, Shield } from "lucide-react";
import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis } from "recharts";
import { ReportsSummaryData } from "../utils/mockData";

interface ReportSummaryProps {
  summary: ReportsSummaryData;
}

export default function ReportSummary({ summary }: ReportSummaryProps) {
  const hasTrend = summary.weeklyTrend.length > 0;
  const riskTone =
    summary.riskLevelIndicator === "Low"
      ? "bg-safe/20 text-safe"
      : summary.riskLevelIndicator === "Medium"
        ? "bg-warning/20 text-warning"
        : summary.riskLevelIndicator === "High"
          ? "bg-danger/20 text-danger"
          : "bg-cyan-300/20 text-cyan-100";

  return (
    <div className="space-y-5">
      <section className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        <article className="glass-card cyber-border rounded-2xl p-4">
          <p className="hud-label">Threats blocked today</p>
          <p className="display-font mt-2 text-3xl font-bold text-white">{summary.threatsBlockedToday ?? "—"}</p>
        </article>
        <article className="glass-card cyber-border rounded-2xl p-4">
          <p className="hud-label">Most common attack type</p>
          <p className="mt-2 text-lg font-semibold text-white">{summary.mostCommonAttackType ?? "No data yet"}</p>
        </article>
        <article className="glass-card cyber-border rounded-2xl p-4">
          <p className="hud-label">Risk level indicator</p>
          <p className={`mt-2 inline-flex rounded-full px-3 py-1 text-sm font-semibold ${riskTone}`}>
            {summary.riskLevelIndicator ?? "Not available"}
          </p>
        </article>
        <article className="glass-card cyber-border rounded-2xl p-4">
          <p className="hud-label">Protection status</p>
          <p className="mt-2 text-sm text-white">{summary.protectionStatus ?? "No protection status data yet."}</p>
        </article>
      </section>

      <section className="glass-card cyber-border rounded-2xl p-4 md:p-5">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <div>
            <p className="hud-label">Weekly security activity</p>
            <h3 className="display-font text-lg font-semibold text-white">Threats stopped over 7 days</h3>
          </div>
          <button
            type="button"
            className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-accent to-cyan-300 px-4 py-2 text-sm font-semibold text-zinc-950 shadow-[0_0_24px_rgba(126,244,255,.35)]"
          >
            <Download className="h-4 w-4" />
            Download Report
          </button>
        </div>

        {hasTrend ? (
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={summary.weeklyTrend} margin={{ top: 10, right: 10, left: 0, bottom: 0 }}>
                <defs>
                  <linearGradient id="trendFill" x1="0" x2="0" y1="0" y2="1">
                    <stop offset="0%" stopColor="#7ef4ff" stopOpacity={0.55} />
                    <stop offset="100%" stopColor="#7ef4ff" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="4 4" stroke="rgba(126,244,255,.14)" />
                <XAxis dataKey="day" stroke="rgba(190,220,255,.5)" />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#101827",
                    border: "1px solid rgba(126,244,255,.25)",
                    borderRadius: 12,
                    color: "#fff"
                  }}
                />
                <Area
                  type="monotone"
                  dataKey="blocked"
                  stroke="#7ef4ff"
                  strokeWidth={2}
                  fill="url(#trendFill)"
                  activeDot={{ r: 6, fill: "#7ef4ff", stroke: "#090b11", strokeWidth: 2 }}
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        ) : (
          <div className="rounded-xl border border-cyan-200/15 bg-cyan-300/5 p-4 text-sm text-muted">
            No data available yet. Weekly report charts will appear after integration.
          </div>
        )}
      </section>

      <section className="glass-card cyber-border rounded-2xl p-4">
        <p className="inline-flex items-center gap-2 text-sm text-accent">
          <Shield className="h-4 w-4" />
          Simple summary for business owners
        </p>
        <p className="mt-2 text-sm text-muted">
          This section will generate business-friendly protection summaries once live data is connected.
        </p>
      </section>
    </div>
  );
}
