import { getAiStatus } from "@/lib/api";

export default async function SettingsPage() {
  const aiStatus = await getAiStatus().catch(() => null);

  const settings = [
    { label: "Frontend URL", value: "http://localhost:3000" },
    { label: "Backend API", value: process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000" },
    { label: "Local database", value: "SQLite" },
    { label: "Production frontend", value: "Vercel" },
    { label: "Production backend", value: "Render" },
    { label: "Production database", value: "PostgreSQL" }
  ];

  return (
    <div className="px-4 py-5 sm:px-6 lg:px-8">
      <div className="mb-6 border-b border-line pb-5">
        <p className="text-sm font-medium text-slate-500">Application Settings</p>
        <h2 className="mt-1 text-2xl font-semibold text-ink">Settings</h2>
      </div>

      <section className="grid gap-4 xl:grid-cols-3">
        {settings.map((setting) => (
          <div className="rounded-lg border border-line bg-white p-4" key={setting.label}>
            <p className="text-sm font-medium text-slate-500">{setting.label}</p>
            <p className="mt-2 break-words text-base font-semibold text-ink">{setting.value}</p>
          </div>
        ))}
      </section>

      <section className="mt-6 rounded-lg border border-line bg-white p-4">
        <h3 className="text-base font-semibold text-ink">AI Status</h3>
        {aiStatus ? (
          <div className="mt-4 grid gap-3 text-sm text-slate-600 sm:grid-cols-2 xl:grid-cols-4">
            <p>Provider: {aiStatus.provider}</p>
            <p>Status: {aiStatus.ollama}</p>
            <p>LLM: {aiStatus.llm_model}</p>
            <p>Embeddings: {aiStatus.embedding_model}</p>
            <p>Vector store: {aiStatus.vector_store}</p>
          </div>
        ) : (
          <p className="mt-3 text-sm text-slate-600">AI status is unavailable.</p>
        )}
      </section>
    </div>
  );
}
