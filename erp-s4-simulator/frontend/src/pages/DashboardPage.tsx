import { useEffect, useState } from "react";
import {
  LineChart,
  Line,
  BarChart,
  Bar,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  Legend,
} from "recharts";
import { TrendingUp, AlertTriangle, Users, Car, Wallet, Banknote } from "lucide-react";
import { analyticsApi } from "@/api/endpoints";
import { money, PageHeader, pct, Spinner } from "@/components/ui";
import type {
  CostCenter,
  Customer,
  HeadlineKPI,
  RevenuePoint,
  Vehicle,
} from "@/types";

const COLORS = ["#0070f3", "#188918", "#f0ab00", "#bb0000", "#7858ff", "#1d2d3e"];

export default function DashboardPage() {
  const [kpi, setKpi] = useState<HeadlineKPI | null>(null);
  const [rev, setRev] = useState<RevenuePoint[]>([]);
  const [cc, setCC] = useState<CostCenter[]>([]);
  const [top, setTop] = useState<{ name: string; revenue: number }[]>([]);
  const [vehicles, setVehicles] = useState<Vehicle[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      analyticsApi.headline(),
      analyticsApi.revenueTimeseries(12),
      analyticsApi.costCenterUtilization(),
      analyticsApi.topCustomers(5),
      fetch("/odata/vehicles?limit=200", { headers: { Authorization: `Bearer ${localStorage.getItem("erp-s4-auth") ? JSON.parse(localStorage.getItem("erp-s4-auth")!).state.token : ""}` } }).then((r) => r.json()),
    ])
      .then(([k, r, c, t, v]) => {
        setKpi(k);
        setRev(r);
        setCC(c);
        setTop(t);
        setVehicles(v);
      })
      .finally(() => setLoading(false));
  }, []);

  if (loading || !kpi) return <Spinner />;

  const vehiclePie = ["AVAILABLE", "ASSIGNED", "MAINTENANCE", "RETIRED"].map((st) => ({
    name: st,
    value: vehicles.filter((v) => v.status === st).length,
  })).filter((x) => x.value > 0);

  return (
    <div>
      <PageHeader
        title="Executive Dashboard"
        subtitle="Real-time KPIs across Finance & Mobility"
      />

      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4 mb-6">
        <Stat icon={<TrendingUp size={20} className="text-sap-blue" />} label="Total Revenue" value={money(kpi.total_revenue)} accent="text-sap-blue" />
        <Stat icon={<Wallet size={20} className="text-sap-green" />} label="MRR" value={money(kpi.mrr)} sublabel={`${kpi.active_subscriptions} subs`} />
        <Stat icon={<Banknote size={20} className="text-sap-gold" />} label="Outstanding" value={money(kpi.outstanding_receivables)} />
        <Stat icon={<AlertTriangle size={20} className="text-sap-red" />} label="Overdue" value={kpi.overdue_invoices} sublabel={money(kpi.overdue_amount)} accent="text-sap-red" />
        <Stat icon={<Users size={20} />} label="Active Customers" value={kpi.active_customers} />
        <Stat icon={<Car size={20} />} label="Fleet" value={`${kpi.vehicles_assigned}/${kpi.vehicles_total}`} sublabel="assigned/total" />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4 mb-6">
        <div className="card p-4 lg:col-span-2">
          <h3 className="font-semibold text-gray-800 mb-3">Revenue trend (12 months)</h3>
          <div className="h-72">
            <ResponsiveContainer>
              <AreaChart data={rev}>
                <defs>
                  <linearGradient id="g1" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#0070f3" stopOpacity={0.4} />
                    <stop offset="95%" stopColor="#0070f3" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#eee" />
                <XAxis dataKey="month" />
                <YAxis tickFormatter={(v) => `${(v / 1000).toFixed(0)}k`} />
                <Tooltip formatter={(v: number) => money(v)} />
                <Area type="monotone" dataKey="revenue" stroke="#0070f3" fill="url(#g1)" strokeWidth={2} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card p-4">
          <h3 className="font-semibold text-gray-800 mb-3">Fleet status</h3>
          <div className="h-72">
            <ResponsiveContainer>
              <PieChart>
                <Pie data={vehiclePie} dataKey="value" nameKey="name" innerRadius={50} outerRadius={80}>
                  {vehiclePie.map((_, i) => <Cell key={i} fill={COLORS[i % COLORS.length]} />)}
                </Pie>
                <Tooltip />
                <Legend />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="card p-4">
          <h3 className="font-semibold text-gray-800 mb-3">Cost center utilization</h3>
          <div className="h-72">
            <ResponsiveContainer>
              <BarChart data={cc.slice(0, 8)} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis type="number" domain={[0, 100]} tickFormatter={(v) => `${v}%`} />
                <YAxis type="category" dataKey="name" width={150} />
                <Tooltip formatter={(v: number) => `${v.toFixed(1)}%`} />
                <Bar dataKey="utilization_pct" fill="#0070f3" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card p-4">
          <h3 className="font-semibold text-gray-800 mb-3">Top customers by revenue</h3>
          <div className="h-72">
            <ResponsiveContainer>
              <BarChart data={top}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="name" tick={{ fontSize: 10 }} angle={-15} textAnchor="end" height={70} />
                <YAxis tickFormatter={(v) => `${(v / 1000).toFixed(0)}k`} />
                <Tooltip formatter={(v: number) => money(v)} />
                <Bar dataKey="revenue" fill="#188918" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
    </div>
  );
}

function Stat({
  icon, label, value, sublabel, accent,
}: {
  icon: React.ReactNode; label: string; value: string | number; sublabel?: string; accent?: string;
}) {
  return (
    <div className="stat-card">
      <div className="flex items-center justify-between mb-1">
        <div className="text-xs text-gray-500 uppercase tracking-wide">{label}</div>
        {icon}
      </div>
      <div className={`text-2xl font-bold ${accent || "text-gray-900"}`}>{value}</div>
      {sublabel && <div className="text-xs text-gray-500 mt-0.5">{sublabel}</div>}
    </div>
  );
}
