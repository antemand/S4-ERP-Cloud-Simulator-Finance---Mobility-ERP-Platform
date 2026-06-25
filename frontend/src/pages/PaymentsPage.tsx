import { useEffect, useState } from "react";
import { paymentApi } from "@/api/endpoints";
import {
  EmptyState, ErrorBox, money, PageHeader, Spinner, StatusBadge,
} from "@/components/ui";
import type { Payment } from "@/types";

export default function PaymentsPage() {
  const [items, setItems] = useState<Payment[]>([]);
  const [loading, setLoading] = useState(true);
  const [status, setStatus] = useState<string>("");
  const [error, setError] = useState<string>("");

  const load = () => {
    setLoading(true);
    paymentApi
      .list({ status: status || undefined, limit: 200 })
      .then(setItems)
      .catch((e) => setError(String(e?.message || e)))
      .finally(() => setLoading(false));
  };
  useEffect(load, [status]);

  return (
    <div>
      <PageHeader title="Payments" subtitle="Incoming payments & invoice clearing (F-28 simulation)" />
      <div className="card p-3 mb-4 flex items-center gap-3">
        <select className="input max-w-[200px]" value={status} onChange={(e) => setStatus(e.target.value)}>
          <option value="">All statuses</option>
          <option>RECEIVED</option><option>MATCHED</option>
          <option>PARTIALLY_MATCHED</option><option>UNMATCHED</option>
        </select>
        <span className="text-xs text-gray-500">{items.length} payments</span>
      </div>
      {error && <ErrorBox message={error} />}
      {loading ? <Spinner /> : items.length === 0 ? <EmptyState title="No payments" /> : (
        <div className="card">
          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th>Payment #</th><th>Date</th><th>Customer</th>
                  <th>Method</th><th className="text-right">Amount</th>
                  <th>Allocations</th><th>Status</th>
                </tr>
              </thead>
              <tbody>
                {items.map((p) => (
                  <tr key={p.id} className="hover:bg-gray-50">
                    <td className="font-mono text-xs">{p.payment_number}</td>
                    <td>{p.payment_date}</td>
                    <td>#{p.customer_id}</td>
                    <td>{p.payment_method}</td>
                    <td className="text-right font-semibold">{money(p.amount, p.currency)}</td>
                    <td className="text-xs">
                      {p.allocations.length === 0
                        ? <span className="text-gray-400">unallocated</span>
                        : p.allocations.map((a) => `Inv#${a.invoice_id} (${money(a.allocated_amount)})`).join(", ")}
                    </td>
                    <td><StatusBadge status={p.status} /></td>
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
