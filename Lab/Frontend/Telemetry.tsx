import React, { useEffect, useState } from "react";
import { ChevronRight } from "lucide-react";
import "./telemetry.css";

type Timing = { status: string; start: number | null; end: number | null };
type Agent = Timing & {
  lane: string;
  thread?: string | null;
  parent?: string | null;
  derived?: boolean;
  measured?: number | null;
  verified?: boolean | null;
  model: string | null;
  effort: string | null;
} & Record<
    | "input"
    | "cached"
    | "output"
    | "reasoning"
    | "total"
    | "retries"
    | "files"
    | "added"
    | "deleted",
    number | null
  >;
type Run = Timing & {
  id: string;
  project: string;
  tests: string | null;
  decision: string | null;
  agents: Agent[];
};
type Quota = {
  remaining: number;
  reset: number | null;
  at: number;
  stale: boolean;
  source: string;
};
type Snapshot = {
  quota: { five_hour: Quota | null; weekly: Quota | null };
  runs: Run[];
  refresh_unavailable?: number;
};

const count = (n: number | null) => n?.toLocaleString("tr-TR") ?? "—";
const date = (ms: number | null) =>
  ms == null
    ? "—"
    : new Date(ms).toLocaleString("tr-TR", {
        dateStyle: "short",
        timeStyle: "short",
      });
const labels: Record<string, string> = {
  unknown: "Bilinmiyor",
  accepted: "Kabul",
  rejected: "Ret",
  passed: "Geçti",
  running: "Çalışıyor",
  queued: "Sırada",
  done: "Tamamlandı",
  error: "Hata",
  failed: "Hata",
  cancelled: "İptal",
};
function duration({ start, end, status }: Timing, now: number) {
  const stop = end ?? (status === "running" ? now : null);
  if (start == null || stop == null || stop < start) return "—";
  const s = Math.floor((stop - start) / 1000);
  return (s >= 60 ? Math.floor(s / 60) + " dk " : "") + (s % 60) + " sn";
}
function Balance({ title, item }: { title: string; item: Quota | null }) {
  return (
    <div className="balance">
      <div>
        <b>{title}</b>
        <strong>
          {item?.stale
            ? "Son ölçüm %" + count(item.remaining)
            : item
              ? "%" + count(item.remaining) + " kaldı"
              : "Veri yok"}
        </strong>
      </div>
      {item && (
        <>
          <progress
            value={item.remaining}
            max={100}
            aria-label={title + " kalan yüzde"}
          />
          <div>
            <span>
              Yenilenme · {date(item.reset == null ? null : item.reset * 1000)}
            </span>
            <b className={item.stale ? "old" : "fresh"}>
              {item.stale ? "Eski ölçüm" : "Güncel"}
            </b>
          </div>
          <span>
            {item.source} · {date(item.at * 1000)}
          </span>
        </>
      )}
    </div>
  );
}
const fields = ["input", "cached", "output", "reasoning", "total"] as const;
function usage(agents: Agent[], key: (typeof fields)[number]) {
  if (!agents.length || agents.some((a) => a[key] == null)) return "—";
  return count(agents.reduce((sum, a) => sum + a[key]!, 0));
}
const role = (a: Agent) =>
  a.lane === "conductor"
    ? "Orkestratör"
    : a.lane === "lead"
      ? "Ana ajan"
      : "Alt ajan";
