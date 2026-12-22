import React, { useState } from "react";
import {
  Brain,
  CheckCircle2,
  RefreshCw,
  FileCheck2,
  Hourglass,
  AlertCircle,
} from "lucide-react";
import "./memory.css";

export type Publication = {
  id: number;
  status: string;
  merged?: string;
  confirmed?: string;
  error?: string;
  rows?: { role: string; file?: string; text: string; revision?: string }[];
  saved?: number;
  text?: string;
  receipt?: string;
  source?: string;
  sha?: string;
  event?: string;
};
const labels = {
  queued: "Sırada",
  checking: "Git ve test kanıtı inceleniyor",
  reviewing: "Ana ajan katkıları inceliyor",
  reviewed: "İnceleme tamamlandı",
  writing: "Not yazılıyor",
  reading: "İçerik geri okunuyor",
  receipt: "Makbuz doğrulanıyor",
  blocked: "Kayıt bekliyor",
  saved: "Makbuz doğrulandı",
};

export function MemoryCard({
  item,
  runId,
  token,
  refresh,
  confirmResult,
}: {
  item?: Publication;
  runId: number;
  token: string;
  confirmResult?: boolean;
  refresh?: () => void;
}) {
  const [pending, set] = useState(false),
    [error, fail] = useState("");
  const [summary, edit] = useState("");
  async function record() {
    set(true);
    fail("");
    try {
      const response = await fetch("/memory/" + runId, {
        method: "POST",
        headers: { "X-Fleet": token, "Content-Type": "application/json" },
        body: confirmResult
          ? JSON.stringify({ summary: item?.confirmed || summary })
          : undefined,
      });
      if (!response.ok) {
        fail((await response.json()).detail || "Kayıt reddedildi");
        return;
      }
      refresh?.();
    } catch {
      fail(
        "Kayıt isteği alınamadı. Bağlantıyı ve görev durumunu kontrol edin.",
      );
    } finally {
      set(false);
    }
  }
  const saved = item?.status === "saved",
    blocked = item?.status === "blocked";
  return (
    <section className="memory panel">
      <div className="memHead">
        <Brain />
        <b>AncalimonBrain · #{String(runId).padStart(3, "0")}</b>
        <span className={saved ? "done" : blocked ? "warn" : ""}>
          {saved ? <CheckCircle2 /> : blocked ? <AlertCircle /> : <Hourglass />}
          {item ? labels[item.status] : "Kayıt yok"}
        </span>
      </div>
      {saved && (
        <>
          <div className="evidence">
            {item.rows?.map((r, i) => (
              <div key={i}>
                <strong>{r.role}</strong>
                <div>{r.text}</div>
                <small>
                  {r.file
                    ? r.file + " · " + r.revision?.slice(0, 9)
                    : item.confirmed
                      ? "Kullanıcı onayı"
                      : "Plan ve son inceleme"}
                </small>
              </div>
            ))}
          </div>
          <details>
            <summary>
              <FileCheck2 />
              Kaydedilen not ve makbuz
            </summary>
            <pre>{item.text}</pre>
            <dl>
              {[
                ["Kayıt zamanı", new Date(item.saved).toLocaleString("tr-TR")],
                ["Kaynak", item.source],
                ["Not SHA-256", item.sha],
                ["Makbuz", item.receipt],
                ["Olay", item.event],
                ["Birleşik commit", item.merged],
              ]
                .filter(([, v]) => v)
                .map(([k, v]) => (
                  <React.Fragment key={k}>
                    <dt>{k}</dt>
                    <dd>{v}</dd>
                  </React.Fragment>
                ))}
            </dl>
          </details>
        </>
      )}
      {!saved && item?.error && <p role="alert">{item.error}</p>}
      {!saved && item?.sha && <p>Not yazıldı. Makbuz onayı bekleniyor.</p>}
      {confirmResult && !item && (
        <label>
          Sonucu kaynaklarıyla karşılaştırın. Yalnız doğruladığınız bulguyu ve
          kaynak adını yazın. Gizli bilgi eklemeyin.
          <textarea
            value={summary}
            maxLength={500}
            onChange={(e) => edit(e.target.value)}
          />
        </label>
      )}
      {(!item || blocked) && (
        <button
          disabled={
            pending || !token || (confirmResult && !item && !summary.trim())
          }
          onClick={record}
        >
          <RefreshCw />
          {item
            ? "Yeniden dene"
            : confirmResult
              ? "Doğruladım, Brain’e kaydet"
              : "İncele ve kaydet"}
        </button>
      )}
      {error && <p role="alert">{error}</p>}
    </section>
  );
}
