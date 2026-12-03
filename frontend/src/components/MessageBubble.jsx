import { Bot, User } from "lucide-react";
import SourceList from "./SourceList.jsx";

// One chat message. User messages on the right (indigo), AI messages on the left (white).
export default function MessageBubble({ message }) {
  const isUser = message.role === "user";

  return (
    <div className={`flex gap-3 ${isUser ? "flex-row-reverse" : ""}`}>
      <div
        className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-full ${
          isUser ? "bg-indigo-600 text-white" : "bg-slate-800 text-white"
        }`}
      >
        {isUser ? <User className="h-4 w-4" /> : <Bot className="h-4 w-4" />}
      </div>

      <div
        className={`max-w-[85%] rounded-2xl px-4 py-3 text-sm leading-relaxed shadow-sm ${
          isUser
            ? "bg-indigo-600 text-white"
            : message.isError
              ? "border border-red-200 bg-red-50 text-red-700"
              : "border border-slate-200 bg-white text-slate-800"
        }`}
      >
        <p className="whitespace-pre-wrap break-words">{message.content}</p>
        {!isUser && !message.isError && <SourceList sources={message.sources} />}
      </div>
    </div>
  );
}
