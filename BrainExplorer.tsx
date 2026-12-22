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
const kinds: Record<string, string> = { fact: "Olgu", knowledge: "Bilgi", connection: "Bağlantı", note: "Not", companion: "Devir kaydı", inference: "Çıkarım", preference: "Tercih", task: "Görev" };
const evidence: Record<string, string> = { verified: "Yazımı doğrulandı", partial: "Yazım kısmen doğrulandı", claim_only: "Ajan beyanı", external: "Kasa dışı iş", unknown: "Yazım kanıtı bilinmiyor" };
const date = (value: string) => new Date(value).toLocaleString("tr-TR", { dateStyle: "medium", timeStyle: "short" });
const short = (value: string, length = 58) => value.length > length ? value.slice(0, length - 1) + "…" : value;
const kindLabel = (note: Note) => (kinds[note.kind] || note.kind) + (note.status === "historical" ? " · Tarihsel" : "");

async function get<T>(path: string, token: string, signal: AbortSignal): Promise<T> {
  const response = await fetch(path, { headers: { "X-Fleet": token }, signal, cache: "no-store" });
  if (!response.ok) throw new Error(response.status === 404 ? "Kaynak artık erişilebilir değil." : "Brain bağlantısı kurulamadı. Yerel kasa ve servisi kontrol edin.");
  return response.json();
}

function Sources({ refs, links, onSelect }: { refs: Ref[]; links: string[]; onSelect: (id: string) => void }) {
  return <div className="brain-sources">
    {refs.map(ref => ref.id ? <button key={ref.source} onClick={() => onSelect(ref.id!)} title={ref.source}><FileText /> <span>{ref.label || ref.source}<small>{ref.label ? ref.source : "Kasa kaynağı"}</small></span><ArrowUpRight /></button> : <div className="brain-outside" key={ref.source}><FileText /><span>{ref.label || ref.source}<small>{ref.label ? ref.source : "Kayıt referansı"}</small></span></div>)}
    {links.map(url => <a key={url} href={url} target="_blank" rel="noopener noreferrer"><Link2 /><span>{url}</span><ArrowUpRight /></a>)}
    {!refs.length && !links.length && <p className="brain-muted">Bu kayıtta görüntülenebilen kaynak bağlantısı yok.</p>}
  </div>;
}

function NoteText({ detail, onSelect }: { detail: Detail; onSelect: (id: string) => void }) {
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
  return <div className="brain-note-body" aria-label="Not içeriği">{detail.body.split(/\n\s*\n/).map((block, i) => {
    const heading = /^#{1,6}\s+([^\n]+)$/.exec(block.trim());
    if (heading) return heading[1] === detail.title ? null : <h4 key={i}>{inline(heading[1])}</h4>;
    if (block.trim().startsWith("```")) return <pre key={i}>{block}</pre>;
    return <p key={i}>{inline(block)}</p>;
  })}</div>;
}

function ReceiptCard({ receipt, onSelect }: { receipt: Receipt; onSelect: (id: string) => void }) {
  return <section className="brain-receipt">
    <div className="brain-receipt-top"><span><Clock3 /> {date(receipt.created_at)}</span><span className={"brain-evidence " + receipt.evidence}><ShieldCheck />{evidence[receipt.evidence] || evidence.unknown}</span></div>
    <p>{receipt.summary}</p>
    <details><summary><Link2 /> Kaynaklar ve makbuz <span>{receipt.refs.length + receipt.links.length}</span></summary>
      <small className="brain-path">{receipt.source}</small><Sources refs={receipt.refs} links={receipt.links} onSelect={onSelect} />
    </details>
  </section>;
}

