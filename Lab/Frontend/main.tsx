import { LanguageContext, languages, type Language } from "./i18n";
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
import { Snapshot, Limits, Tokens, Timeline } from "./Telemetry";
import { Detail, read, Runs, Skill } from "./Workspaces";

import { Economy } from "./Economy";

function App() {
  const [lang, setLang] = useState<Language>(() =>
    localStorage.getItem("lang") === "tr" ? "tr" : "en",
  );
  const l = languages[lang];
  const { num, when } = l;
  React.useLayoutEffect(() => {
    document.documentElement.lang = lang;
    document.title = l.title;
    localStorage.setItem("lang", lang);
  }, [lang, l]);
  const menu = [
    ["overview", l.overview, LayoutDashboard],
    ["live", l.live, Activity],
    ["history", l.history, History],
    ["telemetry", l.telemetry, ChartColumn],
    ["economy", l.economy, ChartSpline],
    ["projects", l.projects, Folder],
    ["brain", l.brain, Brain],
    ["skills", l.skills, Layers],
  ] as const;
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
    <LanguageContext.Provider value={l}>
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
            {l.local}
            <br />
            Orchestra · v1.2.1
          </div>
        </aside>
        <main className="desk">
          <div className="line top">
            <h1>{menu.find(([slug]) => slug === page)?.[1] || l.overview}</h1>
            <div className="sync">
              <small>
                {error
                  ? l.offline
                  : time
                    ? l.updated + when(time)
                    : l.connecting}
              </small>
              <button
                aria-label={l.theme}
                onClick={() => toggle(theme === "dark" ? "light" : "dark")}
              >
                {theme === "dark" ? <Sun /> : <Moon />}
              </button>
              <button
                aria-label={l.switchLanguage}
                title={l.switchLanguage}
                onClick={() => setLang(lang === "en" ? "tr" : "en")}
              >
                {l.target}
              </button>
            </div>
          </div>
          {error && (
            <p role="alert">
              {location.port === "8741" ? (
                <a href="http://127.0.0.1:8742/">{l.oldServer}</a>
              ) : (
                l.unreachable
              )}
            </p>
          )}
          {data && (
            <>
              {!!data.refresh_unavailable && (
                <p role="alert">{l.refreshError(data.refresh_unavailable)}</p>
              )}
              {page === "overview" && (
                <>
                  <div className="stats">
                    {[
                      [l.activeAgents, active.filter((a) => a.parent).length],
                      [l.activeSessions, active.length],
                      [l.recordedRuns, runs.length],
                      [
                        l.knownTokens,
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
                    <h2>{l.recentRuns}</h2>
                    <a href="#/history">{l.allHistory}</a>
                  </div>
                  <Runs names={names} runs={runs.slice(0, 7)} />
                  <p>
                    Collector ·{" "}
                    {l.count(
                      agents.length - known.length,
                      "missing counter",
                      "missing counters",
                      "eksik sayaç",
                    )}{" "}
                    ·{" "}
                    <a href="#/brain">
                      Brain CLI ·{" "}
                      {data.brain_available ? l.available : l.unverified} →
                    </a>
                  </p>
                </>
              )}
              {page === "live" && (
                <>
                  {!live.length && <section>{l.noLive}</section>}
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
                      <a href="#/economy">{l.explore}</a>
                      <p>{l.quotaHelp}</p>
                    </>
                  )}
                  <div className="filters">
                    <select
                      aria-label={l.project}
                      value={project}
                      onChange={(e) => choose(e.target.value)}
                    >
                      <option value="">{l.allProjects}</option>
                      {projects.map((p) => (
                        <option key={p}>{p}</option>
                      ))}
                    </select>
                    <input
                      type="search"
                      value={query}
                      onChange={(e) => search(e.target.value)}
                      placeholder={l.search}
                    />
                  </div>
                  {page === "telemetry" && (
                    <>
                      <Tokens
                        group
                        agents={filtered.flatMap((r) => r.agents)}
                      />
                      <h2>{l.compare}</h2>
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
    </LanguageContext.Provider>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
