"use client";

import { useRef, useState } from "react";
import { Upload } from "lucide-react";

import { uploadDocument } from "@/lib/api";
import type { DealDocument } from "@/types/document";

const allowedExtensions = [".pdf", ".docx", ".csv", ".xlsx"];

export function DocumentUpload({
  dealId,
  onUploaded
}: {
  dealId: number;
  onUploaded: (document: DealDocument) => void;
}) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [file, setFile] = useState<File | null>(null);
  const [isUploading, setIsUploading] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  function chooseFile(nextFile: File | null) {
    setMessage(null);
    setError(null);
    if (!nextFile) {
      setFile(null);
      return;
    }
    const extension = `.${nextFile.name.split(".").pop()?.toLowerCase()}`;
    if (!allowedExtensions.includes(extension)) {
      setFile(null);
      setError("Supported file types are PDF, DOCX, CSV, and XLSX.");
      return;
    }
    setFile(nextFile);
  }

  async function submit() {
    if (!file) {
      setError("Choose a document to upload.");
      return;
    }
    setIsUploading(true);
    setError(null);
    setMessage(null);
    try {
      const response = await uploadDocument(dealId, file);
      onUploaded(response.document);
      setFile(null);
      setMessage(response.message);
      if (inputRef.current) inputRef.current.value = "";
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Upload failed.");
    } finally {
      setIsUploading(false);
    }
  }

  return (
    <div className="rounded-lg border border-line bg-white p-4">
      <div
        className="flex min-h-36 flex-col items-center justify-center rounded-lg border border-dashed border-slate-300 bg-slate-50 px-4 py-6 text-center"
        onDragOver={(event) => event.preventDefault()}
        onDrop={(event) => {
          event.preventDefault();
          chooseFile(event.dataTransfer.files.item(0));
        }}
      >
        <Upload className="h-8 w-8 text-slate-400" />
        <p className="mt-3 text-sm font-medium text-ink">{file ? file.name : "Drop a document here"}</p>
        <p className="mt-1 text-xs text-slate-500">PDF, DOCX, CSV, XLSX up to the configured backend limit</p>
        <input
          accept={allowedExtensions.join(",")}
          className="hidden"
          onChange={(event) => chooseFile(event.target.files?.item(0) ?? null)}
          ref={inputRef}
          type="file"
        />
        <div className="mt-4 flex gap-3">
          <button className="rounded-md border border-line bg-white px-3 py-2 text-sm font-medium" onClick={() => inputRef.current?.click()}>
            Select File
          </button>
          <button
            className="rounded-md bg-signal px-3 py-2 text-sm font-semibold text-white disabled:opacity-50"
            disabled={isUploading || !file}
            onClick={submit}
          >
            {isUploading ? "Uploading..." : "Upload"}
          </button>
        </div>
      </div>
      {message && <p className="mt-3 text-sm text-success">{message}</p>}
      {error && <p className="mt-3 text-sm text-danger">{error}</p>}
    </div>
  );
}
