import { useEffect, useState } from "react";
import { subscriptionApi } from "@/api/endpoints";
import { EmptyState, ErrorBox, money, PageHeader, Spinner, StatusBadge } from "@/components/ui";
import type { Subscription } from "@/types";

export default function SubscriptionsPage() {
  const [items, setItems] = useState<Subscription[]>([]);
  const [loading, setLoading] = useState(true);
  const [status, setStatus] = useState<string>("");
  const [error, setError] = useState("");

  const load = () => {
    setLoading(true);
    subscriptionApi
      .list({ status: status || undefined, limit: 200 })
      .then(setItems)
      .catch((e) => setError(String(e?.message || e)))
      .finally(() => setLoading(false));
  };
  useEffect(load, [status]);

  return (
    <div>
      <PageHeader
        title="Subscriptions"
        subtitle="Vehicle leasing subscriptions (FINN-inspired all-inclusive model)"
      />
      <div className="card p-3 mb-4 flex items-center gap-3">
        <select className="input max-w-[200px]" value={status} onChange={(e) => setStatus(e.target.value)}>
          <option value="">All statuses</option>
          <option>CREATED</option><option>ACTIVE</option>
          <option>PAUSED</option><option>TERMINATED</option><option>EXPIRED</option>
        </select>
        <span className="text-xs text-gray-500">{items.length} subscriptions</span>
      </div>
      {error && <ErrorBox message={error} />}
      {loading ? <Spinner /> : items.length === 0 ? <EmptyState title="No subscriptions" /> : (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          {items.map((s) => (
            <div key={s.id} className="card p-4">
              <div className="flex items-center justify-between mb-2">
                <div>
                  <div className="font-mono text-xs text-gray-500">{s.subscription_number}</div>
                  <div className="font-bold">Customer #{s.customer_id}</div>
                </div>
                <StatusBadge status={s.status} />
              </div>
              <div className="grid grid-cols-2 gap-2 text-sm">
                <div><span className="label">Vehicle</span>{s.vehicle_id ? `#${s.vehicle_id}` : "—"}</div>
                <div><span className="label">Plan</span>{s.plan_type}</div>
                <div><span className="label">Rate</span>{money(s.monthly_rate)}</div>
                <div><span className="label">km/mo</span>{s.included_km_per_month}</div>
                <div className="col-span-2"><span className="label">Term</span>{s.start_date} → {s.end_date}</div>
              </div>
              {s.billing_cycles && s.billing_cycles.length > 0 && (
                <div className="mt-3 pt-3 border-t">
                  <div className="text-xs text-gray-500 mb-1">Billing cycles: {s.billing_cycles.length}</div>
                  <div className="text-xs">
                    {s.billing_cycles.slice(0, 3).map((bc) => (
                      <div key={bc.id} className="flex justify-between">
                        <span>#{bc.cycle_number} {bc.period_start}</span>
                        <span className="font-semibold">{money(bc.total_amount)}</span>
                      </div>
                    ))}
                    {s.billing_cycles.length > 3 && <div className="text-gray-400">+{s.billing_cycles.length - 3} more…</div>}
                  </div>
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
