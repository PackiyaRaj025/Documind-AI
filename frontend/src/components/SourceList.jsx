import { BookOpen } from "lucide-react";

// Citations shown under an AI answer: file name + page number (+ short preview on hover).
export default function SourceList({ sources }) {
  if (!sources || sources.length === 0) return null;

  return (
    <div className="mt-3 border-t border-slate-100 pt-2">
      <p className="mb-1 flex items-center gap-1 text-xs font-semibold text-slate-500">
        <BookOpen className="h-3 w-3" /> Sources
      </p>
      <div className="flex flex-wrap gap-1.5">
        {sources.map((source, index) => (
          <span
            key={`${source.filename}-${source.page}-${index}`}
            title={source.snippet}
            className="rounded-full bg-indigo-50 px-2.5 py-1 text-xs text-indigo-700"
          >
            {source.filename} · p.{source.page}
          </span>
        ))}
      </div>
    </div>
  );
}
