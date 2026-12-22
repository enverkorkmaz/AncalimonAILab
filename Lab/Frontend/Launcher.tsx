import React, { useEffect, useState } from "react";

type Options = {
  models: Record<string, string[]>;
  workspaces: Record<string, string>;
  files: string[];
};
export default function Launcher({
  token,
  busy,
  done,
}: {
  token: string;
  busy: boolean;
  done: (id: number, mode: string) => void;
}) {
  const [options, set] = useState<Options>(),
    [error, fail] = useState(""),
    [pending, send] = useState(false);
  const [mode, select] = useState("orchestra"),
    [workspace, project] = useState("lab"),
    [write, allow] = useState(false),
    [model, choose] = useState(""),
    [merge, policy] = useState("manual");
  useEffect(() => {
    const ctrl = new AbortController();
    fetch("/launcher", { signal: ctrl.signal, headers: { "X-Fleet": token } })
      .then((r) => r.json())
      .then((o: Options) => {
        const first = o.models["gpt-6.2-sol"]
          ? "gpt-6.2-sol"
          : Object.keys(o.models)[0];
        if (!first) throw Error();
        choose(first);
        set(o);
      })
      .catch(() => {
        if (!ctrl.signal.aborted)
          fail(
            "Yerel model kataloğu okunamadı. Lab sunucu sürümünü ve Codex kurulumunu kontrol edin.",
          );
      });
    return () => ctrl.abort();
  }, [token]);
  async function start(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = new FormData(e.currentTarget);
    send(true);
    fail("");
    try {
      const r = await fetch("/runs", {
        method: "POST",
        headers: { "Content-Type": "application/json", "X-Fleet": token },
        body: JSON.stringify({
          ...Object.fromEntries(form),
          write,
          brain_read: form.has("brain_read"),
          save_summary: form.has("save_summary"),
        }),
      });
      const result = await r.json();
      if (!r.ok)
        throw Error(
          r.status === 409
            ? "Başka bir çalışma sürüyor."
            : typeof result.detail === "string"
              ? result.detail
              : "Görev veya seçenekler geçersiz.",
        );
      done(result.id, mode);
    } catch (ex) {
      fail(String(ex));
    } finally {
      send(false);
    }
  }
  if (!options)
    return <p role="status">{error || "Model kataloğu okunuyor…"}</p>;
  return (
    <form className="launcher" onSubmit={start}>
      <div className="modelPicker">
        <label>
          Çalışma modu
          <select
            name="mode"
            value={mode}
            onChange={(e) => select(e.target.value)}
          >
            <option value="orchestra">Ancalimon Orchestra</option>
            <option value="direct">Direct Agent</option>
          </select>
        </label>
        <label>
          Proje
          <select
            name="workspace"
            value={workspace}
            onChange={(e) => {
              project(e.target.value);
              allow(false);
            }}
          >
            {Object.entries(options.workspaces).map(([k, v]) => (
              <option key={k} value={k}>
                {v}
              </option>
            ))}
          </select>
        </label>
      </div>
      <label>
        Görev
        <textarea
          name="task"
          required
          minLength={3}
          maxLength={64000}
          placeholder="Hedefi, kapsamı ve çalışma sınırlarını yazın"
        />
      </label>
      <label>
        Kabul kriterleri
        <textarea name="criteria" maxLength={8000} rows={2} />
      </label>
      <div className="modelPicker">
        <label>
          {mode === "orchestra" ? "Conductor" : "Ajan"} modeli
          <select
            name="model"
            value={model}
            onChange={(e) => choose(e.target.value)}
          >
            {Object.keys(options.models).map((m) => (
              <option key={m}>{m}</option>
            ))}
          </select>
        </label>
        <label>
          Efor
          <select key={model} name="effort" defaultValue="medium">
            {options.models[model].map((m) => (
              <option key={m}>{m}</option>
            ))}
          </select>
        </label>
      </div>
      <label className="choice">
        <input
          type="checkbox"
          checked={write}
          disabled={workspace !== "lab"}
          onChange={(e) => allow(e.target.checked)}
        />
        Kontrollü yazma · yalnız Lab
      </label>
      {write && (
        <div className="modelPicker">
          <label>
            Tek dosya
            <select name="file">
              {options.files.map((f) => (
                <option key={f}>{f}</option>
              ))}
            </select>
          </label>
          <label>
            Birleştirme
            <select
              name="merge"
              value={merge}
              onChange={(e) => policy(e.target.value)}
            >
              <option value="manual">Manuel onay · dalı koru</option>
              <option value="auto">Test sonrası otomatik ff-only</option>
            </select>
          </label>
        </div>
      )}
      <label className="choice">
        <input type="checkbox" name="brain_read" />
        Görev sırasında Brain okumasına izin ver
      </label>
      {(!write || merge === "auto") && (
        <label className="choice">
          <input type="checkbox" name="save_summary" />
          Sonuçta doğruladığım özeti Brain’e kaydetmeyi teklif et
        </label>
      )}
      <p>
        {write
          ? "Tek oturum, ayrı worktree ve testler. GitHub’a gönderilmez."
          : mode === "orchestra"
            ? "Salt okunur. Conductor görevi kendisi tamamlar veya bağımsız işleri Fleet’e verir."
            : "Salt okunur, tek Codex oturumu."}{" "}
        Brain okuma tercihi ajan talimatıdır.
      </p>
      {error && <p role="alert">{error}</p>}
      <button disabled={busy || pending} className="primary">
        {pending ? "Başlatılıyor…" : "Görevi başlat"}
      </button>
    </form>
  );
}
