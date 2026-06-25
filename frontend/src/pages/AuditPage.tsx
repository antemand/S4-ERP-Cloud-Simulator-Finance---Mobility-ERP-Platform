import { useEffect, useState } from "react";
import { auditApi } from "@/api/endpoints";
import { EmptyState, ErrorBox, PageHeader, Spinner } from "@/components/ui";
import type { AuditLog, DomainEvent } from "@/types";

export default function AuditPage() {
  const [logs, setLogs] = useState<AuditLog[]>([]);
  const [events, setEvents] = useState<DomainEvent[]>([]);
  const [tab, setTab] = useState<"events" | "logs">("events");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = () => {
    setLoading(true);
    Promise.all([auditApi.events(200), auditApi.logs({ limit: 200 })])
      .then(([e, l]) => { setEvents(e); setLogs(l); })
      .catch((err) => setError(String(err?.message || err)))
      .finally(() => setLoading(false));
  };
  useEffect(() => { load(); }, []);

  return (
    <div>
      <PageHeader
        title="Audit & Events"
        subtitle="Application log (SLG1) + Domain event stream (Enterprise Event Mesh)"
      />
      {error && <ErrorBox message={error} />}

      <div className="card mb-4">
        <div className="border-b px-2 flex">
          <button
            onClick={() => setTab("events")}
            className={`px-4 py-2 text-sm font-semibold ${tab === "events" ? "border-b-2 border-sap-blue text-sap-blue" : "text-gray-500"}`}
          >
            Domain Events ({events.length})
          </button>
          <button
            onClick={() => setTab("logs")}
            className={`px-4 py-2 text-sm font-semibold ${tab === "logs" ? "border-b-2 border-sap-blue text-sap-blue" : "text-gray-500"}`}
          >
            Audit Log ({logs.length})
          </button>
          <button onClick={load} className="ml-auto px-3 text-xs text-sap-blue">Refresh</button>
        </div>

        {loading ? <Spinner /> : tab === "events" ? (
          events.length === 0 ? <EmptyState title="No events yet" /> : (
            <div className="p-3 space-y-2 max-h-[70vh] overflow-y-auto">
              {events.map((e) => (
                <div key={e.event_id} className="border rounded p-2 text-xs">
                  <div className="flex items-center gap-2">
                    <span className="badge-blue">{e.event_type}</span>
                    <span className="badge-gray">{e.aggregate_type}</span>
                    <span className="text-gray-500">by {e.actor}</span>
                    <span className="text-gray-400 ml-auto">{new Date(e.occurred_at).toLocaleString()}</span>
                  </div>
                  <pre className="text-[10px] bg-gray-50 p-2 rounded mt-1 overflow-x-auto">
                    {JSON.stringify(e.payload, null, 2)}
                  </pre>
                </div>
              ))}
            </div>
          )
        ) : logs.length === 0 ? <EmptyState title="No audit entries" /> : (
          <div className="table-wrap max-h-[70vh] overflow-y-auto">
            <table className="table">
              <thead>
                <tr><th>Timestamp</th><th>Actor</th><th>Event</th><th>Action</th><th>Aggregate</th><th>Description</th></tr>
              </thead>
              <tbody>
                {logs.map((l) => (
                  <tr key={l.id} className="hover:bg-gray-50">
                    <td className="text-xs">{new Date(l.timestamp).toLocaleString()}</td>
                    <td className="text-xs">{l.actor}</td>
                    <td><span className="badge-blue">{l.event_type}</span></td>
                    <td className="text-xs">{l.action}</td>
                    <td className="text-xs">{l.aggregate_type} {l.aggregate_id ? `#${l.aggregate_id}` : ""}</td>
                    <td className="text-xs text-gray-600">{l.description || "—"}</td>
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
