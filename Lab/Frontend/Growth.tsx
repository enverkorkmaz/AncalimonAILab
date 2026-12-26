import { useLanguage } from "./i18n";
import React, { useEffect, useMemo, useRef, useState } from "react";
import "./growth.css";

export type Point = {
  n: number;
  at: number;
  input: number | null;
  cached: number | null;
  uncached: number | null;
  total: number | null;
  model: string | null;
  effort: string | null;
};

type Props = { calls: Point[]; compactions: number[] };
const known = (value: number | null): value is number =>
  value !== null && Number.isFinite(value) && value >= 0;
function lowerBound<T>(items: T[], value: number, key: (item: T) => number) {
  let low = 0;
  let high = items.length;
  while (low < high) {
    const mid = Math.floor((low + high) / 2);
    if (key(items[mid]) < value) low = mid + 1;
    else high = mid;
  }
  return low;
}

function parts(p: Point) {
  const cached = known(p.cached) ? p.cached : 0;
  const uncached = known(p.uncached) ? p.uncached : 0;
  const remainder = known(p.input)
    ? Math.max(0, p.input - cached - uncached)
    : 0;
  return {
    cached,
    uncached,
    remainder,
    height: cached + uncached + remainder,
    incomplete: !known(p.cached) || !known(p.uncached) || !known(p.input),
  };
}

const HEIGHT = 260;
const TOP = 35;
const BOTTOM = 224;
const LEFT = 59;
const RIGHT = 14;

