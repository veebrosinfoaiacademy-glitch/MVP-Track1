"use client";

import { FormEvent, useEffect, useState } from "react";
import { Bot, Send } from "lucide-react";

import { SourceReference } from "@/components/ai/SourceReference";
import { DocumentPreview } from "@/components/documents/DocumentPreview";
import { askDealQuestion, getAiStatus, getDocument } from "@/lib/api";
import type { AiStatus, ChatResponse } from "@/types/chat";
import type { DocumentDetail } from "@/types/document";

export function AiAssistant({ dealId }: { dealId: number }) {
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState<ChatResponse[]>([]);
  const [status, setStatus] = useState<AiStatus | null>(null);
  const [preview, setPreview] = useState<DocumentDetail | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getAiStatus()
      .then(setStatus)
      .catch((exc) => setStatus({ provider: "unknown", ollama: exc instanceof Error ? exc.message : "unavailable", llm_model: "unknown", embedding_model: "unknown", vector_store: "unknown" }));
  }, []);

  async function submit(event: FormEvent) {
    event.preventDefault();
    const clean = question.trim();
    if (!clean) return;
    setIsLoading(true);
    setError(null);
    setQuestion("");
    try {
      const response = await askDealQuestion(dealId, clean);
      setMessages((current) => [...current, response]);
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Unable to answer the question.");
    } finally {
      setIsLoading(false);
    }
  }

  async function openSource(documentId: number) {
    setError(null);
    try {
      setPreview(await getDocument(documentId));
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Unable to open source document.");
    }
  }

  return (
    <div className="grid gap-5">
      <div className="rounded-lg border border-line bg-white p-4">
        <div className="flex items-start gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-md bg-blue-50 text-signal">
            <Bot className="h-5 w-5" />
          </div>
          <div>
            <h3 className="text-base font-semibold text-ink">AI Assistant</h3>
            <p className="mt-1 text-sm text-slate-500">Ask questions about this deal&apos;s indexed documents.</p>
            {status && (
              <p className="mt-2 text-xs text-slate-500">
                Provider: {status.provider} · Status: {status.ollama} · LLM: {status.llm_model} · Embeddings: {status.embedding_model} · Vector store: {status.vector_store}
              </p>
            )}
          </div>
        </div>
      </div>

      <div className="min-h-[28rem] rounded-lg border border-line bg-white">
        <div className="grid gap-5 p-4">
          {!messages.length && (
            <div className="rounded-md border border-dashed border-slate-300 bg-slate-50 p-6 text-center text-sm text-slate-500">
              Index one or more completed documents, then ask about clauses, figures, obligations, or concerns found in those documents.
            </div>
          )}
          {messages.map((message, index) => (
            <div className="grid gap-3" key={`${message.question}-${index}`}>
              <div className="justify-self-end rounded-lg bg-signal px-4 py-3 text-sm font-medium text-white">{message.question}</div>
              <div className="rounded-lg border border-line bg-slate-50 p-4">
                <p className="whitespace-pre-wrap text-sm leading-6 text-ink">{message.answer}</p>
                {message.sources.length > 0 && (
                  <div className="mt-4 grid gap-3">
                    <h4 className="text-sm font-semibold text-ink">Sources</h4>
                    {message.sources.map((source) => (
                      <SourceReference
                        key={`${source.document_id}-${source.chunk_index}`}
                        onOpen={openSource}
                        source={source}
                      />
                    ))}
                  </div>
                )}
              </div>
            </div>
          ))}
          {error && <div className="rounded-md border border-red-200 bg-red-50 p-3 text-sm text-danger">{error}</div>}
        </div>
        <form className="flex gap-3 border-t border-line p-4" onSubmit={submit}>
          <input
            className="h-11 min-w-0 flex-1 rounded-md border border-line px-3 text-sm outline-none ring-signal/20 focus:ring-4"
            onChange={(event) => setQuestion(event.target.value)}
            placeholder="Ask a question about indexed deal documents"
            value={question}
          />
          <button
            className="inline-flex h-11 items-center gap-2 rounded-md bg-signal px-4 text-sm font-semibold text-white disabled:opacity-50"
            disabled={isLoading || !question.trim()}
            type="submit"
          >
            <Send className="h-4 w-4" />
            {isLoading ? "Sending" : "Send"}
          </button>
        </form>
      </div>
      {preview && <DocumentPreview document={preview} onClose={() => setPreview(null)} />}
    </div>
  );
}
