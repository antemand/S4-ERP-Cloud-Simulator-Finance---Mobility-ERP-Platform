import { useEffect, useState } from "react";
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell } from "recharts";
import { costCenterApi } from "@/api/endpoints";
import { EmptyState, ErrorBox, money, PageHeader, pct, Spinner, StatusBadge } from "@/components/ui";
import type { CostCenter } from "@/types";

export default function CostCentersPage() {
  const [items, setItems] = useState<CostCenter[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    costCenterApi.list({ limit: 200 })
      .then(setItems)
      .catch((e) => setError(String(e?.message || e)))
      .finally(() => setLoading(false));
  }, []);

  const chart = items.map((c) => {
    const budget = Number(c.annual_budget);
    const consumed = Number(c.consumed_budget);
    return {
      name: c.name,
      utilization_pct: budget ? (consumed / budget) * 100 : 0,
      overspent: consumed > budget,
    };
  });

  return (
    <div>
      <PageHeader title="Cost Centers" subtitle="Master data + budget consumption (KOSTL / CSKS)" />
      {error && <ErrorBox message={error} />}
      {loading ? <Spinner /> : items.length === 0 ? <EmptyState title="No cost centers" /> : (
        <>
          <div className="card p-4 mb-4">
            <h3 className="font-semibold mb-3">Budget utilization</h3>
            <div className="h-72">
              <ResponsiveContainer>
                <BarChart data={chart}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="name" tick={{ fontSize: 10 }} angle={-15} textAnchor="end" height={70} />
                  <YAxis tickFormatter={(v) => `${v.toFixed(0)}%`} />
                  <Tooltip formatter={(v: number) => `${v.toFixed(1)}%`} />
                  <Bar dataKey="utilization_pct">
                    {chart.map((c, i) => (
                      <Cell key={i} fill={c.overspent ? "#bb0000" : c.utilization_pct > 80 ? "#f0ab00" : "#0070f3"} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
          <div className="card">
            <div className="table-wrap">
              <table className="table">
                <thead>
                  <tr>
                    <th>Code</th><th>Name</th><th>Department</th><th>Responsible</th>
                    <th className="text-right">Annual Budget</th><th className="text-right">Consumed</th>
                    <th className="text-right">Remaining</th>
                    <th>Utilization</th><th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {items.map((c) => {
                    const b = Number(c.annual_budget);
                    const u = Number(c.consumed_budget);
                    const up = b ? (u / b) * 100 : 0;
                    return (
                      <tr key={c.id} className="hover:bg-gray-50">
                        <td className="font-mono text-xs">{c.cost_center_code}</td>
                        <td className="font-semibold">{c.name}</td>
                        <td>{c.department || "—"}</td>
                        <td>{c.responsible_person || "—"}</td>
                        <td className="text-right">{money(b, c.currency)}</td>
                        <td className="text-right">{money(u, c.currency)}</td>
                        <td className="text-right">{money(b - u, c.currency)}</td>
                        <td>
                          <span className={u > b ? "badge-red" : up > 80 ? "badge-yellow" : "badge-green"}>
                            {pct(up)}
                          </span>
                        </td>
                        <td><StatusBadge status={c.status} /></td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