function UsageTable({
  agents,
  now,
  detail = false,
}: {
  agents: Agent[];
  now: number;
  detail?: boolean;
}) {
  const groups = new Map<string, Agent[]>();
  agents.forEach((a, i) => {
    const key = detail
      ? String(i)
      : JSON.stringify([a.model, a.effort, role(a)]);
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key)!.push(a);
  });
  return (
    <div className="meterScroll" tabIndex={0}>
      <table
        aria-label={detail ? "Ajan ayrıntıları" : "Model ve efor toplamları"}
      >
        <thead>
          <tr>
            <th>Rol</th>
            <th>Model · Efor</th>
            {detail ? (
              <>
                <th>Durum</th>
                <th>Süre</th>
              </>
            ) : (
              <th>Oturum</th>
            )}
            <th>Girdi</th>
            <th>Önbellek</th>
            <th>Çıktı</th>
            <th>Akıl yürütme</th>
            <th>Toplam</th>
            {detail && (
              <>
                <th>Tekrar</th>
                <th>Dosya</th>
                <th>Satır (+ / −)</th>
              </>
            )}
          </tr>
        </thead>
        <tbody>
          {Array.from(groups, ([key, list]) => {
            const a = list[0];
            return (
              <tr key={key}>
                <td>
                  {role(a)}
                  {detail && role(a) === "Alt ajan" ? " " + a.lane : ""}
                </td>
                <td>
                  {a.model ?? "—"} · {a.effort ?? "—"}
                  {detail &&
                    (a.verified
                      ? " ✓"
                      : a.verified === false
                        ? " (uyuşmadı)"
                        : " (istek)")}
                </td>
                {detail ? (
                  <>
                    <td>{labels[a.status] ?? a.status}</td>
                    <td>{duration(a, now)}</td>
                  </>
                ) : (
                  <td>{list.length}</td>
                )}
                {fields.map((f) => (
                  <td key={f}>
                    {usage(list, f)}
                    {f === "total" && list.some((a) => a.derived) ? " *" : ""}
                  </td>
                ))}
                {detail && (
                  <>
                    <td>{count(a.retries)}</td>
                    <td>{count(a.files)}</td>
                    <td>
                      {count(a.added)} / {count(a.deleted)}
                    </td>
                  </>
                )}
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
export function Telemetry({ now }: { now: number }) {
  const [data, setData] = useState<Snapshot>();
  const [error, fail] = useState(false);
  const [query, search] = useState("");
  const [status, filter] = useState("");
  useEffect(() => {
    const controller = new AbortController();
    let timer: ReturnType<typeof setTimeout>;
    async function refresh() {
      try {
        const res = await fetch("/telemetry", {
          signal: controller.signal,
          cache: "no-store",
        });
        if (!res.ok) throw Error();
        const result = await res.json();
        if (!result?.quota || !Array.isArray(result.runs)) throw Error();
        setData(result);
        fail(false);
      } catch {
        if (!controller.signal.aborted) fail(true);
      }
      if (!controller.signal.aborted) timer = setTimeout(refresh, 5000);
    }
    refresh();
    return () => {
      controller.abort();
      clearTimeout(timer);
    };
  }, []);
  if (error) return <p role="alert">Telemetri alınamadı. Yeniden deneniyor.</p>;
  if (!data) return <p role="status">Ölçümler yükleniyor…</p>;
  const runs = data.runs.filter(
    (r) =>
      (!status || r.status === status) &&
      (r.project + " " + r.id)
        .toLowerCase()
        .includes(query.trim().toLowerCase()),
  );
  const agents = runs.flatMap((r) => r.agents);
  return (
    <div className="telemetry">
      <div className="liveOrchestra">
        <div className="meterTools">
          <b>Canlı Orchestra</b>
          <span role="status">5 saniyede bir yenilenir</span>
        </div>
        {!!data.refresh_unavailable && (
          <p role="alert">
            {data.refresh_unavailable} oturum grubu yenilenemedi.
          </p>
        )}
        {data.runs
          .filter((r) => r.agents.some((a) => a.status === "running"))
          .map((r) => (
            <div className="liveGroup" key={r.id}>
              <div>
                <b>{r.project}</b>
                <small>{r.id}</small>
              </div>
              {r.agents.map((a, i) => (
                <div className="liveAgent" key={a.thread || a.lane || i}>
                  <i className={a.status} />
                  <div>
                    <b>
                      {a.lane === "conductor"
                        ? "Conductor"
                        : a.lane === "lead"
                          ? "Planlayıcı"
                          : "Ajan " + a.lane}
                    </b>
                    <small>
                      {a.model ?? "—"} · {a.effort ?? "—"}
                    </small>
                  </div>
                  <span>{labels[a.status] ?? a.status}</span>
                  <small>
                    {duration(a, now)} · {count(a.total)} token
                  </small>
                </div>
              ))}
            </div>
          ))}
        {!data.runs.some((r) =>
          r.agents.some((a) => a.status === "running"),
        ) && <p>Son ölçümde çalışan ajan yok.</p>}
        <p>
          Harici oturumlar kayıt üzerinden izlenir. Durdurma ve sürdürme panelin
          yönettiği ajan ayrıntılarındadır.
        </p>
      </div>
      <div className="balances">
        <Balance title="5 saatlik kota" item={data.quota.five_hour} />
        <Balance title="Haftalık kota" item={data.quota.weekly} />
      </div>
      <div className="meterTools">
        <b>{runs.length} görev</b>
        <input
          type="search"
          aria-label="Görev veya proje ara"
          placeholder="Görev veya proje ara"
          value={query}
          onChange={(e) => search(e.target.value)}
        />
        <select
          aria-label="Durum"
          value={status}
          onChange={(e) => filter(e.target.value)}
        >
          <option value="">Tüm durumlar</option>
          {Array.from(
            new Set([
              ...data.runs.map((r) => r.status),
              ...(status ? [status] : []),
            ]),
            (s) => (
              <option key={s} value={s}>
                {labels[s] ?? s}
              </option>
            ),
          )}
        </select>
      </div>
      {agents.length > 0 && (
        <>
          <b>
            Model ve efor ·{" "}
            {runs.every((r) => r.agents.length) ? usage(agents, "total") : "—"}{" "}
            token
          </b>
          <p>
            {agents.filter((a) => a.status === "running").length} çalışan ·{" "}
            {agents.filter((a) => a.status === "done").length} tamamlanan ·{" "}
            {agents.filter((a) => a.status === "error").length} hatalı ajan
          </p>
          <UsageTable agents={agents} now={now} />
        </>
      )}
      <p>
        — eksik ölçümü gösterir. Eksik değer içeren toplamlar hesaplanmaz. ✓
        oturum kaydıyla doğrulandı. Önbellek girdiye, akıl yürütme çıktıya
        dahildir. * toplamı girdi ve çıktıdan hesaplanan kayıtları gösterir.
      </p>
      {!runs.length && (
        <span>
          {data.runs.length ? "Eşleşen görev yok." : "Henüz görev kaydı yok."}
        </span>
      )}
      {runs.map((r) => (
        <details key={JSON.stringify([r.project, r.id])}>
          <summary>
            <ChevronRight />
            <div>
              <b>{r.id}</b>
              <span>{r.project}</span>
            </div>
            <div data-state={r.status}>
              {labels[r.status] ?? r.status}
              <span>{date(r.start)}</span>
            </div>
            <div>
              {usage(r.agents, "total")} token<span>{duration(r, now)}</span>
            </div>
            <div>
              Test · {labels[r.tests ?? ""] ?? r.tests ?? "—"}
              <span>
                Karar · {labels[r.decision ?? ""] ?? r.decision ?? "—"}
              </span>
            </div>
          </summary>
          {r.agents.length ? (
            <UsageTable detail agents={r.agents} now={now} />
          ) : (
            <p>Ajan ölçümü yok.</p>
          )}
        </details>
      ))}
    </div>
  );
}
