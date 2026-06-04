import { useEffect } from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import { useAuthStore } from "@/store/auth";
import LoginPage from "@/pages/LoginPage";
import Layout from "@/components/Layout";
import DashboardPage from "@/pages/DashboardPage";
import InvoicesPage from "@/pages/InvoicesPage";
import PaymentsPage from "@/pages/PaymentsPage";
import CustomersPage from "@/pages/CustomersPage";
import CostCentersPage from "@/pages/CostCentersPage";
import SubscriptionsPage from "@/pages/SubscriptionsPage";
import VehiclesPage from "@/pages/VehiclesPage";
import CopilotPage from "@/pages/CopilotPage";
import AuditPage from "@/pages/AuditPage";
import GLPage from "@/pages/GLPage";

export default function App() {
  const { token, fetchMe } = useAuthStore();

  useEffect(() => {
    if (token) fetchMe();
  }, [token, fetchMe]);

  if (!token) {
    return (
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route path="*" element={<Navigate to="/login" replace />} />
      </Routes>
    );
  }

  return (
    <Layout>
      <Routes>
        <Route path="/" element={<DashboardPage />} />
        <Route path="/invoices" element={<InvoicesPage />} />
        <Route path="/payments" element={<PaymentsPage />} />
        <Route path="/customers" element={<CustomersPage />} />
        <Route path="/cost-centers" element={<CostCentersPage />} />
        <Route path="/subscriptions" element={<SubscriptionsPage />} />
        <Route path="/vehicles" element={<VehiclesPage />} />
        <Route path="/general-ledger" element={<GLPage />} />
        <Route path="/copilot" element={<CopilotPage />} />
        <Route path="/audit" element={<AuditPage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </Layout>
  );
}
