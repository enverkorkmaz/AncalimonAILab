import { useLanguage, type Localisation } from "./i18n";
import React, { useEffect, useMemo, useState } from "react";
import { ArrowUpRight, BookOpen, Brain, Clock3, FileText, GitBranch, Link2, Network, RefreshCw, Search, ShieldCheck } from "lucide-react";
import { MemoryCard, Publication } from "./Memory";
import "./brain.css";

type Note = { id: string; title: string; source: string; kind: string; updated: string; preview: string; status: string };
type Ref = { id: string | null; source: string; label?: string };
type Receipt = { id: string; source: string; created_at: string; summary: string; evidence: string; refs: Ref[]; links: string[]; withheld: boolean };
type Catalog = { notes: Note[]; edges: { source: string; target: string }[]; receipts: Receipt[]; receipt_total: number; refreshed_at: string; truncated: boolean };
type Detail = Note & { body: string; sha256: string; refs: Ref[]; links: { url: string }[] };
type Tab = "map" | "recent" | "fleet";
function noteLabels(l: Localisation) {
  const kinds: Record<string, string> = {
    fact: l.fact, knowledge: l.knowledge, connection: l.connection, note: l.note,
    companion: l.handover, inference: l.inference, preference: l.preference, task: l.task,
  };
  const evidence: Record<string, string> = {
    verified: l.verified, partial: l.partial, claim_only: l.claim,
    external: l.external, unknown: l.unknownWrite,
  };
  const kindLabel = (note: Note) =>
    (kinds[note.kind] || note.kind) + (note.status === "historical" ? l.historical : "");
  return { kindLabel, evidence };
}

const short = (value: string, length = 58) => value.length > length ? value.slice(0, length - 1) + "…" : value;
type LoadError = "missingSource" | "brainError";
const loadErrorKey = (e: unknown): LoadError =>
  e instanceof Error && e.message === "404" ? "missingSource" : "brainError";

async function get<T>(path: string, token: string, signal: AbortSignal): Promise<T> {
  const response = await fetch(path, { headers: { "X-Fleet": token }, signal, cache: "no-store" });
  if (!response.ok) throw new Error(String(response.status));
  return response.json();
}

function Sources({ refs, links, onSelect }: { refs: Ref[]; links: string[]; onSelect: (id: string) => void }) {
  const l = useLanguage();
  return <div className="brain-sources">
    {refs.map(ref => ref.id ? <button key={ref.source} onClick={() => onSelect(ref.id!)} title={ref.source}><FileText /> <span>{ref.label || ref.source}<small>{ref.label ? ref.source : l.vaultSource}</small></span><ArrowUpRight /></button> : <div className="brain-outside" key={ref.source}><FileText /><span>{ref.label || ref.source}<small>{ref.label ? ref.source : l.reference}</small></span></div>)}
    {links.map(url => <a key={url} href={url} target="_blank" rel="noopener noreferrer"><Link2 /><span>{url}</span><ArrowUpRight /></a>)}
    {!refs.length && !links.length && <p className="brain-muted">{l.noSources}</p>}
  </div>;
}

function NoteText({ detail, onSelect }: { detail: Detail; onSelect: (id: string) => void }) {
  const l = useLanguage();
  function inline(text: string) {
    const parts = text.split(/(\*\*[^*\n]+\*\*|`[^`\n]+`|\[[^\]\n]+\]\([^\)\n]+\))/g);
    return parts.map((part, i) => {
      if (part.startsWith("**") && part.endsWith("**")) return <strong key={i}>{part.slice(2, -2)}</strong>;
      if (part.startsWith("`") && part.endsWith("`")) return <code key={i}>{part.slice(1, -1)}</code>;
      const link = /^\[([^\]]+)\]\(([^)]+)\)$/.exec(part);
      if (link) {
        const ref = detail.refs.find(item => item.label === link[1]);
        if (ref?.id) return <button className="brain-inline-link" key={i} onClick={() => onSelect(ref.id!)}>{link[1]}</button>;
        if (detail.links.some(item => item.url === link[2])) return <a key={i} href={link[2]} target="_blank" rel="noopener noreferrer">{link[1]}</a>;
        return <span key={i}>{link[1]}</span>;
      }
      return <React.Fragment key={i}>{part}</React.Fragment>;
    });
  }
  return <div className="brain-note-body" aria-label={l.noteContent}>{detail.body.split(/\n\s*\n/).map((block, i) => {
    const heading = /^#{1,6}\s+([^\n]+)$/.exec(block.trim());
    if (heading) return heading[1] === detail.title ? null : <h4 key={i}>{inline(heading[1])}</h4>;
    if (block.trim().startsWith("```")) return <pre key={i}>{block}</pre>;
    return <p key={i}>{inline(block)}</p>;
  })}</div>;
}

