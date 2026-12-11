import { fmtTime } from "../lib/format";
import type { StoreRow } from "../types";

export function StoreStatusTable({ stores }: { stores: StoreRow[] }) {
  return (
    <table>
      <thead><tr><th>Store</th><th>Acquisition method</th><th>Automation works</th>
        <th>Last successful retrieval</th><th>Last error</th></tr></thead>
      <tbody>
        {stores.map((s) => (
          <tr key={s.id}><td>{s.name}</td><td>{s.acquisition_method ?? "—"}</td>
            <td>{s.automation_works == null ? "Unknown" : s.automation_works ? "Yes" : "No"}</td>
            <td>{fmtTime(s.last_success_at)}</td><td>{s.last_error ?? "—"}</td></tr>
        ))}
      </tbody>
    </table>
  );
}
