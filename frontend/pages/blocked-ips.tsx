import IPTable from "../components/IPTable";
import { blockedIPsSeed } from "../utils/mockData";

function BlockedIPsPage() {
  return (
    <div className="space-y-4">
      <section className="glass-card cyber-border rounded-2xl p-4">
        <p className="hud-label">Automated containment</p>
        <h2 className="display-font text-xl font-semibold">Blocked IPs</h2>
        <p className="mt-1 text-sm text-muted">
          These addresses were blocked automatically to protect your business systems.
        </p>
      </section>
      <IPTable rows={blockedIPsSeed} />
    </div>
  );
}

(BlockedIPsPage as typeof BlockedIPsPage & { pageTitle?: string }).pageTitle = "Blocked IPs";

export default BlockedIPsPage;
