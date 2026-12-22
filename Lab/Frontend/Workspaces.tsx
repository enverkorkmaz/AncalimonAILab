import React, { useEffect, useState } from "react";
import {
  Activity,
  ArrowLeft,
  ArrowRight,
  ArrowUpRight,
  BookOpen,
  Brain,
  CheckCircle2,
  Cpu,
  GitFork,
  Layers3,
  Moon,
  Network,
  Plus,
  Search,
  ShieldCheck,
  Sun,
  Terminal,
  Workflow,
} from "lucide-react";
import "./workspaces.css";

type Timing = { status?: string; start?: number | null; end?: number | null };
type Usage = {
  input?: number | null;
  cached?: number | null;
  output?: number | null;
  reasoning?: number | null;
  total?: number | null;
};
type Agent = Timing &
  Usage & {
    lane?: string;
    thread?: string | null;
    parent?: string | null;
    model?: string | null;
    effort?: string | null;
    verified?: boolean | null;
    tests?: string | null;
    decision?: string | null;
    measured?: number | null;
  };
type Measurement = Timing & {
  id: string;
  project: string;
  mode?: string;
  kind?: string;
  conductor?: string | null;
  tests?: string | null;
  decision?: string | null;
  agents: Agent[];
};
type Lane = Timing & {
  lane?: string;
  role?: string;
  thread?: string;
  task?: string;
  file?: string;
  model?: string;
  effort?: string;
  verified?: boolean;
  observed_model?: string;
  observed_effort?: string;
  supplied?: boolean;
  result?: string;
  usage?: Record<string, number>;
  commands?: { command: string; code: number }[];
};
type FleetRun = Lane & {
  workspace?: string;
  criteria?: string;
  id: number;
  mode?: string;
  conductor?: string;
  lanes?: Lane[];
  tests?: string;
  decision?: string;
  merged?: string;
};
type Quota = {
  remaining: number;
  reset?: number | null;
  at: number;
  stale: boolean;
};
type Snapshot = {
  runs: Measurement[];
  quota: { five_hour: Quota | null; weekly: Quota | null };
  refresh_unavailable?: number;
};
type BrainStatus = {
  state: "loading" | "ready" | "error";
  notes?: number;
  receipts?: number;
};
type Entry = {
  id: string;
  kind: "session" | "registered" | "run";
  measurement?: Measurement;
  run?: FleetRun;
};

const labels: Record<string, string> = {
  queued: "Sırada",
  running: "Çalışıyor",
  done: "Tamamlandı",
  error: "Hata",
  failed: "Başarısız",
  cancelled: "İptal",
  unknown: "Bilinmiyor",
  accepted: "Kabul edildi",
  rejected: "Reddedildi",
  passed: "Geçti",
};
const show = (value?: string | null) =>
  value ? (labels[value] ?? value) : "—";
const number = (value?: number | null) =>
  value == null ? "—" : value.toLocaleString("tr-TR");
const date = (value?: number | null) =>
  value == null
    ? "—"
    : new Date(value).toLocaleString("tr-TR", {
        dateStyle: "short",
        timeStyle: "short",
      });
const duration = ({ start, end, status }: Timing, now: number) => {
  const stop = end ?? (status === "running" ? now : null);
  if (start == null || stop == null || stop < start) return "—";
  const seconds = Math.floor((stop - start) / 1000);
  return (
    (seconds >= 3600 ? Math.floor(seconds / 3600) + " sa " : "") +
    (seconds >= 60 ? (Math.floor(seconds / 60) % 60) + " dk " : "") +
    (seconds % 60) +
    " sn"
  );
};
const sessionLink = (id: string) => "#/orchestra/" + encodeURIComponent(id);
const entryName = (entry: Entry) =>
  entry.kind === "run"
    ? "Fleet · Orchestra"
    : entry.kind === "session"
      ? "Orchestra CLI"
      : "Kayıtlı CLI";
const isOrchestraRun = (run?: { mode?: string; conductor?: string | null }) =>
  !!run && (run.mode === "orchestra" || (!run.mode && !!run.conductor));
const isExplicitSession = (run: Measurement) =>
  run.mode === "orchestra" ||
  run.kind === "orchestra" ||
  (!run.mode && !run.kind && run.project.toLowerCase() === "orchestra");

