import { useLanguage, type Localisation } from "./i18n";
import React, { useState, useEffect } from "react";
import { Agent, Run, Tokens, Timeline, Status, agentLabels } from "./Telemetry";

export async function read<T>(url: string, key = ""): Promise<T> {
  const response = await fetch(url, {
    headers: { "X-Fleet": key },
    cache: "no-store",
  });
  if (!response.ok) throw Error(String(response.status));
  return response.json();
}

export function Runs({
  runs,
  names,
}: {
  runs: Run[];
  names: Record<string, string>;
}) {
  const l = useLanguage();
  const { num, when } = l;
  return (
    <section className="runs">
      {!runs.length && <p>{l.noRecords}</p>}
      {runs.map((r) => {
        const head = r.agents.find((a) => a.thread === r.id) || r.agents[0];
        const known = r.agents.filter((a) => a.total != null);
        const total = known.reduce((s, a) => s + a.total, 0);
        return (
          <a className="run" key={r.id} href={"#/history/" + r.id}>
            <div>
              <b>{head?.reported?.brief || names[r.id] || r.project}</b>
              <small>
                {r.project} · {when(r.start)} · {r.id.slice(0, 13)}
              </small>
            </div>
            <div>
              {head?.model || "—"}
              <small>
                {head?.effort || "—"} ·{" "}
                {l.count(r.agents.length, "record", "records", "kayıt")}{" "}
                {r.shared_threads?.length
                  ? " · " +
                    l.count(
                      r.shared_threads.length,
                      "shared UUID",
                      "shared UUIDs",
                      "ortak UUID",
                    )
                  : ""}
              </small>
            </div>
            <Status value={r.status} />
            <div>
              {known.length ? num(total) : "—"}
              <small>
                {r.shared_threads?.length
                  ? l.excludeShared
                  : known.length === r.agents.length
                    ? l.plural(total, "token", "tokens", "token")
                    : l.plural(
                        total,
                        "known token",
                        "known tokens",
                        "bilinen token",
                      )}
              </small>
            </div>
          </a>
        );
      })}
    </section>
  );
}

const evidenceLabels = (l: Localisation): Record<string, string> => ({
  brief: l.task,
  role: l.role,
  delegation: l.delegation,
  selection: l.selection,
  parallel: l.parallel,
  depends: l.depends,
  ownership: l.ownership,
  failure: l.failure,
  changed: l.changed,
  tests: l.tests,
  decision: l.decision,
  outcome: l.outcome,
  retries: l.retries,
});
function Evidence({ a }: { a: Agent }) {
  const l = useLanguage();
  const { num, when } = l;
  const { label, seconds } = agentLabels(l);
  const labels = evidenceLabels(l);
  return (
    <section>
      <div className="line">
        <h3>
          {label(a)} · {a.model || l.unknownModel} / {a.effort || "—"}
        </h3>
        <Status value={a.status} />
      </div>
      <dl>
        {Object.entries({
          [l.session]: a.thread,
          [l.parent]: a.parent_conflict ? l.conflict : a.parent,
          [l.parentSource]: a.parent_source,
          [l.modelEvidence]: a.model_evidence,
          [l.start]: when(a.start),
          [l.end]: when(a.end),
          [l.duration]: seconds(a),
          [l.counter]: a.usage_kind
            ? a.usage_source + " · " + a.usage_kind
            : "—",
          [l.measured]: when(a.measured * 1000),
          [l.retries]: a.retries == null ? null : num(a.retries),
          [l.files]: a.files == null ? null : num(a.files),
        }).map(([k, v]) => (
          <React.Fragment key={k}>
            <dt>{k}</dt>
            <dd>{v ?? "—"}</dd>
          </React.Fragment>
        ))}
      </dl>
      {Object.keys(a.reported || {}).length > 0 && (
        <>
          <h3>{l.conductor}</h3>
          <dl>
            {Object.entries(a.reported).map(([k, v]) => (
              <React.Fragment key={k}>
                <dt>{labels[k] || k}</dt>
                <dd>{typeof v === "number" ? num(v) : v}</dd>
              </React.Fragment>
            ))}
          </dl>
        </>
      )}
    </section>
  );
}