function KnowledgeMap({ catalog, selected, onSelect }: { catalog: Catalog; selected: Note; onSelect: (id: string) => void }) {
  const byId = new Map(catalog.notes.map(note => [note.id, note]));
  const incoming = catalog.edges.filter(edge => edge.target === selected.id).map(edge => byId.get(edge.source)).filter(Boolean) as Note[];
  const outgoing = catalog.edges.filter(edge => edge.source === selected.id).map(edge => byId.get(edge.target)).filter(Boolean) as Note[];
  const related = [...new Map([...incoming, ...outgoing].map(note => [note.id, note])).values()];
  const visible = related.slice(0, 5);
  const points = visible.map((note, i) => {
    const angle = Math.PI / 2 + 2 * Math.PI * i / visible.length;
    return { note, x: 50 + 34 * Math.cos(angle), y: 50 + 34 * Math.sin(angle) };
  });
  return <section className="brain-map" aria-label="Bilgi haritası">
    <div className="brain-section-head"><Network /><b>Bilgi haritası</b><small>{related.length} ilişkili kaynak</small></div>
    <div className="brain-orbit">
      <svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true" className="brain-edges">
        {points.map(({ note, x, y }) => <path key={note.id} fill="none" d={`M50 50 Q${(x + 50)/2 + (y - 50)/6} ${(y + 50)/2 - (x - 50)/6} ${x} ${y}`} className={outgoing.some(n => n.id === note.id) ? "brain-edge-out" : "brain-edge-in"} />)}
      </svg>
      <div className="brain-center" title={selected.title}><Brain /><strong>{short(selected.title, 32)}</strong><small>{kindLabel(selected)}</small></div>
      {points.map(({ note, x, y }) => <button className="brain-node" style={{ left: `${x}%`, top: `${y}%` }} key={note.id} title={note.title} aria-label={note.title} onClick={() => onSelect(note.id)}><BookOpen /><span>{short(note.title, 24)}</span></button>)}
      {!related.length && <p className="brain-map-empty">Bu notta haritada çözülebilen bağlantı yok.</p>}
    </div>
    <div className="brain-map-legend"><span><i /> Giden bağlantı</span><span><i /> Gelen bağlantı</span></div>
    {related.length > visible.length && <small className="brain-muted">Diğer bağlantılar kaynak ilişkileri listesinde görülebilir.</small>}
    <details className="atlas-links"><summary>Kaynak ilişkileri ({related.length})</summary><div className="brain-relationships">
      {[{ title: "Bağlandığı kaynaklar", notes: outgoing }, { title: "Bu nota bağlananlar", notes: incoming }].map(group => <div key={group.title}><h4>{group.title} <span>{group.notes.length}</span></h4>{group.notes.map(note => <button key={note.id} onClick={() => onSelect(note.id)} title={note.title}><GitBranch />{note.title}</button>)}{!group.notes.length && <small>Bağlantı yok</small>}</div>)}
    </div></details>
  </section>;
}