function ReceiptCard({ receipt, onSelect }: { receipt: Receipt; onSelect: (id: string) => void }) {
  const l = useLanguage();
  const { num, date } = l;
  const { evidence } = noteLabels(l);
  return <section className="brain-receipt">
    <div className="brain-receipt-top"><span><Clock3 /> {date(receipt.created_at)}</span><span className={"brain-evidence " + receipt.evidence}><ShieldCheck />{evidence[receipt.evidence] || evidence.unknown}</span></div>
    <p>{receipt.summary}</p>
    <details><summary><Link2 /> {l.sourcesReceipt} <span>{num(receipt.refs.length + receipt.links.length)}</span></summary>
      <small className="brain-path">{receipt.source}</small><Sources refs={receipt.refs} links={receipt.links} onSelect={onSelect} />
    </details>
  </section>;
}

function KnowledgeMap({ catalog, selected, onSelect }: { catalog: Catalog; selected: Note; onSelect: (id: string) => void }) {
  const l = useLanguage();
  const { num } = l;
  const { kindLabel } = noteLabels(l);
  const byId = new Map(catalog.notes.map(note => [note.id, note]));
  const incoming = catalog.edges.filter(edge => edge.target === selected.id).map(edge => byId.get(edge.source)).filter(Boolean) as Note[];
  const outgoing = catalog.edges.filter(edge => edge.source === selected.id).map(edge => byId.get(edge.target)).filter(Boolean) as Note[];
  const related = [...new Map([...incoming, ...outgoing].map(note => [note.id, note])).values()];
  const visible = related.slice(0, 5);
  const points = visible.map((note, i) => {
    const angle = Math.PI / 2 + 2 * Math.PI * i / visible.length;
    return { note, x: 50 + 34 * Math.cos(angle), y: 50 + 34 * Math.sin(angle) };
  });
  return <section className="brain-map" aria-label={l.map}>
    <div className="brain-section-head"><Network /><b>{l.map}</b><small>{l.count(related.length,"related source","related sources","ilişkili kaynak")}</small></div>
    <div className="brain-orbit">
      <svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true" className="brain-edges">
        {points.map(({ note, x, y }) => <path key={note.id} fill="none" d={`M50 50 Q${(x + 50)/2 + (y - 50)/6} ${(y + 50)/2 - (x - 50)/6} ${x} ${y}`} className={outgoing.some(n => n.id === note.id) ? "brain-edge-out" : "brain-edge-in"} />)}
      </svg>
      <div className="brain-center" title={selected.title}><Brain /><strong>{short(selected.title, 32)}</strong><small>{kindLabel(selected)}</small></div>
      {points.map(({ note, x, y }) => <button className="brain-node" style={{ left: `${x}%`, top: `${y}%` }} key={note.id} title={note.title} aria-label={note.title} onClick={() => onSelect(note.id)}><BookOpen /><span>{short(note.title, 24)}</span></button>)}
      {!related.length && <p className="brain-map-empty">{l.noMapLinks}</p>}
    </div>
    <div className="brain-map-legend"><span><i /> {l.outgoing}</span><span><i /> {l.incoming}</span></div>
    {related.length > visible.length && <small className="brain-muted">{l.moreLinks}</small>}
    <details className="atlas-links"><summary>{l.relationships} ({num(related.length)})</summary><div className="brain-relationships">
      {[{ title: l.linksTo, notes: outgoing }, { title: l.linksFrom, notes: incoming }].map(group => <div key={group.title}><h4>{group.title} <span>{num(group.notes.length)}</span></h4>{group.notes.map(note => <button key={note.id} onClick={() => onSelect(note.id)} title={note.title}><GitBranch />{note.title}</button>)}{!group.notes.length && <small>{l.noLinks}</small>}</div>)}
    </div></details>
  </section>;
}

