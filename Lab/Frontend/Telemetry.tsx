import { useLanguage, type Localisation } from "./i18n";
import React from "react";
export type Agent = {
  thread?: string;
  parent?: string;
  lane: string;
  model?: string;
  effort?: string;
  status: string;
  start?: number;
  end?: number;
  measured?: number;
  usage_source: string;
  usage_kind?: string;
  model_evidence: string;
  reported?: Record<string, string | number>;
  timeline?: [number, string][];
  parent_source?: string;
  parent_conflict?: boolean;
  files?: number;
  retries?: number;
} & Partial<
  Record<
    "input" | "output" | "cached" | "uncached" | "reasoning" | "total",
    number
  >
>;
export type Run = {
  id: string;
  project: string;
  source: string;
  status: string;
  start?: number;
  end?: number;
  agents: Agent[];
  shared_threads?: string[];
  tests?: string;
  decision?: string;
  orchestra_evidence?: string;
};
export type Snapshot = {
  runs: Run[];
  refresh_unavailable: number;
  brain_available?: boolean;
  quota: Record<
    string,
    { remaining: number; at: number; reset?: number; stale: boolean } | null
  >;
};
export function agentLabels(l: Localisation) {
  const { num } = l;
  const seconds = (a: Agent) =>
    a.start && (a.end || a.status === "running")
      ? num(Math.max(0, Math.round(((a.end || Date.now()) - a.start) / 1000))) +
        l.seconds
      : "—";
  const label = (a: Agent) =>
    a.reported?.role ||
    (a.parent ? l.subagent : a.lane === "conductor" ? l.mainSession : a.lane);
  return { label, seconds };
}
export function Status({ value }: { value: string }) {
  const l = useLanguage();
  return (
    <span className={"state " + value}>
      {{
        running: l.running,
        done: l.done,
        error: l.error,
        unknown: l.unknown,
        queued: l.queued,
      }[value] || value}
    </span>
  );
}
export function Limits({ data }: { data: Snapshot }) {
  const l = useLanguage();
  const { when } = l;
  return (
    <div className="pairs">
      {["five_hour", "weekly"].map((key, i) => {
        const q = data.quota[key];
        return (
          <section key={key}>
            <div className="line">
              <b>{i ? l.weekly : l.fiveHour}</b>
              <strong>
                {q
                  ? (q.stale ? l.stale : "") +
                    l.percent(q.remaining) +
                    l.remaining
                  : l.noMeasurement}
              </strong>
            </div>
            {q && (
              <>
                <progress
                  max={100}
                  value={q.remaining}
                  className={q.stale ? "old" : ""}
                />
                <small>
                  {l.measured} {when(q.at * 1000)} · {l.reset}{" "}
                  {when(q.reset * 1000)}
                </small>
              </>
            )}
          </section>
        );
      })}
    </div>
  );
}
const columns = [
  "input",
  "cached",
  "uncached",
  "output",
  "reasoning",
  "total",
] as const;
export function Tokens({
  agents,
  group = false,
}: {
  agents: Agent[];
  group?: boolean;
}) {
  const l = useLanguage();
  const { num } = l;
  const { label } = agentLabels(l);
  const rows = new Map<string, Agent[]>();
  agents.forEach((a, i) => {
    const key = group ? a.model || "" : String(i);
    rows.set(key, [...(rows.get(key) || []), a]);
  });
  return (
    <div className="scroll">
      <table>
        <thead>
          <tr>
            <th>{group ? l.model : l.agent}</th>
            {[
              l.input,
              l.cached,
              l.uncached,
              l.output,
              l.reasoning,
              l.total,
            ].map((h) => (
              <th key={h}>{h}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {[...rows].map(([name, list]) => (
            <tr key={name}>
              <td>
                {group
                  ? (name || l.unknown) + " · " + num(list.length)
                  : num(Number(name) + 1) + " · " + label(list[0])}
              </td>
              {columns.map((k) => (
                <td key={k}>
                  {num(
                    list.some((a) => a[k] == null)
                      ? null
                      : list.reduce((n, a) => n + a[k], 0),
                  )}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
export function Timeline({ agents }: { agents: Agent[] }) {
  const l = useLanguage();
  const { when } = l;
  const { label, seconds } = agentLabels(l);
  const timed = agents.filter((a) => a.start);
  if (!timed.length) return <p>{l.noTiming}</p>;
  const min = Math.min(...timed.map((a) => a.start)),
    end = (a: Agent) =>
      a.end || (a.status === "running" ? Date.now() : a.start),
    span = Math.max(1, ...timed.map((a) => end(a) - min));
  function depth(a: Agent) {
    const seen = new Set<Agent>();
    while (a?.parent && !seen.has(a)) {
      seen.add(a);
      a = agents.find((b) => b.thread === a.parent);
    }
    return Math.min(6, seen.size);
  }
  return (
    <section>
      <h3>{l.timeline}</h3>
      {timed.map((a, i) => (
        <div className="timeRow" key={i}>
          <span style={{ paddingLeft: depth(a) * 12 }}>
            {a.parent ? "↳ " : ""}
            {label(a)}
          </span>
          <div className="track">
            <i
              title={when(a.start) + " — " + when(a.end)}
              style={{
                left: (100 * (a.start - min)) / span + "%",
                width: (100 * (end(a) - a.start)) / span + "%",
              }}
            />
          </div>
          <small>{seconds(a)}</small>
        </div>
      ))}
      <div className="line">
        <small>{when(min)}</small>
        <small>{when(min + span)}</small>
      </div>
    </section>
  );
}
