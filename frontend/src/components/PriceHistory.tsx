import { useEffect, useMemo, useState } from "react";
import { inr } from "../lib/format";
import type { HistorySeries } from "../types";

const W = 640;
const H = 200;
const PAD = { left: 56, right: 12, top: 12, bottom: 28 };

function fmtDate(iso: string) {
  const d = new Date(iso.includes("Z") || iso.includes("+") ? iso : iso + "Z");
  return d.toLocaleDateString("en-IN", { day: "numeric", month: "short" });
}

/**
 * Minimal inline-SVG price-history chart for one store at a time.
 * Keeps the page clean: one line, min/max labels, first/last dates.
 */
export function PriceHistory({ series, defaultStore }: { series: HistorySeries[]; defaultStore?: string }) {
  const stores = useMemo(
    () => Array.from(new Set(series.map((s) => s.store))), [series]);
  const [store, setStore] = useState("");

  useEffect(() => {
    if (stores.length && !stores.includes(store)) {
      setStore(stores.includes(defaultStore ?? "") ? (defaultStore as string) : stores[0]);
    }
  }, [stores, defaultStore]);

  const chosen = series.find((s) => s.store === store) ?? series[0];
  const points = (chosen?.points ?? []).filter((p) => p.price != null);

  const chart = useMemo(() => {
    if (points.length === 0) return null;
    const times = points.map((p) => new Date(p.observed_at).getTime());
    const prices = points.map((p) => p.price as number);
    let min = Math.min(...prices);
    let max = Math.max(...prices);
    if (min === max) { min -= 1000; max += 1000; }
    const pad = (max - min) * 0.08;
    min -= pad; max += pad;
    const t0 = Math.min(...times);
    const t1 = Math.max(...times);
    const xy = points.map((p) => {
      const t = new Date(p.observed_at).getTime();
      const x = t1 === t0 ? W / 2 : PAD.left + ((t - t0) / (t1 - t0)) * (W - PAD.left - PAD.right);
      const y = PAD.top + (1 - ((p.price as number) - min) / (max - min)) * (H - PAD.top - PAD.bottom);
      return { x, y, p };
    });
    return { xy, min, max, first: points[0], last: points[points.length - 1] };
  }, [points]);

  return (
    <section className="history">
      <div className="history-head">
        <h2>Price history</h2>
        {stores.length > 1 && (
          <select value={store} onChange={(e) => setStore(e.target.value)} aria-label="History store">
            {stores.map((s) => <option key={s} value={s}>{s}</option>)}
          </select>
        )}
      </div>
      {!chart ? (
        <p className="hint">No recorded price history yet for this selection.</p>
      ) : (
        <svg viewBox={`0 0 ${W} ${H}`} className="chart" role="img"
             aria-label={`Price history for ${chosen.store}`}>
          <line x1={PAD.left} y1={PAD.top} x2={W - PAD.right} y2={PAD.top} stroke="#ececf1" />
          <line x1={PAD.left} y1={H - PAD.bottom} x2={W - PAD.right} y2={H - PAD.bottom} stroke="#ececf1" />
          <text x={PAD.left - 6} y={PAD.top + 4} textAnchor="end" className="axis">{inr(Math.round(chart.max))}</text>
          <text x={PAD.left - 6} y={H - PAD.bottom + 4} textAnchor="end" className="axis">{inr(Math.round(chart.min))}</text>
          <text x={PAD.left} y={H - 6} className="axis">{fmtDate(chart.first.observed_at)}</text>
          <text x={W - PAD.right} y={H - 6} textAnchor="end" className="axis">{fmtDate(chart.last.observed_at)}</text>
          <polyline fill="none" stroke="#157347" strokeWidth="2"
                    points={chart.xy.map((d) => `${d.x},${d.y}`).join(" ")} />
          {chart.xy.map((d, i) => (
            <circle key={i} cx={d.x} cy={d.y} r="3" fill="#157347">
              <title>{`${fmtDate(d.p.observed_at)} — ${inr(d.p.price)}`}</title>
            </circle>
          ))}
        </svg>
      )}
      {chart && (
        <p className="hint">
          {chosen.store}{chosen.colour ? ` · ${chosen.colour}` : ""} — now {inr(chart.last.price)}
          {" · "}{points.length} recorded {points.length === 1 ? "price" : "prices"}
        </p>
      )}
    </section>
  );
}
