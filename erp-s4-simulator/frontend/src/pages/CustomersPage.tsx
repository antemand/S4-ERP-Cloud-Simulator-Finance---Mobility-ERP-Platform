import { useEffect, useState } from "react";
import { customerApi } from "@/api/endpoints";
import { EmptyState, ErrorBox, money, PageHeader, Spinner, StatusBadge } from "@/components/ui";
import type { Customer } from "@/types";

export default function CustomersPage() {
  const [items, setItems] = useState<Customer[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [error, setError] = useState("");

  const load = () => {
    setLoading(true);
    customerApi
      .list({ search: search || undefined, limit: 200 })
      .then(setItems)
      .catch((e) => setError(String(e?.message || e)))
      .finally(() => setLoading(false));
  };
  useEffect(load, [search]);

  return (
    <div>
      <PageHeader title="Customers" subtitle="Business Partner / Customer master (KNA1 / BP)" />
      <div className="card p-3 mb-4">
        <input className="input max-w-md" placeholder="Search by name, customer #, email, city…"
               value={search} onChange={(e) => setSearch(e.target.value)} />
      </div>
      {error && <ErrorBox message={error} />}
      {loading ? <Spinner /> : items.length === 0 ? <EmptyState title="No customers" /> : (
        <div className="card">
          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th>Customer #</th><th>Name</th><th>City</th><th>Country</th>
                  <th>Industry</th><th>Segment</th><th>Terms</th>
                  <th className="text-right">Credit Limit</th><th>Status</th>
                </tr>
              </thead>
              <tbody>
                {items.map((c) => (
                  <tr key={c.id} className="hover:bg-gray-50">
                    <td className="font-mono text-xs">{c.customer_number}</td>
                    <td className="font-semibold">{c.name}</td>
                    <td>{c.city || "—"}</td>
                    <td>{c.country}</td>
                    <td>{c.industry || "—"}</td>
                    <td><span className="badge-blue">{c.customer_segment}</span></td>
                    <td className="text-xs">{c.payment_terms}</td>
                    <td className="text-right">{money(c.credit_limit)}</td>
                    <td><StatusBadge status={c.status} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
