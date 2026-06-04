import { useEffect, useState } from "react";
import { glApi } from "@/api/endpoints";
import { EmptyState, ErrorBox, money, PageHeader, Spinner } from "@/components/ui";
import type { GLEntry } from "@/types";

export default function GLPage() {
  const [entries, setEntries] = useState<GLEntry[]>([]);
  const [trial, setTrial] = useState<{ gl_account: string; debit: number; credit: number; balance: number }[]>([]);
  const [tab, setTab] = useState<"entries" | "trial">("trial");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([glApi.entries({ limit: 200 }), glApi.trialBalance()])
      .then(([e, t]) => { setEntries(e); setTrial(t); })
      .catch((err) => setError(String(err?.message || err)))
      .finally(() => setLoading(false));
  }, []);

  const totalD = trial.reduce((s, t) => s + Number(t.debit || 0), 0);
  const totalC = trial.reduce((s, t) => s + Number(t.credit || 0), 0);

  return (
    <div>
      <PageHeader
        title="General Ledger"
        subtitle="Double-entry accounting view (BSEG / F-02 / AC-DOCA)"
      />
      {error && <ErrorBox message={error} />}

      <div className="card">
        <div className="border-b px-2 flex">
          <button onClick={() => setTab("trial")}
                  className={`px-4 py-2 text-sm font-semibold ${tab === "trial" ? "border-b-2 border-sap-blue text-sap-blue" : "text-gray-500"}`}>
            Trial Balance
          </button>
          <button onClick={() => setTab("entries")}
                  className={`px-4 py-2 text-sm font-semibold ${tab === "entries" ? "border-b-2 border-sap-blue text-sap-blue" : "text-gray-500"}`}>
            GL Entries ({entries.length})
          </button>
        </div>

        {loading ? <Spinner /> : tab === "trial" ? (
          trial.length === 0 ? <EmptyState title="No GL postings yet" /> : (
            <>
              <div className="table-wrap">
                <table className="table">
                  <thead>
                    <tr>
                      <th>GL Account</th>
                      <th className="text-right">Debit</th>
                      <th className="text-right">Credit</th>
                      <th className="text-right">Balance</th>
                    </tr>
                  </thead>
                  <tbody>
                    {trial.map((t) => (
                      <tr key={t.gl_account} className="hover:bg-gray-50">
                        <td className="font-mono">{t.gl_account}</td>
                        <td className="text-right">{money(t.debit)}</td>
                        <td className="text-right">{money(t.credit)}</td>
                        <td className={`text-right font-semibold ${Number(t.balance) < 0 ? "text-red-600" : ""}`}>
                          {money(t.balance)}
                        </td>
                      </tr>
                    ))}
                    <tr className="bg-gray-100 font-bold">
                      <td>TOTAL</td>
                      <td className="text-right">{money(totalD)}</td>
                      <td className="text-right">{money(totalC)}</td>
                      <td className="text-right">{money(totalD - totalC)}</td>
                    </tr>
                  </tbody>
                </table>
              </div>
              <div className="p-3 text-xs text-gray-500 border-t">
                {Math.abs(totalD - totalC) < 0.01
                  ? "✅ Trial balance is BALANCED (debit = credit)"
                  : `❌ Trial balance is UNBALANCED by ${money(Math.abs(totalD - totalC))}`}
              </div>
            </>
          )
        ) : entries.length === 0 ? <EmptyState title="No GL entries" /> : (
          <div className="table-wrap max-h-[70vh] overflow-y-auto">
            <table className="table">
              <thead>
                <tr>
                  <th>Doc #</th><th>Date</th><th>Account</th><th>Cost Ctr</th>
                  <th className="text-right">Debit</th><th className="text-right">Credit</th>
                  <th>Reference</th><th>Text</th>
                </tr>
              </thead>
              <tbody>
                {entries.map((e) => (
                  <tr key={e.id} className="hover:bg-gray-50">
                    <td className="font-mono text-xs">{e.document_number}</td>
                    <td>{e.posting_date}</td>
                    <td className="font-mono">{e.gl_account}</td>
                    <td className="text-xs">{e.cost_center_id || "—"}</td>
                    <td className="text-right">{Number(e.debit_amount) > 0 ? money(e.debit_amount) : ""}</td>
                    <td className="text-right">{Number(e.credit_amount) > 0 ? money(e.credit_amount) : ""}</td>
                    <td className="text-xs">{e.reference_document_type} #{e.reference_document_id}</td>
                    <td className="text-xs text-gray-600">{e.text || "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
