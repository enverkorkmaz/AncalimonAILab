import React, { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  Activity,
  ChartSpline,
  Brain,
  ChartColumn,
  Folder,
  History,
  LayoutDashboard,
  Layers,
  Sun,
  Moon,
  Orbit,
} from "lucide-react";
import "./style.css";
import "./atlas.css";
import { BrainExplorer } from "./BrainExplorer";
import type { Publication } from "./Memory";
import { Snapshot, Limits, Tokens, Timeline, num, when } from "./Telemetry";
import { Detail, read, Runs, Skill } from "./Workspaces";

import { Economy } from "./Economy";

const menu = [
  ["overview", "Genel bakış", LayoutDashboard],
  ["live", "Canlı", Activity],
  ["history", "Geçmiş", History],
  ["telemetry", "Telemetri", ChartColumn],
  ["economy", "Bağlam ekonomisi", ChartSpline],
  ["projects", "Projeler", Folder],
  ["brain", "Brain", Brain],
  ["skills", "Beceriler", Layers],
] as const;
function App() {
  const [hash, route] = useState(location.hash),
    [theme, toggle] = useState(localStorage.getItem("theme") || "dark");
  const [, page = "overview", id] = hash.split("/");
  const [key, connect] = useState(""),
    [data, set] = useState<Snapshot>(),
    [time, tick] = useState<number>(),
    [error, fail] = useState(false);
  const [archive, save] = useState<Publication[]>([]),
    [memoryError, warn] = useState(false),
    [names, name] = useState<Record<string, string>>({});
  const [query, search] = useState(""),
    [project, choose] = useState("");
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    localStorage.setItem("theme", theme);
  }, [theme]);
  useEffect(() => {
    const move = () => {
      route(location.hash);
      window.scrollTo(0, 0);
      search("");
      choose("");
    };
    window.addEventListener("hashchange", move);
    return () => window.removeEventListener("hashchange", move);
  }, []);
  useEffect(() => {
    let active = true,
      timer: number,
      token = "";
    async function refresh() {
      try {
        if (!token) token = (await read<{ key: string }>("/observer")).key;
        const snapshot = await read<Snapshot>("/telemetry", token);
        if (active) {
          connect(token);
          set(snapshot);
          tick(Date.now());
          fail(false);
        }
      } catch {
        token = "";
        if (active) fail(true);
      }
      if (active)
        timer = window.setTimeout(refresh, document.hidden ? 30000 : 5000);
    }
    refresh();
    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, []);
  useEffect(() => {
    if (!key) return;
    if (page === "brain")
      read<Publication[]>("/memory", key)
        .then((a) => {
          save(a);
          warn(false);
        })
        .catch(() => warn(true));
    if (page === "history")
      read<{ id: number; task: string }[]>("/history", key)
        .then((rows) =>
          name(Object.fromEntries(rows.map((r) => [r.id, r.task]))),
        )
        .catch(() => name({}));
  }, [key, page]);
  const runs = data?.runs || [],
    agents = runs.flatMap((r) => r.agents),
    active = agents.filter((a) => a.status === "running"),
    live = runs.filter((r) => r.agents.some((a) => a.status === "running"));
  const projects = [...new Set(runs.map((r) => r.project))].sort();
  const filtered = runs.filter(
    (r) =>
      (!project || r.project === project) &&
      [
        r.project,
        r.id,
        names[r.id],
        ...r.agents.flatMap((a) => [
          a.thread,
          a.model,
          a.status,
          a.effort,
          a.reported?.role,
          a.reported?.brief,
        ]),
      ]
        .join(" ")
        .toLocaleLowerCase("tr")
        .includes(query.toLocaleLowerCase("tr")),
  );
  const known = agents.filter((a) => a.total != null);
  return (
    <div className="shell">
      <aside className="rail">
        <div className="brand">
          <Orbit /> Ancalimon <em>AI LAB</em>
        </div>
        <nav>
          {menu.map(([slug, title, Icon]) => (
            <a
              key={slug}
              aria-current={page === slug ? "page" : undefined}
              href={"#/" + slug}
            >
              <Icon />
              {title}
            </a>
          ))}
        </nav>
        <div className="local">
          Yerel gözlem
          <br />
          Orchestra · v1.1
        </div>
      </aside>
      <main className="desk">
        <div className="line top">
          <h1>{menu.find(([slug]) => slug === page)?.[1] || "Genel bakış"}</h1>
          <div className="sync">
            <small>
              {error
                ? "Bağlantı kesildi"
                : time
                  ? "Son okuma · " + when(time)
                  : "Bağlanıyor"}
            </small>
            <button
              aria-label="Temayı değiştir"
              onClick={() => toggle(theme === "dark" ? "light" : "dark")}
            >
              {theme === "dark" ? <Sun /> : <Moon />}
            </button>
          </div>
        </div>
        {error && (
          <p role="alert">
            {location.port === "8741" ? (
              <a href="http://127.0.0.1:8742/">
                Eski sunucu · Gözlem merkezini aç →
              </a>
            ) : (
              "Gözlem sunucusuna erişilemiyor. Son okuma güncel olmayabilir."
            )}
          </p>
        )}
        {data && (
          <>
            {!!data.refresh_unavailable && (
              <p role="alert">
                {data.refresh_unavailable} grup yenilenemedi. Kayıtlı değerler
                gösteriliyor.
              </p>
            )}
            {page === "overview" && (
              <>
                <div className="stats">
                  {[
                    ["Etkin alt ajan", active.filter((a) => a.parent).length],
                    ["Etkin oturum", active.length],
                    ["Kayıtlı çalışma", runs.length],
                    [
                      "Bilinen token",
                      known.length
                        ? known.reduce((s, a) => s + a.total, 0)
                        : null,
                    ],
                  ].map(([k, v]) => (
                    <section key={k}>
                      <small>{k}</small>
                      <strong>{num(v as number)}</strong>
                    </section>
                  ))}
                </div>
                <Limits data={data} />
                <div className="line">
                  <h2>Son çalışmalar</h2>
                  <a href="#/history">Tüm geçmiş →</a>
                </div>
                <Runs names={names} runs={runs.slice(0, 7)} />
                <p>
                  Collector · {agents.length - known.length} eksik sayaç ·{" "}
                  <a href="#/brain">
                    Brain CLI ·{" "}
                    {data.brain_available ? "mevcut" : "doğrulanamadı"} →
                  </a>
                </p>
              </>
            )}
            {page === "live" && (
              <>
                {!live.length && <section>Etkin kayıtlı oturum yok.</section>}
                {live.map((r) => (
                  <div key={r.id}>
                    <h2>
                      <a href={"#/history/" + r.id}>
                        {r.project} · {r.id.slice(0, 13)} →
                      </a>
                    </h2>
                    <Timeline agents={r.agents} />
                    <Runs names={names} runs={[r]} />
                  </div>
                ))}
              </>
            )}
            {page === "economy" && (
              <Economy key={id} id={id} token={key} tick={time} />
            )}
            {page === "history" && id && (
              <Detail key={id} id={id} token={key} />
            )}
            {["history", "projects", "telemetry"].includes(page) && !id && (
              <>
                {page === "telemetry" && (
                  <>
                    <Limits data={data} />
                    <a href="#/economy">Bağlam ekonomisini incele →</a>
                    <p>
                      Kota hesap genelindedir. Önbellek girdiye, muhakeme
                      çıktıya dahildir. Eksik ölçümler çizgiyle gösterilir.
                    </p>
                  </>
                )}
                <div className="filters">
                  <select
                    aria-label="Proje"
                    value={project}
                    onChange={(e) => choose(e.target.value)}
                  >
                    <option value="">Tüm projeler</option>
                    {projects.map((p) => (
                      <option key={p}>{p}</option>
                    ))}
                  </select>
                  <input
                    type="search"
                    value={query}
                    onChange={(e) => search(e.target.value)}
                    placeholder="Oturum, model, rol veya görev ara"
                  />
                </div>
                {page === "telemetry" && (
                  <>
                    <Tokens group agents={filtered.flatMap((r) => r.agents)} />
                    <h2>Görev karşılaştırması</h2>
                  </>
                )}
                {page === "projects" ? (
                  projects
                    .filter((p) => filtered.some((r) => r.project === p))
                    .map((p) => (
                      <div key={p}>
                        <h2>{p}</h2>
                        <Runs
                          names={names}
                          runs={filtered.filter((r) => r.project === p)}
                        />
                      </div>
                    ))
                ) : (
                  <Runs names={names} runs={filtered} />
                )}
              </>
            )}
            {page === "brain" && (
              <BrainExplorer
                token={key}
                archive={archive}
                loadError={memoryError}
              />
            )}
            {page === "skills" && <Skill key={id} id={id} token={key} />}
          </>
        )}
      </main>
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