export function BrainExplorer({ token, archive, loadError }: { token: string; archive: Publication[]; loadError: boolean }) {
  const [catalog, setCatalog] = useState<Catalog>();
  const [detail, setDetail] = useState<Detail>();
  const [tab, setTab] = useState<Tab>("map");
  const [selected, choose] = useState("");
  const [query, search] = useState("");
  const [kind, filter] = useState("all");
  const [refresh, update] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [detailError, setDetailError] = useState("");
  useEffect(() => {
    if (!token) return;
    const controller = new AbortController();
    setLoading(true);
    get<Catalog>("/brain/catalog", token, controller.signal).then(result => {
      setCatalog(result); setError("");
      choose(current => result.notes.some(n => n.id === current) ? current : (result.notes.find(n => n.source === "knowledge/concepts/ancalimon-ai-lab.md") || result.notes.find(n => n.source.startsWith("knowledge/concepts/") && !n.source.endsWith("index.md")) || result.notes[0])?.id || "");
    }).catch(e => { if (!controller.signal.aborted) { setCatalog(undefined); setError(e.message); } }).finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => controller.abort();
  }, [token, refresh]);
  useEffect(() => {
    const interval = window.setInterval(() => update(value => value + 1), 30000);
    return () => window.clearInterval(interval);
  }, []);
  useEffect(() => {
    setDetail(previous => previous?.id === selected ? previous : undefined); setDetailError("");
    if (!token || !selected || !catalog || tab !== "map") return;
    const controller = new AbortController();
    get<Detail>("/brain/source/" + selected, token, controller.signal).then(setDetail).catch(e => { if (!controller.signal.aborted) { setDetail(undefined); setDetailError(e.message); } });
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
    <div className="brain-intro"><div><span className="brain-live"><i /> {catalog ? "Yerel hafızaya bağlı" : loading ? "Bağlanıyor" : "Bağlantı yok"}</span></div><button className="brain-refresh" onClick={() => update(value => value + 1)} disabled={loading}><RefreshCw /> Yenile</button></div>
    <nav className="brain-tabs" aria-label="Brain bölümleri">
      <button aria-pressed={tab === "map"} onClick={() => setTab("map")}><Network /> Bilgi haritası</button>
      <button aria-pressed={tab === "recent"} onClick={() => setTab("recent")}><Clock3 /> Son kayıtlar</button>
      <button aria-pressed={tab === "fleet"} onClick={() => setTab("fleet")}><GitBranch /> Fleet kayıtları</button>
    </nav>
    {error && <div role="alert" className="brain-error">{error}</div>}
    {loading && !catalog && tab !== "fleet" && <p role="status">Gerçek Brain kaynakları okunuyor…</p>}
    {catalog && tab === "map" && <div className="brain-layout">
      <section className="brain-library"><div className="brain-section-head"><BookOpen /><b>Kaynaklar</b><small>{notes.length}</small></div>
        <label className="brain-search"><Search /><input aria-label="Bilgi ara" placeholder="Bilgi ara…" value={query} onChange={e => search(e.target.value)} /></label>
        <select className="brain-filter" aria-label="Kaynak türü" value={kind} onChange={e => filter(e.target.value)}><option value="all">Tüm kaynaklar</option><option value="knowledge">Bilgi ve ilişkiler</option><option value="notes">Çalışma notları</option><option value="companion">Devir kayıtları</option></select>
        <div className="brain-note-list">{notes.map(note => <button className={"brain-note-row " + (selected === note.id ? "selected" : "")} key={note.id} aria-pressed={selected === note.id} onClick={() => openNote(note.id)}><FileText /><span><strong>{note.title}</strong><small>{kindLabel(note)} · {date(note.updated)}</small></span></button>)}{!notes.length && <p className="brain-muted">Aramayla eşleşen not yok.</p>}</div>
      </section>
      {selectedNote ? <><KnowledgeMap catalog={catalog} selected={selectedNote} onSelect={openNote} />
        <section ref={detailPane} className="brain-detail"><div className="brain-section-head"><FileText /><b>Kaynak ayrıntısı</b></div><div className="brain-note-heading"><small>{kindLabel(selectedNote)} · {date(selectedNote.updated)}</small><h2>{selectedNote.title}</h2><div className="brain-path">{selectedNote.source}</div></div>
          {detailError && <p role="alert" className="brain-error">{detailError}</p>}
          {!detail && !detailError && <p role="status">Kaynak okunuyor…</p>}
          {detail && <><NoteText detail={detail} onSelect={openNote} /><h3>Kaynak bağlantıları</h3><Sources refs={detail.refs} links={detail.links.map(link => link.url)} onSelect={openNote} /><details className="brain-digest"><summary>Kaynak doğrulaması</summary><small>SHA-256</small><code>{detail.sha256}</code><pre className="brain-raw-note">{detail.body}</pre></details></>}
          {!!relatedReceipts.length && <><h3>İlişkili kayıtlar <span>{relatedReceipts.length}</span></h3>{relatedReceipts.slice(0, 5).map(receipt => <ReceiptCard receipt={receipt} onSelect={openNote} key={receipt.id} />)}</>}
        </section></> : <div className="brain-no-notes">Görüntülenebilir kaynak bulunamadı.</div>}
    </div>}
    {catalog && tab === "map" && <section className="atlas-recent">
      <div className="brain-section-head"><Clock3 /><b>Son kayıtlar</b><button onClick={() => setTab("recent")}>Tümünü gör <ArrowUpRight /></button></div>
      <div>{catalog.notes.filter(note => !note.source.endsWith("/index.md")).slice(0,5).map(note =>
        <button key={note.id} onClick={() => openNote(note.id)} aria-pressed={note.id === selected}>
          <FileText /><span><strong>{note.title}</strong><small>{date(note.updated)}</small></span>
        </button>)}</div>
    </section>}
    {catalog && tab === "recent" && <div className="brain-recent"><div className="brain-section-head"><Clock3 /><b>Son kaynaklı kayıtlar</b><small>{catalog.receipts.length} / {catalog.receipt_total}</small></div><p className="brain-muted">Makbuzlar ajanların çalışma beyanlarıdır. Yazım kanıtı, kaynağın değiştiğini gösterir.</p><div className="brain-learnings"><h3>Son güncellenen bilgi notları</h3>{catalog.notes.filter(note => note.source.startsWith("knowledge/") && !note.source.endsWith("/index.md")).slice(0, 5).map(note => <button key={note.id} onClick={() => openNote(note.id)}><BookOpen /><span><strong>{note.title}</strong><small>{date(note.updated)}</small></span><ArrowUpRight /></button>)}</div>{catalog.receipts.length ? catalog.receipts.map(receipt => <ReceiptCard key={receipt.id} receipt={receipt} onSelect={openNote} />) : <p>Henüz görünür makbuz yok.</p>}</div>}
    {tab === "fleet" && <div className="brain-fleet">{loadError ? <p role="alert">Panel kayıtları alınamadı.</p> : archive.length ? archive.map(m => <MemoryCard item={m} key={m.id} runId={m.id} token={token} />) : <p>Henüz kayıt yok. Testleri geçen ve ana dala alınan yazma görevleri burada görünür.</p>}</div>}
    <div className="brain-stats">
      <div><BookOpen /><strong>{catalog ? catalog.notes.filter(n => n.source.startsWith("knowledge/")).length : "—"}</strong><span>Bilgi notu</span></div>
      <div><FileText /><strong>{catalog ? catalog.notes.length : "—"}</strong><span>Görüntülenebilir kaynak</span></div>
      <div><Network /><strong>{catalog ? catalog.edges.length : "—"}</strong><span>Not bağlantısı</span></div>
      <div><Clock3 /><strong>{catalog ? catalog.receipt_total : "—"}</strong><span>Son 365 günlük kayıt</span></div>
    </div>
    {catalog && <footer className="brain-footer">Salt okunur yerel görünüm · Son yenileme {date(catalog.refreshed_at)}{catalog.truncated ? " · Kaynak görüntüleme sınırına ulaşıldı" : ""}</footer>}
  </div>;
}
