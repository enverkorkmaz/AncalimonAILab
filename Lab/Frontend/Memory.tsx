import { useLanguage, type Localisation } from "./i18n";
import React from "react";
import {
  Brain,
  CheckCircle2,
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
const publicationLabels = (l: Localisation): Record<string, string> => ({
  queued: l.queued,
  checking: l.checking,
  reviewing: l.reviewing,
  reviewed: l.reviewed,
  writing: l.writing,
  reading: l.reading,
  receipt: l.receiptCheck,
  blocked: l.blocked,
  saved: l.saved,
});

export function MemoryCard({
  item,
  runId,
}: {
  item: Publication;
  runId: number;
}) {
  const l = useLanguage();
  const labels = publicationLabels(l);
  const saved = item?.status === "saved",
    blocked = item?.status === "blocked";
  return (
    <section className="memory panel">
      <div className="memHead">
        <Brain />
        <b>AncalimonBrain · #{String(runId).padStart(3, "0")}</b>
        <span className={saved ? "done" : blocked ? "warn" : ""}>
          {saved ? <CheckCircle2 /> : blocked ? <AlertCircle /> : <Hourglass />}
          {item ? labels[item.status] : l.noRecord}
        </span>
      </div>
      {saved && (
        <>
          <details>
            <summary>
              <FileCheck2 />
              {l.receiptDetails}
            </summary>

            <dl>
              {[
                [l.savedAt, new Date(item.saved).toLocaleString(l.locale)],
                [l.source, item.source],
                [l.sha, item.sha],
                [l.receipt, item.receipt],
                [l.event, item.event],
                [l.merged, item.merged],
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
      {!saved && item?.sha && <p>{l.pending}</p>}
    </section>
  );
}
