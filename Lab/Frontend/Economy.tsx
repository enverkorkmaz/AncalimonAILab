import { useLanguage, type Localisation } from "./i18n";
import React, { useState, useEffect } from "react";
import { read } from "./Workspaces";
import { Growth, type Point } from "./Growth";
import "./economy.css";

type N = number | null;
type Stats = Record<
  | "first"
  | "last"
  | "average"
  | "peak"
  | "growth"
  | "count"
  | "input"
  | "output"
  | "cached"
  | "uncached"
  | "total"
  | "reasoning"
  | "hit",
  N
>;
type Row = { name: string; kind: string; stats: Stats; tools: N };
type Agent = {
  id: string;
  parent: string | null;
  role: string;
  report: Record<string, string>;
  start: N;
  end: N;
  status: string;
  calls: Point[];
  stats: Stats;
  tools: N;
  compactions: number[];
  absolute?: Stats;
  failed: N;
  malformed: number;
  available: boolean;
  efficiency: {
    chars: N;
    outputs: number;
    truncated: N;
    largest: { at: number; chars: number }[];
    reads: { path: string; count: number; overlaps: number }[];
  };
};
type Data = {
  root: string;
  sessions: { id: string; brief: string; project: string; start: N }[];
  turns: { start: number; end: N; status: string }[];
  models: string[];
  choices: { id: string; role: string }[];
  groups: Row[];
  stats: Stats;
  agents: Agent[];
};
const label = (id: string) => id.slice(0, 13);
const status = (l: Localisation, s: string) =>
  ({ running: l.running, error: l.error, done: l.done })[s] || l.missing;
