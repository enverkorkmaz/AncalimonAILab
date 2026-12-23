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
const fmt = (n: N, d = 0) =>
  n == null ? "—" : n.toLocaleString("tr-TR", { maximumFractionDigits: d });
const date = (n: N) => (n ? new Date(n).toLocaleString("tr-TR") : "—");
const percent = (n: N) => (n == null ? "—" : "%" + fmt(n * 100, 2));
const label = (id: string) => id.slice(0, 13);
const status = (s: string) =>
  ({ running: "Çalışıyor", error: "Hata", done: "Tamamlandı" })[s] ||
  "Bilinmiyor";
function Comparison({ data }: { data: Data }) {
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
        <h2>Tüketim dağılımı</h2>
        <select
          aria-label="Gruplama"
          value={kind}
          onChange={(e) => set(e.target.value)}
        >
          <option value="side">Conductor / Worker</option>
          <option value="agent">Ajan</option>
          <option value="role">Rol</option>
          <option value="model">Model</option>
        </select>
      </div>
      <div className="eco-table">
        <table>
          <thead>
            <tr>
              {[
                "Grup",
                "Ham pay",
                "Toplam",
                "Girdi",
                "Önbellek",
                "Yeni girdi",
                "Çıktı",
                "Yeni + çıktı",
                "Muhakeme",
                "Çağrı",
                "Araç",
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
      <small>
        Pay, seçili çağrıların ham token oranıdır. Kota veya ücret göstermez.
        Yeni girdi önbelleksiz kısımdır. Muhakeme çıktıya dahildir.
      </small>
    </section>
  );
}
function Details({ a, root, full }: { a: Agent; root: string; full: boolean }) {
  const r = a.report,
    e = a.efficiency,
    s = a.stats;
  return (
    <details className="eco-detail">
      <summary>
        {a.id === root ? "● " : "↳ "}
        {a.role} · {label(a.id)} · {status(a.status)} · {fmt(s.total)} token
        {a.parent && (
          <span className="eco-parent">Üst ajan · {label(a.parent)}</span>
        )}
      </summary>
      <p>
        {a.id} {a.parent && " ← " + a.parent}
      </p>
      <p>
        {date(a.start)} → {date(a.end)} ·{" "}
        {a.end && a.start
          ? fmt((a.end - a.start) / 1000, 1) + " sn"
          : "Süre açık veya bilinmiyor"}
      </p>
      <p>
        {Array.from(
          new Set(
            a.calls.map(
              (p) => (p.model ?? "Bilinmiyor") + " / " + (p.effort ?? "—"),
            ),
          ),
        ).join(" · ")}{" "}
        · {fmt(s.count)} çağrı · {fmt(a.tools)} araç
      </p>
      <h3>Orchestra beyanları · oturum</h3>
      <dl>
        {Object.entries({
          brief: "Görev",
          delegation: "Delegasyon",
          selection: "Seçim",
          parallel: "Paralellik",
          depends: "Bağımlılık",
          ownership: "Sorumluluk",
          changed: "Bildirilen değişiklik",
          tests: "Test",
          decision: "Kabul",
          outcome: "Sonuç",
          retries: "Tekrar",
          failure: "Hata",
        }).map(([k, v]) => (
          <React.Fragment key={k}>
            <dt>{v}</dt>
            <dd>{r[k] ?? "—"}</dd>
          </React.Fragment>
        ))}
      </dl>
      <p>
        Hatalı turlarda ölçülen token · {fmt(a.failed)}. Tekrarların ayrı
        tüketimi ayrıştırılamıyor. Dosya beyanları Git yazarlığını kanıtlamaz.
      </p>
      {full && (
        <p>
          JSONL kümülatif toplamı · {fmt(a.absolute?.total)} / Çağrı toplamı ·{" "}
          {fmt(s.total)} · Bozuk satır {fmt(a.malformed)}
        </p>
      )}
      <h3>Araç çıktıları</h3>
      <p>
        {fmt(a.available ? e.outputs : null)} metin çıktısı · {fmt(e.chars)}{" "}
        karakter · {fmt(e.truncated)} kesilme işareti
      </p>
      {e.largest.map((x, i) => (
        <div key={i}>
          {date(x.at)} · {fmt(x.chars)} karakter
        </div>
      ))}
      <h3>Sık okunan kaynaklar</h3>
      {e.reads.map((x) => (
        <div key={x.path}>
          {x.path} · {x.count} okuma · {x.overlaps} örtüşen aralık
        </div>
      ))}
      <small>
        Yalnız tanınan doğrudan yerel kabuk okumaları. İç içe komutlarda dosya
        tespiti yapılamaz. Tekrarlar gerekli olabilir. Karakter sayısı token
        ölçümü değildir.
      </small>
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
        Analiz alınamadı.{" "}
        {location.port === "8742" &&
          "Sunucuyu güncel sürümle yeniden başlatın."}{" "}
        <a href="#/economy">Oturumlara dön</a>
      </p>
    );
  if (!data) return <p>Ölçümler okunuyor…</p>;
  if (!data.sessions.length) return <p>Kayıtlı oturum yok.</p>;
  const a =
      data.agents.find((x) => x.id === chart) ??
      data.agents.find((x) => x.calls.length) ??
      data.agents[0],
    s = a?.stats;
  return (
    <div className="economy">
      <section className="eco-filters">
        <label>
          Oturum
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
          Ana tur
          <select
            value={turn}
            onChange={(e) => {
              T(e.target.value);
              M("");
              C("");
            }}
          >
            <option value="">Tüm turlar</option>
            {data.turns.map((t, i) => (
              <option value={i + 1} key={i}>
                {i + 1} · {date(t.start)}
              </option>
            ))}
          </select>
        </label>
        <label>
          Ajan
          <select
            value={agent}
            onChange={(e) => {
              A(e.target.value);
              C("");
            }}
          >
            <option value="">Tüm ajanlar</option>
            {data.choices?.map((x) => (
              <option key={x.id} value={x.id}>
                {x.role || "Ajan"} · {label(x.id)}
              </option>
            ))}
          </select>
        </label>
        <label>
          Model
          <select
            value={model}
            onChange={(e) => {
              M(e.target.value);
              C("");
            }}
          >
            <option value="">Tüm modeller</option>
            {data.models.map((m) => (
              <option key={m}>{m}</option>
            ))}
          </select>
        </label>
      </section>
      <div className="stats">
        {[
          ["Ölçülen token", fmt(data.stats.total)],
          ["Model çağrısı", fmt(data.stats.count)],
          ["Önbellek isabeti", percent(data.stats.hit)],
          ["Yeni girdi", fmt(data.stats.uncached)],
        ].map(([l, v]) => (
          <section key={l}>
            {l}
            <strong>{v}</strong>
          </section>
        ))}
      </div>
      {data.agents.some((x) => x.status === "running") && (
        <p role="status">Canlı oturum · ölçümler henüz kesinleşmedi.</p>
      )}
      {data.agents.some(
        (x) =>
          !x.available ||
          x.malformed ||
          (!turn && !model && x.stats.total !== x.absolute?.total),
      ) && (
        <p role="status">
          Eksik veya farklı sayaçlar var. Dağılım yalnız ölçülen çağrıları
          kapsar. Devralınan toplam ve sıkıştırma çağrıları farklılık
          yaratabilir.
        </p>
      )}
      {a && (
        <section>
          <div className="eco-line">
            <h2>Çağrı profili</h2>
            <select
              aria-label="Grafik ajanı"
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
              ["İlk", fmt(s.first)],
              ["Son", fmt(s.last)],
              ["Tepe", fmt(s.peak)],
              ["Ortalama", fmt(s.average, 1)],
              ["Büyüme", s.growth != null ? fmt(s.growth, 2) + "×" : "—"],
              ["Sıkıştırma", a.available ? fmt(a.compactions.length) : "—"],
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
            Çağrı girdisi bağlam doluluğunu ölçmez. Büyüme son girdinin ilk
            girdiye oranıdır. {a.compactions.map(date).join(" · ")}
          </small>
        </section>
      )}
      {!data.stats.count && <p>Bu seçimde çağrı ölçümü yok.</p>}
      <Comparison data={data} />
      <section>
        <div className="eco-line">
          <h2>Görevler ve araçlar</h2>
          <a href={"#/history/" + data.root}>Orchestra kaydı →</a>
        </div>
        <p>
          Alt ajanlar üst kimlikleriyle gösterilir. Tur filtresi alt ajanların
          ilgili zaman aralığındaki olaylarını kapsar. Süreler ve beyanlar
          oturum düzeyindedir.
        </p>
        <div className="eco-tree">
          {data.agents.map((x) => (
            <Details key={x.id} root={data.root} a={x} full={!turn && !model} />
          ))}
        </div>
      </section>
    </div>
  );
}
