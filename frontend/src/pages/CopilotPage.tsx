import { useRef, useState } from "react";
import toast from "react-hot-toast";
import { Bot, Send, Sparkles } from "lucide-react";
import { copilotApi } from "@/api/endpoints";
import { ErrorBox, PageHeader } from "@/components/ui";
import type { CopilotResponse } from "@/types";

const EXAMPLES = [
  "Why did revenue drop last month?",
  "Show overdue invoices",
  "Which cost centers are overspending?",
  "What is the forecast for the next quarter?",
  "Top 5 customers by revenue",
  "Are there any anomalies in recent invoices?",
  "What is the trial balance?",
];

interface Message {
  role: "user" | "assistant";
  text: string;
  data?: CopilotResponse;
}

export default function CopilotPage() {
  const [messages, setMessages] = useState<Message[]>([
    {
      role: "assistant",
      text: "👋 Hi! I'm your ERP Copilot. Ask me anything about your finance, mobility, customers, or KPIs.",
    },
  ]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const endRef = useRef<HTMLDivElement>(null);

  const ask = async (q: string) => {
    if (!q.trim()) return;
    setError("");
    setInput("");
    setMessages((m) => [...m, { role: "user", text: q }]);
    setLoading(true);
    try {
      const resp = await copilotApi.ask(q);
      setMessages((m) => [...m, { role: "assistant", text: resp.insight, data: resp }]);
    } catch (e) {
      setError(String(e));
      toast.error("Copilot error");
    } finally {
      setLoading(false);
      setTimeout(() => endRef.current?.scrollIntoView({ behavior: "smooth" }), 100);
    }
  };

  return (
    <div>
      <PageHeader
        title="AI Copilot"
        subtitle="Natural language → SQL → business insight (READ-ONLY, schema-scoped)"
        action={
          <span className="inline-flex items-center gap-2 text-xs px-3 py-1.5 bg-sap-blue text-white rounded">
            <Sparkles size={14} /> Joule-style
          </span>
        }
      />

      {error && <ErrorBox message={error} />}

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-4 mb-4">
        <div className="lg:col-span-1 card p-4">
          <h3 className="font-semibold text-sm mb-2">Try asking…</h3>
          <div className="space-y-2">
            {EXAMPLES.map((e) => (
              <button
                key={e}
                onClick={() => ask(e)}
                className="w-full text-left text-xs px-2 py-1.5 bg-gray-50 hover:bg-gray-100 rounded border"
              >
                {e}
              </button>
            ))}
          </div>
        </div>

        <div className="lg:col-span-3 card flex flex-col" style={{ height: "calc(100vh - 240px)" }}>
          <div className="flex-1 overflow-y-auto p-4 space-y-3">
            {messages.map((m, i) => (
              <div key={i} className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}>
                <div className={`max-w-3xl rounded-lg p-3 text-sm ${m.role === "user" ? "bg-sap-blue text-white" : "bg-gray-100 text-gray-900"}`}>
                  {m.role === "assistant" && (
                    <div className="flex items-center gap-2 mb-1 font-semibold">
                      <Bot size={14} className="text-sap-blue" /> Copilot
                    </div>
                  )}
                  <div className="whitespace-pre-wrap">{m.text}</div>
                  {m.data && (
                    <details className="mt-3 text-xs">
                      <summary className="cursor-pointer text-gray-500 hover:text-gray-700">
                        Show technical details
                      </summary>
                      <div className="mt-2 space-y-2">
                        <div>
                          <span className="badge-blue">Intent: {m.data.intent}</span>
                          <span className={`badge ml-2 ${m.data.guardrails.ok ? "badge-green" : "badge-red"}`}>
                            Guardrails: {m.data.guardrails.ok ? "OK" : m.data.guardrails.reason}
                          </span>
                          <span className="badge-gray ml-2">{m.data.row_count} rows</span>
                        </div>
                        {m.data.sql && (
                          <pre className="bg-sap-darker text-green-300 p-2 rounded text-[11px] overflow-x-auto whitespace-pre-wrap">
                            {m.data.sql}
                          </pre>
                        )}
                        {m.data.rows && m.data.rows.length > 0 && (
                          <div className="bg-white border rounded p-2 max-h-60 overflow-auto">
                            <table className="text-[11px] w-full">
                              <thead>
                                <tr>{Object.keys(m.data.rows[0]).map((k) => <th key={k} className="text-left px-2 py-1 border-b">{k}</th>)}</tr>
                              </thead>
                              <tbody>
                                {m.data.rows.slice(0, 10).map((r, j) => (
                                  <tr key={j}>
                                    {Object.values(r).map((v, k) => (
                                      <td key={k} className="px-2 py-1 border-b">
                                        {typeof v === "number" ? Number(v).toLocaleString() : String(v ?? "—")}
                                      </td>
                                    ))}
                                  </tr>
                                ))}
                              </tbody>
                            </table>
                          </div>
                        )}
                      </div>
                    </details>
                  )}
                </div>
              </div>
            ))}
            {loading && (
              <div className="flex justify-start">
                <div className="bg-gray-100 rounded-lg p-3 text-sm">
                  <div className="flex items-center gap-2">
                    <div className="animate-spin h-3 w-3 border-2 border-sap-blue border-t-transparent rounded-full" />
                    <span>Copilot is thinking…</span>
                  </div>
                </div>
              </div>
            )}
            <div ref={endRef} />
          </div>

          <form
            onSubmit={(e) => { e.preventDefault(); ask(input); }}
            className="border-t p-3 flex items-center gap-2"
          >
            <input
              className="input flex-1"
              placeholder="Ask a question about your ERP data…"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              disabled={loading}
            />
            <button type="submit" disabled={loading || !input.trim()} className="btn-primary">
              <Send size={14} /> Ask
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}
