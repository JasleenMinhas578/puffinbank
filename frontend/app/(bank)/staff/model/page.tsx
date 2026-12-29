import type { Metadata } from "next";
import { redirect } from "next/navigation";

import { PageHead } from "@/components/PageHead";
import { api } from "@/lib/api";
import { formatDateTime } from "@/lib/money";
import { requireUser } from "@/lib/session";
import type { ModelMeasures, ModelOverview } from "@/lib/types";

import { ModelButton } from "./ModelButtons";

export const metadata: Metadata = { title: "Fraud model" };

const percent = (value: number) => `${(value * 100).toFixed(value < 0.1 && value > 0 ? 1 : 0)}%`;
const DRIFT_WORDS = { stable: "Stable", watch: "Watch", drifted: "Drifted", "not enough data": "Not enough data" } as const;

function Measures({ name, m }: { name: string; m: ModelMeasures }) {
  return (
    <tr>
      <th scope="row">{name}</th>
      <td className="num strong">{percent(m.recall)}</td>
      <td className="num strong">{percent(m.precision)}</td>
      <td className="num">{percent(m.false_positive_rate)}</td>
      <td className="num">{m.average_precision.toFixed(2)}</td>
      <td className="num">{m.caught}</td><td className="num">{m.missed}</td><td className="num">{m.false_alarms}</td>
    </tr>
  );
}

