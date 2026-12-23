import React, { useState, useEffect } from "react";
import {
  Agent,
  Run,
  Tokens,
  Timeline,
  Status,
  num,
  when,
  label,
  seconds,
} from "./Telemetry";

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
  return (
    <section className="runs">
      {!runs.length && <p>Bu görünümde kayıt yok.</p>}
      {runs.map((r) => {
        const head = r.agents.find((a) => a.thread === r.id) || r.agents[0];
        const known = r.agents.filter((a) => a.total != null);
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
                {head?.effort || "—"} · {r.agents.length} kayıt{" "}
                {r.shared_threads?.length
                  ? " · " + r.shared_threads.length + " ortak UUID"
                  : ""}
              </small>
            </div>
            <Status value={r.status} />
            <div>
              {known.length ? num(known.reduce((s, a) => s + a.total, 0)) : "—"}
              <small>
                {r.shared_threads?.length
                  ? "ortaklar hariç"
                  : known.length === r.agents.length
                    ? "token"
                    : "bilinen token"}
              </small>
            </div>
          </a>
        );
      })}
    </section>
  );
}

const labels = {
  brief: "Görev",
  role: "Rol",
  delegation: "Delegasyon",
  selection: "Model seçimi",
  parallel: "Paralellik",
  depends: "Bağımlılık",
  ownership: "Sorumluluk",
  failure: "Hata türü",
  changed: "Değişen dosyalar",
  tests: "Test",
  decision: "Kabul",
  outcome: "Sonuç",
  retries: "Tekrar",
};
function Evidence({ a }: { a: Agent }) {
  return (
    <section>
      <div className="line">
        <h3>
          {label(a)} · {a.model || "Model belirsiz"} / {a.effort || "—"}
        </h3>
        <Status value={a.status} />
      </div>
      <dl>
        {Object.entries({
          Oturum: a.thread,
          "Üst oturum": a.parent_conflict ? "Çelişkili" : a.parent,
          "Bağ kaynağı": a.parent_source,
          "Model kanıtı": a.model_evidence,
          Başlangıç: when(a.start),
          Bitiş: when(a.end),
          "Süre (hesaplanan)": seconds(a),
          Sayaç: a.usage_kind ? a.usage_source + " · " + a.usage_kind : "—",
          Ölçüm: when(a.measured * 1000),
          Tekrar: a.retries,
          "Dosya sayısı": a.files,
        }).map(([k, v]) => (
          <React.Fragment key={k}>
            <dt>{k}</dt>
            <dd>{v ?? "—"}</dd>
          </React.Fragment>
        ))}
      </dl>
      {Object.keys(a.reported || {}).length > 0 && (
        <>
          <h3>Conductor bildirimi</h3>
          <dl>
            {Object.entries(a.reported).map(([k, v]) => (
              <React.Fragment key={k}>
                <dt>{labels[k] || k}</dt>
                <dd>{v}</dd>
              </React.Fragment>
            ))}
          </dl>
        </>
      )}
    </section>
  );
}

export function Detail({ id, token }: { id: string; token: string }) {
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
  if (error || !run) return <p>{error ? "Kayıt okunamadı." : "Yükleniyor…"}</p>;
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
      <a href="#/history">← Geçmiş</a>
      <h2>
        {run.project} · {id}
      </h2>
      <p>
        {run.source} · Orchestra kanıtı {run.orchestra_evidence || "yok"} · Test{" "}
        {run.tests || "—"} · Kabul {run.decision || "—"}
      </p>
      {run.source === "registered_cli" && (
        <a href={"#/economy/" + id}>Bağlam ekonomisi →</a>
      )}
      <Timeline agents={run.agents} />
      {!!events.length && (
        <section>
          <h3>
            Olayları izle · {pos + 1} / {events.length}
          </h3>
          <input
            type="range"
            aria-label="Olay"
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
      <small>
        {data.linked
          ? "Keşif yolu kaynakla eşleşiyor"
          : "Keşif bağlantısı doğrulanmadı"}
      </small>
      <pre>{data.body}</pre>
    </section>
  ) : (
    <p>{error ? "Kaynak okunamadı" : "Yükleniyor…"}</p>
  );
}