function entriesFor(snapshot: Snapshot | undefined, runs: FleetRun[]): Entry[] {
  const entries: Entry[] = [];
  for (const measurement of snapshot?.runs ?? []) {
    if (!/^\d+$/.test(measurement.id)) {
      entries.push({
        id: measurement.id,
        measurement,
        kind: isExplicitSession(measurement) ? "session" : "registered",
      });
    } else {
      const run = runs.find((r) => String(r.id) === measurement.id);
      if (isOrchestraRun(run ?? measurement))
        entries.push({
          id: "run-" + measurement.id,
          kind: "run",
          measurement,
          run,
        });
    }
  }
  for (const run of runs) {
    if (isOrchestraRun(run) && !entries.some((e) => e.id === "run-" + run.id)) {
      entries.push({ id: "run-" + run.id, kind: "run", run });
    }
  }
  return entries.sort(
    (a, b) =>
      ((b.run ?? b.measurement)?.start ?? 0) -
      ((a.run ?? a.measurement)?.start ?? 0),
  );
}
function useMeasurements(enabled: boolean) {
  const [snapshot, setSnapshot] = useState<Snapshot>();
  const [error, setError] = useState(false);
  useEffect(() => {
    if (!enabled) return;
    const controller = new AbortController();
    let timer: ReturnType<typeof setTimeout>;
    async function refresh() {
      try {
        const response = await fetch("/telemetry", {
          signal: controller.signal,
          cache: "no-store",
        });
        if (!response.ok) throw Error();
        const value = await response.json();
        if (!Array.isArray(value.runs) || !value.quota) throw Error();
        if (!controller.signal.aborted) {
          setSnapshot(value);
          setError(false);
        }
      } catch {
        if (!controller.signal.aborted) setError(true);
      }
      if (!controller.signal.aborted) timer = setTimeout(refresh, 5000);
    }
    refresh();
    return () => {
      controller.abort();
      clearTimeout(timer);
    };
  }, [enabled]);
  return { snapshot, error };
}
function useBrainStatus(enabled: boolean, token: string): BrainStatus {
  const [status, setStatus] = useState<BrainStatus>({ state: "loading" });
  useEffect(() => {
    if (!enabled || !token) return;
    const controller = new AbortController();
    let timer: ReturnType<typeof setTimeout>;
    async function refresh() {
      try {
        const response = await fetch("/brain/catalog", {
          headers: { "X-Fleet": token },
          signal: controller.signal,
          cache: "no-store",
        });
        if (!response.ok) throw Error();
        const catalog = await response.json();
        if (!Array.isArray(catalog.notes)) throw Error();
        if (!controller.signal.aborted)
          setStatus({
            state: "ready",
            notes: catalog.notes.length,
            receipts: catalog.receipt_total,
          });
      } catch {
        if (!controller.signal.aborted) setStatus({ state: "error" });
      }
      if (!controller.signal.aborted) timer = setTimeout(refresh, 30000);
    }
    refresh();
    return () => {
      controller.abort();
      clearTimeout(timer);
    };
  }, [enabled, token]);
  return token ? status : { state: "loading" };
}
function Status({ value }: { value?: string | null }) {
  return (
    <span className="ws-status" data-state={value ?? "unknown"}>
      <i />
      {show(value)}
    </span>
  );
}
function PageTitle({
  title,
  description,
  action,
}: {
  title: string;
  description?: string;
  action?: React.ReactNode;
}) {
  return (
    <div className="ws-heading">
      <div>
        <h1>{title}</h1>
        {description && <p>{description}</p>}
      </div>
      {action}
    </div>
  );
}
function Panel({
  title,
  icon: Icon,
  action,
  children,
  className = "",
}: {
  title: string;
  icon?: React.ElementType;
  action?: React.ReactNode;
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <div className={"ws-panel " + className}>
      <div className="ws-panel-head">
        <h2>
          {Icon && <Icon />}
          {title}
        </h2>
        {action}
      </div>
      <div className="ws-panel-body">{children}</div>
    </div>
  );
}
function Link({ to, children }: { to: string; children: React.ReactNode }) {
  return (
    <a className="ws-link" href={to}>
      {children}
      <ArrowRight />
    </a>
  );
}
function Facts({ facts }: { facts: [string, React.ReactNode][] }) {
  return (
    <dl className="ws-facts">
      {facts.map(([label, value]) => (
        <div key={label}>
          <dt>{label}</dt>
          <dd>{value ?? "—"}</dd>
        </div>
      ))}
    </dl>
  );
}
function Empty({ children }: { children: React.ReactNode }) {
  return <div className="ws-empty">{children}</div>;
}
function QuotaCard({ title, quota }: { title: string; quota?: Quota | null }) {
  return (
    <div className="ws-quota">
      <div>
        <span>{title}</span>
        <strong>{quota ? "%" + number(quota.remaining) : "—"}</strong>
      </div>
      {quota && (
        <progress
          aria-label={title + " kalan kota"}
          value={quota.remaining}
          max={100}
        />
      )}
      <small>
        {quota
          ? (quota.stale ? "Eski ölçüm" : "Güncel ölçüm") +
            " · " +
            date(quota.at * 1000)
          : "Ölçüm yok"}
      </small>
      {quota?.reset != null && (
        <small>Yenilenme {date(quota.reset * 1000)}</small>
      )}
    </div>
  );
}
function EntryRow({ entry, now }: { entry: Entry; now: number }) {
  const record = entry.run ?? entry.measurement!;
  const root = entry.measurement?.agents.find(
    (a) => a.thread === entry.measurement?.id || a.lane === "lead",
  );
  const models = [
    root?.model ?? entry.run?.model,
    root?.effort ?? entry.run?.effort,
  ]
    .filter(Boolean)
    .join(" · ");
  return (
    <a className="ws-entry" href={sessionLink(entry.id)}>
      <div className="ws-entry-icon">
        {entry.kind === "run" ? <Workflow /> : <Terminal />}
      </div>
      <div className="ws-entry-title">
        <strong>
          {entry.run?.task ||
            entry.measurement?.project ||
            "Çalışma " + entry.id}
        </strong>
        <small>
          {entryName(entry)} · {entry.id}
        </small>
        {models && <small>{models}</small>}
      </div>
      <div className="ws-entry-meta">
        <Status value={record.status} />
        <small>{date(record.start)}</small>
      </div>
      <div className="ws-entry-time">
        {duration(record, now)}
        <small>
          {entry.run?.lanes?.length ?? entry.measurement?.agents.length ?? "—"}{" "}
          kayıt
        </small>
      </div>
      <ArrowUpRight className="ws-row-arrow" />
    </a>
  );
}
function Overview({
  runs,
  entries,
  snapshot,
  error,
  online,
  brain,
  now,
  launch,
  selectRun,
}: {
  runs: FleetRun[];
  entries: Entry[];
  snapshot?: Snapshot;
  error: boolean;
  online: boolean;
  brain: BrainStatus;
  now: number;
  launch: () => void;
  selectRun: (run: FleetRun) => void;
}) {
  const active = runs.filter((r) => r.status === "running");
  const sessions = entries.filter((e) => e.kind !== "run");
  const registeredAgents = sessions.flatMap((e) => e.measurement?.agents ?? []);
  return (
    <>
      <div className="ws-hero">
        <div className="ws-hero-copy">
          <div className="ws-eyebrow">
            <Activity /> ANCALIMON AI LAB <span> / ATLAS</span>
          </div>
          <h1>Genel bakış</h1>
          <p>
            Görevler, bağımsız Codex oturumları, yerel bilgi ve araştırma aynı
            çalışma alanında.
          </p>
          <div className="ws-actions">
            <button
              className="ws-primary"
              onClick={launch}
              disabled={!online || active.length > 0}
            >
              <Plus /> Yeni görev
            </button>
            <Link to="#/orchestra">Oturumları keşfet</Link>
          </div>
        </div>
        <div className="ws-service-map" aria-label="Lab çalışma alanları">
          <a className="ws-map-center" href="#/orchestra">
            <Workflow />
            <strong>Orchestra</strong>
            <small>İş bölümü</small>
          </a>
          <a className="ws-map-node ws-map-fleet" href="#/fleet">
            <Network />
            <strong>Fleet</strong>
            <small>Yürütme</small>
          </a>
          <a className="ws-map-node ws-map-brain" href="#/brain">
            <Brain />
            <strong>Brain</strong>
            <small>Bilgi</small>
          </a>
          <a className="ws-map-node ws-map-meter" href="#/telemetry">
            <Activity />
            <strong>Telemetri</strong>
            <small>Ölçüm</small>
          </a>
        </div>
      </div>
      <div className="ws-metrics">
        <div>
          <Network />
          <span>Çalışan Fleet ajanları</span>
          <strong>
            {online
              ? active
                  .flatMap((r) => r.lanes ?? [r])
                  .filter((a) => a.status === "running").length
              : "—"}
          </strong>
          <small>
            {online
              ? active.length +
                " görev · " +
                active.filter((r) => r.mode === "orchestra").length +
                " Orchestra"
              : "Bağlantı bekleniyor"}
          </small>
        </div>
        <div>
          <Terminal />
          <span>Kayıtlı CLI oturumları</span>
          <strong>{snapshot ? registeredAgents.length : "—"}</strong>
          <small>
            {snapshot
              ? sessions.length + " oturum grubu"
              : "Telemetri bekleniyor"}
          </small>
        </div>
        <div>
          <Activity />
          <span>Çalışan kayıtlı oturumlar</span>
          <strong>
            {snapshot
              ? registeredAgents.filter((a) => a.status === "running").length
              : "—"}
          </strong>
          <small>
            {error || snapshot?.refresh_unavailable
              ? "Son alınan ölçüm"
              : "CLI telemetrisi"}
          </small>
        </div>
        <div>
          <Brain />
          <span>Brain kaynakları</span>
          <strong>{number(brain.notes)}</strong>
          <small>
            {brain.state === "ready"
              ? number(brain.receipts) + " makbuz"
              : brain.state === "error"
                ? "Bağlantı yok"
                : "Bağlantı bekleniyor"}
          </small>
        </div>
      </div>
      <div className="ws-grid ws-grid-main">
        <Panel
          title="Orchestra oturumları"
          icon={Workflow}
          action={<Link to="#/orchestra">Tümü</Link>}
        >
          {error && (
            <p className="ws-notice" role="status">
              Telemetri yenilenemedi. Mevcut kayıtlar gösteriliyor.
            </p>
          )}
          {entries.length ? (
            entries
              .slice(0, 5)
              .map((e) => <EntryRow key={e.id} entry={e} now={now} />)
          ) : (
            <Empty>
              {snapshot
                ? "Henüz Orchestra veya CLI kaydı yok."
                : "Oturum ölçümleri yükleniyor…"}
            </Empty>
          )}
        </Panel>
        <Panel
          title="Kota pencereleri"
          icon={Activity}
          action={<Link to="#/telemetry">Ayrıntılar</Link>}
        >
          <QuotaCard title="5 saatlik" quota={snapshot?.quota.five_hour} />
          <QuotaCard title="Haftalık" quota={snapshot?.quota.weekly} />
        </Panel>
        <Panel
          title="Son görevler ve projeler"
          icon={Network}
          action={<Link to="#/fleet">Fleet</Link>}
        >
          {runs.length ? (
            runs.slice(0, 5).map((r) => (
              <button
                className="ws-run-button"
                key={r.id}
                onClick={() => selectRun(r)}
              >
                <div>
                  <strong>{r.task || "#" + r.id}</strong>
                  <small>
                    #{r.id} ·{" "}
                    {r.workspace === "okx" ? "OkxWaveLab" : "Ancalimon AI Lab"}{" "}
                    · {date(r.start)}
                  </small>
                </div>
                <Status value={r.status} />
                <ArrowUpRight />
              </button>
            ))
          ) : (
            <Empty>
              {online ? "Henüz görev yok." : "Fleet bağlantısı bekleniyor."}
            </Empty>
          )}
        </Panel>
        <Panel
          title="Bilgi merkezi"
          icon={Brain}
          action={<Link to="#/brain">Brain</Link>}
        >
          <p>Yerel kaynaklar, not bağlantıları ve çalışma makbuzları.</p>
          <Facts
            facts={[
              [
                "Bağlantı",
                brain.state === "ready"
                  ? "Bağlı"
                  : brain.state === "error"
                    ? "Erişilemiyor"
                    : "Bekleniyor",
              ],
              ["Görüntülenebilir kaynak", number(brain.notes)],
              ["Makbuz", number(brain.receipts)],
            ]}
          />
        </Panel>
      </div>
    </>
  );
}