export function Growth({ calls, compactions }: Props) {
  const l = useLanguage();
  const { number, compact } = l;
  const format = (value: number | null) =>
    known(value) ? number.format(value) : l.missing;
  const time = (at: number) =>
    Number.isFinite(new Date(at).getTime())
      ? new Date(at).toLocaleString(l.locale)
      : l.missing;

  const plot = useRef<HTMLDivElement>(null);
  const [width, setWidth] = useState(760);
  const [selectedN, setSelectedN] = useState<number | null>(null);
  useEffect(() => {
    const el = plot.current;
    if (!el) return;
    const measure = () => setWidth(Math.max(180, Math.round(el.clientWidth)));
    measure();
    const observer = new ResizeObserver(measure);
    observer.observe(el);
    return () => observer.disconnect();
  }, []);

  const points = useMemo(() => [...calls].sort((a, b) => a.n - b.n), [calls]);
  const first = points[0]?.n ?? 0;
  const last = points[points.length - 1]?.n ?? first;
  const span = Math.max(1, last - first + 1);
  const plotWidth = width - LEFT - RIGHT;
  const x = (n: number) => LEFT + ((n - first + 0.5) / span) * plotWidth;
  const data = useMemo(() => {
    const segments = points.map(parts);
    let max = 0;
    for (const part of segments) max = Math.max(max, part.height);
    const stepBase = Math.pow(10, Math.floor(Math.log10(Math.max(1, max) / 4)));
    const step = Math.max(
      1,
      [1, 2, 5, 10].find((v) => v * stepBase >= max / 4)! * stepBase,
    );
    const ceiling = Math.max(step, Math.ceil(max / step) * step);
    const timed = points
      .filter((p) => Number.isFinite(p.at))
      .sort((a, b) => a.at - b.at);
    const events = compactions
      .filter(Number.isFinite)
      .sort((a, b) => a - b)
      .flatMap((at) => {
        if (
          !timed.length ||
          at < timed[0].at ||
          at > timed[timed.length - 1].at
        )
          return [];
        const after = lowerBound(timed, at, (p) => p.at);
        const next = timed[after];
        const prev = timed[after - 1];
        const n =
          !prev || next.at === at
            ? next.n
            : prev.n +
              ((next.n - prev.n) * (at - prev.at)) / (next.at - prev.at);
        return [{ at, n, nextN: next.n }];
      });
    return { segments, step, ceiling, events };
  }, [points, compactions]);

  const geometry = useMemo(() => {
    const scale = (BOTTOM - TOP) / data.ceiling;
    const barWidth = Math.min(24, (plotWidth / span) * 0.84);
    const paths = {
      cached: "",
      uncached: "",
      remainder: "",
      unknown: "",
      zero: "",
      model: "",
      effort: "",
      compaction: "",
    };
    const rect = (left: number, bottom: number, height: number) =>
      height > 0 ? `M${left},${bottom}v${-height}h${barWidth}v${height}Z` : "";
    points.forEach((p, i) => {
      const center = x(p.n);
      const left = center - barWidth / 2;
      const part = data.segments[i];
      paths.cached += rect(left, BOTTOM, part.cached * scale);
      paths.uncached += rect(
        left,
        BOTTOM - part.cached * scale,
        part.uncached * scale,
      );
      paths.remainder += rect(
        left,
        BOTTOM - (part.cached + part.uncached) * scale,
        part.remainder * scale,
      );
      if (!part.height) {
        const marker = `M${center - Math.max(1, barWidth / 2)},${BOTTOM - 2}h${Math.max(2, barWidth)}`;
        if (part.incomplete && !known(p.input)) paths.unknown += marker;
        else paths.zero += marker;
      } else if (part.incomplete && !known(p.input)) {
        paths.unknown += `M${center},${BOTTOM - part.height * scale}v-4`;
      }
      if (i && p.model !== points[i - 1].model) paths.model += `M${center},8v9`;
      if (i && p.effort !== points[i - 1].effort)
        paths.effort += `M${center},21v9`;
    });
    data.events.forEach((event) => {
      paths.compaction += `M${x(event.n)},${TOP}V${BOTTOM}`;
    });
    return paths;
  }, [points, data, first, span, plotWidth]);

  const found =
    selectedN === null ? -1 : lowerBound(points, selectedN, (p) => p.n);
  const index =
    found >= 0 && points[found]?.n === selectedN ? found : points.length - 1;
  const selected = points[index];
  const previous = points[index - 1];
  const select = (i: number) => {
    const point = points[Math.max(0, Math.min(points.length - 1, i))];
    if (point) setSelectedN(point.n);
  };
  const inspect = (event: React.PointerEvent<SVGSVGElement>) => {
    const bounds = event.currentTarget.getBoundingClientRect();
    const local = ((event.clientX - bounds.left) / bounds.width) * width;
    const n = first - 0.5 + ((local - LEFT) / plotWidth) * span;
    const after = lowerBound(points, n, (p) => p.n);
    select(
      after > 0 &&
        (after === points.length ||
          n - points[after - 1].n <= points[after].n - n)
        ? after - 1
        : after,
    );
  };
  const ticks = Array.from(
    { length: Math.round(data.ceiling / data.step) + 1 },
    (_, i) => i * data.step,
  );
  const tickCount = Math.min(width < 400 ? 3 : 5, span);
  const xTicks = [
    ...new Set(
      Array.from({ length: tickCount }, (_, i) =>
        Math.round(first + ((last - first) * i) / Math.max(1, tickCount - 1)),
      ),
    ),
  ];
  const nearbyEvents = selected
    ? data.events.filter((event) => event.nextN === selected.n)
    : [];

  return (
    <section className="growth">
      <header className="growth-header">
        <div>
          <h3>{l.inputGrowth}</h3>
          <small>
            {l.perCall} · {l.count(points.length, "call", "calls", "çağrı")}
          </small>
        </div>
        <small>
          {l.count(
            data.events.length,
            "visible context compaction",
            "visible context compactions",
            "görünür bağlam sıkıştırma",
          )}
        </small>
      </header>
      <div className="growth-legend">
        <span>
          <i className="growth-cached" />
          {l.cachedInput}
        </span>
        <span>
          <i className="growth-uncached" />
          {l.uncached}
        </span>
        <span>
          <i className="growth-remainder" />
          {l.noSplit}
        </span>
        <span>
          <i className="growth-unknown" />
          {l.missingMeasurement}
        </span>
        <span>
          <i className="growth-compaction" />
          {l.compaction}
        </span>
        <span>
          <i className="growth-model" />
          {l.modelChange}
        </span>
        <span>
          <i className="growth-effort" />
          {l.effortChange}
        </span>
      </div>
      <div className="growth-plot" ref={plot}>
        {!selected ? (
          <p className="growth-empty">{l.emptyChart}</p>
        ) : (
          <svg
            className="growth-svg"
            viewBox={`0 0 ${width} ${HEIGHT}`}
            role="img"
            aria-label={l.chartLabel}
            onPointerMove={(event) => {
              if (event.pointerType === "mouse") inspect(event);
            }}
            onPointerDown={inspect}
          >
            {ticks.map((tick) => {
              const y = BOTTOM - (tick / data.ceiling) * (BOTTOM - TOP);
              return (
                <g key={tick}>
                  <line
                    className="growth-grid"
                    x1={LEFT}
                    x2={width - RIGHT}
                    y1={y}
                    y2={y}
                  />
                  <text x={LEFT - 8} y={y + 4} textAnchor="end">
                    {compact.format(tick)}
                  </text>
                </g>
              );
            })}
            <path className="growth-cached" d={geometry.cached} />
            <path className="growth-uncached" d={geometry.uncached} />
            <path className="growth-remainder" d={geometry.remainder} />
            <path className="growth-zero" d={geometry.zero} />
            <path className="growth-unknown" d={geometry.unknown} />
            <path className="growth-compaction" d={geometry.compaction} />
            <path className="growth-model" d={geometry.model} />
            <path className="growth-effort" d={geometry.effort} />
            <line
              className="growth-selection"
              x1={x(selected.n)}
              x2={x(selected.n)}
              y1={TOP}
              y2={BOTTOM}
            />
            <circle
              className="growth-selection-dot"
              cx={x(selected.n)}
              cy={
                BOTTOM -
                (data.segments[index].height / data.ceiling) * (BOTTOM - TOP)
              }
              r={3.5}
            />
            {xTicks.map((n) => (
              <text
                key={n}
                x={x(n)}
                y={BOTTOM + 18}
                textAnchor={
                  n === first ? "start" : n === last ? "end" : "middle"
                }
              >
                {number.format(n)}
              </text>
            ))}
            <text x={width - RIGHT} y={HEIGHT - 4} textAnchor="end">
              {l.callNumber}
            </text>
          </svg>
        )}
      </div>
      {selected && (
        <>
          <div className="growth-navigation">
            <button
              type="button"
              disabled={index === 0}
              onClick={() => select(index - 1)}
              aria-label={l.previousCall}
            >
              ‹
            </button>
            <input
              type="range"
              min={0}
              max={Math.max(0, points.length - 1)}
              step={1}
              value={index}
              onChange={(event) => select(Number(event.currentTarget.value))}
              aria-label={l.selectCall}
              aria-valuetext={l.pick(
                `Call ${number.format(selected.n)}, ${time(selected.at)}, input ${format(selected.input)}, cached input ${format(selected.cached)}, uncached input ${format(selected.uncached)}, total ${format(selected.total)}, model ${selected.model ?? l.missing}, effort ${selected.effort ?? l.missing}`,
                `Çağrı ${number.format(selected.n)}, ${time(selected.at)}, girdi ${format(selected.input)}, önbellekli ${format(selected.cached)}, önbelleksiz ${format(selected.uncached)}, toplam ${format(selected.total)}, model ${selected.model ?? l.missing}, efor ${selected.effort ?? l.missing}`,
              )}
            />
            <button
              type="button"
              disabled={index === points.length - 1}
              onClick={() => select(index + 1)}
              aria-label={l.nextCall}
            >
              ›
            </button>
          </div>
          <div className="growth-inspection">
            <div className="growth-detail-heading">
              <strong>
                {l.call} #{number.format(selected.n)}
              </strong>
              <small>{time(selected.at)}</small>
            </div>
            <dl>
              <div>
                <dt>{l.input}</dt>
                <dd>{format(selected.input)}</dd>
              </div>
              <div>
                <dt>{l.cachedInput}</dt>
                <dd>{format(selected.cached)}</dd>
              </div>
              <div>
                <dt>{l.uncached}</dt>
                <dd>{format(selected.uncached)}</dd>
              </div>
              <div>
                <dt>{l.total}</dt>
                <dd>{format(selected.total)}</dd>
              </div>
              <div>
                <dt>{l.model}</dt>
                <dd>{selected.model ?? l.missing}</dd>
                {previous && previous.model !== selected.model && (
                  <small>
                    {l.previous} {previous.model ?? l.missing}
                  </small>
                )}
              </div>
              <div>
                <dt>{l.effort}</dt>
                <dd>{selected.effort ?? l.missing}</dd>
                {previous && previous.effort !== selected.effort && (
                  <small>
                    {l.previous} {previous.effort ?? l.missing}
                  </small>
                )}
              </div>
            </dl>
            {nearbyEvents.length > 0 && (
              <p className="growth-event-detail">
                {l.compaction} ·{" "}
                {nearbyEvents.map((event) => time(event.at)).join(" · ")}
              </p>
            )}
          </div>
          <small className="growth-hint">{l.chartHelp}</small>
        </>
      )}
    </section>
  );
}
