import { ReactNode } from "react";
import { NavLink, useNavigate } from "react-router-dom";
import {
  LayoutDashboard,
  FileText,
  Banknote,
  Users,
  Building2,
  Car,
  CalendarRange,
  Bot,
  ScrollText,
  BookOpen,
  LogOut,
} from "lucide-react";
import { useAuthStore } from "@/store/auth";

interface Props {
  children: ReactNode;
}

export default function Layout({ children }: Props) {
  const { user, logout } = useAuthStore();
  const navigate = useNavigate();

  const nav = [
    { to: "/", label: "Dashboard", icon: LayoutDashboard },
    { to: "/invoices", label: "Invoices", icon: FileText },
    { to: "/payments", label: "Payments", icon: Banknote },
    { to: "/customers", label: "Customers", icon: Users },
    { to: "/cost-centers", label: "Cost Centers", icon: Building2 },
    { to: "/subscriptions", label: "Subscriptions", icon: CalendarRange },
    { to: "/vehicles", label: "Vehicles", icon: Car },
    { to: "/general-ledger", label: "General Ledger", icon: BookOpen },
    { to: "/copilot", label: "AI Copilot", icon: Bot },
    { to: "/audit", label: "Audit & Events", icon: ScrollText },
  ];

  return (
    <div className="flex h-full">
      <aside className="w-64 bg-sap-darker text-white flex flex-col">
        <div className="px-5 py-5 border-b border-sap-dark flex items-center gap-3">
          <div className="w-9 h-9 bg-sap-blue rounded flex items-center justify-center font-bold text-sm">
            S/4
          </div>
          <div>
            <div className="text-sm font-bold">ERP Cloud</div>
            <div className="text-[10px] text-gray-400">Finance & Mobility</div>
          </div>
        </div>

        <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
          {nav.map((n) => (
            <NavLink
              key={n.to}
              to={n.to}
              end={n.to === "/"}
              className={({ isActive }) => `nav-link ${isActive ? "active" : ""}`}
            >
              <n.icon size={18} />
              <span>{n.label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="p-3 border-t border-sap-dark">
          <div className="flex items-center justify-between mb-2">
            <div className="text-xs">
              <div className="font-semibold text-white">{user?.full_name || "—"}</div>
              <div className="text-gray-400 text-[10px]">{user?.email}</div>
            </div>
            <span className="badge-blue text-[10px]">{user?.role}</span>
          </div>
          <button
            onClick={() => {
              logout();
              navigate("/login");
            }}
            className="w-full btn-secondary !text-xs !py-1 justify-center"
          >
            <LogOut size={14} /> Logout
          </button>
        </div>
      </aside>

      <main className="flex-1 overflow-y-auto bg-gray-50">
        <div className="p-6 max-w-[1600px] mx-auto">{children}</div>
      </main>
    </div>
  );
}
