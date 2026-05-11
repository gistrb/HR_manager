import { useMemo } from "react";
import { Bot, User } from "lucide-react";
import { marked } from "marked";

marked.setOptions({ breaks: true, gfm: true });

export default function ChatMessage({ role, content }) {
  const isUser = role === "user";

  const html = useMemo(() => {
    if (isUser) return null;
    return marked.parse(content);
  }, [content, isUser]);

  return (
    <div className={`flex gap-3 px-5 py-4 ${isUser ? "bg-slate-800/50" : "bg-slate-900"}`}>
      <div
        className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-full ${
          isUser ? "bg-indigo-600" : "bg-emerald-600"
        }`}
      >
        {isUser ? <User size={16} className="text-white" /> : <Bot size={16} className="text-white" />}
      </div>

      <div className="min-w-0 flex-1">
        <p className="mb-1 text-xs font-semibold uppercase tracking-wide text-slate-400">
          {isUser ? "You" : "HR Agent"}
        </p>
        {isUser ? (
          <div className="whitespace-pre-wrap text-sm leading-relaxed text-slate-200">
            {content}
          </div>
        ) : (
          <div
            className="prose prose-sm prose-invert max-w-none text-sm leading-relaxed [&_strong]:text-slate-100 [&_li]:text-slate-200 [&_p]:text-slate-200 [&_h1]:text-slate-100 [&_h2]:text-slate-100 [&_h3]:text-slate-100 [&_code]:bg-slate-800 [&_code]:px-1 [&_code]:rounded [&_table]:border-collapse [&_th]:border [&_th]:border-slate-600 [&_th]:px-3 [&_th]:py-1 [&_td]:border [&_td]:border-slate-600 [&_td]:px-3 [&_td]:py-1"
            dangerouslySetInnerHTML={{ __html: html }}
          />
        )}
      </div>
    </div>
  );
}
