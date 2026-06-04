import { useEffect, useState } from "react";
import toast from "react-hot-toast";
import { FileText, X } from "lucide-react";
import { invoiceApi } from "@/api/endpoints";
import {
  EmptyState, ErrorBox, money, PageHeader, Spinner, StatusBadge,
} from "@/components/ui";
import type { Invoice } from "@/types";

export default function InvoicesPage() {
  const [items, setItems] = useState<Invoice[]>([]);
  const [loading, setLoading] = useState(true);
  const [status, setStatus] = useState<string>("");
  const [search, setSearch] = useState("");
  const [selected, setSelected] = useState<Invoice | null>(null);
  const [error, setError] = useState<string>("");

  const load = () => {
    setLoading(true);
    invoiceApi
      .list({ status: status || undefined, search: search || undefined, limit: 200 })
      .then(setItems)
      .catch((e) => setError(String(e?.message || e)))
      .finally(() => setLoading(false));
  };

  useEffect(load, [status, search]);

  const post = async (id: number) => {
    try {
      await invoiceApi.post(id);
      toast.success("Invoice posted (GL entry created)");
      load();
    } catch (e) { toast.error(String(e)); }
  };

  return (
    <div>
      <PageHeader title="Invoices" subtitle="Billing documents (VBRK / VBRP) - AR & GL automatic" />
      <div className="card p-3 mb-4 flex items-center gap-3 flex-wrap">
        <input className="input max-w-xs" placeholder="Search invoice # / notes…"
               value={search} onChange={(e) => setSearch(e.target.value)} />
        <select className="input max-w-[180px]" value={status} onChange={(e) => setStatus(e.target.value)}>
          <option value="">All statuses</option>
          <option>DRAFT</option><option>POSTED</option><option>PARTIALLY_PAID</option>
          <option>PAID</option><option>OVERDUE</option><option>CANCELLED</option>
        </select>
        <span className="text-xs text-gray-500">{items.length} invoices</span>
      </div>
      {error && <ErrorBox message={error} />}
      {loading ? <Spinner /> : items.length === 0 ? <EmptyState title="No invoices found" /> : (
        <div className="card">
          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th>Invoice #</th><th>Customer</th><th>Date</th><th>Due</th>
                  <th className="text-right">Net</th><th className="text-right">Tax</th>
                  <th className="text-right">Gross</th><th className="text-right">Outstanding</th>
                  <th>Status</th><th>Payment</th><th></th>
                </tr>
              </thead>
              <tbody>
                {items.map((i) => (
                  <tr key={i.id} className="hover:bg-gray-50">
                    <td className="font-mono text-xs">{i.invoice_number}</td>
                    <td>#{i.customer_id}</td>
                    <td>{i.invoice_date}</td>
                    <td>{i.due_date}</td>
                    <td className="text-right">{money(i.net_amount)}</td>
                    <td className="text-right">{money(i.tax_amount)}</td>
                    <td className="text-right font-semibold">{money(i.gross_amount)}</td>
                    <td className="text-right text-red-600">{money(i.outstanding_amount)}</td>
                    <td><StatusBadge status={i.status} /></td>
                    <td><StatusBadge status={i.payment_status} /></td>
                    <td className="text-right">
                      <button className="btn-secondary !py-1 !px-2 !text-xs mr-1" onClick={() => setSelected(i)}>View</button>
                      {i.status === "DRAFT" && (
                        <button className="btn-primary !py-1 !px-2 !text-xs" onClick={() => post(i.id)}>Post</button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
      {selected && <InvoiceDetailModal invoice={selected} onClose={() => setSelected(null)} />}
    </div>
  );
}

function InvoiceDetailModal({ invoice, onClose }: { invoice: Invoice; onClose: () => void }) {
  return (
    <div className="fixed inset-0 bg-black/40 flex items-center justify-center p-4 z-50">
      <div className="bg-white rounded-lg max-w-3xl w-full max-h-[85vh] overflow-y-auto shadow-2xl">
        <div className="flex items-center justify-between p-4 border-b">
          <div className="flex items-center gap-2">
            <FileText size={20} className="text-sap-blue" />
            <div>
              <div className="font-bold">{invoice.invoice_number}</div>
              <div className="text-xs text-gray-500">{invoice.invoice_date} • {invoice.status}</div>
            </div>
          </div>
          <button onClick={onClose} className="text-gray-400 hover:text-gray-700"><X /></button>
        </div>
        <div className="p-4 grid grid-cols-2 gap-4 text-sm">
          <div><span className="label">Customer</span>#{invoice.customer_id}</div>
          <div><span className="label">Currency</span>{invoice.currency}</div>
          <div><span className="label">Invoice date</span>{invoice.invoice_date}</div>
          <div><span className="label">Due date</span>{invoice.due_date}</div>
          <div><span className="label">Net</span>{money(invoice.net_amount)}</div>
          <div><span className="label">Tax</span>{money(invoice.tax_amount)}</div>
          <div className="col-span-2"><span className="label">Gross</span><b>{money(invoice.gross_amount)}</b></div>
          {invoice.notes && <div className="col-span-2 text-gray-600"><span className="label">Notes</span>{invoice.notes}</div>}
        </div>
        <div className="p-4 border-t">
          <h3 className="font-semibold text-sm mb-2">Line items</h3>
          <table className="table">
            <thead><tr><th>#</th><th>Description</th><th>Qty</th><th>Unit price</th><th>Tax %</th><th className="text-right">Net</th><th className="text-right">Tax</th></tr></thead>
            <tbody>
              {invoice.items.map((it) => (
                <tr key={it.id}>
                  <td>{it.line_number}</td>
                  <td>{it.description}</td>
                  <td>{it.quantity} {it.unit}</td>
                  <td className="text-right">{money(it.unit_price)}</td>
                  <td className="text-right">{it.tax_rate}%</td>
                  <td className="text-right">{money(it.net_amount)}</td>
                  <td className="text-right">{money(it.tax_amount)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