function OrchestraList({
  entries,
  snapshot,
  error,
  now,
  launch,
  available,
}: {
  entries: Entry[];
  snapshot?: Snapshot;
  error: boolean;
  now: number;
  launch: () => void;
  available: boolean;
}) {
  const [query, setQuery] = useState("");
  const [kind, setKind] = useState("");
  const [status, setStatus] = useState("");
  const filtered = entries.filter((e) => {
    const r = e.run ?? e.measurement;
    const searchable = [
      e.id,
      e.run?.task,
      e.measurement?.project,
      ...(e.measurement?.agents.flatMap((a) => [a.model, a.thread]) ?? []),
    ]
      .join(" ")
      .toLocaleLowerCase("tr");
    return (
      (!kind || e.kind === kind) &&
      (!status || r?.status === status) &&
      searchable.includes(query.trim().toLocaleLowerCase("tr"))
    );
  });
  return (
    <>
      <PageTitle
        title="Orchestra"
        description="Kayıtlı CLI oturumları, bağlı ajanlar ve Orchestra görevleri."
        action={
          <button className="ws-primary" onClick={launch} disabled={!available}>
            <Plus /> Yeni görev
          </button>
        }
      />
      <div className="ws-metrics ws-three">
        <div>
          <Workflow />
          <span>Orchestra CLI grupları</span>
          <strong>
            {snapshot
              ? entries.filter((e) => e.kind === "session").length
              : "—"}
          </strong>
          <small>Açık Orchestra kaydı</small>
        </div>
        <div>
          <Terminal />
          <span>Diğer CLI grupları</span>
          <strong>
            {snapshot
              ? entries.filter((e) => e.kind === "registered").length
              : "—"}
          </strong>
          <small>Kayıtlı oturumlar</small>
        </div>
        <div>
          <Network />
          <span>Orchestra görevleri</span>
          <strong>{entries.filter((e) => e.kind === "run").length}</strong>
          <small>Fleet kayıtları</small>
        </div>
      </div>
      <Panel
        title="Oturum ve görev kayıtları"
        icon={GitFork}
        action={<Link to="#/telemetry">Telemetri</Link>}
      >
        <div className="ws-filters">
          <label className="ws-search">
            <Search />
            <input
              type="search"
              placeholder="Proje, model, görev veya UUID"
              aria-label="Oturumlarda ara"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
            />
          </label>
          <select
            aria-label="Kayıt türü"
            value={kind}
            onChange={(e) => setKind(e.target.value)}
          >
            <option value="">Tüm kayıt türleri</option>
            <option value="session">Orchestra CLI</option>
            <option value="registered">Kayıtlı CLI</option>
            <option value="run">Fleet · Orchestra</option>
          </select>
          <select
            aria-label="Durum filtresi"
            value={status}
            onChange={(e) => setStatus(e.target.value)}
          >
            <option value="">Tüm durumlar</option>
            {Array.from(
              new Set(
                entries
                  .map((e) => (e.run ?? e.measurement)?.status)
                  .filter(Boolean),
              ),
            ).map((s) => (
              <option key={s} value={s}>
                {show(s)}
              </option>
            ))}
          </select>
          <small>{filtered.length} kayıt</small>
        </div>
        {error && (
          <p className="ws-notice" role="alert">
            Telemetri alınamadı. Yeniden deneniyor.
          </p>
        )}
        {!!snapshot?.refresh_unavailable && (
          <p className="ws-notice">
            {snapshot.refresh_unavailable} oturum grubu yenilenemedi.
          </p>
        )}
        {filtered.length ? (
          filtered.map((e) => <EntryRow key={e.id} entry={e} now={now} />)
        ) : (
          <Empty>
            {entries.length
              ? "Filtreye uygun kayıt bulunamadı."
              : snapshot
                ? "Henüz kayıt yok."
                : "Ölçümler yükleniyor…"}
          </Empty>
        )}
        <p className="ws-note">
          CLI grupları yalnız kayıtlı oturumları kapsar. Genel CLI kaydı,
          Orchestra kullanımının açık kanıtı olmadığında ayrı gösterilir.
        </p>
      </Panel>
    </>
  );
}
function TokenFacts({ agent }: { agent: Usage }) {
  return (
    <Facts
      facts={[
        ["Girdi", number(agent.input)],
        ["Önbellek", number(agent.cached)],
        ["Çıktı", number(agent.output)],
        ["Akıl yürütme", number(agent.reasoning)],
        ["Toplam", number(agent.total)],
      ]}
    />
  );
}
function laneUsage(lane: Lane): Usage {
  const u = lane.usage ?? {};
  return {
    input: u.input_tokens,
    cached: u.cached_input_tokens,
    output: u.output_tokens,
    reasoning: u.reasoning_output_tokens,
    total:
      u.total_tokens ??
      (u.input_tokens != null && u.output_tokens != null
        ? u.input_tokens + u.output_tokens
        : undefined),
  };
}
function SessionAgent({
  agent,
  group,
  selected,
  now,
}: {
  agent: Agent;
  group: Measurement;
  selected: boolean;
  now: number;
}) {
  const root = agent.thread === group.id;
  return (
    <div className={"ws-agent-card" + (selected ? " ws-agent-selected" : "")}>
      <div className="ws-agent-title">
        <div className="ws-icon">
          <Cpu />
        </div>
        <div>
          <h3>
            {root ? "Ana CLI oturumu" : "Bağlı oturum " + (agent.lane ?? "")}
          </h3>
          {agent.thread &&
            (/^\d+$/.test(group.id) ? (
              <small>{agent.thread}</small>
            ) : (
              <a className="ws-uuid" href={sessionLink(agent.thread)}>
                {agent.thread}
              </a>
            ))}
        </div>
        <Status value={agent.status} />
      </div>
      <Facts
        facts={[
          ["Model", agent.model],
          ["Efor", agent.effort],
          [
            "Doğrulama",
            agent.verified === true
              ? "Oturum kaydı"
              : agent.verified === false
                ? "Uyuşmadı"
                : "—",
          ],
          [
            "Üst oturum",
            agent.parent ? (
              !/^\d+$/.test(group.id) &&
              group.agents.some((a) => a.thread === agent.parent) ? (
                <a href={sessionLink(agent.parent)}>{agent.parent}</a>
              ) : (
                agent.parent
              )
            ) : (
              "—"
            ),
          ],
          ["Başlangıç", date(agent.start)],
          ["Bitiş", date(agent.end)],
          ["Süre", duration(agent, now)],
          [
            "Ölçüm",
            date(agent.measured == null ? null : agent.measured * 1000),
          ],
          ["Test", show(agent.tests)],
          ["Karar", show(agent.decision)],
        ]}
      />
      <div className="ws-token">
        <TokenFacts agent={agent} />
      </div>
    </div>
  );
}
function LaneCard({
  lane,
  agent,
  parent,
  now,
}: {
  lane: Lane;
  agent?: Agent;
  parent?: string | null;
  now: number;
}) {
  const verified = agent?.verified ?? lane.verified;
  return (
    <div className="ws-agent-card">
      <div className="ws-agent-title">
        <div className="ws-icon">
          <Cpu />
        </div>
        <div>
          <h3>{lane.role ?? lane.lane ?? "Ajan"}</h3>
          <small>
            {lane.supplied
              ? "Hazır plan kaydı"
              : (lane.thread ?? lane.lane ?? "—")}
          </small>
        </div>
        <Status value={lane.status} />
      </div>
      <Facts
        facts={[
          [
            "Model",
            lane.supplied
              ? "—"
              : agent
                ? agent.model
                : verified === false
                  ? lane.observed_model
                  : lane.model,
          ],
          [
            "Efor",
            lane.supplied
              ? "—"
              : agent
                ? agent.effort
                : verified === false
                  ? lane.observed_effort
                  : lane.effort,
          ],
          [
            "Doğrulama",
            lane.supplied
              ? "Hazır plan"
              : verified === true
                ? "Oturum kaydı"
                : verified === false
                  ? "Uyuşmadı"
                  : "İstek / bilinmiyor",
          ],
          ["Üst oturum", agent?.parent ?? parent],
          ["Başlangıç", date(lane.start)],
          ["Bitiş", date(lane.end)],
          ["Süre", duration(lane, now)],
          ["Komut", number(lane.commands?.length)],
          ["Dosya", lane.file],
        ]}
      />
      {lane.task && <p className="ws-preserve">{lane.task}</p>}
      {!lane.supplied && (
        <div className="ws-token">
          <TokenFacts agent={agent ?? laneUsage(lane)} />
        </div>
      )}
      {lane.result && (
        <details className="ws-result">
          <summary>Sonuç raporu</summary>
          <div className="ws-preserve">{lane.result}</div>
        </details>
      )}
      {!!lane.commands?.length && (
        <details className="ws-result">
          <summary>Komutlar ({lane.commands.length})</summary>
          <ul>
            {lane.commands.map((c, i) => (
              <li key={i}>
                <code>{c.command}</code>
                <span>Çıkış {c.code}</span>
              </li>
            ))}
          </ul>
        </details>
      )}
    </div>
  );
}
function OrchestraDetail({
  id,
  entries,
  runs,
  snapshot,
  error,
  now,
  selectRun,
}: {
  id: string;
  entries: Entry[];
  runs: FleetRun[];
  snapshot?: Snapshot;
  error: boolean;
  now: number;
  selectRun: (run: FleetRun) => void;
}) {
  const entry = entries.find(
    (e) =>
      e.id === id ||
      (e.kind !== "run" && e.measurement?.agents.some((a) => a.thread === id)),
  );
  const currentRun = entry?.run ?? runs.find((r) => "run-" + r.id === id);
  const [history, setHistory] = useState<FleetRun>();
  const [historyError, setHistoryError] = useState("");
  useEffect(() => {
    if (!/^run-\d+$/.test(id) || currentRun) return;
    const controller = new AbortController();
    setHistoryError("");
    fetch("/history/" + id.slice(4), {
      signal: controller.signal,
      cache: "no-store",
    })
      .then((res) => {
        if (!res.ok) throw Error();
        return res.json();
      })
      .then((value) => {
        if (!controller.signal.aborted) setHistory(value);
      })
      .catch(() => {
        if (!controller.signal.aborted) setHistoryError(id);
      });
    return () => controller.abort();
  }, [id, currentRun]);
  const run =
    currentRun ?? (history && "run-" + history.id === id ? history : undefined);
  const measurement = entry?.measurement;
  const back = (
    <a className="ws-back" href="#/orchestra">
      <ArrowLeft /> Orchestra kayıtları
    </a>
  );
  if (!entry && !run)
    return (
      <>
        {back}
        <Panel title="Oturum ayrıntıları">
          <Empty>
            {historyError === id || (snapshot && !id.startsWith("run-"))
              ? "Kayıt bulunamadı."
              : error
                ? "Ölçüm alınamadı."
                : "Kayıt yükleniyor…"}
          </Empty>
        </Panel>
      </>
    );
  if (id.startsWith("run-")) {
    if (run && !isOrchestraRun(run))
      return (
        <Empty>
          Bu görev Fleet içinde açılabilir.{" "}
          <Link to={"#/fleet/" + run.id}>Göreve git</Link>
        </Empty>
      );
    const record = run ?? measurement!;
    const lanes = run?.lanes ?? (run ? [run] : []);
    const conductor =
      run?.conductor ??
      measurement?.conductor ??
      lanes.find((a) => a.lane === "lead" && !a.supplied)?.thread ??
      (run?.mode === "orchestra" ? lanes[0]?.thread : null);
    const parentEntry = entries.find((e) => e.id === conductor);
    return (
      <>
        {back}
        <PageTitle
          title={"Çalışma #" + id.slice(4)}
          description="Fleet görev ayrıntıları"
          action={
            run ? (
              <button className="ws-primary" onClick={() => selectRun(run)}>
                <Network /> Fleet'te aç
              </button>
            ) : (
              <Link to="#/fleet">Fleet</Link>
            )
          }
        />
        <Panel
          title={run?.task || "Görev kaydı"}
          icon={Workflow}
          action={<Status value={record.status} />}
        >
          <Facts
            facts={[
              ["Tür", run?.mode ?? measurement?.mode ?? "—"],
              ["Kabul kriterleri", run?.criteria],
              ["Başlangıç", date(record.start)],
              ["Bitiş", date(record.end)],
              ["Süre", duration(record, now)],
              ["Test", show(run?.tests ?? measurement?.tests)],
              [
                "Karar",
                show(
                  run?.decision ??
                    measurement?.decision ??
                    (run?.merged ? "accepted" : null),
                ),
              ],
              ["Birleşim", run?.merged],
              [
                "Conductor",
                parentEntry ? (
                  <a href={sessionLink(parentEntry.id)}>{conductor}</a>
                ) : (
                  conductor
                ),
              ],
            ]}
          />
          {run?.result && (
            <details className="ws-result" open>
              <summary>Görev sonucu</summary>
              <div className="ws-preserve">{run.result}</div>
            </details>
          )}
        </Panel>
        <Panel
          title="Görev dağılımı"
          icon={GitFork}
          action={
            <small>
              {lanes.length || measurement?.agents.length || 0} kayıt
            </small>
          }
        >
          {lanes.length ? (
            <div className="ws-agent-grid">
              {lanes.map((lane, i) => {
                const agent =
                  measurement?.agents.find(
                    (a) =>
                      (lane.thread && a.thread === lane.thread) ||
                      a.lane === lane.lane,
                  ) ??
                  snapshot?.runs
                    .filter((r) => !/^\d+$/.test(r.id))
                    .flatMap((r) => r.agents)
                    .find((a) => lane.thread && a.thread === lane.thread);
                const parent =
                  lane.lane !== "lead"
                    ? (lanes.find((a) => a.lane === "lead" && !a.supplied)
                        ?.thread ?? conductor)
                    : conductor;
                return (
                  <LaneCard
                    key={lane.lane ?? i}
                    lane={lane}
                    agent={agent}
                    parent={parent}
                    now={now}
                  />
                );
              })}
            </div>
          ) : measurement?.agents.length ? (
            <div className="ws-agent-grid">
              {measurement.agents.map((agent, i) => (
                <SessionAgent
                  key={agent.thread ?? i}
                  agent={agent}
                  group={measurement}
                  now={now}
                  selected={false}
                />
              ))}
            </div>
          ) : (
            <Empty>
              {historyError === id
                ? "Görev ayrıntıları alınamadı."
                : "Ajan kaydı bulunmuyor."}
            </Empty>
          )}
        </Panel>
      </>
    );
  }
  if (!measurement || !entry)
    return (
      <>
        {back}
        <Empty>Oturum verisi bulunamadı.</Empty>
      </>
    );
  const children = measurement.agents.filter(
    (a) => a.thread !== measurement.id,
  );
  const related = entries.filter(
    (e) =>
      e.kind === "run" &&
      (e.run?.conductor ?? e.measurement?.conductor) === measurement.id,
  );
  const ordered = [...measurement.agents].sort(
    (a, b) =>
      Number(b.thread === measurement.id) - Number(a.thread === measurement.id),
  );
  return (
    <>
      {back}
      <PageTitle
        title={measurement.project}
        description={entryName(entry) + " · " + measurement.id}
        action={<Status value={measurement.status} />}
      />
      <div className="ws-grid ws-grid-main">
        <Panel title="Oturum özeti" icon={Terminal}>
          <Facts
            facts={[
              ["Kayıt", entryName(entry)],
              ["Başlangıç", date(measurement.start)],
              ["Bitiş", date(measurement.end)],
              ["Süre", duration(measurement, now)],
              ["Bağlı oturum", children.length],
              ["Test sonucu", show(measurement.tests)],
              ["Karar", show(measurement.decision)],
            ]}
          />
        </Panel>
        <Panel
          title="Token ölçümü"
          icon={Activity}
          action={<Link to="#/telemetry">Telemetri</Link>}
        >
          <strong className="ws-big-number">
            {number(
              ordered.length && ordered.every((a) => a.total != null)
                ? ordered.reduce((sum, a) => sum + a.total!, 0)
                : null,
            )}
          </strong>
          <p>Grubun toplam tokenı</p>
          <small>
            Eksik ölçüm varsa toplam gösterilmez. Önbellek girdiye, akıl yürütme
            çıktıya dahildir.
          </small>
        </Panel>
      </div>
      <Panel
        title="Ana ve bağlı CLI oturumları"
        icon={GitFork}
        action={<small>{ordered.length} oturum</small>}
      >
        {ordered.length ? (
          <div className="ws-agent-grid">
            {ordered.map((agent, i) => (
              <SessionAgent
                key={agent.thread ?? i}
                agent={agent}
                group={measurement}
                now={now}
                selected={agent.thread === id}
              />
            ))}
          </div>
        ) : (
          <Empty>Oturum ölçümü yok.</Empty>
        )}
      </Panel>
      <Panel title="Bağlı Fleet çalışmaları" icon={Network}>
        {related.length ? (
          related.map((e) => <EntryRow key={e.id} entry={e} now={now} />)
        ) : (
          <Empty>
            Bu Conductor ile ilişkilendirilmiş Fleet kaydı bulunamadı.
          </Empty>
        )}
      </Panel>
    </>
  );
}
const labRoot = "https://github.com/enverkorkmaz/AncalimonAILab";
const skillsRoot =
  "https://github.com/avenoxai/avenoxskills/blob/33f72d428425638db77a617c72a15bdb22083da5/";
