import { useEffect, useState } from "react";
import { getCatalogue, getStores } from "../api/catalogue";
import type { Product, StoreRow } from "../types";

export function useCatalogue() {
  const [catalogue, setCatalogue] = useState<Product[]>([]);
  const [stores, setStores] = useState<StoreRow[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getCatalogue()
      .then(setCatalogue)
      .catch((e) =>
        setError(`Backend unreachable (${e}). Start it: cd backend && uvicorn app.main:app --port 8000`));
    getStores().then(setStores).catch(() => {});
  }, []);

  return { catalogue, stores, error, setError };
}