function Comparison({ data }: { data: Data }) {
  const l = useLanguage();
  const { fmt, ratio: percent } = l;
  const [kind, set] = useState("side");
  const rows: Row[] =
    kind === "agent"
      ? data.agents.map((a) => ({
          ...a,
          kind,
          name: a.role + " · " + label(a.id),
        }))
      : data.groups.filter((g) => g.kind === kind);
  return (
    <section>
      <div className="eco-line">
        <h2>{l.distribution}</h2>
        <select
          aria-label={l.groupBy}
          value={kind}
          onChange={(e) => set(e.target.value)}
        >
          <option value="side">{l.side}</option>
          <option value="agent">{l.agent}</option>
          <option value="role">{l.role}</option>
          <option value="model">{l.model}</option>
        </select>
      </div>
      <div className="eco-table">
        <table>
          <thead>
            <tr>
              {[
                l.group,
                l.share,
                l.total,
                l.input,
                l.cached,
                l.newInput,
                l.output,
                l.newOutput,
                l.reasoning,
                l.calls,
                l.tools,
              ].map((h) => (
                <th key={h}>{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map(({ name, stats: s, tools }) => {
              const share =
                data.stats.total && s.total != null
                  ? s.total / data.stats.total
                  : null;
              return (
                <tr key={name}>
                  <th>{name}</th>
                  <td>
                    {percent(share)}
                    {share != null && <progress value={share} max={1} />}
                  </td>
                  {[
                    s.total,
                    s.input,
                    s.cached,
                    s.uncached,
                    s.output,
                    s.uncached != null && s.output != null
                      ? s.uncached + s.output
                      : null,
                    s.reasoning,
                    s.count,
                    tools,
                  ].map((v, i) => (
                    <td key={i}>{fmt(v)}</td>
                  ))}
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <small>{l.shareHelp}</small>
    </section>
  );
}
function Details({ a, root, full }: { a: Agent; root: string; full: boolean }) {
  const l = useLanguage();
  const { fmt, when: date } = l;
  const r = a.report,
    e = a.efficiency,
    s = a.stats;
  return (
    <details className="eco-detail">
      <summary>
        {a.id === root ? "● " : "↳ "}
        {a.role} · {label(a.id)} · {status(l, a.status)} ·{" "}
        {l.count(s.total, "token", "tokens", "token")}
        {a.parent && (
          <span className="eco-parent">
            {l.parentAgent} · {label(a.parent)}
          </span>
        )}
      </summary>
      <p>
        {a.id} {a.parent && " ← " + a.parent}
      </p>
      <p>
        {date(a.start)} → {date(a.end)} ·{" "}
        {a.end && a.start
          ? fmt((a.end - a.start) / 1000, 1) + l.seconds
          : l.openDuration}
      </p>
      <p>
        {Array.from(
          new Set(
            a.calls.map(
              (p) => (p.model ?? l.missing) + " / " + (p.effort ?? "—"),
            ),
          ),
        ).join(" · ")}{" "}
        · {l.count(s.count, "call", "calls", "çağrı")} ·{" "}
        {l.count(a.tools, "tool", "tools", "araç")}
      </p>
      <h3>{l.reports}</h3>
      <dl>
        {Object.entries({
          brief: l.task,
          delegation: l.delegation,
          selection: l.choice,
          parallel: l.parallel,
          depends: l.depends,
          ownership: l.ownership,
          changed: l.changes,
          tests: l.tests,
          decision: l.decision,
          outcome: l.outcome,
          retries: l.retries,
          failure: l.error,
        }).map(([k, v]) => (
          <React.Fragment key={k}>
            <dt>{v}</dt>
            <dd>{r[k] ?? "—"}</dd>
          </React.Fragment>
        ))}
      </dl>
      <p>
        {l.failedTokens} · {fmt(a.failed)}. {l.retryHelp}
      </p>
      {full && (
        <p>
          {l.cumulative} · {fmt(a.absolute?.total)} / {l.callTotal} ·{" "}
          {fmt(s.total)} · {l.malformed} {fmt(a.malformed)}
        </p>
      )}
      <h3>{l.toolOutputs}</h3>
      <p>
        {l.count(
          a.available ? e.outputs : null,
          "text output",
          "text outputs",
          "metin çıktısı",
        )}{" "}
        · {l.count(e.chars, "character", "characters", "karakter")} ·{" "}
        {l.count(
          e.truncated,
          "truncation marker",
          "truncation markers",
          "kesilme işareti",
        )}
      </p>
      {e.largest.map((x, i) => (
        <div key={i}>
          {date(x.at)} ·{" "}
          {l.count(x.chars, "character", "characters", "karakter")}
        </div>
      ))}
      <h3>{l.frequent}</h3>
      {e.reads.map((x) => (
        <div key={x.path}>
          {x.path} · {l.count(x.count, "read", "reads", "okuma")} ·{" "}
          {l.count(
            x.overlaps,
            "overlapping range",
            "overlapping ranges",
            "örtüşen aralık",
          )}
        </div>
      ))}
      <small>{l.readHelp}</small>
    </details>
  );
}
export function Economy({
  id,
  token,
  tick,
}: {
  id?: string;
  token: string;
  tick?: number;
}) {
  const l = useLanguage();
  const { fmt, when: date, ratio: percent } = l;
  const [turn, T] = useState(""),
    [agent, A] = useState(""),
    [model, M] = useState(""),
    [chart, C] = useState(""),
    [data, D] = useState<Data>(),
    [error, E] = useState(false);
  const query = new URLSearchParams(
    Object.entries({ root: id || "", turn, agent, model }).filter(([, v]) => v),
  ).toString();
  useEffect(() => {
    let ok = true;
    read<Data>("/telemetry/economy?" + query, token)
      .then((d) => {
        if (ok) {
          D(d);
          E(false);
        }
      })
      .catch(() => {
        if (ok) E(true);
      });
    return () => {
      ok = false;
    };
  }, [query, token, tick]);
  if (error)
    return (
      <p>
        {l.analysisError} {location.port === "8742" && l.restart}{" "}
        <a href="#/economy">{l.backSessions}</a>
      </p>
    );
  if (!data) return <p>{l.loadingMetrics}</p>;
  if (!data.sessions.length) return <p>{l.noSessions}</p>;
  const a =
      data.agents.find((x) => x.id === chart) ??
      data.agents.find((x) => x.calls.length) ??
      data.agents[0],
    s = a?.stats;
  return (
    <div className="economy">
      <section className="eco-filters">
        <label>
          {l.session}
          <select
            value={data.root}
            onChange={(e) => (location.hash = "/economy/" + e.target.value)}
          >
            {data.sessions.map((x) => (
              <option key={x.id} value={x.id}>
                {x.project} · {x.brief ?? label(x.id)} · {date(x.start)}
              </option>
            ))}
          </select>
        </label>
        <label>
          {l.turn}
          <select
            value={turn}
            onChange={(e) => {
              T(e.target.value);
              M("");
              C("");
            }}
          >
            <option value="">{l.allTurns}</option>
            {data.turns.map((t, i) => (
              <option value={i + 1} key={i}>
                {l.num(i + 1)} · {date(t.start)}
              </option>
            ))}
          </select>
        </label>
        <label>
          {l.agent}
          <select
            value={agent}
            onChange={(e) => {
              A(e.target.value);
              C("");
            }}
          >
            <option value="">{l.allAgents}</option>
            {data.choices?.map((x) => (
              <option key={x.id} value={x.id}>
                {x.role || l.agent} · {label(x.id)}
              </option>
            ))}
          </select>
        </label>
        <label>
          {l.model}
          <select
            value={model}
            onChange={(e) => {
              M(e.target.value);
              C("");
            }}
          >
            <option value="">{l.allModels}</option>
            {data.models.map((m) => (
              <option key={m}>{m}</option>
            ))}
          </select>
        </label>
      </section>
      <div className="stats">
        {[
          [l.tokensMeasured, fmt(data.stats.total)],
          [l.modelCalls, fmt(data.stats.count)],
          [l.hit, percent(data.stats.hit)],
          [l.newInput, fmt(data.stats.uncached)],
        ].map(([l, v]) => (
          <section key={l}>
            {l}
            <strong>{v}</strong>
          </section>
        ))}
      </div>
      {data.agents.some((x) => x.status === "running") && (
        <p role="status">{l.provisional}</p>
      )}
      {data.agents.some(
        (x) =>
          !x.available ||
          x.malformed ||
          (!turn && !model && x.stats.total !== x.absolute?.total),
      ) && <p role="status">{l.incomplete}</p>}
      {a && (
        <section>
          <div className="eco-line">
            <h2>{l.profile}</h2>
            <select
              aria-label={l.chartAgent}
              value={a.id}
              onChange={(e) => C(e.target.value)}
            >
              {data.agents.map((x) => (
                <option key={x.id} value={x.id}>
                  {x.role} · {label(x.id)}
                </option>
              ))}
            </select>
          </div>
          <div className="eco-metrics">
            {[
              [l.first, fmt(s.first)],
              [l.last, fmt(s.last)],
              [l.peak, fmt(s.peak)],
              [l.average, fmt(s.average, 1)],
              [l.growth, s.growth != null ? fmt(s.growth, 2) + "×" : "—"],
              [l.compaction, a.available ? fmt(a.compactions.length) : "—"],
            ].map(([l, v]) => (
              <div key={l}>
                {l}
                <b>{v}</b>
              </div>
            ))}
          </div>
          <Growth
            key={a.id + turn + model}
            calls={a.calls}
            compactions={a.compactions}
          />
          <small>
            {l.growthHelp} {a.compactions.map(date).join(" · ")}
          </small>
        </section>
      )}
      {!data.stats.count && <p>{l.noMetrics}</p>}
      <Comparison data={data} />
      <section>
        <div className="eco-line">
          <h2>{l.tasksTools}</h2>
          <a href={"#/history/" + data.root}>{l.orchestraRecord}</a>
        </div>
        <p>{l.turnHelp}</p>
        <div className="eco-tree">
          {data.agents.map((x) => (
            <Details key={x.id} root={data.root} a={x} full={!turn && !model} />
          ))}
        </div>
      </section>
    </div>
  );
}
