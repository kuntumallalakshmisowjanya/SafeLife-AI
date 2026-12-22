import { useEffect, useRef, useState } from "react";
import { AlertTriangle, MessageCircle, Send } from "lucide-react";
import api from "../services/api.js";

export default function AssistantChat({ purpose = "emergency" }) {
  const isHealthChat = purpose === "health";
  const [messages, setMessages] = useState(() => [{
    role: "assistant",
    content: isHealthChat
      ? "Hello, I'm the SAFELIFE AI health assistant. I can share general health information, but I can't diagnose or treat."
      : "Hello, I'm the SAFELIFE AI assistant. Tell me what kind of emergency support you need.",
  }]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const messagesEndRef = useRef(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, busy]);

  async function submit(event) {
    event.preventDefault();
    const content = input.trim();
    if (!content || busy) return;

    const conversation = [...messages, { role: "user", content }];
    const context = conversation.slice(-16);
    setMessages(conversation);
    setInput("");
    setError("");
    setBusy(true);
    try {
      const response = await api.post("/agents/chat", { messages: context, purpose });
      setMessages([...conversation, { role: "assistant", content: response.data.reply }]);
    } catch (requestError) {
      setError(requestError.response?.data?.detail || "Could not reach the AI assistant. Try again.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="page-shell assistant-chat-shell">
      <div className="page-heading">
        <span>{isHealthChat ? "Health information" : "Emergency support"}</span>
        <h1><MessageCircle aria-hidden="true" /> {isHealthChat ? "AI health assistant" : "AI emergency assistant"}</h1>
        <p>{isHealthChat ? "Ask general health questions and get help deciding what to discuss with a healthcare professional." : "Ask for practical safety information or help finding the next step."}</p>
      </div>
      <div className="chat-safety-notice" role="note">
        <AlertTriangle size={20} />
        <p>{isHealthChat
          ? <><strong>Severe or life-threatening symptoms? Call 112 now.</strong> This assistant provides general information only; it cannot diagnose, recommend treatment, or replace a healthcare professional.</>
          : <><strong>Immediate danger? Call 112 now.</strong> This AI is not an emergency dispatcher or medical professional. Never wait for a chat reply instead of seeking urgent help.</>}</p>
        <a href="tel:112">Call 112</a>
      </div>
      <section className="chat-card" aria-label={isHealthChat ? "Chat with the SAFELIFE AI health assistant" : "Chat with SAFELIFE AI"}>
        <div className="chat-messages" aria-live="polite">
          {messages.map((message, index) => (
            <article className={`chat-message chat-message-${message.role}`} key={`${index}-${message.role}`}>
              <strong>{message.role === "assistant" ? "SAFELIFE AI" : "You"}</strong>
              <p>{message.content}</p>
            </article>
          ))}
          {busy && <p className="chat-thinking" role="status">Assistant is responding...</p>}
          <div ref={messagesEndRef} />
        </div>
        {error && <p className="admin-error chat-error" role="alert">{error}</p>}
        <form className="chat-input-form" onSubmit={submit}>
          <label className="sr-only" htmlFor="assistant-message">Your message</label>
          <textarea
            id="assistant-message"
            value={input}
            onChange={(event) => setInput(event.target.value)}
            placeholder="Type your question..."
            maxLength={2000}
            rows={2}
            disabled={busy}
          />
          <button className="primary-button" type="submit" disabled={busy || !input.trim()}>
            <Send size={18} /> Send
          </button>
        </form>
        <p className="chat-privacy-note">Messages are sent to the AI provider configured by this service and are not saved by this app. Avoid sharing passwords or unnecessary personal details.</p>
      </section>
    </main>
  );
}