export default async function ModelPage() {
  const user = await requireUser();
  if (user.role !== "admin") redirect(user.role === "customer" ? "/accounts" : "/staff");
  const data = await api<ModelOverview>("/admin/model");
  const latest = data.models[0];
  const live = data.models.find((model) => model.active);
  const drifted = data.drift.filter((row) => row.status === "drifted").length;
  const largest = latest ? Math.max(...latest.weights.map(Math.abs), 0.01) : 1;

  return (
    <>
      <PageHead title="Fraud model">
        {live
          ? `Live transfers are scored by model version ${live.version}. You can retrain it, compare it with the rules, or switch back.`
          : "Live transfers are scored by the fixed rules. Train a model from reviewed transfers, check it, then switch it on."}
      </PageHead>

      <dl className="tiles">
        <div><dt>Scoring live transfers</dt><dd>{live ? `Model v${live.version}` : "Rules"}</dd></div>
        <div><dt>Reviewed transfers to learn from</dt><dd>{data.labels.usable.toLocaleString("en-US")}</dd></div>
        <div><dt>Confirmed fraud among them</dt><dd>{data.labels.fraud}</dd></div>
        <div><dt>{latest ? "New since the last training" : "Models trained"}</dt><dd>{latest ? data.labels.since_training : 0}</dd></div>
      </dl>

      <div className="quick">
        <ModelButton step="train" label={latest ? "Train a new version" : "Train the first model"} pendingLabel="Training…" primary />
        {latest && !latest.active && <ModelButton step="use" version={latest.version} label={`Switch live scoring to version ${latest.version}`} pendingLabel="Switching…" />}
        {live && <ModelButton step="rules" label="Switch back to the rules" pendingLabel="Switching…" />}
      </div>
      <p className="hint">Training never switches a model on. A person compares the numbers first, then decides. Both steps are written to the audit log.</p>

      {!latest ? (
        <div className="tablewrap"><p className="empty"><strong>No model has been trained yet.</strong>Training uses the oldest 80% of reviewed transfers and tests on the newest 20%.</p></div>
      ) : (
        <>
          <h2 className="caption">Accuracy of version {latest.version}, on the newest {latest.metrics.test_rows} transfers it never saw</h2>
          <div className="tablewrap">
            <table className="table">
              <thead>
                <tr>
                  <th scope="col">Scorer</th><th scope="col" className="num">Fraud caught (recall)</th><th scope="col" className="num">Holds that were fraud (precision)</th>
                  <th scope="col" className="num">Genuine transfers held</th><th scope="col" className="num">Average precision</th>
                  <th scope="col" className="num">Caught</th><th scope="col" className="num">Missed</th><th scope="col" className="num">False alarms</th>
                </tr>
              </thead>
              <tbody>
                <Measures name={`Model version ${latest.version}`} m={latest.metrics.model} />
                <Measures name="The fixed rules" m={latest.metrics.rules} />
              </tbody>
            </table>
          </div>
          <p className="hint">
            The test set holds {latest.metrics.test_fraud} fraud cases, so one case moves recall by about {Math.round(100 / Math.max(latest.metrics.test_fraud, 1))} points. Treat small differences with care. All data here is synthetic.
          </p>

          <div className="split split--even">
            <div>
              <h2 className="caption">What version {latest.version} learned</h2>
              <div className="tablewrap">
                <table className="table">
                  <thead><tr><th scope="col">Input</th><th scope="col">Pull on the score</th><th scope="col" className="num">Weight</th></tr></thead>
                  <tbody>
                    {data.inputs.map((input, i) => (
                      <tr key={input}>
                        <td>{input}</td>
                        <td><span className="meter" role="img" aria-label={latest.weights[i] >= 0 ? "Raises the score" : "Lowers the score"}><span style={{ width: `${Math.round((Math.abs(latest.weights[i]) / largest) * 100)}%` }} /></span></td>
                        <td className="num">{latest.weights[i] >= 0 ? "+" : "−"}{Math.abs(latest.weights[i]).toFixed(2)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <p className="hint">A bigger weight means that input moves the score more. The model is these six weights plus one starting value, and nothing else.</p>
            </div>
            <div>
              <h2 className="caption">Drift: the last 14 days against version {data.drift_from_version}&rsquo;s training data</h2>
              <div className="tablewrap">
                <table className="table">
                  <thead><tr><th scope="col">Input</th><th scope="col" className="num">When trained</th><th scope="col" className="num">Now</th><th scope="col" className="num">Shift (PSI)</th><th scope="col">Status</th></tr></thead>
                  <tbody>
                    {data.drift.map((row) => (
                      <tr key={row.input} data-status={row.status === "drifted" ? "held" : undefined}>
                        <td>{row.input}</td>
                        <td className="num">{row.trained_mean.toFixed(2)}</td>
                        <td className="num">{row.recent_mean === null ? "" : row.recent_mean.toFixed(2)}</td>
                        <td className="num">{row.psi === null ? "" : row.psi.toFixed(2)}</td>
                        <td className={row.status === "drifted" ? "strong" : undefined}>{DRIFT_WORDS[row.status]}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <p className="hint">
                {drifted > 0 ? `${drifted} ${drifted === 1 ? "input has" : "inputs have"} drifted. Recent transfers no longer look like the training data, so retrain and compare.` : "Recent transfers still look like the training data."}{" "}
                Shift under 0.10 is stable, 0.10 to 0.25 is worth watching, above 0.25 has drifted. Based on {data.recent_transfers} recent transfers.
              </p>
            </div>
          </div>
        </>
      )}

      <h2 className="caption">Week by week</h2>
      <div className="tablewrap">
        <table className="table">
          <thead><tr><th scope="col">Week starting</th><th scope="col" className="num">Transfers</th><th scope="col" className="num">Held</th><th scope="col" className="num">Hold rate</th><th scope="col" className="num">Confirmed fraud</th></tr></thead>
          <tbody>
            {data.weekly.map((week) => (
              <tr key={week.week}>
                <td>{week.week}</td><td className="num">{week.transfers}</td><td className="num">{week.held}</td>
                <td className="num">{percent(week.transfers ? week.held / week.transfers : 0)}</td><td className="num">{week.fraud}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="hint">A hold rate that climbs while confirmed fraud stays flat means the scorer is getting noisier.</p>

      {data.models.length > 0 && (
        <>
          <h2 className="caption">Training history</h2>
          <div className="tablewrap">
            <table className="table">
              <thead><tr><th scope="col">Version</th><th scope="col">Trained</th><th scope="col">By</th><th scope="col" className="num">Transfers used</th><th scope="col" className="num">Recall</th><th scope="col" className="num">Precision</th><th scope="col">Status</th><th scope="col">Action</th></tr></thead>
              <tbody>
                {data.models.map((model) => (
                  <tr key={model.version}>
                    <td className="strong">Version {model.version}</td>
                    <td className="nowrap">{formatDateTime(model.trained_at)}</td>
                    <td>{model.trained_by_name ?? ""}</td>
                    <td className="num">{model.rows_used.toLocaleString("en-US")}</td>
                    <td className="num">{percent(model.metrics.model.recall)}</td>
                    <td className="num">{percent(model.metrics.model.precision)}</td>
                    <td className={model.active ? "strong" : "muted"}>{model.active ? "Live" : "Not in use"}</td>
                    <td>{model.active ? "" : <ModelButton step="use" version={model.version} label={`Use version ${model.version}`} pendingLabel="Switching…" />}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </>
  );
}
