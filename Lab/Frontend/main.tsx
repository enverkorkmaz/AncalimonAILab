import React, { useEffect, useRef, useState } from "react";
import { MemoryCard, Publication } from "./Memory";
import { BrainExplorer } from "./BrainExplorer";
import { Telemetry } from "./Telemetry";
import { Brain, Gauge } from "lucide-react";
import { createRoot } from "react-dom/client";
import {
  Activity,
  Sun,
  Moon,
  Box,
  Clock3,
  Command,
  FileText,
  History,
  Layers3,
  Network,
  Play,
  Plus,
  ShieldCheck,
  Terminal,
  Workflow,
  X,
  ArrowUpRight,
  ChevronRight,
  Cpu,
  PanelLeft,
  Radio,
} from "lucide-react";
import "./style.css";
import "./fleet.css";
import "./atlas.css";
import "./history.css";
import { Team, Chart, Archive, FullDiff, agentsAt } from "./Fleet";

type Run = {
  id: number;
  model?: string;
  task: string;
  start: number;
  end?: number;
  status: string;
  thread?: string;
  lanes?: any[];
  write?: boolean;
  merged?: string;
  branch?: string;
  candidate?: string;
  base?: string;
  tests?: string;
  save_summary?: boolean;
  mode?: string;
  verified?: boolean;
  replaying?: boolean;
  event_count?: number;
  history_partial?: boolean;
  recovery_reason?: string;
  recovery_state?: string;
  events: [number, string, string, string?][];
  commands: { command: string; code: number }[];
  result: string;
  usage?: { output_tokens: number };
};
async function historicalRun(id: number, signal: AbortSignal): Promise<Run> {
  const response = await fetch(`/history/${id}`, { signal });
  if (!response.ok) throw Error("Görev alınamadı");
  const record: Run = await response.json();
  const through = record.event_count ?? record.events.length;
  if (through <= record.events.length) return record;
  const events: Run["events"] = [];
  let after = 0;
  while (after < through) {
    const response = await fetch(
      `/history/${id}/events?after=${after}&limit=500&through=${through}`,
      { signal },
    );
    if (!response.ok) throw Error("Olaylar alınamadı");
    const page = await response.json();
    if (page.through !== through || page.next_after <= after ||
        page.next_after > through || page.events.length !== page.next_after - after)
      throw Error("Olay sayfası eksik");
    events.push(...page.events);
    after = page.next_after;
    if (!page.more) break;
  }
  if (events.length !== through) throw Error("Olay geçmişi eksik");
  return { ...record, events };
}
const sample =
  "Panelin canlı olay akışını incele. Verilerin CLI’dan ekrana nasıl ulaştığını üç kısa maddede anlat.";
