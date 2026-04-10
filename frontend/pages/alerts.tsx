import { useState } from "react";
import AlertCard from "../components/AlertCard";
import { alertsSeed } from "../utils/mockData";

function AlertsPage() {
  const [openAlertId, setOpenAlertId] = useState<string | null>(alertsSeed[0]?.id ?? null);

  return (
    <div className="space-y-4">
      <section className="glass-card cyber-border rounded-2xl p-4">
        <p className="hud-label">Actionable alerts</p>
        <h2 className="display-font text-xl font-semibold">Alerts & Fix Suggestions</h2>
        <p className="mt-1 text-sm text-muted">
          Each alert explains what happened, why it matters, and what to do next.
        </p>
      </section>
      {alertsSeed.length === 0 ? (
        <section className="glass-card cyber-border rounded-2xl p-5">
          <p className="hud-label">No alerts yet</p>
          <p className="mt-2 text-sm text-muted">
            No data available yet. Security alerts will appear here after integration.
          </p>
        </section>
      ) : (
        <div className="space-y-3">
          {alertsSeed.map((alert) => (
            <AlertCard
              key={alert.id}
              alert={alert}
              isOpen={openAlertId === alert.id}
              onToggle={() => setOpenAlertId((current) => (current === alert.id ? null : alert.id))}
            />
          ))}
        </div>
      )}
    </div>
  );
}

(AlertsPage as typeof AlertsPage & { pageTitle?: string }).pageTitle = "Alerts & Fixes";

export default AlertsPage;
