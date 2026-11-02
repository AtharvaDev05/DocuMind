import { useState } from "react";
import { uploadDocument } from "../utils/api";

function UploadArea({ isOpen, onClose, onUploadSuccess }) {
  const [selectedFile, setSelectedFile] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [errorMsg, setErrorMsg] = useState("");
  const [dragOver, setDragOver] = useState(false);

  if (!isOpen) return null;

  const handleFileChange = (e) => {
    const file = e.target.files?.[0];
    validateAndSet(file);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setDragOver(false);
    const file = e.dataTransfer.files?.[0];
    validateAndSet(file);
  };

  const validateAndSet = (file) => {
    if (!file) return;
    if (file.type !== "application/pdf" && !file.name.toLowerCase().endsWith(".pdf")) {
      setErrorMsg("Only PDF files are supported.");
      return;
    }
    setErrorMsg("");
    setSelectedFile(file);
  };

  const handleUploadSubmit = async () => {
    if (!selectedFile) return;

    setUploading(true);
    setErrorMsg("");

    try {
      const newDoc = await uploadDocument(selectedFile);
      setSelectedFile(null);
      if (onUploadSuccess) onUploadSuccess(newDoc);
      if (onClose) onClose();
    } catch (err) {
      console.error("Upload error:", err);
      setErrorMsg(err.message || "Failed to upload and process PDF.");
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-xs p-4 animate-fadeIn">
      <div className="w-full max-w-lg rounded-2xl border border-slate-200 bg-white p-6 shadow-2xl dark:border-slate-800 dark:bg-slate-900 transition-colors">
        {/* Header */}
        <div className="flex items-center justify-between pb-3 border-b border-slate-100 dark:border-slate-800">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-tr from-indigo-500 to-purple-600 text-white font-bold shadow-xs">
              ↑
            </div>
            <div>
              <h3 className="text-sm font-bold text-slate-900 dark:text-white">Upload PDF Document</h3>
              <p className="text-[11px] text-slate-500 dark:text-slate-400">Processed with hybrid search & reranking</p>
            </div>
          </div>

          <button
            onClick={onClose}
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 hover:text-slate-700 dark:hover:text-slate-200 cursor-pointer"
          >
            ✕
          </button>
        </div>

        {/* Drop zone */}
        <div
          onDragOver={(e) => {
            e.preventDefault();
            setDragOver(true);
          }}
          onDragLeave={() => setDragOver(false)}
          onDrop={handleDrop}
          className={`mt-4 flex flex-col items-center justify-center rounded-2xl border-2 border-dashed p-6 text-center transition ${
            dragOver
              ? "border-indigo-500 bg-indigo-50/50 dark:bg-indigo-950/40"
              : "border-slate-300 dark:border-slate-700 bg-slate-50/60 dark:bg-slate-850 hover:border-indigo-400"
          }`}
        >
          <span className="text-3xl text-indigo-500">📄</span>
          <p className="mt-2 text-xs font-semibold text-slate-800 dark:text-slate-200">
            {selectedFile ? selectedFile.name : "Drag & drop your PDF file here"}
          </p>
          <p className="mt-1 text-[11px] text-slate-400 dark:text-slate-500">
            {selectedFile
              ? `${(selectedFile.size / 1024).toFixed(1)} KB`
              : "Supports standard PDF documents"}
          </p>

          <label className="mt-3.5 inline-flex cursor-pointer items-center justify-center rounded-xl bg-white dark:bg-slate-800 px-3.5 py-1.5 text-xs font-semibold text-slate-700 dark:text-slate-200 shadow-2xs border border-slate-200 dark:border-slate-700 hover:bg-slate-50 dark:hover:bg-slate-700 transition">
            Browse File
            <input
              type="file"
              accept="application/pdf"
              className="hidden"
              onChange={handleFileChange}
              disabled={uploading}
            />
          </label>
        </div>

        {/* Error message */}
        {errorMsg && (
          <div className="mt-3 rounded-xl border border-red-200 bg-red-50 dark:border-red-900/60 dark:bg-red-950/40 p-2.5 text-xs text-red-600 dark:text-red-400">
            ⚠️ {errorMsg}
          </div>
        )}

        {/* Action Buttons */}
        <div className="mt-5 flex items-center justify-end gap-2.5">
          <button
            onClick={onClose}
            disabled={uploading}
            className="rounded-xl px-4 py-2 text-xs font-medium text-slate-600 hover:bg-slate-100 dark:text-slate-400 dark:hover:bg-slate-800 transition cursor-pointer"
          >
            Cancel
          </button>

          <button
            onClick={handleUploadSubmit}
            disabled={!selectedFile || uploading}
            className="flex items-center gap-2 rounded-xl bg-gradient-to-r from-slate-900 to-indigo-950 dark:from-indigo-600 dark:to-purple-600 px-4 py-2 text-xs font-semibold text-white shadow-sm hover:opacity-90 disabled:opacity-50 disabled:cursor-not-allowed transition cursor-pointer"
          >
            {uploading ? (
              <>
                <span className="h-3 w-3 animate-spin rounded-full border-2 border-slate-400 border-t-white"></span>
                <span>Extracting & Indexing...</span>
              </>
            ) : (
              <span>Start Ingestion</span>
            )}
          </button>
        </div>
      </div>
    </div>
  );
}

export default UploadArea;