const states = {
  queued: "Sırada",
  running: "Çalışıyor",
  done: "Tamamlandı",
  error: "Hata",
};
const time = (v: number) => new Date(v).toLocaleTimeString("tr-TR");
const id = (n: number) => "#" + String(n).padStart(3, "0");
const names = {
  assign: "Atama",
  start: "Başlangıç",
  stage: "Aşama",
  test: "Test",
  edit: "Dosya",
  patch: "Fark",
  system: "Sistem",
  agent: "Ajan",
  tool: "Komut",
  done: "Sonuç",
  warn: "Uyarı",
  error: "Hata",
};
function LabMark({ className = "" }) {
  return (
    <svg className={className} viewBox="0 0 32 32" aria-hidden="true">
      <path
        fill="currentColor"
        d="M1 27 15 3h4l12 24h-8l-7-14-8 14zm11 0 5-8 4 8z"
      />
    </svg>
  );
}
function Robot() {
  return <LabMark className="robot" />;
}
import Workspaces from "./Workspaces";
import Launcher from "./Launcher";
import "./shell.css";
import { LayoutDashboard, FolderGit2, BookOpen, Settings } from "lucide-react";
const pages = {
  overview: ["Overview", LayoutDashboard],
  orchestra: ["Orchestra", Workflow],
  fleet: ["Fleet", Network],
  brain: ["Brain", Brain],
  telemetry: ["Telemetry", Gauge],
  projects: ["Projects", FolderGit2],
  research: ["Research", BookOpen],
  settings: ["Settings", Settings],
} as const;
function App() {
  const [hash, route] = useState(location.hash);
  useEffect(() => {
    function change() {
      route(location.hash);
      window.scrollTo(0, 0);
    }
    window.addEventListener("hashchange", change);
    return () => window.removeEventListener("hashchange", change);
  }, []);
  const [, area, item, tab, lane, section] = hash.split("/");
  const page = Object.hasOwn(pages, area) ? area : "overview";
  const fleet = page === "fleet";
  const chosen = fleet && /^\d+$/.test(item) ? Number(item) : 0;
  const view =
    page === "brain"
      ? "memory"
      : page === "telemetry"
        ? "telemetry"
        : fleet
          ? item === "history"
            ? "history"
            : tab || ""
          : "";
  const go = (path: string) => {
    location.hash = "#/" + path;
  };
  const select = (n: number) => go("fleet" + (n ? "/" + n : ""));
  const [action, act] = useState("");

  const open = (name: string) => {
    if (!name || name === "task" || name === "new") act(name);
    else if (name === "history") go("fleet/history");
    else go("fleet/" + (run?.id || 0) + "/" + name);
  };
  useEffect(() => act(""), [hash]);
  const navigation = Object.entries(pages).map(([key, [label, Icon]]) => (
    <button
      key={key}
      aria-current={key === page ? "page" : undefined}
      className={
        "nav " +
        (key === page ? "current " : "") +
        (key === "brain" ? "memNav" : "")
      }
      onClick={() => go(key)}
    >
      <Icon />
      {label}
    </button>
  ));

  const [theme, setTheme] = useState(() =>
    localStorage.getItem("ancalimon-theme") === "light" ? "light" : "dark",
  );
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    localStorage.setItem("ancalimon-theme", theme);
  }, [theme]);
  const [data, set] = useState<{
    runs: Run[];
    models?: Record<string, string[]>;
    model: string;
    key: string;
    memory?: Publication[];
    max_lanes?: number;
    max_writers?: number;
  }>({
    runs: [],
    model: "",
    key: "",
  });
  const [online, connect] = useState(false),
    [task, edit] = useState(sample),
    [error, alert] = useState(""),
    [pending, send] = useState(false),
    [now, tick] = useState(Date.now()),
    [compact, toggle] = useState(false);
  const log = useRef<HTMLDivElement>(null),
    dialog = useRef<HTMLDialogElement>(null);
  const [write, allow] = useState(false);
  const [past, cache] = useState<Run>();
  const [model, setModel] = useState(""),
    [effort, setEffort] = useState("medium");
  const [remember, auto] = useState(false),
    [archive, setArchive] = useState<Publication[]>([]),
    [loadError, setLoadError] = useState(false);
  useEffect(() => {
    if (view !== "memory" && !past) return;
    const controller = new AbortController();
    fetch("/memory", { signal: controller.signal })
      .then((res) => res.json())
      .then((items) => {
        setArchive(items);
        setLoadError(false);
      })
      .catch(() => {
        if (!controller.signal.aborted) setLoadError(true);
      });
    return () => controller.abort();
  }, [view, data.memory, past]);
  const [parallel, mode] = useState(true),
    [filter, choose] = useState(""),
    [paused, pause] = useState(false);
  const [missing, fail] = useState(false);
  const current = chosen ? data.runs.find((r) => r.id === chosen) : data.runs[0];
  const target = chosen || current?.id;
  const live = current?.status === "running" || current?.status === "queued";
  const recentComplete = current && !live && current.events.length < 500 &&
    (current.event_count ?? current.events.length) <= current.events.length;
  useEffect(() => {
    fail(false);
    if (!fleet || view === "history" || !target || !online || live) return;
    const controller = new AbortController();
    historicalRun(target, controller.signal)
      .then(cache)
      .catch(() => {
        if (!controller.signal.aborted) fail(true);
      });
    return () => controller.abort();
  }, [fleet, view === "history", target, online, live, current?.end]);
  const source = live ? current : past?.id === target ? past : recentComplete ? current : undefined;
  function show(a) {
    if (a) {
      go("fleet/" + run.id + "/detail/" + a.lane + "/logs");
    }
  }
  const queue = useRef<any[]>([]);
  function pick(r, rest = []) {
    queue.current = rest;
    select(r.id);
    choose("");
    pause(false);
    open("");
    play(r.end ? { id: r.id, step: 1 } : null);
  }
  const [replay, play] = useState<{ id: number; step: number } | null>(null);
  const playing = !view && !!replay && replay.id === source?.id && !!source.events.length && !live;
  useEffect(() => {
    if (!playing || paused) return;
    const timer = setTimeout(() => {
      if (replay.step < source.events.length)
        play({ ...replay, step: replay.step + 1 });
      else if (queue.current.length) {
        const [next, ...rest] = queue.current;
        pick(next, rest);
      } else play(null);
    }, 850);
    return () => clearTimeout(timer);
  }, [playing, replay, paused, source]);
  useEffect(() => {
    choose("");
    pause(false);
    if (replay?.id !== chosen && replay?.id !== target) queue.current = [];
  }, [target]);
  const visible = playing ? source.events.slice(0, replay.step) : [];
  const count = visible.filter((e) =>
    e[2].startsWith("Komut sona erdi"),
  ).length;
  const run: Run = playing
    ? {
        ...source,
        events: visible,
        lanes: source.lanes?.filter(
          (a) =>
            !source.events.some((e) => e[3] === a.lane && e[1] === "assign") ||
            visible.some((e) => e[3] === a.lane && e[1] === "assign"),
        ),
        replaying: true,
        status: "running",
        end: visible.at(-1)[0],
        commands: source.commands.slice(0, count),
        usage: undefined,
        result: "",
      }
    : source;
  const agents = run ? agentsAt(run) : [];
  useEffect(() => {
    if (playing && filter && !agents.some((a) => a.lane === filter)) choose("");
  }, [playing, filter, agents]);
  const completedCommands = agents.reduce(
    (total, agent) => total + agent.commands.length,
    0,
  );
  const selected = agents.find((a) => a.lane === lane);
  const events = run?.events.filter(
    (e) => !filter || (e[3] || "fleet") === filter,
  );
  const active = run?.status === "running",
    busy = pending || data.runs[0]?.status === "running";
  const status = playing ? "Tekrar" : run ? states[run.status] : "Hazır";
  const duration = run
    ? Math.max(0, Math.floor(((run.end || now) - run.start) / 1000))
    : 0;
  const bullets =
    (active ? "" : run?.result)
      ?.split(/\n+/)
      .filter(Boolean)
      .map((s) => s.replace(/^[-*•]\s*/, "")) || [];
  useEffect(() => {
    const es = new EventSource("/events");
    es.onmessage = (e) => {
      set(JSON.parse(e.data));
      connect(true);
    };
    es.onerror = () => connect(false);
    const interval = setInterval(() => tick(Date.now()), 1000);
    return () => {
      es.close();
      clearInterval(interval);
    };
  }, []);
  useEffect(() => {
    if (log.current) log.current.scrollTop = log.current.scrollHeight;
  }, [run, filter]);
  useEffect(() => {
    if (action) dialog.current?.showModal();
    else dialog.current?.close();
  }, [action]);
  async function controlAgent(action: "stop" | "resume") {
    if (!selected || !run || playing || pending) return;
    if (action === "stop" && !window.confirm("Bu ajan durdurulsun mu?")) return;
    send(true);
    alert("");
    try {
      const result = await fetch(
        "/runs/" +
          run.id +
          "/agents/" +
          encodeURIComponent(selected.lane) +
          "/" +
          action,
        { method: "POST", headers: { "X-Fleet": data.key } },
      );
      const body = await result.json();
      if (!result.ok) throw Error(body.detail || "Ajan işlemi reddedildi.");
      if (action === "resume") {
        select(body.id);
        play(null);
        open("");
      }
    } catch (e) {
      alert(String(e));
    } finally {
      send(false);
    }
  }
  const manualRequest = useRef<{ payload: string; id: string }>();
  async function start() {
    send(true);
    alert("");
    try {
      const payload = {
          task,
          parallel,
          write: write && parallel,
          auto_memory: write && parallel && remember,
          ...(model ? { model, effort } : {}),
      };
      const serialized = JSON.stringify(payload);
      if (manualRequest.current?.payload !== serialized)
        manualRequest.current = { payload: serialized, id: crypto.randomUUID() };
      const res = await fetch("/runs", {
        method: "POST",
        headers: { "Content-Type": "application/json", "X-Fleet": data.key },
        body: JSON.stringify({ ...payload, request_id: manualRequest.current.id }),
      });
      if (!res.ok)
        throw Error(
          res.status === 409
            ? "Bir çalışma zaten sürüyor."
            : "İstek reddedildi. Bağlantıyı kontrol et.",
        );
      select((await res.json()).id);
      manualRequest.current = undefined;
      open("");
    } catch (e) {
      alert(String(e));
    } finally {
      send(false);
    }
  }
  const history = data.runs.map((r) => (
    <button
      className={"past " + (r === source ? "selected" : "")}
      key={r.id}
      onClick={() => {
        select(r.id);
        open("");
      }}
    >
      <span>
        <i className={r.status} />
        {id(r.id)} · {time(r.start)}
      </span>
      <div>{r.task}</div>
    </button>
  ));
  const title =
    view === "task"
      ? "Yeni görev"
      : view === "agent"
        ? "Ajan ayrıntıları"
        : view === "history"
          ? "Çalışma geçmişi"
          : view === "cmd"
            ? "Çalıştırılan komutlar"
            : view === "input"
              ? "Görev tanımı"
              : view === "detail"
                ? "Görev ve komutlar"
                : "Ajan raporu";
  return (
    <div className={"app " + (compact ? "compact" : "")}>
      <aside>
        <div className="brand">
          <LabMark />
          Ancalimon<em> AI Lab</em>
        </div>
        <section>
          <small>ÇALIŞMA ALANI</small>
          {navigation}
        </section>
        {fleet && (
          <section className="fleet-local">
            <button className="nav" onClick={() => open("agent")}>
              <Cpu />
              Ajanlar
            </button>
            <button className="nav" onClick={() => open("history")}>
              <History />
              Geçmiş
            </button>
          </section>
        )}
        <section className="recent">
          <small>SON GÖREVLER</small>
          {history.length ? history : <p>Henüz görev yok</p>}
        </section>
        <div className="foot">
          <ShieldCheck />
          {online ? "Yerel bağlantı" : "Çevrimdışı"}
          <span>v0.2</span>
        </div>
      </aside>
      <main>
        <header>
          <button
            aria-expanded={!compact}
            aria-label="Kenar çubuğu"
            onClick={() => toggle(!compact)}
          >
            <PanelLeft />
          </button>
          <LabMark className="header-mark" /> Ancalimon AI Lab <ChevronRight />
          <span>{pages[page][0]}</span>
          <div className="push" />
          <button
            className="theme-toggle"
            aria-label={theme === "dark" ? "Açık tema" : "Koyu tema"}
            onClick={() => setTheme(theme === "dark" ? "light" : "dark")}
          >
            {theme === "dark" ? <Sun /> : <Moon />}
          </button>
          <div className="connection" role="status" aria-live="polite">
            <i className={online ? "done" : "error"} />
            {online ? "Bağlı" : "Bağlanıyor"}
          </div>
          <button
            className="primary"
            disabled={!online || busy}
            onClick={() => open("new")}
          >
            <Plus />
            Yeni görev
          </button>
        </header>
        <nav aria-label="Lab" className="lab-dock">
          {navigation}
        </nav>
        {fleet && (
          <nav className="fleet-tools">
            <button onClick={() => select(chosen)}>Görev akışı</button>
            <button onClick={() => open("agent")}>Ajanlar</button>
            <button onClick={() => open("history")}>Geçmiş</button>
            <button
              className="primary"
              disabled={!online || busy}
              onClick={() => {
                allow(false);
                auto(false);
                mode(true);
                setModel(data.models?.[data.model] ? data.model : "");
                setEffort("medium");
                edit(sample);
                manualRequest.current = undefined;
                alert("");
                open("task");
              }}
            >
              Manuel Fleet
            </button>
          </nav>
        )}
        {fleet && target && view !== "history" && !source ? (
          <p className="body">
            {missing ? "Görev bulunamadı" : "Görev yükleniyor…"}
          </p>
        ) : fleet && !view ? (
          <article>
            <div className="heading">
              <div>
                <small>{run && id(run.id)}</small>
                <h1>Görev akışı</h1>
              </div>
              <div className="push" />
              <div className="stat">
                <Clock3 />
                {String(Math.floor(duration / 60)).padStart(2, "0")}:
                {String(duration % 60).padStart(2, "0")}
              </div>
              <div className="badge">
                <i className={run?.status} />
                {status}
              </div>
              <div className="badge">{completedCommands} komut tamamlandı</div>
            </div>
            {run && <HistoryNotice run={run} />}
            {run?.lanes ? (
              <Team
                run={run}
                Robot={Robot}
                filter={filter}
                choose={choose}
                show={show}
              />
            ) : (
              <div className="layout">
                <div className="canvas panel">
                  <div className="cap">
                    <Workflow />
                    Akış haritası
                    <div className="push" />
                    <span>01 ajan</span>
                  </div>
                  <div className={"graph " + (active ? "live" : "")}>
                    <button className="node" onClick={() => open("input")}>
                      <div className="tile">
                        <Layers3 />
                      </div>
                      Görev<small>{run ? id(run.id) : "Bekliyor"}</small>
                    </button>
                    <div className="wire" />
                    <button className="bot" onClick={() => open("agent")}>
                      <div className="halo">
                        <Robot />
                      </div>
                      <b>Codex · 01</b>
                      <small>{run?.model || data.model || "Codex CLI"}</small>
                    </button>
                    <div className="wire" />
                    <button className="node" onClick={() => open("output")}>
                      <div className="tile green">
                        <FileText />
                      </div>
                      Rapor
                      <small>
                        {!active && run?.result ? "Hazır" : "Bekliyor"}
                      </small>
                    </button>
                  </div>
                  <button
                    className="prompt"
                    onClick={() => open(run ? "input" : "new")}
                  >
                    <Command />
                    <span>{run?.task || "İlk inceleme görevini başlat"}</span>
                    <ArrowUpRight />
                  </button>
                </div>
                <div className="outputs panel">
                  <div className="cap">
                    <Box />
                    Çıktılar
                    <div className="push" />
                    <span>{bullets.length} bulgu</span>
                  </div>
                  <div className="cards">
                    {bullets.length ? (
                      bullets.map((v, i) => (
                        <button
                          key={i}
                          onClick={() => open("output")}
                          className="card"
                        >
                          <div className={"mini m" + (i % 3)}>
                            {i % 3 === 0 ? (
                              <Network />
                            ) : i % 3 === 1 ? (
                              <Terminal />
                            ) : (
                              <FileText />
                            )}
                            <small>0{i + 1}</small>
                          </div>
                          <div>{v}</div>
                          <ArrowUpRight />
                        </button>
                      ))
                    ) : (
                      <div className="empty">
                        <FileText />
                        {active
                          ? "Ajan inceliyor…"
                          : run
                            ? "Rapor alınamadı"
                            : "Rapor burada görünecek"}
                      </div>
                    )}
                  </div>
                  <button className="commands" onClick={() => open("cmd")}>
                    <Terminal />
                    {run?.commands.length || 0} komut
                    <ChevronRight />
                  </button>
                </div>
              </div>
            )}
            {source && !live && source.events.length > 0 && (
              <div className="scrub">
                <button
                  onClick={() => {
                    if (playing) pause(!paused);
                    else {
                      pause(false);
                      play({ id: source.id, step: 1 });
                    }
                  }}
                >
                  <Play />
                  {playing ? (paused ? "Sürdür" : "Duraklat") : "Tekrar oynat"}
                </button>
                <input
                  type="range"
                  aria-label="Olay zamanı"
                  min={1}
                  max={source.events.length}
                  value={playing ? replay.step : source.events.length}
                  onChange={(e) => {
                    pause(true);
                    play({ id: source.id, step: +e.target.value });
                  }}
                />
                <small>
                  {time(run.end)} · {run.events.length}/{source.events.length}
                </small>
                {playing && (
                  <button
                    onClick={() => {
                      queue.current = [];
                      play(null);
                    }}
                  >
                    Bitir
                  </button>
                )}
              </div>
            )}
            {run && (
              <Chart run={run} now={now} filter={filter} choose={choose} />
            )}
            {run?.write && (
              <section className="pipeline panel">
                <b>
                  Entegrasyon ·{" "}
                  {run.events.filter((e) => e[1] === "stage").at(-1)?.[2] ||
                    "Hazırlanıyor"}
                </b>
                <div>
                  {[
                    "Hazırlık",
                    "Planlama",
                    "Kodlama",
                    "Fark kontrolü",
                    "Birleştirme",
                    "Test",
                    "Ana dala alındı",
                  ].map((x, i) => {
                    const done = run.events.some(
                      (e) => e[1] === "stage" && e[2].startsWith(x + " ·"),
                    );
                    return (
                      <span key={i} className={done ? "reached" : ""}>
                        {i + 1} {x}
                      </span>
                    );
                  })}
                </div>
                {run.events
                  .filter((e) => ["patch", "test", "error"].includes(e[1]))
                  .map(([ts, k, v], i) => (
                    <details key={i}>
                      <summary>
                        {time(ts)} · {names[k]} ·{" "}
                        {v.split(String.fromCharCode(10))[0]}
                      </summary>
                      <pre>{v}</pre>
                    </details>
                  ))}
              </section>
            )}
            {run?.status === "done" &&
              !playing &&
              (run.save_summary
                ? !run.write || run.merged
                : run.merged && (!run.mode || run.mode === "fleet")) && (
                <MemoryCard
                  key={run.id}
                  confirmResult={run.save_summary}
                  item={
                    data.memory?.find((m) => m.id === run.id) ||
                    archive.find((m) => m.id === run.id)
                  }
                  runId={run.id}
                  token={data.key}
                />
              )}
            <div className="panel terminal">
              <div className="cap">
                <Terminal />
                Olay günlüğü
                <div className="push" />
                {active && !playing && (
                  <span>
                    <Radio /> Canlı
                  </span>
                )}
                <span>{events?.length || 0} olay</span>
              </div>
              <div className="log" ref={log}>
                {events?.map(([ts, k, v, lane], i) => (
                  <div className="line" key={i}>
                    <time>{time(ts)}</time>
                    <strong className={k}>{names[k]}</strong>
                    <div>
                      {run.lanes && (
                        <b className="who">
                          {lane === "lead"
                            ? "Ana ajan"
                            : lane === "fleet"
                              ? "Fleet"
                              : "Ajan " + String(lane).padStart(2, "0")}{" "}
                          ·{" "}
                        </b>
                      )}
                      {k === "patch" ? v.split(String.fromCharCode(10))[0] : v}
                    </div>
                  </div>
                )) || "Görev başlatıldığında CLI olayları burada görünecek."}
              </div>
            </div>
          </article>
        ) : view ? (
          <section
            key={hash}
            className={
              "lab-detail " +
              (view === "telemetry"
                ? "meterDialog"
                : view === "memory"
                  ? "brainDialog"
                  : "")
            }
          >
            <div className="cap">
              {view === "memory" && <LabMark />}
              {view === "telemetry"
                ? "Telemetri · Kota ve görevler"
                : view === "memory"
                  ? "AncalimonBrain · Bilgi merkezi"
                  : title}
              <div className="push" />
              <button
                aria-label="Kapat"
                onClick={() =>
                  go(fleet ? "fleet/" + (chosen || "") : "overview")
                }
              >
                <X />
              </button>
            </div>
            <div className="body">
              {view === "telemetry" ? (
                <Telemetry now={now} />
              ) : view === "memory" ? (
                <BrainExplorer
                  token={data.key}
                  archive={archive}
                  loadError={loadError}
                />
              ) : view === "history" ? (
                <Archive pick={pick} revision={`${data.runs[0]?.id}:${data.runs[0]?.status}`} />
              ) : view === "detail" ? (
                selected ? (
                  <>
                    <h2>{selected.role}</h2>
                    <HistoryNotice run={run} />
                    {selected.task}
                    <p>
                      {[
                        states[selected.status],
                        selected.model,
                        selected.effort,
                      ]
                        .filter(Boolean)
                        .join(" · ")}{" "}
                      · {selected.thread || "—"}
                    </p>
                    {run.branch && (
                      <p>
                        Worktree ·{" "}
                        {selected.lane === "lead"
                          ? "Planlama"
                          : ".runtime/" + run.branch + "/" + selected.lane}{" "}
                        · {run.branch}
                        <br />
                        Taban {run.base} · Aday {run.candidate || "—"} · Test{" "}
                        {run.tests || "—"} · Main {run.merged || "—"}
                      </p>
                    )}
                    {selected.cancelled && (
                      <p role="status">Durdurma istendi</p>
                    )}
                    {!playing && (
                      <div className="agentControls">
                        {selected.can_stop && (
                          <button
                            className="primary"
                            disabled={pending || !online}
                            onClick={() => controlAgent("stop")}
                          >
                            Ajanı durdur
                          </button>
                        )}
                        {selected.can_resume && (
                          <button
                            className="primary"
                            disabled={busy || !online}
                            onClick={() => controlAgent("resume")}
                          >
                            Oturumu sürdür
                          </button>
                        )}
                        {run?.write && selected.status === "error" && (
                          <small>
                            Yazma oturumunun worktree kurtarması gerekir.
                          </small>
                        )}
                      </div>
                    )}
                    {error && <p role="alert">{error}</p>}
                    {selected.status === "done"
                      ? selected.result
                      : selected.latest?.[2]}
                    <nav className="fleet-tools">
                      {Object.entries({
                        logs: "Loglar",
                        commands: "Komutlar",
                        diff: "Git diff",
                        tests: "Testler",
                      }).map(([k, v]) => (
                        <button
                          key={k}
                          className={k === (section || "logs") ? "current" : ""}
                          onClick={() =>
                            go("fleet/" + run.id + "/detail/" + lane + "/" + k)
                          }
                        >
                          {v}
                        </button>
                      ))}
                    </nav>
                    {section === "diff" && !live && selected.file && /^\d+$/.test(String(selected.lane)) && (
                      <FullDiff key={`${run.id}:${selected.lane}`} runId={run.id} lane={selected.lane} />
                    )}
                    {section !== "commands" && (
                      <div className="lane-events">
                        {run.events
                          .filter((e) =>
                            section === "diff"
                              ? e[1] === "patch"
                              : section === "tests"
                                ? ["test", "stage"].includes(e[1])
                                : (e[3] || "fleet") === lane,
                          )
                          .map(([ts, k, v], i) => (
                            <pre key={i}>
                              {time(ts)} · {names[k] || k} · {v}
                            </pre>
                          ))}
                      </div>
                    )}
                    {section === "commands" && !selected.commands.length && (
                      <p>Komut yok.</p>
                    )}
                    {section === "commands" &&
                      selected.commands.map((c, i) => (
                        <pre key={i}>
                          Çıkış {c.code} · {c.command}
                        </pre>
                      ))}
                  </>
                ) : (
                  "Görev atanmadı"
                )
              ) : view === "agent" && run ? (
                agents.map((a) => (
                  <button className="nav" key={a.lane} onClick={() => show(a)}>
                    {a.role} · {states[a.status]} →
                  </button>
                ))
              ) : view === "agent" ? (
                <>
                  <Robot />
                  <h2>Codex · 01</h2>
                  {run?.model || data.model} · {status}
                  <p>Salt okunur · AncalimonFleet</p>
                  <p>Oturum · {run?.thread || "—"}</p>Çıkış tokenı ·{" "}
                  {run?.usage?.output_tokens ?? "—"}
                </>
              ) : view === "input" ? (
                run?.task
              ) : view === "cmd" ? (
                run?.commands.length ? (
                  run.commands.map((c, i) => (
                    <pre key={i}>
                      Çıkış {c.code} · {c.command}
                    </pre>
                  ))
                ) : (
                  "Tamamlanmış komut yok."
                )
              ) : active ? (
                "Ajan çalışıyor. Son yanıt bekleniyor."
              ) : (
                run?.result || "Henüz rapor yok."
              )}
            </div>
          </section>
        ) : (
          <div className="lab-page">
            <Workspaces
              page={page}
              id={item}
              data={data}
              online={online}
              theme={theme}
              setTheme={setTheme}
              launch={() => open("new")}
              selectRun={(r) => select(r.id)}
            />
          </div>
        )}
      </main>
      <dialog ref={dialog} onCancel={() => act("")}>
        <div className="cap">
          {action === "task" ? "Manuel Fleet" : "Yeni görev"}
          <div className="push" />
          <button aria-label="Kapat" onClick={() => act("")}>
            <X />
          </button>
        </div>
        <div className="body">
          {action === "new" ? (
            <Launcher
              token={data.key}
              busy={busy || !online}
              done={(id, mode) => {
                act("");
                go(
                  mode === "orchestra" ? "orchestra/run-" + id : "fleet/" + id,
                );
              }}
            />
          ) : action === "task" ? (
            <>
              <label>
                Görev
                <textarea
                  maxLength={64000}
                  value={task}
                  onChange={(e) => edit(e.target.value)}
                />
              </label>
              {data.models?.[model] && (
                <div className="modelPicker">
                  <label>
                    {parallel ? "Planlayıcı modeli" : "Ajan modeli"}
                    <select
                      value={model}
                      onChange={(e) => {
                        const next = e.target.value;
                        setModel(next);
                        if (!data.models[next].includes(effort))
                          setEffort("medium");
                      }}
                    >
                      {Object.keys(data.models).map((m) => (
                        <option key={m}>{m}</option>
                      ))}
                    </select>
                  </label>
                  <label>
                    Efor
                    <select
                      value={effort}
                      onChange={(e) => setEffort(e.target.value)}
                    >
                      {data.models[model].map((e) => (
                        <option key={e}>{e}</option>
                      ))}
                    </select>
                  </label>
                </div>
              )}
              <label className="choice">
                <input
                  type="checkbox"
                  checked={parallel}
                  onChange={(e) => mode(e.target.checked)}
                />{" "}
                Ana ajan + göreve göre ekip
              </label>
              {parallel && (
                <label className="choice">
                  <input
                    type="checkbox"
                    checked={write}
                    onChange={(e) => allow(e.target.checked)}
                  />
                  Kod yaz, test et ve main dalına birleştir
                </label>
              )}
              {write && parallel && (
                <label className="choice">
                  <input
                    type="checkbox"
                    checked={remember}
                    onChange={(e) => auto(e.target.checked)}
                  />
                  Doğrulanan katkıları AncalimonBrain’e kaydet
                </label>
              )}
              {write && parallel ? (
                <p>
                  Her ajana ayrı bir kaynak dosyası verilir. Ajanlar ayrı Git
                  alanlarında otomatik izin incelemesiyle çalışır. Testler
                  geçerse temiz ana dal ilerletilir. GitHub’a otomatik
                  gönderilmez.
                </p>
              ) : (
                <p>AncalimonFleet · {model || data.model} · Salt okunur</p>
              )}
              <p>
                {parallel
                  ? ((write ? data.max_writers : data.max_lanes)
                      ? "En fazla " +
                        (write ? data.max_writers : data.max_lanes) +
                        " alt ajan. "
                      : "") +
                    "Alt ajanların modelini ve eforunu planlayıcı seçer. Planlama ve her alt görev ayrı bir Codex oturumu kullanır." +
                    (write && remember
                      ? " Kayıt öncesi inceleme de kota kullanır."
                      : "")
                  : "Bir Codex oturumu hesabının kotasından düşer."}
              </p>
              {error && <p role="alert">{error}</p>}
              <button
                className="primary"
                disabled={busy || !online || task.trim().length < 3}
                onClick={start}
              >
                <Play />
                {parallel ? "Ekibi başlat" : "Ajanı başlat"}
              </button>
            </>
          ) : null}
        </div>
      </dialog>
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
