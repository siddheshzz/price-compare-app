import { useEffect, useState } from "react";
import { getCatalogue } from "../api/catalogue";
import type { Product } from "../types";

export function useCatalogue() {
  const [catalogue, setCatalogue] = useState<Product[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getCatalogue()
      .then(setCatalogue)
      .catch((e) =>
        setError(
          `Backend unreachable (${e}). Start the stack with: docker compose up -d — ` +
            `or locally: cd backend && uvicorn app.main:app --port 8000`,
        ));
  }, []);

  return { catalogue, error };
}
