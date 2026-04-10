import { useEffect, useMemo, useRef, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { Bot, MessageCircle, Send, Sparkles, User, X } from "lucide-react";
import { chatbotSuggestions } from "../utils/mockData";

type Message = {
  id: string;
  role: "assistant" | "user";
  content: string;
};

const quickReplies: Record<(typeof chatbotSuggestions)[number], string> = {
  "Explain latest alert":
    "I do not have a latest alert yet. Connect your data source and I will explain each alert in plain language.",
  "Show blocked attackers":
    "Blocked attacker records are not available yet. Open the Blocked IPs page after backend integration.",
  "How can I improve security?":
    "Enable two-step verification for all staff accounts, keep software updated weekly, and run a quick security scan every day.",
  "Run system scan":
    "A live system scan needs your backend connection. Once connected, I can run and summarize scans."
};

export default function ChatbotWidget() {
  const [open, setOpen] = useState(false);
  const [typing, setTyping] = useState(false);
  const [input, setInput] = useState("");
  const [messages, setMessages] = useState<Message[]>([
    {
      id: "msg-0",
      role: "assistant",
      content: "Hi! I'm R.O.B.I.N. Connect your data source and I can explain your live security status."
    }
  ]);

  const bottomRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, typing, open]);

  const suggestionList = useMemo(() => [...chatbotSuggestions], []);

  const sendAssistantReply = (content: string) => {
    setTyping(true);
    setTimeout(() => {
      setMessages((prev) => [
        ...prev,
        { id: `msg-${Date.now()}`, role: "assistant", content }
      ]);
      setTyping(false);
    }, 680);
  };

  const sendUserMessage = (content: string) => {
    const trimmed = content.trim();
    if (!trimmed) return;
    setMessages((prev) => [...prev, { id: `msg-${Date.now()}`, role: "user", content: trimmed }]);
    setInput("");
    sendAssistantReply("Thanks. I am watching your dashboard and will keep this security status easy to understand.");
  };

  return (
    <>
      <motion.button
        type="button"
        whileHover={{ scale: 1.06 }}
        whileTap={{ scale: 0.94 }}
        onClick={() => setOpen((state) => !state)}
        animate={{ boxShadow: ["0 0 18px rgba(184,255,108,.35)", "0 0 28px rgba(126,244,255,.5)", "0 0 18px rgba(184,255,108,.35)"] }}
        transition={{ duration: 2.6, repeat: Infinity, ease: "easeInOut" }}
        className="fixed bottom-6 right-6 z-50 inline-flex h-14 w-14 items-center justify-center rounded-full bg-gradient-to-br from-accent to-cyan-300 text-zinc-950"
      >
        {open ? <X className="h-5 w-5" /> : <MessageCircle className="h-5 w-5" />}
      </motion.button>

      <AnimatePresence>
        {open ? (
          <motion.section
            initial={{ opacity: 0, y: 24, scale: 0.97 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: 24, scale: 0.97 }}
            transition={{ duration: 0.25, ease: "easeOut" }}
            className="fixed bottom-24 right-6 z-50 w-[min(380px,calc(100vw-1.5rem))] overflow-hidden rounded-2xl border border-cyan-200/25 bg-[#0b1120] shadow-panel"
          >
            <header className="flex items-center justify-between border-b border-cyan-200/15 bg-cyan-300/5 px-4 py-3">
              <p className="display-font inline-flex items-center gap-2 text-sm font-semibold">
                <Sparkles className="h-4 w-4 text-cyan-200" />
                R.O.B.I.N. Assistant
              </p>
            </header>

            <div className="max-h-[360px] space-y-3 overflow-y-auto p-4">
              {messages.map((message) => (
                <div
                  key={message.id}
                  className={`flex items-start gap-2 ${message.role === "user" ? "justify-end" : "justify-start"}`}
                >
                  {message.role === "assistant" ? (
                    <span className="rounded-full bg-accent/20 p-1 text-accent">
                      <Bot className="h-4 w-4" />
                    </span>
                  ) : null}
                  <div
                    className={`max-w-[80%] rounded-2xl px-3 py-2 text-sm ${
                      message.role === "assistant"
                        ? "border border-cyan-200/15 bg-cyan-300/5 text-white"
                        : "bg-gradient-to-r from-accent to-cyan-300 text-zinc-900"
                    }`}
                  >
                    {message.content}
                  </div>
                  {message.role === "user" ? (
                    <span className="rounded-full bg-white/10 p-1 text-white">
                      <User className="h-4 w-4" />
                    </span>
                  ) : null}
                </div>
              ))}
              {typing ? (
                <div className="flex items-center gap-2 rounded-xl bg-white/5 px-3 py-2 text-sm text-muted">
                  <span className="inline-flex gap-1">
                    <motion.span animate={{ y: [0, -4, 0] }} transition={{ repeat: Infinity, duration: 0.8 }}>
                      •
                    </motion.span>
                    <motion.span
                      animate={{ y: [0, -4, 0] }}
                      transition={{ repeat: Infinity, duration: 0.8, delay: 0.1 }}
                    >
                      •
                    </motion.span>
                    <motion.span
                      animate={{ y: [0, -4, 0] }}
                      transition={{ repeat: Infinity, duration: 0.8, delay: 0.2 }}
                    >
                      •
                    </motion.span>
                  </span>
                  Assistant is typing
                </div>
              ) : null}
              <div ref={bottomRef} />
            </div>

            <div className="border-t border-white/10 p-3">
              <div className="mb-3 flex flex-wrap gap-2">
                {suggestionList.map((suggestion) => (
                  <button
                    key={suggestion}
                    type="button"
                    onClick={() => {
                      setMessages((prev) => [
                        ...prev,
                        { id: `msg-${Date.now()}-${suggestion}`, role: "user", content: suggestion }
                      ]);
                      sendAssistantReply(quickReplies[suggestion]);
                    }}
                    className="rounded-full border border-cyan-200/20 bg-cyan-300/5 px-3 py-1.5 text-xs text-white transition hover:border-accent hover:text-accent"
                  >
                    {suggestion}
                  </button>
                ))}
              </div>
              <form
                onSubmit={(event) => {
                  event.preventDefault();
                  sendUserMessage(input);
                }}
                className="flex items-center gap-2"
              >
                <input
                  value={input}
                  onChange={(event) => setInput(event.target.value)}
                  placeholder="Ask R.O.B.I.N..."
                  className="w-full rounded-xl border border-cyan-200/20 bg-cyan-300/5 px-3 py-2 text-sm text-white outline-none ring-cyan-300/50 placeholder:text-muted focus:ring-2"
                />
                <button
                  type="submit"
                  className="inline-flex items-center justify-center rounded-xl bg-gradient-to-r from-accent to-cyan-300 p-2 text-zinc-900"
                >
                  <Send className="h-4 w-4" />
                </button>
              </form>
            </div>
          </motion.section>
        ) : null}
      </AnimatePresence>
    </>
  );
}
