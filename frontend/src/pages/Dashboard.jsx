import { useCallback, useEffect, useState } from "react";
import { AlertCircle, Eraser, Menu } from "lucide-react";
import Sidebar from "../components/Sidebar.jsx";
import ChatWindow from "../components/ChatWindow.jsx";
import ChatInput from "../components/ChatInput.jsx";
import {
  askQuestion,
  deleteDocument,
  getDocuments,
  getErrorMessage,
  summarizeDocument,
  uploadFiles,
} from "../services/api.js";

const MAX_FILE_MB = 20; // must match MAX_FILE_SIZE_MB in backend/.env
const HISTORY_LIMIT = 6; // how many earlier messages we send for follow-up questions

// Main page. It owns ALL the state and passes it down to the smaller components.
export default function Dashboard() {
  const [documents, setDocuments] = useState([]);
  const [messages, setMessages] = useState([]);
  const [asking, setAsking] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [uploadMessages, setUploadMessages] = useState([]);
  const [summaries, setSummaries] = useState({});
  const [summarizingId, setSummarizingId] = useState(null);
  const [pageError, setPageError] = useState("");
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const loadDocuments = useCallback(async () => {
    try {
      setDocuments(await getDocuments());
      setPageError("");
    } catch (error) {
      setPageError(getErrorMessage(error));
    }
  }, []);

  useEffect(() => {
    loadDocuments();
  }, [loadDocuments]);

  // ---- Upload: validate on the client first, then send valid files together ----
  const handleFiles = async (fileList) => {
    const problems = [];
    const validFiles = [];
    Array.from(fileList).forEach((file) => {
      if (!file.name.toLowerCase().endsWith(".pdf")) {
        problems.push({ type: "error", text: `${file.name}: only PDF files are allowed.` });
      } else if (file.size > MAX_FILE_MB * 1024 * 1024) {
        problems.push({ type: "error", text: `${file.name}: larger than ${MAX_FILE_MB} MB.` });
      } else {
        validFiles.push(file);
      }
    });

    setUploadMessages(problems);
    if (validFiles.length === 0) return;

    setUploading(true);
    setUploadProgress(0);
    try {
      const data = await uploadFiles(validFiles, setUploadProgress);
      const results = data.results.map((result) =>
        result.success
          ? {
              type: "success",
              text: `${result.filename}: ready (${result.document.pages} ${
                result.document.pages === 1 ? "page" : "pages"
              }, ${result.document.chunks} ${result.document.chunks === 1 ? "chunk" : "chunks"})`,
            }
          : { type: "error", text: `${result.filename}: ${result.error}` }
      );
      setUploadMessages([...problems, ...results]);
      await loadDocuments();
    } catch (error) {
      setUploadMessages([...problems, { type: "error", text: getErrorMessage(error) }]);
    } finally {
      setUploading(false);
    }
  };

  // ---- Remove a document ----
  const handleDelete = async (doc) => {
    try {
      await deleteDocument(doc.doc_id);
      setSummaries((previous) => {
        const copy = { ...previous };
        delete copy[doc.doc_id];
        return copy;
      });
      await loadDocuments();
    } catch (error) {
      setPageError(getErrorMessage(error));
    }
  };

  // ---- Summarize a document ----
  const handleSummarize = async (doc) => {
    setSummarizingId(doc.doc_id);
    try {
      const data = await summarizeDocument(doc.doc_id);
      setSummaries((previous) => ({ ...previous, [doc.doc_id]: data.summary }));
    } catch (error) {
      setSummaries((previous) => ({ ...previous, [doc.doc_id]: `⚠ ${getErrorMessage(error)}` }));
    } finally {
      setSummarizingId(null);
    }
  };

  // ---- Ask a question ----
  const handleAsk = async (question) => {
    // Earlier messages (without error bubbles) give the AI context for follow-ups
    const history = messages
      .filter((message) => !message.isError)
      .slice(-HISTORY_LIMIT)
      .map((message) => ({ role: message.role, content: message.content }));

    setMessages((previous) => [...previous, { role: "user", content: question }]);
    setAsking(true);
    try {
      const data = await askQuestion(question, history);
      setMessages((previous) => [
        ...previous,
        { role: "assistant", content: data.answer, sources: data.sources },
      ]);
    } catch (error) {
      setMessages((previous) => [
        ...previous,
        { role: "assistant", content: getErrorMessage(error), isError: true },
      ]);
    } finally {
      setAsking(false);
    }
  };

  const hasDocuments = documents.length > 0;

  return (
    <div className="flex h-screen overflow-hidden bg-slate-50">
      <Sidebar
        documents={documents}
        uploading={uploading}
        uploadProgress={uploadProgress}
        uploadMessages={uploadMessages}
        summaries={summaries}
        summarizingId={summarizingId}
        onFiles={handleFiles}
        onDelete={handleDelete}
        onSummarize={handleSummarize}
        open={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
      />

      <main className="flex min-w-0 flex-1 flex-col">
        <header className="flex items-center justify-between border-b border-slate-200 bg-white px-4 py-3">
          <div className="flex items-center gap-3">
            <button onClick={() => setSidebarOpen(true)} className="md:hidden" aria-label="Open sidebar">
              <Menu className="h-5 w-5 text-slate-700" />
            </button>
            <div>
              <h2 className="font-semibold text-slate-800">Chat</h2>
              <p className="text-xs text-slate-500">
                {documents.length} {documents.length === 1 ? "document" : "documents"} loaded
              </p>
            </div>
          </div>
          <button
            onClick={() => setMessages([])}
            disabled={messages.length === 0}
            className="flex items-center gap-1.5 rounded-lg border border-slate-200 px-3 py-1.5 text-sm text-slate-600 hover:bg-slate-100 disabled:cursor-not-allowed disabled:opacity-40"
          >
            <Eraser className="h-4 w-4" /> Clear chat
          </button>
        </header>

        {pageError && (
          <div className="flex items-center gap-2 border-b border-red-200 bg-red-50 px-4 py-2 text-sm text-red-700">
            <AlertCircle className="h-4 w-4 shrink-0" /> {pageError}
          </div>
        )}

        <ChatWindow
          messages={messages}
          asking={asking}
          hasDocuments={hasDocuments}
          onExample={handleAsk}
        />

        <div className="border-t border-slate-200 bg-white p-3 md:p-4">
          <div className="mx-auto max-w-3xl">
            <ChatInput
              onSend={handleAsk}
              disabled={asking || !hasDocuments}
              loading={asking}
              placeholder={
                hasDocuments ? "Ask a question about your documents…" : "Upload a PDF to start chatting"
              }
            />
          </div>
        </div>
      </main>
    </div>
  );
}
