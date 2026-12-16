import { useEffect, useMemo, useRef, useState } from "react";
import { ReadingStatus } from "../lib/constants";
import { inr, parseIso, shortDate } from "../lib/format";
import type { HistorySeries } from "../types";

// Validated categorical palette (fixed order, colour follows the store, never
// its rank); the dark set is the same hues stepped for the dark surface.
const PALETTE = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"];
const PALETTE_DARK = ["#338ced", "#e76624", "#00a888", "#d28e05", "#e24d8b", "#0aac23", "#9887ef", "#eb6263"];
const OTHER = "#8a8a8a";
const W = 560;
const H = 270;
const TOP = 14;
const BOTTOM = 30;
const LEFT = 66;

interface Point { t: number; price: number }
interface Line { store: string; color: string; points: Point[]; lastT: number }

/** One line per store: at each check, the store's lowest confirmed price across
 * its listings (colours of the same phone), held until the next change. */
function buildLines(series: HistorySeries[], palette: string[]): Line[] {
  const stores = Array.from(new Set(series.map((s) => s.store))).sort();
  return stores.map((store, i) => {
    const events: { t: number; key: number; price: number }[] = [];
    series.forEach((s, key) => {
      if (s.store !== store) return;
      for (const p of s.points) {
        if (p.price != null && p.status === ReadingStatus.ACCEPTED) {
          events.push({ t: parseIso(p.observed_at).getTime(), key, price: p.price });
        }
      }
    });
    events.sort((a, b) => a.t - b.t);
    const latest = new Map<number, number>();
    const points: Point[] = [];
    for (const e of events) {
      latest.set(e.key, e.price);
      const price = Math.min(...Array.from(latest.values()));
      const prev = points[points.length - 1];
      if (prev && prev.t === e.t) prev.price = price;
      else if (!prev || prev.price !== price) points.push({ t: e.t, price });
    }
    // Lines stop at the store's last confirmed check: a later "no price" check
    // must not look like the old price still holds.
    const lastT = events.length ? events[events.length - 1].t : 0;
    return { store, color: i < palette.length ? palette[i] : OTHER, points, lastT };
  }).filter((l) => l.points.length > 0);
}

function niceTicks(min: number, max: number, count = 4): number[] {
  const span = Math.max(max - min, 1);
  const raw = span / count;
  const mag = 10 ** Math.floor(Math.log10(raw));
  const step = [1, 2, 2.5, 5, 10].map((m) => m * mag).find((s) => s >= raw) ?? raw;
  const ticks = [];
  for (let v = Math.ceil(min / step) * step; v <= max + 1e-6; v += step) ticks.push(v);
  return ticks;
}

const priceAt = (line: Line, t: number) => {
  if (t > line.lastT) return null;
  let p: number | null = null;
  for (const pt of line.points) { if (pt.t <= t) p = pt.price; else break; }
  return p;
};

const compactInr = (n: number) =>
  n >= 100000 ? `₹${(n / 100000).toFixed(n % 100000 === 0 ? 0 : 2)}L` : `₹${Math.round(n / 1000)}k`;

