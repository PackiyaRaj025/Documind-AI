import { CheckCircle2, FileText, Loader2, Sparkles, Trash2 } from "lucide-react";

// Shows every uploaded PDF with status, summarize and remove buttons.
export default function DocumentList({ documents, summaries, summarizingId, onDelete, onSummarize }) {
  if (documents.length === 0) {
    return (
      <p className="rounded-lg bg-slate-800/60 p-3 text-xs text-slate-400">
        No documents yet. Upload a PDF to start chatting.
      </p>
    );
  }

  return (
    <ul className="space-y-2">
      {documents.map((doc) => (
        <li key={doc.doc_id} className="rounded-lg bg-slate-800 p-3">
          <div className="flex items-start gap-2">
            <FileText className="mt-0.5 h-4 w-4 shrink-0 text-indigo-400" />
            <div className="min-w-0 flex-1">
              <p className="truncate text-sm font-medium text-slate-100" title={doc.filename}>
                {doc.filename}
              </p>
              <p className="mt-0.5 flex items-center gap-1 text-xs text-slate-400">
                <CheckCircle2 className="h-3 w-3 text-emerald-400" />
                Ready · {doc.pages} {doc.pages === 1 ? "page" : "pages"} · {doc.chunks}{" "}
                {doc.chunks === 1 ? "chunk" : "chunks"}
              </p>
            </div>
          </div>

          <div className="mt-2 flex gap-2">
            <button
              onClick={() => onSummarize(doc)}
              disabled={summarizingId === doc.doc_id}
              className="flex flex-1 items-center justify-center gap-1 rounded-md bg-slate-700 px-2 py-1 text-xs text-slate-100 hover:bg-slate-600 disabled:opacity-60"
            >
              {summarizingId === doc.doc_id ? (
                <Loader2 className="h-3 w-3 animate-spin" />
              ) : (
                <Sparkles className="h-3 w-3" />
              )}
              Summarize
            </button>
            <button
              onClick={() => onDelete(doc)}
              className="flex items-center justify-center gap-1 rounded-md bg-slate-700 px-2 py-1 text-xs text-red-300 hover:bg-red-500/20"
              title="Remove document"
            >
              <Trash2 className="h-3 w-3" />
              Remove
            </button>
          </div>

          {summaries[doc.doc_id] && (
            <p className="mt-2 whitespace-pre-wrap rounded-md bg-slate-900 p-2 text-xs leading-relaxed text-slate-300">
              {summaries[doc.doc_id]}
            </p>
          )}
        </li>
      ))}
    </ul>
  );
}
