import ThreatFeed from "../components/ThreatFeed";
import { useThreatFeed } from "../hooks/useThreatFeed";

function LiveThreatsPage() {
  const { threats } = useThreatFeed();

  return (
    <div className="space-y-4">
      <section className="glass-card cyber-border rounded-2xl p-4">
        <p className="hud-label">Live perimeter feed</p>
        <h2 className="display-font text-xl font-semibold">Live Threat Activity</h2>
        <p className="mt-1 text-sm text-muted">
          This feed shows suspicious behavior in plain language so your team can react quickly.
        </p>
      </section>
      <ThreatFeed threats={threats} />
    </div>
  );
}

(LiveThreatsPage as typeof LiveThreatsPage & { pageTitle?: string }).pageTitle = "Live Threats";

export default LiveThreatsPage;
