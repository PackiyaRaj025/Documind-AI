import { useRef, useState } from "react";
import { Loader2, UploadCloud } from "lucide-react";

// Drag-and-drop + click-to-browse PDF upload area.
export default function UploadBox({ onFiles, uploading, progress }) {
  const inputRef = useRef(null);
  const [dragging, setDragging] = useState(false);

  const handleDrop = (event) => {
    event.preventDefault();
    setDragging(false);
    if (!uploading) onFiles(event.dataTransfer.files);
  };

  const handleChange = (event) => {
    onFiles(event.target.files);
    event.target.value = ""; // lets the user pick the same file again later
  };

  return (
    <div>
      <div
        onClick={() => !uploading && inputRef.current?.click()}
        onDragOver={(event) => {
          event.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={handleDrop}
        className={`cursor-pointer rounded-xl border-2 border-dashed p-5 text-center transition ${
          dragging
            ? "border-indigo-400 bg-indigo-500/10"
            : "border-slate-600 hover:border-indigo-400 hover:bg-slate-800"
        } ${uploading ? "cursor-not-allowed opacity-70" : ""}`}
      >
        {uploading ? (
          <Loader2 className="mx-auto h-7 w-7 animate-spin text-indigo-400" />
        ) : (
          <UploadCloud className="mx-auto h-7 w-7 text-indigo-400" />
        )}
        <p className="mt-2 text-sm font-medium text-slate-100">
          {uploading
            ? progress < 100
              ? `Uploading… ${progress}%`
              : "Processing PDFs (reading, chunking, embedding)…"
            : "Drop PDFs here or click to browse"}
        </p>
        <p className="mt-1 text-xs text-slate-400">PDF only · max 20 MB each</p>
        <input
          ref={inputRef}
          type="file"
          accept="application/pdf,.pdf"
          multiple
          className="hidden"
          onChange={handleChange}
        />
      </div>

      {uploading && (
        <div className="mt-2 h-1.5 overflow-hidden rounded-full bg-slate-700">
          <div
            className={`h-full bg-indigo-500 transition-all ${progress >= 100 ? "animate-pulse" : ""}`}
            style={{ width: `${progress}%` }}
          />
        </div>
      )}
    </div>
  );
}
