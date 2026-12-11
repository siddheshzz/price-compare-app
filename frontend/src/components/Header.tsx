export type Page = "compare" | "community" | "stores";

const TABS: { id: Page; label: string }[] = [
  { id: "compare", label: "Compare" },
  { id: "community", label: "Community" },
  { id: "stores", label: "Store status" },
];

export function Header({ page, onNavigate }: { page: Page; onNavigate: (p: Page) => void }) {
  return (
    <header>
      <h1>Smartphone Price Comparison <span className="poc">POC · India</span></h1>
      <nav>
        {TABS.map((t) => (
          <button key={t.id} className={page === t.id ? "active" : ""}
                  onClick={() => onNavigate(t.id)}>{t.label}</button>
        ))}
      </nav>
    </header>
  );
}