const seraiRoot =
  "https://github.com/avenoxai/serai-oss/blob/435bd6e3ca4451390c45e3d6666bfbea892fcf42/";
const brainRoot =
  "https://github.com/avenoxai/avenoxbeyin/blob/89509f59455edf99a79e6b6debb32558996ede91/";
function Source({ url, children }: { url: string; children: React.ReactNode }) {
  return (
    <a className="ws-source" href={url} target="_blank" rel="noreferrer">
      {children}
      <ArrowUpRight />
    </a>
  );
}
function Projects() {
  return (
    <>
      <PageTitle
        title="Projeler"
        description="Lab deposu ve içindeki geliştirme alanları."
      />
      <div className="ws-grid ws-projects">
        <div className="ws-project ws-panel">
          <div className="ws-project-top">
            <div className="ws-project-mark">
              <Layers3 />
            </div>
            <span className="ws-project-label">Ana depo</span>
          </div>
          <h2>Ancalimon AI Lab</h2>
          <p>
            React ve FastAPI ile yerel Codex yönetimi. Fleet süreçleri yürütür.
            Orchestra iş bölümünü yönetir. Brain doğrulanmış bilgiye bağlanır.
          </p>
          <code className="ws-path">AncalimonAILab/</code>
          <div className="ws-project-links">
            <Link to="#/fleet">Fleet</Link>
            <Link to="#/orchestra">Orchestra</Link>
            <Link to="#/brain">Brain</Link>
          </div>
          <Source url={labRoot}>GitHub deposu</Source>
        </div>
        <div className="ws-project ws-panel">
          <div className="ws-project-top">
            <div className="ws-project-mark ws-mark-market">
              <Activity />
            </div>
            <span className="ws-project-label">Geliştirme alanı</span>
          </div>
          <h2>OkxWaveLab</h2>
          <p>
            OKX USDT perpetual piyasası için pivot motoru, Elliott Wave ve
            Harmonic formasyon analizi. Tarihsel geliştirme kopyası.
          </p>
          <code className="ws-path">Projects/OkxWaveLab</code>
          <div className="ws-project-links">
            <span>Pivot Engine</span>
            <span>Elliott Wave</span>
            <span>Harmonic</span>
          </div>
          <Source url={labRoot + "/tree/main/Projects/OkxWaveLab"}>
            Proje kaynakları
          </Source>
        </div>
      </div>
    </>
  );
}
const findings = [
  {
    title: "İş bölümü ve model seçimi",
    icon: GitFork,
    text: "Astra yönlendirme talimatı görevin zorluğuna göre açık model ve efor seçer. Ana ajan kabul ölçütlerini belirler ve kanıtı değerlendirir. Codex Fleet ayrı süreçlerin yürütme tarifini sunar.",
    links: [
      [
        "Astra yönlendirme",
        skillsRoot + "skills/astra-orchestration/SKILL.md#the-routing-table",
      ],
      ["Codex Fleet", skillsRoot + "skills/codex-fleet/SKILL.md"],
    ],
  },
  {
    title: "Conductor ve denetim",
    icon: ShieldCheck,
    text: "Serai CLI bir manifest, süreç izleyicisi ve günlük üzerinden ilan edilmiş kararları uygular. Belirsiz yanıt, başarısız kontrol ve kapsam dışı durumlar operatöre çıkar. Lab'ın kendi yürütme yetenekleri yerel uygulama ve test kanıtıyla değerlendirilir.",
    links: [
      ["Conductor kaynak kodu", seraiRoot + "apps/cli/src/fleet-conductor.ts"],
      [
        "İşletim rehberi",
        seraiRoot +
          ".agents/skills/serai-codex-fleet/references/conductor-and-program.md",
      ],
    ],
  },
  {
    title: "Kota ve token ölçümü",
    icon: Activity,
    text: "Lab, Codex JSONL olaylarından artımlı ölçüm alır. Tek tur ve birikimli sayaçlar ayrı değerlendirilir. Kota yüzdesi abonelik penceresini, tokenlar iş hacmini gösterir. Eksik veya eski ölçümler açıkça işaretlenir.",
    links: [
      ["Limit talimatı", skillsRoot + "skills/limit/SKILL.md"],
      ["Limit okuyucu", skillsRoot + "skills/limit/scripts/limit.py"],
    ],
  },
  {
    title: "Kalıcı bilgi ve kayıt",
    icon: Brain,
    text: "Beyin oturumlar arası bağlam ve kaynaklı bilgi sağlar. Lab doğrulanmış sonucu kanıt ve makbuzla saklar. Ham süreç günlükleri ve konuşmalar ortak bilgi notuna aktarılmaz.",
    links: [
      ["AvenoxBeyin", brainRoot + "README.md"],
      [
        "Codex kaynak okuyucusu",
        brainRoot + "template/.claude/scripts/beyin_v3_codex_sources.py",
      ],
    ],
  },
];
function Research() {
  return (
    <>
      <PageTitle
        title="Araştırma"
        description="Orchestra tasarımını besleyen kaynak incelemeleri."
      />
      <div className="ws-research-lead ws-panel">
        <div className="ws-project-mark">
          <BookOpen />
        </div>
        <div>
          <small>22 Aralık 2026 · Kaynak incelemesi</small>
          <h2>Avenox ajanları nasıl yönetiyor?</h2>
          <p>
            Skill talimatları, Serai Conductor uygulaması, kota gözlemi ve Brain
            kalıcı bilgi katmanı incelendi. İnceleme sabit kaynak sürümlerine
            dayanıyor. Kişisel kurulum ve saha performansı doğrulanmış değil.
          </p>
          <Source url={labRoot + "/blob/main/Docs/Orchestra/Arastirma.md"}>
            Docs/Orchestra/Arastirma.md
          </Source>
        </div>
      </div>
      <div className="ws-grid ws-projects">
        {findings.map((f) => (
          <Panel key={f.title} title={f.title} icon={f.icon}>
            <p>{f.text}</p>
            <div className="ws-sources">
              {f.links.map(([name, url]) => (
                <Source key={url} url={url}>
                  {name}
                </Source>
              ))}
            </div>
          </Panel>
        ))}
      </div>
    </>
  );
}
function Settings({
  data,
  online,
  theme,
  setTheme,
  brain,
}: {
  data: any;
  online: boolean;
  theme: string;
  setTheme: (theme: string) => void;
  brain: BrainStatus;
}) {
  return (
    <>
      <PageTitle
        title="Ayarlar"
        description="Arayüz tercihleri ve yerel çalışma sınırları."
      />
      <div className="ws-grid ws-projects">
        <Panel title="Görünüm" icon={Sun}>
          <p>Atlas arayüzünün renk temasını seçin.</p>
          <div className="ws-theme-options">
            {[
              { value: "light", label: "Açık", Icon: Sun },
              { value: "dark", label: "Koyu", Icon: Moon },
            ].map(({ value, label, Icon }) => (
              <button
                key={value}
                className="ws-theme-choice"
                aria-pressed={theme === value}
                onClick={() => setTheme(value)}
              >
                <div>
                  <Icon />
                  <strong>{label}</strong>
                </div>
                {theme === value && <CheckCircle2 />}
              </button>
            ))}
          </div>
        </Panel>
        <Panel title="Yerel bağlantılar" icon={Network}>
          <Facts
            facts={[
              ["Fleet", online ? "Bağlı" : "Bağlanıyor"],
              [
                "Brain",
                brain.state === "ready"
                  ? "Bağlı"
                  : brain.state === "error"
                    ? "Erişilemiyor"
                    : "Bekleniyor",
              ],
              ["Panel", "127.0.0.1:8741"],
              ["Oturum verileri", "Yerel"],
            ]}
          />
        </Panel>
        <Panel title="Görev sınırları" icon={ShieldCheck}>
          <Facts
            facts={[
              ["Varsayılan model", data.model || "—"],
              ["Alt görev üst sınırı", number(data.max_lanes)],
              [
                "Yazma sınırı",
                data.max_writers == null
                  ? "—"
                  : number(data.max_writers) + " dosya",
              ],
            ]}
          />
          <p className="ws-note">
            Bu değerler Fleet servisinden okunur. Göreve özel model ve efor
            merkezi görev formundan seçilir.
          </p>
        </Panel>
        <Panel title="Model ve efor seçenekleri" icon={Cpu}>
          {Object.keys(data.models ?? {}).length ? (
            Object.entries(data.models as Record<string, string[]>).map(
              ([model, efforts]) => (
                <div className="ws-model" key={model}>
                  <strong>{model}</strong>
                  <div>
                    {efforts.map((e) => (
                      <span key={e}>{e}</span>
                    ))}
                  </div>
                </div>
              ),
            )
          ) : (
            <Empty>Model yapılandırması bekleniyor.</Empty>
          )}
        </Panel>
      </div>
    </>
  );
}
export default function Workspaces({
  page,
  id,
  data,
  online,
  theme,
  setTheme,
  launch,
  selectRun,
}: any) {
  const { snapshot, error } = useMeasurements(
    page === "overview" || page === "orchestra",
  );
  const brain = useBrainStatus(
    page === "overview" || page === "settings",
    data.key,
  );
  const [now, setNow] = useState(Date.now());
  useEffect(() => {
    const timer = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(timer);
  }, []);
  const runs: FleetRun[] = data.runs ?? [];
  const entries = entriesFor(snapshot, runs);
  const available = online && !runs.some((r) => r.status === "running");
  return (
    <div className="atlas-workspaces">
      {page === "overview" && (
        <Overview
          runs={runs}
          entries={entries}
          snapshot={snapshot}
          error={error}
          online={online}
          brain={brain}
          now={now}
          launch={launch}
          selectRun={selectRun}
        />
      )}
      {page === "orchestra" &&
        (id ? (
          <OrchestraDetail
            id={id}
            entries={entries}
            runs={runs}
            snapshot={snapshot}
            error={error}
            now={now}
            selectRun={selectRun}
          />
        ) : (
          <OrchestraList
            entries={entries}
            snapshot={snapshot}
            error={error}
            now={now}
            launch={launch}
            available={available}
          />
        ))}
      {page === "projects" && <Projects />}
      {page === "research" && <Research />}
      {page === "settings" && (
        <Settings
          data={data}
          online={online}
          theme={theme}
          setTheme={setTheme}
          brain={brain}
        />
      )}
    </div>
  );
}
