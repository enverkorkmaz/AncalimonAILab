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
export const num = (value?: number) =>
  value == null ? "—" : value.toLocaleString("tr-TR");
export const when = (ms?: number) =>
  ms ? new Date(ms).toLocaleString("tr-TR") : "—";
export const seconds = (a: Agent) =>
  a.start && (a.end || a.status === "running")
    ? num(Math.max(0, Math.round(((a.end || Date.now()) - a.start) / 1000))) +
      " sn"
    : "—";
export const label = (a: Agent) =>
  a.reported?.role ||
  (a.parent ? "Alt ajan" : a.lane === "conductor" ? "Ana oturum" : a.lane);
export function Status({ value }: { value: string }) {
  return (
    <span className={"state " + value}>
      {{
        running: "Çalışıyor",
        done: "Tamamlandı",
        error: "Hata",
        unknown: "Belirsiz",
        queued: "Sırada",
      }[value] || value}
    </span>
  );
}
export function Limits({ data }: { data: Snapshot }) {
  return (
    <div className="pairs">
      {["five_hour", "weekly"].map((key, i) => {
        const q = data.quota[key];
        return (
          <section key={key}>
            <div className="line">
              <b>{i ? "Haftalık" : "5 saatlik"} kota</b>
              <strong>
                {q
                  ? (q.stale ? "Eski · " : "") +
                    "%" +
                    num(q.remaining) +
                    " kalan"
                  : "Ölçüm yok"}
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
                  Ölçüm {when(q.at * 1000)} · Yenileme {when(q.reset * 1000)}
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
  const rows = new Map<string, Agent[]>();
  agents.forEach((a, i) => {
    const key = group ? a.model || "Belirsiz" : i + 1 + " · " + label(a);
    rows.set(key, [...(rows.get(key) || []), a]);
  });
  return (
    <div className="scroll">
      <table>
        <thead>
          <tr>
            <th>{group ? "Model" : "Ajan"}</th>
            {[
              "Girdi",
              "Önbellek",
              "Önbelleksiz",
              "Çıktı",
              "Muhakeme",
              "Toplam",
            ].map((h) => (
              <th key={h}>{h}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {[...rows].map(([name, list]) => (
            <tr key={name}>
              <td>
                {name} {group && " · " + list.length}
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
  const timed = agents.filter((a) => a.start);
  if (!timed.length) return <p>Zaman kaydı yok.</p>;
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
      <h3>Ortak zaman çizelgesi</h3>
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
