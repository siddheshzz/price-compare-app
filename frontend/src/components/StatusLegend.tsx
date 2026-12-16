/** What the labels in the price table mean. */
export function StatusLegend() {
  return (
    <details className="legend">
      <summary>What do the labels mean?</summary>
      <dl>
        <dt><span className="lowest-badge">Lowest</span></dt>
        <dd>The cheapest confirmed price right now.</dd>
        <dt><span className="tag tag-accepted tag-stale">Stale</span></dt>
        <dd>Confirmed, but last checked over 12 hours ago — it may have changed. Prices older than 48 hours are hidden.</dd>
        <dt><span className="tag tag-flagged">Not confirmed</span></dt>
        <dd>We found a price but something looks off (a big jump, no seller, above MRP). Check the store before buying.</dd>
        <dt><span className="tag tag-out_of_stock">Out of stock</span></dt>
        <dd>The store lists the phone but can't sell it right now.</dd>
        <dt><span className="tag tag-unavailable">Price not shown</span></dt>
        <dd>The store page had no price — usually out of stock, “coming soon” or “notify me”.</dd>
        <dt><span className="tag tag-rejected">Wrong listing</span></dt>
        <dd>The page turned out to be a different item (another model, an accessory, refurbished).</dd>
      </dl>
    </details>
  );
}
