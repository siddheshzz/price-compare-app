import { useEffect, useMemo, useState } from "react";
import { inr } from "../lib/format";
import type { HistorySeries } from "../types";

const W = 640;
const H = 200;
const PAD = { left: 56, right: 12, top: 12, bottom: 28 };
const LINE_COLOURS = ["#157347", "#0969da", "#b35c00", "#8250df", "#cf222e", "#0f766e", "#854d0e", "#be185d"];

function fmtDate(iso: string) {
  const d = new Date(iso.includes("Z") || iso.includes("+") ? iso : iso + "Z");
  return d.toLocaleDateString("en-IN", { day: "numeric", month: "short" });
}

interface Rep {
  store: string;
  series: HistorySeries;
  colour: string; // assigned line colour
}

function latestPrice(s: HistorySeries): number | null {
  const pts = s.points.filter((p) => p.price != null);
  return pts.length ? (pts[pts.length - 1].price as number) : null;
}

/**
 * Price-history chart comparing several stores at once.
 * Tick/untick store checkboxes to overlay their price lines on one chart.
 * One representative series per store (its lowest-priced colour listing).
 */
export function PriceHistory({ series, defaultStore }: { series: HistorySeries[]; defaultStore?: string }) {
  const reps = useMemo<Rep[]>(() => {
    const byStore = new Map<string, HistorySeries>();
    for (const s of series) {
      const cur = byStore.get(s.store);
      const curPrice = cur ? latestPrice(cur) : null;
      const price = latestPrice(s);
      if (!cur || (price != null && (curPrice == null || price < curPrice))) {
        byStore.set(s.store, s);
      }
    }
    return Array.from(byStore.entries()).map(([store, s], i) => ({
      store,
      series: s,
      colour: LINE_COLOURS[i % LINE_COLOURS.length],
    }));
  }, [series]);

  const [selected, setSelected] = useState<Set<string>>(new Set());
  useEffect(() => {
    const initial = reps.some((r) => r.store === defaultStore) ? defaultStore : reps[0]?.store;
    setSelected(new Set(initial ? [initial] : []));
    // Reset selection whenever the underlying data set changes (phone/colour).
  }, [reps]);

  const toggle = (store: string) =>
    setSelected((prev) => {
      const next = new Set(prev);
      if (next.has(store)) next.delete(store);
      else next.add(store);
      return next;
    });

  const shown = reps.filter((r) => selected.has(r.store));
  const allPoints = shown.flatMap((r) =>
    r.series.points.filter((p) => p.price != null).map((p) => ({
      t: new Date(p.observed_at).getTime(),
      price: p.price as number,
      at: p.observed_at,
      store: r.store,
      colour: r.colour,
    })));
  const chart = useMemo(() => {
    if (!allPoints.length) return null;
    let min = Math.min(...allPoints.map((p) => p.price));
    let max = Math.max(...allPoints.map((p) => p.price));
    if (min === max) { min -= 1000; max += 1000; }
    const pad = (max - min) * 0.08;
    min -= pad; max += pad;
    const t0 = Math.min(...allPoints.map((p) => p.t));
    const t1 = Math.max(...allPoints.map((p) => p.t));
    const xy = (t: number, price: number) => ({
      x: t1 === t0 ? W / 2 : PAD.left + ((t - t0) / (t1 - t0)) * (W - PAD.left - PAD.right),
      y: PAD.top + (1 - (price - min) / (max - min)) * (H - PAD.top - PAD.bottom),
    });
    const first = allPoints.reduce((a, b) => (a.t < b.t ? a : b));
    const last = allPoints.reduce((a, b) => (a.t > b.t ? a : b));
    return { xy, min, max, first, last };
  }, [shown.map((r) => r.store).join(","), series]);

  return (
    <section className="history">
      <h2>Price history</h2>
      {reps.length === 0 ? (
        <p className="hint">No recorded price history yet for this selection.</p>
      ) : (
        <>
          <div className="store-checks">
            {reps.map((r) => (
              <label key={r.store} className={selected.has(r.store) ? "chip on" : "chip"}>
                <input
                  type="checkbox"
                  checked={selected.has(r.store)}
                  onChange={() => toggle(r.store)}
                />
                <span className="swatch" style={{ background: r.colour }} />
                {r.store}
              </label>
            ))}
          </div>
          {!chart ? (
            <p className="hint">Tick at least one store to see its history.</p>
          ) : (
            <svg viewBox={`0 0 ${W} ${H}`} className="chart" role="img" aria-label="Price history comparison chart">
              <line x1={PAD.left} y1={PAD.top} x2={W - PAD.right} y2={PAD.top} stroke="#ececf1" />
              <line x1={PAD.left} y1={H - PAD.bottom} x2={W - PAD.right} y2={H - PAD.bottom} stroke="#ececf1" />
              <text x={PAD.left - 6} y={PAD.top + 4} textAnchor="end" className="axis">{inr(Math.round(chart.max))}</text>
              <text x={PAD.left - 6} y={H - PAD.bottom + 4} textAnchor="end" className="axis">{inr(Math.round(chart.min))}</text>
              <text x={PAD.left} y={H - 6} className="axis">{fmtDate(chart.first.at)}</text>
              <text x={W - PAD.right} y={H - 6} textAnchor="end" className="axis">{fmtDate(chart.last.at)}</text>
              {shown.map((r) => {
                const pts = r.series.points.filter((p) => p.price != null);
                return (
                  <g key={r.store}>
                    <polyline
                      fill="none" stroke={r.colour} strokeWidth="2"
                      points={pts.map((p) => {
                        const { x, y } = chart.xy(new Date(p.observed_at).getTime(), p.price as number);
                        return `${x},${y}`;
                      }).join(" ")}
                    />
                    {pts.map((p, i) => {
                      const { x, y } = chart.xy(new Date(p.observed_at).getTime(), p.price as number);
                      return (
                        <circle key={i} cx={x} cy={y} r="3" fill={r.colour}>
                          <title>{`${r.store} — ${fmtDate(p.observed_at)} — ${inr(p.price)}`}</title>
                        </circle>
                      );
                    })}
                  </g>
                );
              })}
            </svg>
          )}
          {selected.size > 0 && (
            <p className="hint">
              {shown.map((r) => `${r.store} ${inr(latestPrice(r.series))}`).join("  ·  ")}
            </p>
          )}
        </>
      )}
    </section>
  );
}