export function PriceHistory({ series, dark = false }: { series: HistorySeries[]; dark?: boolean }) {
  const lines = useMemo(() => buildLines(series, dark ? PALETTE_DARK : PALETTE), [series, dark]);
  const [hidden, setHidden] = useState<Set<string>>(new Set());
  const [hover, setHover] = useState<number | null>(null); // index into times
  const svgRef = useRef<SVGSVGElement>(null);
  const storeKey = lines.map((l) => l.store).join("|");
  useEffect(() => { setHidden(new Set()); setHover(null); }, [storeKey]);

  const visible = lines.filter((l) => !hidden.has(l.store));
  const labelled = visible.length <= 4; // direct labels at line ends
  const right = labelled ? 112 : 16;
  const plotW = W - LEFT - right;
  const plotH = H - TOP - BOTTOM;

  const times = Array.from(new Set(visible.flatMap((l) => [...l.points.map((p) => p.t), l.lastT])))
    .sort((a, b) => a - b);
  const prices = visible.flatMap((l) => l.points.map((p) => p.price));
  if (lines.length === 0) {
    return (
      <section className="history">
        <h2>Price history</h2>
        <p className="empty">No confirmed prices to chart yet.</p>
      </section>
    );
  }

  let t0 = times[0] ?? Date.now();
  let t1 = times[times.length - 1] ?? Date.now();
  if (t1 - t0 < 36e5) { t0 -= 12 * 36e5; t1 += 12 * 36e5; } // a single check still gets a visible span
  const lo = prices.length ? Math.min(...prices) : 0;
  const hi = prices.length ? Math.max(...prices) : 1;
  const pad = Math.max((hi - lo) * 0.08, hi * 0.01);
  const ticks = niceTicks(lo - pad, hi + pad);
  const yMin = Math.min(lo - pad, ticks[0]);
  const yMax = Math.max(hi + pad, ticks[ticks.length - 1]);
  const x = (t: number) => LEFT + ((t - t0) / (t1 - t0)) * plotW;
  const y = (p: number) => TOP + (1 - (p - yMin) / (yMax - yMin)) * plotH;

  const path = (l: Line) => {
    const [first, ...rest] = l.points;
    let d = `M${x(first.t).toFixed(1)},${y(first.price).toFixed(1)}`;
    for (const p of rest) d += `H${x(p.t).toFixed(1)}V${y(p.price).toFixed(1)}`;
    return `${d}H${x(l.lastT).toFixed(1)}`;
  };

  const xTicks = Array.from({ length: 5 }, (_, i) => t0 + ((t1 - t0) * i) / 4)
    .filter((t, i, all) => i === 0 || shortDate(t) !== shortDate(all[i - 1]));

  // Direct end labels, nudged apart so they never overlap.
  const ends = visible
    .map((l) => ({ l, y: y(l.points[l.points.length - 1].price), x: x(l.lastT) }))
    .sort((a, b) => a.y - b.y);
  for (let i = 1; i < ends.length; i++) ends[i].y = Math.max(ends[i].y, ends[i - 1].y + 15);

  const hoverT = hover != null ? times[hover] : null;
  const readout = hoverT == null ? [] : visible
    .map((l) => ({ l, price: priceAt(l, hoverT) }))
    .filter((r): r is { l: Line; price: number } => r.price != null)
    .sort((a, b) => a.price - b.price);

  function onMove(e: React.PointerEvent<SVGSVGElement>) {
    const rect = svgRef.current?.getBoundingClientRect();
    if (!rect || times.length === 0) return;
    const t = t0 + (((e.clientX - rect.left) / rect.width) * W - LEFT) / plotW * (t1 - t0);
    let best = 0;
    times.forEach((tt, i) => { if (Math.abs(tt - t) < Math.abs(times[best] - t)) best = i; });
    setHover(best);
  }

  function onKey(e: React.KeyboardEvent) {
    if (!times.length) return;
    if (e.key === "ArrowRight") { e.preventDefault(); setHover((h) => Math.min((h ?? -1) + 1, times.length - 1)); }
    if (e.key === "ArrowLeft") { e.preventDefault(); setHover((h) => Math.max((h ?? times.length) - 1, 0)); }
    if (e.key === "Escape") setHover(null);
  }

  const tipLeft = hoverT != null && x(hoverT) > LEFT + plotW / 2;

  return (
    <section className="history" aria-labelledby="history-title">
      <div className="history-head">
        <h2 id="history-title">Price history</h2>
        <span className="hint">Steps down when a store cuts its price</span>
      </div>
      <div className="store-checks" role="group" aria-label="Stores shown on the chart">
        {lines.map((l) => {
          const on = !hidden.has(l.store);
          return (
            <label key={l.store} className={`chip${on ? " on" : ""}`}>
              <input type="checkbox" checked={on} onChange={() => setHidden((cur) => {
                const next = new Set(cur);
                if (next.has(l.store)) next.delete(l.store); else next.add(l.store);
                return next;
              })} />
              <svg width="14" height="4" aria-hidden="true"><line x1="0" y1="2" x2="14" y2="2" stroke={l.color} strokeWidth="3" strokeLinecap="round" /></svg>
              {l.store}
            </label>
          );
        })}
      </div>
      <div className="chart-wrap">
        <svg ref={svgRef} className="chart" viewBox={`0 0 ${W} ${H}`} role="img" tabIndex={0}
             aria-label="Price history by store. Use left and right arrow keys to read prices on each date."
             onPointerMove={onMove} onPointerLeave={() => setHover(null)} onKeyDown={onKey}
             onBlur={() => setHover(null)}>
          {ticks.map((v) => (
            <g key={v}>
              <line x1={LEFT} x2={LEFT + plotW} y1={y(v)} y2={y(v)} className="grid" />
              <text x={LEFT - 8} y={y(v)} className="axis" textAnchor="end" dominantBaseline="middle">{compactInr(v)}</text>
            </g>
          ))}
          {xTicks.map((t) => (
            <text key={t} x={x(t)} y={H - 10} className="axis" textAnchor="middle">{shortDate(t)}</text>
          ))}
          {visible.map((l) => (
            <g key={l.store}>
              <path d={path(l)} fill="none" stroke={l.color} strokeWidth="2" strokeLinejoin="round" />
              {l.points.map((p) => (
                <circle key={p.t} cx={x(p.t)} cy={y(p.price)} r="4" fill={l.color} style={{ stroke: "var(--surface)" }} strokeWidth="2" />
              ))}
            </g>
          ))}
          {labelled && ends.map(({ l, y: ly }) => (
            <g key={l.store}>
              <line x1={LEFT + plotW + 4} x2={LEFT + plotW + 14} y1={ly} y2={ly} stroke={l.color} strokeWidth="2" strokeLinecap="round" strokeDasharray={l.lastT < t1 ? "2 3" : undefined} />
              <text x={LEFT + plotW + 18} y={ly} className="end-label" dominantBaseline="middle">{l.store}</text>
            </g>
          ))}
          {hoverT != null && (
            <line x1={x(hoverT)} x2={x(hoverT)} y1={TOP} y2={TOP + plotH} className="crosshair" />
          )}
        </svg>
        {hoverT != null && readout.length > 0 && (
          <div className="chart-tip" role="status"
               style={{ left: `${(x(hoverT) / W) * 100}%`, transform: tipLeft ? "translateX(calc(-100% - 10px))" : "translateX(10px)" }}>
            <div className="tip-date">{shortDate(hoverT)}</div>
            {readout.map(({ l, price }) => (
              <div key={l.store} className="tip-row">
                <svg width="12" height="4" aria-hidden="true"><line x1="0" y1="2" x2="12" y2="2" stroke={l.color} strokeWidth="3" strokeLinecap="round" /></svg>
                <strong>{inr(price)}</strong> <span>{l.store}</span>
              </div>
            ))}
          </div>
        )}
      </div>
      <table className="change-table">
        <caption className="sr-only">Price change per store</caption>
        <thead><tr><th>Store</th><th>First seen</th><th>Last confirmed</th><th className="price-col">Change</th></tr></thead>
        <tbody>
          {[...lines].sort((a, b) => a.points[a.points.length - 1].price - b.points[b.points.length - 1].price).map((l) => {
            const first = l.points[0];
            const last = l.points[l.points.length - 1];
            const diff = last.price - first.price;
            const pct = first.price ? (diff / first.price) * 100 : 0;
            return (
              <tr key={l.store}>
                <td><svg width="12" height="4" aria-hidden="true"><line x1="0" y1="2" x2="12" y2="2" stroke={l.color} strokeWidth="3" strokeLinecap="round" /></svg> {l.store}</td>
                <td>{inr(first.price)} <span className="hint">{shortDate(first.t)}</span></td>
                <td>{inr(last.price)} <span className="hint">{shortDate(l.lastT)}</span></td>
                <td className={`price-col ${diff < 0 ? "down" : diff > 0 ? "up" : ""}`}>
                  {diff === 0 ? "No change" : `${diff < 0 ? "▼" : "▲"} ${inr(Math.abs(diff))} (${Math.abs(pct).toFixed(1)}%)`}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </section>
  );
}
