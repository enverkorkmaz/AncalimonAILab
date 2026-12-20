import React, { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  Activity,
  Box,
  Clock3,
  Command,
  FileText,
  FolderGit2,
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

type Run = {
  id: number;
  task: string;
  start: number;
  end?: number;
  status: string;
  thread?: string;
  events: [number, string, string][];
  commands: { command: string; code: number }[];
  result: string;
  usage?: { output_tokens: number };
};
const sample =
  "Panelin canlı olay akışını incele. Verilerin CLI’dan ekrana nasıl ulaştığını üç kısa maddede anlat.";
const states = { running: "Çalışıyor", done: "Tamamlandı", error: "Hata" };
const time = (v: number) => new Date(v).toLocaleTimeString("tr-TR");
const id = (n: number) => "#" + String(n).padStart(3, "0");
const names = {
  system: "Sistem",
  agent: "Ajan",
  tool: "Komut",
  done: "Sonuç",
  warn: "Uyarı",
  error: "Hata",
};
function Robot() {
  return (
    <svg viewBox="0 0 128 120" className="robot" aria-hidden="true">
      <defs>
        <linearGradient id="shell" x2=".2" y2="1">
          <stop stopColor="#fff" />
          <stop offset=".55" stopColor="#e7ebf1" />
          <stop offset="1" stopColor="#8390a7" />
        </linearGradient>
        <linearGradient id="visor" x2="0" y2="1">
          <stop stopColor="#31384a" />
          <stop offset="1" stopColor="#070911" />
        </linearGradient>
      </defs>
      <path d="M64 32V14" stroke="#9aa7c0" strokeWidth="5" />
      <circle cx="64" cy="12" r="7" fill="#ff774b" />
      <circle cx="62" cy="10" r="2" fill="#ffd9c7" />
      <rect x="5" y="52" width="118" height="33" rx="12" fill="#ff774b" />
      <path d="M33 114Q34 90 64 90T95 114Q64 125 33 114" fill="url(#shell)" />
      <rect x="14" y="25" width="100" height="76" rx="32" fill="url(#shell)" />
      <rect
        x="23"
        y="40"
        width="82"
        height="49"
        rx="22"
        fill="url(#visor)"
        stroke="#828ba0"
        strokeWidth="2"
      />
      <path
        d="M32 57Q35 47 48 47H73"
        fill="none"
        stroke="#535f73"
        strokeWidth="2"
      />
      {[47, 81].map((x) => (
        <rect
          key={x}
          x={x - 5}
          y="55"
          width="10"
          height="19"
          rx="5"
          fill="#ff9461"
          style={{ filter: "drop-shadow(0 0 5px #ff6838)" }}
        />
      ))}
      <path
        d="M59 109h10"
        stroke="#ff703e"
        strokeWidth="4"
        strokeLinecap="round"
      />
    </svg>
  );
}
function App() {
  const [data, set] = useState<{ runs: Run[]; model: string; key: string }>({
    runs: [],
    model: "",
    key: "",
  });
  const [online, connect] = useState(false),
    [chosen, select] = useState(0),
    [modal, open] = useState(""),
    [task, edit] = useState(sample),
    [error, alert] = useState(""),
    [pending, send] = useState(false),
    [now, tick] = useState(Date.now()),
    [compact, toggle] = useState(false);
  const log = useRef<HTMLDivElement>(null),
    dialog = useRef<HTMLDialogElement>(null);
  const source = data.runs.find((r) => r.id === chosen) || data.runs[0];
  const [replay, play] = useState<{ id: number; step: number } | null>(null);
  const playing = !!replay && replay.id === source?.id;
  useEffect(() => {
    if (!playing) return;
    const timer = setTimeout(
      () =>
        play(
          replay.step >= source.events.length
            ? null
            : { ...replay, step: replay.step + 1 },
        ),
      850,
    );
    return () => clearTimeout(timer);
  }, [playing, replay]);
  useEffect(() => {
    play(null);
  }, [source?.id]);
  const visible = playing ? source.events.slice(0, replay.step) : [];
  const count = visible.filter((e) =>
    e[2].startsWith("Komut sona erdi"),
  ).length;
  const run: Run = playing
    ? {
        ...source,
        events: visible,
        status: "running",
        end: visible.at(-1)[0],
        commands: source.commands.slice(0, count),
        usage: undefined,
        result: "",
      }
    : source;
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
  }, [run]);
  useEffect(() => {
    if (modal) dialog.current?.showModal();
    else dialog.current?.close();
  }, [modal]);
  async function start() {
    send(true);
    alert("");
    try {
      const res = await fetch("/runs", {
        method: "POST",
        headers: { "Content-Type": "application/json", "X-Fleet": data.key },
        body: JSON.stringify({ task }),
      });
      if (!res.ok)
        throw Error(
          res.status === 409
            ? "Bir çalışma zaten sürüyor."
            : "İstek reddedildi. Bağlantıyı kontrol et.",
        );
      select(0);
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
    modal === "task"
      ? "Yeni görev"
      : modal === "agent"
        ? "Ajan ayrıntıları"
        : modal === "history"
          ? "Çalışma geçmişi"
          : modal === "cmd"
            ? "Çalıştırılan komutlar"
            : modal === "input"
              ? "Görev tanımı"
              : "Ajan raporu";
  return (
    <div className={"app " + (compact ? "compact" : "")}>
      <aside>
        <div className="brand">
          <svg width="32" height="32" viewBox="0 0 32 32">
            <path
              fill="#ff7145"
              d="M1 27 15 3h4l12 24h-8l-7-14-8 14zm11 0 5-8 4 8z"
            />
          </svg>
          Avenox <em>Fleet</em>
        </div>
        <section>
          <small>ÇALIŞMA ALANI</small>
          <button className="nav current" onClick={() => select(0)}>
            <Network />
            Canlı panel
          </button>
          <button className="nav" onClick={() => open("agent")}>
            <Cpu />
            Ajan <span>01</span>
          </button>
          <button className="nav" onClick={() => open("history")}>
            <History />
            Geçmiş
          </button>
        </section>
        <section className="recent">
          <small>SON GÖREVLER</small>
          {history.length ? history : <p>Henüz görev yok</p>}
        </section>
        <div className="foot">
          <ShieldCheck />
          Salt okunur<span>v0.1</span>
        </div>
      </aside>
      <main>
        <header>
          <button aria-label="Kenar çubuğu" onClick={() => toggle(!compact)}>
            <PanelLeft />
          </button>
          <FolderGit2 /> AvenoxFleet <ChevronRight />
          <span>Canlı panel</span>
          <div className="push" />
          <div className="connection">
            <i className={online ? "done" : "error"} />
            {online ? "Bağlı" : "Bağlanıyor"}
          </div>
          <button
            className="primary"
            disabled={!online || busy}
            onClick={() => {
              edit(sample);
              alert("");
              open("task");
            }}
          >
            <Plus />
            Yeni görev
          </button>
        </header>
        <article>
          <div className="heading">
            <div>
              <small>FLEET / {run ? id(run.id) : "01"}</small>
              <h1>Görev akışı</h1>
            </div>
            <div className="push" />
            <button className="mobile" onClick={() => open("history")}>
              <History />
              Geçmiş
            </button>
            <div className="stat">
              <Clock3 />
              {String(Math.floor(duration / 60)).padStart(2, "0")}:
              {String(duration % 60).padStart(2, "0")}
            </div>
            <div className="badge">
              <i className={run?.status} />
              {status}
            </div>
          </div>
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
                  <small>{data.model || "Codex CLI"}</small>
                </button>
                <div className="wire" />
                <button className="node" onClick={() => open("output")}>
                  <div className="tile green">
                    <FileText />
                  </div>
                  Rapor
                  <small>{!active && run?.result ? "Hazır" : "Bekliyor"}</small>
                </button>
              </div>
              <button
                className="prompt"
                onClick={() => open(run ? "input" : "task")}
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
          <div className="panel terminal">
            <div className="cap">
              <Terminal />
              Olay günlüğü
              <div className="push" />
              {source && source.status !== "running" && (
                <button
                  className="replay"
                  onClick={() =>
                    play(playing ? null : { id: source.id, step: 1 })
                  }
                >
                  <Play />
                  {playing ? "Durdur" : "Tekrar oynat"}
                </button>
              )}
              {active && !playing && (
                <span>
                  <Radio /> Canlı
                </span>
              )}
              <span>{run?.events.length || 0} olay</span>
            </div>
            <div className="log" ref={log}>
              {run?.events.map(([ts, k, v], i) => (
                <div className="line" key={i}>
                  <time>{time(ts)}</time>
                  <strong className={k}>{names[k]}</strong>
                  <div>{v}</div>
                </div>
              )) || "Görev başlatıldığında CLI olayları burada görünecek."}
            </div>
          </div>
        </article>
      </main>
      <dialog ref={dialog} onClose={() => open("")}>
        <div className="cap">
          {title}
          <div className="push" />
          <button aria-label="Kapat" onClick={() => open("")}>
            <X />
          </button>
        </div>
        <div className="body">
          {modal === "task" ? (
            <>
              <label>
                Görev
                <textarea
                  maxLength={900}
                  value={task}
                  onChange={(e) => edit(e.target.value)}
                />
              </label>
              <p>AvenoxFleet · {data.model} · Salt okunur</p>
              <p>
                Gerçek Codex oturumu başlatılır ve hesabının kullanım kotasından
                düşer.
              </p>
              {error && <p role="alert">{error}</p>}
              <button
                className="primary"
                disabled={busy || !online || task.trim().length < 3}
                onClick={start}
              >
                <Play />
                Ajanı başlat
              </button>
            </>
          ) : modal === "history" ? (
            history.length ? (
              history
            ) : (
              "Henüz görev yok"
            )
          ) : modal === "agent" ? (
            <>
              <Robot />
              <h2>Codex · 01</h2>
              {data.model} · {status}
              <p>Salt okunur · AvenoxFleet</p>
              <p>Oturum · {run?.thread || "—"}</p>Çıkış tokenı ·{" "}
              {run?.usage?.output_tokens ?? "—"}
            </>
          ) : modal === "input" ? (
            run?.task
          ) : modal === "cmd" ? (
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
      </dialog>
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
