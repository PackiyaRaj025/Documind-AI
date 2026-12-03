import { AlertCircle, CheckCircle2, FileText, X } from "lucide-react";
import UploadBox from "./UploadBox.jsx";
import DocumentList from "./DocumentList.jsx";

// Left panel: app name, upload area, upload messages and the document list.
export default function Sidebar({
  documents,
  uploading,
  uploadProgress,
  uploadMessages,
  summaries,
  summarizingId,
  onFiles,
  onDelete,
  onSummarize,
  open,
  onClose,
}) {
  return (
    <>
      {/* Dark overlay on mobile when the sidebar is open */}
      {open && <div className="fixed inset-0 z-20 bg-black/50 md:hidden" onClick={onClose} />}

      <aside
        className={`fixed inset-y-0 left-0 z-30 flex w-80 max-w-[85vw] flex-col bg-slate-900 text-white transition-transform md:static md:translate-x-0 ${
          open ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <div className="flex items-center justify-between border-b border-slate-800 px-5 py-4">
          <div className="flex items-center gap-2">
            <div className="rounded-lg bg-indigo-600 p-1.5">
              <FileText className="h-5 w-5" />
            </div>
            <div>
              <h1 className="text-lg font-bold leading-tight">DocuMind AI</h1>
              <p className="text-xs text-slate-400">Chat with your PDFs</p>
            </div>
          </div>
          <button onClick={onClose} className="md:hidden" aria-label="Close sidebar">
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="flex-1 space-y-4 overflow-y-auto p-4">
          <UploadBox onFiles={onFiles} uploading={uploading} progress={uploadProgress} />

          {uploadMessages.length > 0 && (
            <ul className="space-y-1">
              {uploadMessages.map((message, index) => (
                <li
                  key={index}
                  className={`flex items-start gap-1.5 rounded-md p-2 text-xs ${
                    message.type === "success"
                      ? "bg-emerald-500/10 text-emerald-300"
                      : "bg-red-500/10 text-red-300"
                  }`}
                >
                  {message.type === "success" ? (
                    <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                  ) : (
                    <AlertCircle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                  )}
                  <span className="break-words">{message.text}</span>
                </li>
              ))}
            </ul>
          )}

          <div>
            <h2 className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-400">
              Documents ({documents.length})
            </h2>
            <DocumentList
              documents={documents}
              summaries={summaries}
              summarizingId={summarizingId}
              onDelete={onDelete}
              onSummarize={onSummarize}
            />
          </div>
        </div>
      </aside>
    </>
  );
}
