import { useState } from "react";
import { faviconUrl } from "../lib/storeIcon";

/** Store favicon (from its website), falling back to the store's initial. */
export function StoreIcon({ store, website }: { store: string; website?: string | null }) {
  const [failed, setFailed] = useState(false);
  const url = faviconUrl(website);
  if (!url || failed) {
    return <span className="store-icon fallback" aria-hidden="true">{store.charAt(0)}</span>;
  }
  return (
    <img className="store-icon" src={url} alt="" width={16} height={16} loading="lazy"
         referrerPolicy="no-referrer" onError={() => setFailed(true)} />
  );
}
