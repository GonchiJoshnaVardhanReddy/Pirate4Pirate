import ReportSummary from "../components/ReportSummary";
import { reportSummarySeed } from "../utils/mockData";

function ReportsPage() {
  return (
    <div className="space-y-4">
      <section className="glass-card cyber-border rounded-2xl p-4">
        <p className="hud-label">Business summary</p>
        <h2 className="display-font text-xl font-semibold">Reports</h2>
        <p className="mt-1 text-sm text-muted">
          A simple daily view of how well your protections are performing.
        </p>
      </section>
      <ReportSummary summary={reportSummarySeed} />
    </div>
  );
}

(ReportsPage as typeof ReportsPage & { pageTitle?: string }).pageTitle = "Reports";

export default ReportsPage;
