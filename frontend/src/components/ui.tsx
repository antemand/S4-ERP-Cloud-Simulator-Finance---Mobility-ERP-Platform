// Reusable utility components
import { ReactNode } from "react";

export function PageHeader({
  title,
  subtitle,
  action,
}: {
  title: string;
  subtitle?: string;
  action?: ReactNode;
}) {
  return (
    <div className="flex items-end justify-between mb-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">{title}</h1>
        {subtitle && <p className="text-sm text-gray-500 mt-1">{subtitle}</p>}
      </div>
      {action}
    </div>
  );
}

export function StatusBadge({ status }: { status: string }) {
  const cls: Record<string, string> = {
    PAID: "badge-green",
    CLEARED: "badge-green",
    ACTIVE: "badge-green",
    AVAILABLE: "badge-green",
    MATCHED: "badge-green",
    OPEN: "badge-yellow",
    PARTIAL: "badge-yellow",
    PARTIALLY_PAID: "badge-yellow",
    PARTIALLY_MATCHED: "badge-yellow",
    POSTED: "badge-blue",
    CREATED: "badge-blue",
    DRAFT: "badge-gray",
    OVERDUE: "badge-red",
    CANCELLED: "badge-red",
    REVERSED: "badge-red",
    BLOCKED: "badge-red",
    TERMINATED: "badge-red",
    ASSIGNED: "badge-blue",
    EXPIRED: "badge-red",
    PLANNED: "badge-gray",
    INVOICED: "badge-blue",
    CLOSED: "badge-green",
  };
  return <span className={cls[status] || "badge-gray"}>{status}</span>;
}

export function Spinner() {
  return (
    <div className="flex items-center justify-center py-12">
      <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-sap-blue" />
    </div>
  );
}

export function EmptyState({ title, hint }: { title: string; hint?: string }) {
  return (
    <div className="text-center py-12 text-gray-500">
      <div className="text-3xl mb-2">📭</div>
      <div className="font-medium">{title}</div>
      {hint && <div className="text-sm mt-1">{hint}</div>}
    </div>
  );
}

export function ErrorBox({ message }: { message: string }) {
  return (
    <div className="bg-red-50 border border-red-200 text-red-800 px-4 py-3 rounded text-sm">
      ⚠️ {message}
    </div>
  );
}

export function money(v: number | string | undefined | null, currency = "€") {
  const n = Number(v || 0);
  if (Number.isNaN(n)) return "—";
  return `${currency}${n.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
}

export function pct(v: number | string | undefined | null) {
  const n = Number(v || 0);
  if (Number.isNaN(n)) return "—";
  return `${n.toFixed(1)}%`;
}
