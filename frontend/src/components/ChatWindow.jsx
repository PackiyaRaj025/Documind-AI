import { useEffect, useRef } from "react";
import { Bot, FileUp, MessageSquare } from "lucide-react";
import MessageBubble from "./MessageBubble.jsx";

const EXAMPLE_QUESTIONS = [
  "Summarize the main points of my documents",
  "What are the key topics covered?",
  "List any important dates, numbers or deadlines",
  "Compare what the different documents say about the same topic",
];

// Scrollable message area. Shows an empty state, example questions, messages and a typing indicator.
export default function ChatWindow({ messages, asking, hasDocuments, onExample }) {
  const bottomRef = useRef(null);

  // Scroll to the newest message whenever something changes
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, asking]);

  if (messages.length === 0) {
    return (
      <div className="flex flex-1 flex-col items-center justify-center overflow-y-auto p-6 text-center">
        {hasDocuments ? (
          <>
            <MessageSquare className="h-10 w-10 text-indigo-500" />
            <h2 className="mt-3 text-xl font-semibold text-slate-800">Ask anything about your PDFs</h2>
            <p className="mt-1 text-sm text-slate-500">Answers come only from your documents, with sources.</p>
            <div className="mt-5 grid w-full max-w-xl gap-2 sm:grid-cols-2">
              {EXAMPLE_QUESTIONS.map((question) => (
                <button
                  key={question}
                  onClick={() => onExample(question)}
                  className="rounded-xl border border-slate-200 bg-white p-3 text-left text-sm text-slate-700 transition hover:border-indigo-400 hover:bg-indigo-50"
                >
                  {question}
                </button>
              ))}
            </div>
          </>
        ) : (
          <>
            <FileUp className="h-10 w-10 text-indigo-500" />
            <h2 className="mt-3 text-xl font-semibold text-slate-800">Welcome to DocuMind AI</h2>
            <p className="mt-1 max-w-sm text-sm text-slate-500">
              Upload one or more PDF files from the sidebar, then ask questions about them.
            </p>
          </>
        )}
      </div>
    );
  }

  return (
    <div className="flex-1 space-y-5 overflow-y-auto p-4 md:p-6">
      {messages.map((message, index) => (
        <MessageBubble key={index} message={message} />
      ))}

      {asking && (
        <div className="flex gap-3">
          <div className="flex h-8 w-8 items-center justify-center rounded-full bg-slate-800 text-white">
            <Bot className="h-4 w-4" />
          </div>
          <div className="flex items-center gap-1 rounded-2xl border border-slate-200 bg-white px-4 py-3 shadow-sm">
            <span className="h-2 w-2 animate-bounce rounded-full bg-slate-400" />
            <span className="h-2 w-2 animate-bounce rounded-full bg-slate-400 [animation-delay:150ms]" />
            <span className="h-2 w-2 animate-bounce rounded-full bg-slate-400 [animation-delay:300ms]" />
          </div>
        </div>
      )}
      <div ref={bottomRef} />
    </div>
  );
}
