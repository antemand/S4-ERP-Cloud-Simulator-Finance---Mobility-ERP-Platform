import { useState } from "react";
import { useNavigate } from "react-router-dom";
import toast from "react-hot-toast";
import { useAuthStore } from "@/store/auth";

export default function LoginPage() {
  const navigate = useNavigate();
  const { login, loading, error } = useAuthStore();
  const [email, setEmail] = useState("admin@erp.local");
  const [password, setPassword] = useState("Admin123!");

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await login(email, password);
      toast.success("Welcome back!");
      navigate("/");
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Login failed";
      toast.error(msg);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-sap-darker to-sap-dark p-4">
      <div className="w-full max-w-md">
        <div className="text-center mb-8">
          <div className="inline-flex items-center gap-3">
            <div className="w-12 h-12 bg-sap-blue rounded flex items-center justify-center text-white font-bold">
              S/4
            </div>
            <div className="text-left">
              <div className="text-2xl font-bold text-white">ERP Cloud</div>
              <div className="text-xs text-gray-400">Finance & Mobility Platform</div>
            </div>
          </div>
        </div>

        <div className="bg-white rounded-lg shadow-2xl p-8">
          <h2 className="text-xl font-bold mb-1">Sign in</h2>
          <p className="text-sm text-gray-500 mb-6">Use your enterprise credentials</p>

          <form onSubmit={onSubmit} className="space-y-4">
            <div>
              <label className="label">Email</label>
              <input
                type="email"
                className="input"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
              />
            </div>
            <div>
              <label className="label">Password</label>
              <input
                type="password"
                className="input"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
              />
            </div>
            {error && (
              <div className="text-sm text-red-600 bg-red-50 border border-red-200 rounded px-3 py-2">
                {error}
              </div>
            )}
            <button
              type="submit"
              disabled={loading}
              className="btn-primary w-full justify-center !py-2.5"
            >
              {loading ? "Signing in..." : "Sign In"}
            </button>
          </form>

          <div className="mt-6 pt-6 border-t text-xs text-gray-500">
            <div className="font-semibold mb-2">Demo accounts:</div>
            <div>Admin: <code>admin@erp.local</code> / <code>Admin123!</code></div>
            <div>Analyst: <code>analyst@erp.local</code> / <code>Analyst123!</code></div>
            <div>Viewer: <code>viewer@erp.local</code> / <code>Viewer123!</code></div>
          </div>
        </div>
      </div>
    </div>
  );
}