export function Detail({ id, token }: { id: string; token: string }) {
  const l = useLanguage();
  const { num, when } = l;
  const { label } = agentLabels(l);
  const [run, set] = useState<Run>(),
    [error, fail] = useState(false),
    [cursor, seek] = useState<number>(),
    [archive, save] = useState<[number, string, string][]>([]);
  useEffect(() => {
    let alive = true;
    async function load() {
      try {
        const data = await read<{ runs: Run[] }>(
          "/telemetry?focus=" + encodeURIComponent(id),
          token,
        );
        const item = data.runs.find((r) => r.id === id);
        if (!item) throw Error();
        if (alive) {
          set(item);
          fail(false);
        }
      } catch {
        if (alive) fail(true);
      }
    }
    load();
    if (/^\d+$/.test(id))
      read<{ events: [number, string, string][] }>("/history/" + id, token)
        .then((r) => {
          if (alive) save(r.events);
        })
        .catch(() => {
          if (alive) fail(true);
        });
    const timer = setInterval(load, 5000);
    return () => {
      alive = false;
      clearInterval(timer);
    };
  }, [id, token]);
  if (error || !run) return <p>{error ? l.recordError : l.loading}</p>;
  const events = [
    ...archive,
    ...run.agents.flatMap((a) =>
      (a.timeline || []).map(
        ([ms, k]) => [ms, k, String(label(a))] as [number, string, string],
      ),
    ),
  ].sort((a, b) => a[0] - b[0]);
  const pos = Math.min(cursor ?? events.length - 1, events.length - 1);
  return (
    <>
      <a href="#/history">← {l.history}</a>
      <h2>
        {run.project} · {id}
      </h2>
      <p>
        {run.source} · {l.orchestraEvidence} {run.orchestra_evidence || l.none}{" "}
        · {l.tests} {run.tests || "—"} · {l.decision} {run.decision || "—"}
      </p>
      {run.source === "registered_cli" && (
        <a href={"#/economy/" + id}>{l.economy} →</a>
      )}
      <Timeline agents={run.agents} />
      {!!events.length && (
        <section>
          <h3>
            {l.replay} · {num(pos + 1)} / {num(events.length)}
          </h3>
          <input
            type="range"
            aria-label={l.event}
            min="0"
            max={events.length - 1}
            value={pos}
            onChange={(e) => seek(Number(e.target.value))}
          />
          {events
            .slice(Math.max(0, pos - 5), pos + 1)
            .map(([ms, k, lane], i) => (
              <div key={i}>
                {when(ms)} · {k} · {lane}
              </div>
            ))}
        </section>
      )}
      <Tokens agents={run.agents} />
      <div className="pairs">
        {run.agents.map((a, i) => (
          <Evidence key={i} a={a} />
        ))}
      </div>
    </>
  );
}

export function Skill({ token, id }: { token: string; id?: string }) {
  const l = useLanguage();
  const [data, set] = useState<{
      names?: string[];
      linked: boolean;
      body: string;
      source: string;
    }>(),
    [error, fail] = useState(false);
  useEffect(() => {
    read<typeof data>(
      "/skills?name=" + encodeURIComponent(id || "ancalimon-orchestra"),
      token,
    )
      .then(set)
      .catch(() => fail(true));
  }, [token, id]);
  return data ? (
    <section>
      <div className="filters">
        {data.names?.map((name) => (
          <a key={name} href={"#/skills/" + name}>
            {name}
          </a>
        ))}
      </div>
      <h3>{data.source}</h3>
      <small>{data.linked ? l.linked : l.notLinked}</small>
      <pre>{data.body}</pre>
    </section>
  ) : (
    <p>{error ? l.sourceError : l.loading}</p>
  );
}
