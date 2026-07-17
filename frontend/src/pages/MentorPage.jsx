import { useState, useEffect, useRef } from 'react';
import api from '../services/api';

export default function MentorPage() {
  const [sessions, setSessions] = useState([]);
  const [activeSession, setActiveSession] = useState(null);
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const messagesEndRef = useRef(null);

  useEffect(() => { loadSessions(); }, []);
  useEffect(() => {
    if (activeSession) {
      api.get(`/mentor/sessions/${activeSession}`)
        .then(res => setMessages(res.data.data.messages || []))
        .catch(() => setMessages([]));
    }
  }, [activeSession]);
  useEffect(() => { messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' }); }, [messages]);

  const loadSessions = async () => {
    try {
      const res = await api.get('/mentor/sessions');
      const list = res.data.data || [];
      setSessions(list);
      if (list.length > 0 && !activeSession) setActiveSession(list[0].id);
    } catch {}
  };

  const createSession = async () => {
    try {
      const res = await api.post('/mentor/sessions', { topic: 'New Chat' });
      const ns = res.data.data;
      setSessions(prev => [ns, ...prev]);
      setActiveSession(ns.id);
      setMessages([]);
    } catch { setError('Failed to create session'); }
  };

  const deleteSession = async (id) => {
    if (!confirm('Delete this chat session?')) return;
    try {
      await api.delete(`/mentor/sessions/${id}`);
      setSessions(prev => prev.filter(s => s.id !== id));
      if (activeSession === id) { setActiveSession(null); setMessages([]); }
    } catch {}
  };

  const sendMessage = async (e) => {
    e.preventDefault();
    if (!input.trim() || !activeSession) return;
    const msg = input.trim(); setInput('');
    setMessages(prev => [...prev, { role: 'user', content: msg, id: 'temp-' + Date.now() }]);
    setLoading(true); setError('');
    try {
      const res = await api.post('/mentor/chat', { session_id: activeSession, message: msg });
      const reply = res.data.data;
      setMessages(prev => {
        const filtered = prev.filter(m => !m.id?.startsWith('temp-'));
        return [...filtered, reply.user_message, reply.assistant_message];
      });
    } catch (err) {
      const msg = err.response?.data?.message || err.response?.data?.detail || 'Failed to get response. Please try again.';
      setError(msg);
      setMessages(prev => prev.filter(m => !m.id?.startsWith('temp-')));
    } finally { setLoading(false); }
  };

  const renderContent = (content) => {
    const parts = content.split(/(```[\s\S]*?```)/g);
    return parts.map((part, i) => {
      if (part.startsWith('```')) {
        const code = part.replace(/```\w*\n?/, '').replace(/```$/, '');
        return <pre key={i} className="bg-[#0f0f23] text-[#e2e8f0] p-4 rounded-lg text-xs font-mono my-2 overflow-x-auto border border-[#1e1e3a]">{code}</pre>;
      }
      const bold = part.replace(/\*\*(.*?)\*\*/g, '<strong class="text-[#e5e2e3]">$1</strong>');
      return <span key={i} dangerouslySetInnerHTML={{ __html: bold }} />;
    });
  };

  return (
    <div className="flex h-[calc(100vh-0px)]">
      {/* Session Sidebar */}
      <div className="w-72 bg-[#0e0e0f] border-r border-[#1E1E20] flex flex-col p-4 shrink-0">
        <button onClick={createSession}
          className="w-full flex items-center justify-center gap-2 py-3 bg-[#c0c1ff] text-[#1000a9] rounded-lg text-sm font-semibold hover:opacity-90 transition-opacity mb-4">
          <span className="material-symbols-outlined text-lg">add</span>New Chat
        </button>

        <div className="flex-1 overflow-y-auto space-y-1">
          {sessions.length === 0 && <p className="text-xs text-[#c7c4d7] text-center p-6">No sessions yet</p>}
          {sessions.map(s => (
            <div key={s.id}
              className={`flex items-center gap-2 px-3 py-2.5 rounded-lg cursor-pointer text-sm transition-all ${activeSession === s.id ? 'bg-[#1c1b1c] text-[#c0c1ff]' : 'text-[#c7c4d7] hover:bg-[#1c1b1c]/50 hover:text-[#e5e2e3]'}`}>
              <span className="material-symbols-outlined text-lg opacity-60">chat_bubble</span>
              <span className="flex-1 truncate" onClick={() => setActiveSession(s.id)}>{s.title || 'New Chat'}</span>
              <button onClick={(e) => { e.stopPropagation(); deleteSession(s.id); }}
                className="opacity-0 group-hover:opacity-100 text-[#c7c4d7] hover:text-[#ffb4ab] transition-all">
                <span className="material-symbols-outlined text-base">close</span>
              </button>
            </div>
          ))}
        </div>
      </div>

      {/* Chat Area */}
      <div className="flex-1 flex flex-col bg-[#131314]">
        {error && <div className="mx-6 mt-4 px-4 py-2 bg-[#93000a]/10 border border-[#93000a]/30 rounded-lg text-sm text-[#ffb4ab]">{error}</div>}

        <div className="flex-1 overflow-y-auto p-6 space-y-4">
          {!activeSession && (
            <div className="flex flex-col items-center justify-center h-full text-center">
              <div className="w-16 h-16 rounded-2xl bg-[#1c1b1c] border border-[#1E1E20] flex items-center justify-center mb-6">
                <span className="material-symbols-outlined text-3xl text-[#c0c1ff]">psychology</span>
              </div>
              <h2 className="text-lg font-semibold text-[#e5e2e3] mb-2">AI Mentor</h2>
              <p className="text-sm text-[#c7c4d7] font-light">Create a new chat to start learning!</p>
            </div>
          )}
          {activeSession && messages.length === 0 && !loading && (
            <div className="flex flex-col items-center justify-center h-full text-center">
              <p className="text-sm text-[#c7c4d7] font-light">Ask me anything about programming!</p>
            </div>
          )}
          {messages.map((m, i) => (
            <div key={m.id || i} className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
              <div className={`max-w-[70%] px-5 py-3.5 rounded-2xl text-sm leading-relaxed ${m.role === 'user' ? 'bg-[#c0c1ff]/15 text-[#e5e2e3] rounded-br-md' : 'bg-[#1c1b1c] border border-[#1E1E20] text-[#c7c4d7] rounded-bl-md'}`}>
                {renderContent(m.content)}
              </div>
            </div>
          ))}
          {loading && (
            <div className="flex justify-start">
              <div className="bg-[#1c1b1c] border border-[#1E1E20] rounded-2xl rounded-bl-md px-5 py-3.5 flex items-center gap-3">
                <div className="flex gap-1">
                  <div className="w-1.5 h-1.5 rounded-full bg-[#c0c1ff] animate-bounce" style={{animationDelay:'0ms'}} />
                  <div className="w-1.5 h-1.5 rounded-full bg-[#c0c1ff] animate-bounce" style={{animationDelay:'150ms'}} />
                  <div className="w-1.5 h-1.5 rounded-full bg-[#c0c1ff] animate-bounce" style={{animationDelay:'300ms'}} />
                </div>
                <span className="text-sm text-[#c7c4d7]">Thinking...</span>
              </div>
            </div>
          )}
          <div ref={messagesEndRef} />
        </div>

        <form onSubmit={sendMessage} className="p-4 border-t border-[#1E1E20]">
          <div className="flex gap-3 items-center max-w-4xl mx-auto">
            <input value={input} onChange={e => setInput(e.target.value)}
              placeholder={activeSession ? "Ask your mentor..." : "Create a session first"}
              disabled={loading || !activeSession}
              className="flex-1 bg-[#1c1b1c] border border-[#1E1E20] rounded-xl px-5 py-3.5 text-sm text-[#e5e2e3] placeholder-[#555] outline-none focus:border-[#c0c1ff] transition-colors disabled:opacity-40" />
            <button type="submit" disabled={loading || !activeSession || !input.trim()}
              className="w-11 h-11 bg-[#c0c1ff] rounded-xl flex items-center justify-center hover:opacity-90 transition-opacity disabled:opacity-30 shrink-0">
              <span className="material-symbols-outlined text-[#1000a9]">send</span>
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
