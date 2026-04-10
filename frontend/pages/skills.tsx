import { PlugZap, ShieldCheck } from "lucide-react";
import { skillCards } from "../utils/mockData";

function SkillsPage() {
  return (
    <div className="space-y-4">
      <section className="glass-card cyber-border rounded-2xl p-4">
        <p className="hud-label">Assistant capabilities</p>
        <h2 className="display-font text-xl font-semibold">Skills</h2>
        <p className="mt-1 text-sm text-muted">
          These R.O.B.I.N. skills are ready to use once your data source is connected.
        </p>
      </section>

      <section className="grid gap-4 md:grid-cols-2">
        {skillCards.map((skill) => (
          <article key={skill.title} className="glass-card cyber-border rounded-2xl p-4">
            <p className="inline-flex items-center gap-2 text-accent">
              <ShieldCheck className="h-4 w-4" />
              {skill.title}
            </p>
            <p className="mt-2 text-sm text-muted">{skill.description}</p>
            <p className="mt-3 text-xs text-cyan-100">No data available yet</p>
          </article>
        ))}
      </section>

      <section className="glass-card cyber-border rounded-2xl p-5">
        <p className="inline-flex items-center gap-2 text-sm font-semibold text-cyan-100">
          <PlugZap className="h-4 w-4" />
          Connect data source
        </p>
        <p className="mt-2 text-sm text-muted">
          Connect your backend APIs to activate live skill outputs across this page.
        </p>
      </section>
    </div>
  );
}

(SkillsPage as typeof SkillsPage & { pageTitle?: string }).pageTitle = "Skills";

export default SkillsPage;
