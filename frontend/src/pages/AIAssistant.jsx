import React, { useState, useEffect, useRef } from 'react';
import { api } from '../services/api';
import { Bot, Send, Trash2, Database } from 'lucide-react';

const SUGGESTIONS = [
  'How much protein is in Soya Chunks?',
  'இந்த உணவில் எவ்வளவு protein இருக்கு?',
  'Intha food la calories evlo?',
  'Soya chunks-ku alternative enna?',
  'Compare Idli vs Adai dosa for protein and fiber',
];

const WELCOME_MSG = {
  sender: 'bot',
  text:
    'Vanakkam! I am your DHASA AI Nutrition Assistant.\n\n' +
    'Ask me in English, Tamil (தமிழ்), or Tanglish about food calories, protein, alternatives, comparisons, or your latest food scan!',
  language_detected: 'en',
  referenced_foods: [],
};

export default function AIAssistant({ scanContextId = null }) {
  const [messages, setMessages] = useState([WELCOME_MSG]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const bottomRef = useRef(null);

  useEffect(() => {
    api
      .getAssistantHistory('default')
      .then((rows) => {
        if (Array.isArray(rows) && rows.length > 0) {
          setMessages(
            rows.map((r) => ({
              sender: r.role === 'user' ? 'user' : 'bot',
              text: r.content,
              language_detected: r.language_detected,
              referenced_foods: [],
            }))
          );
        }
      })
      .catch(() => {});
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, loading]);

  const handleSend = async (textToSend) => {
    const msg = (textToSend ?? input).trim();
    if (!msg) return;

    setMessages((prev) => [...prev, { sender: 'user', text: msg }]);
    if (!textToSend) setInput('');
    setLoading(true);

    try {
      const res = await api.assistantChat(msg, 'default', scanContextId);
      setMessages((prev) => [
        ...prev,
        {
          sender: 'bot',
          text: res.reply,
          language_detected: res.language_detected,
          referenced_foods: res.referenced_foods || [],
          uncertainty_note: res.uncertainty_note,
        },
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        { sender: 'bot', text: 'Unable to reach DHASA AI Assistant: ' + err.message },
      ]);
    } finally {
      setLoading(false);
    }
  };

  const handleClear = async () => {
    try {
      await api.clearAssistantHistory('default');
      setMessages([WELCOME_MSG]);
    } catch (err) {
      console.error(err);
    }
  };

  return (
    <div className="space-y-4 pb-8 max-w-4xl mx-auto flex flex-col h-[calc(100vh-120px)]">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="space-y-1">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-brand-100 dark:bg-brand-950 text-brand-700 dark:text-brand-300 text-xs font-bold">
            <Bot className="w-3.5 h-3.5" />
            <span>English &bull; தமிழ் &bull; Tanglish AI</span>
          </div>
          <h1 className="text-xl sm:text-2xl font-extrabold text-slate-900 dark:text-white">
            DHASA AI Assistant
          </h1>
        </div>

        <button
          onClick={handleClear}
          className="px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-800 text-xs font-bold text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 inline-flex items-center gap-1.5"
        >
          <Trash2 className="w-3.5 h-3.5" />
          <span>Clear Chat</span>
        </button>
      </div>

      {/* Multilingual Quick Prompts */}
      <div className="flex items-center gap-2 overflow-x-auto pb-1">
        {SUGGESTIONS.map((s, idx) => (
          <button
            key={idx}
            onClick={() => handleSend(s)}
            className="px-3 py-1.5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 hover:border-brand-500 text-slate-700 dark:text-slate-300 text-xs font-semibold whitespace-nowrap transition-colors shadow-sm"
          >
            {s}
          </button>
        ))}
      </div>

      {/* Chat Log */}
      <div className="flex-1 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-4 sm:p-5 overflow-y-auto space-y-4 shadow-sm">
        {messages.map((m, idx) => (
          <div
            key={idx}
            className={`flex items-start gap-3 ${m.sender === 'user' ? 'flex-row-reverse' : ''}`}
          >
            <div
              className={`w-8 h-8 rounded-xl flex items-center justify-center shrink-0 text-white font-bold text-xs ${
                m.sender === 'user' ? 'bg-slate-800 dark:bg-slate-700' : 'bg-brand-500'
              }`}
            >
              {m.sender === 'user' ? 'You' : <Bot className="w-4 h-4" />}
            </div>

            <div className="max-w-xl space-y-1.5">
              <div
                className={`p-4 rounded-2xl text-xs sm:text-sm leading-relaxed whitespace-pre-line ${
                  m.sender === 'user'
                    ? 'bg-brand-500 text-white font-medium rounded-tr-none'
                    : 'bg-slate-50 dark:bg-slate-800/70 border border-slate-200/70 dark:border-slate-700/60 text-slate-800 dark:text-slate-200 rounded-tl-none'
                }`}
              >
                {m.text}
              </div>

              {m.sender === 'bot' && m.referenced_foods?.length > 0 && (
                <div className="flex flex-wrap items-center gap-1.5 px-1">
                  <Database className="w-3 h-3 text-emerald-500" />
                  {m.referenced_foods.map((rf) => (
                    <span
                      key={rf.id}
                      className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-emerald-50 dark:bg-emerald-950/60 text-emerald-700 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-800"
                    >
                      {rf.name} ({rf.protein}g P)
                    </span>
                  ))}
                </div>
              )}
            </div>
          </div>
        ))}

        {loading && (
          <div className="flex items-center gap-2 text-xs text-slate-400 py-2">
            <div className="w-4 h-4 border-2 border-brand-500 border-t-transparent rounded-full animate-spin" />
            <span>DHASA AI analyzing verified food database...</span>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      {/* Input Form */}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          handleSend();
        }}
        className="flex gap-2"
      >
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask in English, Tamil (தமிழ்), or Tanglish..."
          className="flex-1 px-4 py-3 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-xs sm:text-sm text-slate-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-brand-500 shadow-sm"
        />
        <button
          type="submit"
          disabled={loading || !input.trim()}
          className="px-5 py-3 rounded-2xl bg-brand-500 hover:bg-brand-600 disabled:opacity-50 text-white font-bold text-xs flex items-center gap-1.5 shadow-sm"
        >
          <Send className="w-4 h-4" />
          <span>Send</span>
        </button>
      </form>
    </div>
  );
}
