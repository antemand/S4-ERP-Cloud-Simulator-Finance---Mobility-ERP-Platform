import { useEffect, useState } from "react";
import { vehicleApi } from "@/api/endpoints";
import { EmptyState, ErrorBox, money, PageHeader, Spinner, StatusBadge } from "@/components/ui";
import type { Vehicle } from "@/types";

export default function VehiclesPage() {
  const [items, setItems] = useState<Vehicle[]>([]);
  const [loading, setLoading] = useState(true);
  const [status, setStatus] = useState<string>("");
  const [search, setSearch] = useState("");
  const [error, setError] = useState("");

  const load = () => {
    setLoading(true);
    vehicleApi
      .list({ status: status || undefined, search: search || undefined, limit: 200 })
      .then(setItems)
      .catch((e) => setError(String(e?.message || e)))
      .finally(() => setLoading(false));
  };
  useEffect(load, [status, search]);

  return (
    <div>
      <PageHeader title="Vehicles" subtitle="Fleet / vehicle master (EQUI simulation)" />
      <div className="card p-3 mb-4 flex items-center gap-3 flex-wrap">
        <input className="input max-w-xs" placeholder="Search make/model/VIN/plate…"
               value={search} onChange={(e) => setSearch(e.target.value)} />
        <select className="input max-w-[180px]" value={status} onChange={(e) => setStatus(e.target.value)}>
          <option value="">All statuses</option>
          <option>AVAILABLE</option><option>ASSIGNED</option>
          <option>MAINTENANCE</option><option>RETIRED</option>
        </select>
        <span className="text-xs text-gray-500">{items.length} vehicles</span>
      </div>
      {error && <ErrorBox message={error} />}
      {loading ? <Spinner /> : items.length === 0 ? <EmptyState title="No vehicles" /> : (
        <div className="card">
          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th>Plate</th><th>Make / Model</th><th>Year</th><th>Segment</th>
                  <th>Fuel</th><th className="text-right">Odometer</th>
                  <th className="text-right">Value</th><th>Location</th><th>Status</th>
                </tr>
              </thead>
              <tbody>
                {items.map((v) => (
                  <tr key={v.id} className="hover:bg-gray-50">
                    <td className="font-mono text-xs">{v.license_plate}</td>
                    <td className="font-semibold">{v.make} {v.model}</td>
                    <td>{v.model_year}</td>
                    <td><span className="badge-gray">{v.segment}</span></td>
                    <td className="text-xs">{v.fuel_type}</td>
                    <td className="text-right">{v.odometer_km.toLocaleString()} km</td>
                    <td className="text-right">{money(v.current_value)}</td>
                    <td>{v.home_location || "—"}</td>
                    <td><StatusBadge status={v.status} /></td>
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