export function BrainExplorer({ token, archive, loadError }: { token: string; archive: Publication[]; loadError: boolean }) {
  const l = useLanguage();
  const { num, date } = l;
  const { kindLabel } = noteLabels(l);
  const [catalog, setCatalog] = useState<Catalog>();
  const [detail, setDetail] = useState<Detail>();
  const [tab, setTab] = useState<Tab>("map");
  const [selected, choose] = useState("");
  const [query, search] = useState("");
  const [kind, filter] = useState("all");
  const [refresh, update] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<LoadError>();
  const [detailError, setDetailError] = useState<LoadError>();
  useEffect(() => {
    if (!token) return;
    const controller = new AbortController();
    setLoading(true);
    get<Catalog>("/brain/catalog", token, controller.signal).then(result => {
      setCatalog(result); setError(undefined);
      choose(current => result.notes.some(n => n.id === current) ? current : (result.notes.find(n => n.source === "knowledge/concepts/ancalimon-ai-lab.md") || result.notes.find(n => n.source.startsWith("knowledge/concepts/") && !n.source.endsWith("index.md")) || result.notes[0])?.id || "");
    }).catch(e => { if (!controller.signal.aborted) { setCatalog(undefined); setError(loadErrorKey(e)); } }).finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => controller.abort();
  }, [token, refresh]);
  useEffect(() => {
    const interval = window.setInterval(() => update(value => value + 1), 30000);
    return () => window.clearInterval(interval);
  }, []);
  useEffect(() => {
    setDetail(previous => previous?.id === selected ? previous : undefined); setDetailError(undefined);
    if (!token || !selected || !catalog || tab !== "map") return;
    const controller = new AbortController();
    get<Detail>("/brain/source/" + selected, token, controller.signal).then(setDetail).catch(e => { if (!controller.signal.aborted) { setDetail(undefined); setDetailError(loadErrorKey(e)); } });
    return () => controller.abort();
  }, [token, selected, catalog, tab]);
  const notes = useMemo(() => (catalog?.notes || []).filter(note => {
    const text = (note.title + " " + note.source + " " + note.preview).toLocaleLowerCase("tr-TR");
    return (kind === "all" || (kind === "knowledge" ? note.source.startsWith("knowledge/") : kind === "notes" ? note.source.startsWith("notes/") : note.kind === "companion")) && text.includes(query.trim().toLocaleLowerCase("tr-TR"));
  }), [catalog, query, kind]);
  const selectedNote = catalog?.notes.find(note => note.id === selected);
  const detailPane = React.useRef<HTMLElement>(null);
  function openNote(id: string) {
    choose(id);
    setTab("map");
    requestAnimationFrame(() => {
      const pane = detailPane.current;
      if (!pane) return;
      pane.scrollTop = 0;
      if (pane.getBoundingClientRect().top > window.innerHeight / 2 || pane.getBoundingClientRect().top < 50)
        pane.scrollIntoView({ block: "start" });
    });
  }
  const relatedReceipts = catalog?.receipts.filter(receipt => receipt.refs.some(ref => ref.id === selected)) || [];
  return <div className="brain-explorer">
    <div className="brain-intro"><div><span className="brain-live"><i /> {catalog ? l.connected : loading ? l.connecting : l.disconnected}</span></div><button className="brain-refresh" onClick={() => update(value => value + 1)} disabled={loading}><RefreshCw /> {l.refresh}</button></div>
    <nav className="brain-tabs" aria-label={l.sections}>
      <button aria-pressed={tab === "map"} onClick={() => setTab("map")}><Network /> {l.map}</button>
      <button aria-pressed={tab === "recent"} onClick={() => setTab("recent")}><Clock3 /> {l.recent}</button>
      <button aria-pressed={tab === "fleet"} onClick={() => setTab("fleet")}><GitBranch /> {l.fleet}</button>
    </nav>
    {error && <div role="alert" className="brain-error">{l[error]}</div>}
    {loading && !catalog && tab !== "fleet" && <p role="status">{l.loadingBrain}</p>}
    {catalog && tab === "map" && <div className="brain-layout">
      <section className="brain-library"><div className="brain-section-head"><BookOpen /><b>{l.sources}</b><small>{num(notes.length)}</small></div>
        <label className="brain-search"><Search /><input aria-label={l.searchBrain} placeholder={l.searchHint} value={query} onChange={e => search(e.target.value)} /></label>
        <select className="brain-filter" aria-label={l.sourceType} value={kind} onChange={e => filter(e.target.value)}><option value="all">{l.allSources}</option><option value="knowledge">{l.knowledgeLinks}</option><option value="notes">{l.workNotes}</option><option value="companion">{l.handovers}</option></select>
        <div className="brain-note-list">{notes.map(note => <button className={"brain-note-row " + (selected === note.id ? "selected" : "")} key={note.id} aria-pressed={selected === note.id} onClick={() => openNote(note.id)}><FileText /><span><strong>{note.title}</strong><small>{kindLabel(note)} · {date(note.updated)}</small></span></button>)}{!notes.length && <p className="brain-muted">{l.noMatches}</p>}</div>
      </section>
      {selectedNote ? <><KnowledgeMap catalog={catalog} selected={selectedNote} onSelect={openNote} />
        <section ref={detailPane} className="brain-detail"><div className="brain-section-head"><FileText /><b>{l.sourceDetails}</b></div><div className="brain-note-heading"><small>{kindLabel(selectedNote)} · {date(selectedNote.updated)}</small><h2>{selectedNote.title}</h2><div className="brain-path">{selectedNote.source}</div></div>
          {detailError && <p role="alert" className="brain-error">{l[detailError]}</p>}
          {!detail && !detailError && <p role="status">{l.loadingSource}</p>}
          {detail && <><NoteText detail={detail} onSelect={openNote} /><h3>{l.sourceLinks}</h3><Sources refs={detail.refs} links={detail.links.map(link => link.url)} onSelect={openNote} /><details className="brain-digest"><summary>{l.verification}</summary><small>SHA-256</small><code>{detail.sha256}</code><pre className="brain-raw-note">{detail.body}</pre></details></>}
          {!!relatedReceipts.length && <><h3>{l.relatedRecords} <span>{num(relatedReceipts.length)}</span></h3>{relatedReceipts.slice(0, 5).map(receipt => <ReceiptCard receipt={receipt} onSelect={openNote} key={receipt.id} />)}</>}
        </section></> : <div className="brain-no-notes">{l.noVisible}</div>}
    </div>}
    {catalog && tab === "map" && <section className="atlas-recent">
      <div className="brain-section-head"><Clock3 /><b>{l.recent}</b><button onClick={() => setTab("recent")}>{l.viewAll} <ArrowUpRight /></button></div>
      <div>{catalog.notes.filter(note => !note.source.endsWith("/index.md")).slice(0,5).map(note =>
        <button key={note.id} onClick={() => openNote(note.id)} aria-pressed={note.id === selected}>
          <FileText /><span><strong>{note.title}</strong><small>{date(note.updated)}</small></span>
        </button>)}</div>
    </section>}
    {catalog && tab === "recent" && <div className="brain-recent"><div className="brain-section-head"><Clock3 /><b>{l.recentSources}</b><small>{num(catalog.receipts.length)} / {num(catalog.receipt_total)}</small></div><p className="brain-muted">{l.receiptHelp}</p><div className="brain-learnings"><h3>{l.updatedNotes}</h3>{catalog.notes.filter(note => note.source.startsWith("knowledge/") && !note.source.endsWith("/index.md")).slice(0, 5).map(note => <button key={note.id} onClick={() => openNote(note.id)}><BookOpen /><span><strong>{note.title}</strong><small>{date(note.updated)}</small></span><ArrowUpRight /></button>)}</div>{catalog.receipts.length ? catalog.receipts.map(receipt => <ReceiptCard key={receipt.id} receipt={receipt} onSelect={openNote} />) : <p>{l.noReceipts}</p>}</div>}
    {tab === "fleet" && <div className="brain-fleet">{loadError ? <p role="alert">{l.panelError}</p> : archive.length ? archive.map(m => <MemoryCard item={m} key={m.id} runId={m.id} />) : <p>{l.noFleet}</p>}</div>}
    <div className="brain-stats">
      <div><BookOpen /><strong>{catalog ? num(catalog.notes.filter(n => n.source.startsWith("knowledge/")).length) : "—"}</strong><span>{l.knowledgeNotes}</span></div>
      <div><FileText /><strong>{catalog ? num(catalog.notes.length) : "—"}</strong><span>{l.visibleSources}</span></div>
      <div><Network /><strong>{catalog ? num(catalog.edges.length) : "—"}</strong><span>{l.noteLinks}</span></div>
      <div><Clock3 /><strong>{catalog ? num(catalog.receipt_total) : "—"}</strong><span>{l.yearRecords}</span></div>
    </div>
    {catalog && <footer className="brain-footer">{l.footer} {date(catalog.refreshed_at)}{catalog.truncated ? l.truncated : ""}</footer>}
  </div>;
}
