import React, { useEffect, useState } from "react";
import {
  Activity,
  ArrowUpRight,
  Bot,
  Clock3,
  GitFork,
  Play,
  Terminal,
  Workflow,
} from "lucide-react";
const stamp = (v: number) => new Date(v).toLocaleTimeString("tr-TR");
const date = (v: number) => new Date(v).toLocaleDateString("tr-TR");
const colors = ["#ff8a59", "#ab96ff", "#51debb"];
const color = (i: number) => colors[i] ?? `hsl(${(i * 137.508) % 360} 78% 72%)`;
const status = {
  queued: "Sırada",
  running: "Çalışıyor",
  done: "Tamamlandı",
  error: "Hata",
};
const short = (s: string) =>
  s
    ?.split(/ -Command /)
    .at(-1)
    ?.replace(/^[“"']/, "");
export function agentsAt(run) {
  if (!run.lanes) return [{ ...run, role: "Codex · 01", lane: "fleet" }];
  if (!run.replaying) return run.lanes;
  return run.lanes
    .filter((a) => a.start <= run.end || !run.end)
    .map((a) => {
      const ev = run.events.filter((e) => e[3] === a.lane);
      const closed = ev.some(
        (e) => e[1] === "done" || (e[1] === "error" && e[0] === a.end),
      );
      return {
        ...a,
        latest: ev.at(-1),
        end: closed ? a.end : null,
        status: closed
          ? a.status
          : a.lane !== "lead" &&
              ev.length &&
              ev.every((e) => ["assign", "edit"].includes(e[1]))
            ? "queued"
            : "running",
        result: closed ? a.result : "",
        commands: a.commands.slice(
          0,
          ev.filter((e) => e[2].startsWith("Komut sona erdi")).length,
        ),
      };
    });
}
export function Team({ run, Robot, filter, choose, show }) {
  const agents = agentsAt(run),
    lead = agents[0],
    children = agents.slice(1);
  const now = run.end ?? Date.now();
  function card(a, i) {
    return (
      <button
        key={a.lane}
        className={"branch " + (filter === a?.lane ? "picked" : "")}
        aria-pressed={filter === a.lane}
        style={{ "--accent": color(i) } as React.CSSProperties}
        title={a.task}
        onClick={() => choose(filter === a.lane ? "" : a.lane)}
      >
        <div>
          <Bot /> {a.role}
          <i className={a?.status} />
        </div>
        <span>{a.task}</span>
        <small>
          {status[a.status]} · {a.commands.length} komut
        </small>
      </button>
    );
  }
  return (
    <div className="layout team">
      <div className="panel canvas">
        <div className="cap">
          <GitFork />
          Görev dağılımı
          <div className="push" />
          <span>
            {agents.filter((a) => a.status === "running").length} aktif ·{" "}
            {children.length} alt ajan
          </span>
        </div>
        <div className="tree">
          <button
            className={"bot " + (lead?.status === "running" ? "live" : "")}
            aria-pressed={filter === "lead"}
            onClick={() => choose(filter === "lead" ? "" : "lead")}
          >
            <div className="halo">
              <Robot />
            </div>
            <b>Ana ajan</b>
            <small>
              {lead?.status === "done"
                ? "Plan hazır"
                : lead?.status === "error"
                  ? "Plan hatası"
                  : "Planlıyor"}
            </small>
          </button>
          <div className="branches">
            {children.length ? (
              children.map((a, i) => card(a, i + 1))
            ) : (
              <small>
                {lead?.status === "error"
                  ? "Görev dağıtılamadı"
                  : "Görev dağılımı bekleniyor"}
              </small>
            )}
          </div>
        </div>
        <button className="prompt" onClick={() => show(lead)}>
          <Workflow />
          <span>{lead?.result || run.task}</span>
          <ArrowUpRight />
        </button>
      </div>
      <div className="panel outputs">
        <div className="cap">
          <Activity />
          Ajan etkinliği
        </div>
        <div className="feed">
          {agents.map((a, i) => (
            <button key={a.lane} onClick={() => show(a)}>
              <b style={{ color: color(i) }}>{a.role}</b>
              <ArrowUpRight />
              <span>
                {a.status === "done"
                  ? a.result
                  : short(a.latest?.[2]) || a.task}
              </span>
              <small>
                {stamp(a.start)} – {a.end ? stamp(a.end) : "şimdi"}
                {" · "}
                {Math.max(0, Math.floor(((a.end ?? now) - a.start) / 1000))} sn
              </small>
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
export function Chart({ run, now, filter, choose }) {
  const agents = agentsAt(run),
    end = Math.floor((run.end || now) / 1000),
    start = end - 59;
  const series: number[][] = agents.map(() => Array(60).fill(0));
  const starts = new Map<string, number>();
  const byLane = new Map<string, number[]>(
    agents.map((a, i) => [a.lane, series[i]]),
  );
  for (const [time, kind, , lane] of run.events) {
    if (kind === "start") starts.set(lane, time);
    const values = byLane.get(lane || "fleet");
    const bucket = Math.floor(time / 1000) - start;
    if (values && bucket >= 0 && bucket < 60) values[bucket]++;
  }
  const height = Math.max(102, 84 + 6 * agents.length);
  const max = Math.max(2, ...series.flat());
  const [point, hover] = useState<number | null>(null);
  return (
    <div className="panel chart">
      <div className="cap">
        <Activity />
        Olay / sn
        <div className="push" />
        <span>
          {run.replaying ? "Oynatım" : run.end ? "Son 60 sn" : "Canlı · 60 sn"}
        </span>
      </div>
      <div className="legend">
        <button aria-pressed={!filter} onClick={() => choose("")}>
          Tümü
        </button>
        {agents.map((a, i) => (
          <button
            key={i}
            aria-pressed={filter === a.lane}
            onClick={() => choose(filter === a.lane ? "" : a.lane)}
          >
            <i style={{ background: color(i) }} />
            {a.role} ·{" "}
            {point === null
              ? series[i].reduce((x, y) => x + y, 0)
              : series[i][point]}
          </button>
        ))}
      </div>
      <div
        className="plot"
        style={{ height }}
        onPointerLeave={() => hover(null)}
        onPointerMove={(e) => {
          const b = e.currentTarget.getBoundingClientRect();
          hover(
            Math.min(
              59,
              Math.max(0, Math.round((59 * (e.clientX - b.left)) / b.width)),
            ),
          );
        }}
      >
        <small>{max}</small>
        <svg viewBox={"0 0 590 " + height} preserveAspectRatio="none">
          {series.map((values, i) => {
            const a = agents[i];
            const left = Math.max(
                0,
                ((starts.get(a.lane) ?? a.start) / 1000 - start) * 10,
              ),
              right = Math.min(
                590,
                ((a.end || run.end || now) / 1000 - start) * 10,
              );
            return (
              <g
                key={i}
                opacity={filter && filter !== a.lane?.toString() ? 0.13 : 1}
              >
                <polyline
                  points={values
                    .map((v, j) => j * 10 + "," + (78 - (74 * v) / max))
                    .join(" ")}
                  fill="none"
                  stroke={color(i)}
                  strokeWidth="2"
                  vectorEffect="non-scaling-stroke"
                />
                <rect
                  x={left}
                  y={84 + 6 * i}
                  width={a.status === "queued" ? 0 : Math.max(0, right - left)}
                  height="4"
                  fill={color(i)}
                  rx="2"
                />
              </g>
            );
          })}
          {point !== null && (
            <path
              d={"M" + point * 10 + " 0v" + height}
              stroke="#afbacd"
              vectorEffect="non-scaling-stroke"
            />
          )}
        </svg>
      </div>
      <div className="axis">
        <span>{stamp(start * 1000)}</span>
        <span>
          {point === null
            ? "Alt şeritler · çalışma süreleri"
            : stamp((start + point) * 1000)}
        </span>
        <span>{stamp(end * 1000)}</span>
      </div>
    </div>
  );
}
export function Archive({ pick, revision }) {
  const [rows, set] = useState<any[]>([]),
    [err, fail] = useState(false);
  useEffect(() => {
    const controller = new AbortController();
    fetch("/history", { signal: controller.signal })
      .then((r) => r.json())
      .then(set)
      .catch(() => {
        if (!controller.signal.aborted) fail(true);
      });
    return () => controller.abort();
  }, [revision]);
  return (
    <div className="archive">
      {rows.length ? (
        <small>
          {date(rows.at(-1).start)} → {date(Date.now())} · {rows.length} görev
        </small>
      ) : err ? (
        "Geçmiş alınamadı"
      ) : (
        "Henüz kayıt yok"
      )}
      {rows.length > 0 && (
        <button
          className="sequence"
          onClick={() => {
            const [first, ...rest] = [...rows].reverse();
            pick(first, rest);
          }}
        >
          <em>
            <Play />
            İlk kayıttan bugüne oynat
          </em>
          <small>Görevler arasındaki boş süreler atlanır.</small>
        </button>
      )}
      {rows.map((r) => {
        const end = r.end || Date.now(),
          width = Math.max(1, end - r.start);
        return (
          <button key={r.id} onClick={() => pick(r)}>
            <b>
              #{r.id} · {date(r.start)} · {stamp(r.start)} –{" "}
              {r.end ? stamp(r.end) : "şimdi"}
            </b>
            <span>{r.task}</span>
            {r.agents.map((a, i) => (
              <div key={i}>
                <small>
                  {a.role || "Codex · 01"} · {stamp(a.start)} –{" "}
                  {a.end ? stamp(a.end) : "şimdi"} · {status[a.status]}
                </small>
                <div className="track">
                  <div
                    style={{
                      background: color(i),
                      marginLeft: (100 * (a.start - r.start)) / width + "%",
                      width: (100 * ((a.end || end) - a.start)) / width + "%",
                    }}
                  />
                </div>
              </div>
            ))}
            <em>
              <Play />
              {r.end ? "Kaydı oynat" : "Canlı izle"}
            </em>
          </button>
        );
      })}
    </div>
  );
}
