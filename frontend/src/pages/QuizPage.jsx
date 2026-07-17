import { useState, useEffect } from 'react';
import api from '../services/api';

const QUESTION_COUNTS = [5, 10, 15, 20, 30, 50];

export default function QuizPage() {
  const [history, setHistory] = useState([]);
  const [activeQuiz, setActiveQuiz] = useState(null);
  const [answers, setAnswers] = useState({});
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [currentQ, setCurrentQ] = useState(0);
  const [error, setError] = useState('');
  const [genForm, setGenForm] = useState({ topic: '', difficulty: 'medium', num_questions: 10, quiz_type: 'mcq' });

  useEffect(() => { loadHistory(); }, []);
  const loadHistory = () => { api.get('/quiz/history/list').then(res => setHistory(res.data.data || [])).catch(() => {}); };

  const generateQuiz = async (e) => {
    e.preventDefault(); setLoading(true); setError('');
    try { const res = await api.post('/quiz/generate', genForm); setActiveQuiz(res.data.data); setAnswers({}); setResult(null); setCurrentQ(0); loadHistory(); }
    catch (err) { setError(err.response?.data?.message || 'Failed to generate quiz'); }
    setLoading(false);
  };

  const submitQuiz = async () => {
    if (!activeQuiz) return; setLoading(true);
    try { const res = await api.post(`/quiz/${activeQuiz.id}/submit`, { answers: Object.keys(answers).map(qid => ({ question_id: qid, answer: answers[qid] })) }); setResult(res.data.data); loadHistory(); }
    catch { setError('Failed to submit quiz'); } setLoading(false);
  };

  // ---- ACTIVE QUIZ ----
  if (activeQuiz && !result) {
    const questions = activeQuiz.questions || [];
    const q = questions[currentQ];
    const totalQ = questions.length;
    const answered = Object.keys(answers).length;
    return (
      <div className="p-8 max-w-5xl mx-auto">
        <div className="flex justify-between items-center mb-8">
          <div>
            <h1 className="text-xl font-semibold text-[#e5e2e3]">{activeQuiz.title}</h1>
            <p className="text-sm text-[#c7c4d7] mt-1">Question {currentQ + 1} of {totalQ}</p>
          </div>
          <button onClick={() => { setActiveQuiz(null); setAnswers({}); }}
            className="flex items-center gap-2 px-4 py-2 text-sm text-[#ffb4ab] hover:bg-[#93000a]/20 rounded-lg transition-colors">
            <span className="material-symbols-outlined text-lg">close</span>Exit
          </button>
        </div>

        <div className="h-1 w-full bg-[#1E1E20] rounded-full mb-8 overflow-hidden">
          <div className="h-full bg-[#c0c1ff] transition-all" style={{ width: `${(answered / totalQ) * 100}%` }} />
        </div>

        <div className="flex gap-6">
          <div className="bg-[#1c1b1c] border border-[#1E1E20] rounded-xl p-3 w-20 shrink-0">
            <div className="grid grid-cols-2 gap-1.5">
              {questions.map((qi, i) => (
                <button key={qi.id} onClick={() => setCurrentQ(i)}
                  className={`w-8 h-8 rounded-md text-xs font-semibold transition-all ${i === currentQ ? 'bg-[#c0c1ff] text-[#1000a9]' : answers[qi.id] ? 'bg-[#c0c1ff]/20 text-[#c0c1ff]' : 'bg-[#131314] text-[#c7c4d7] hover:bg-[#201f20]'}`}>
                  {i + 1}
                </button>
              ))}
            </div>
          </div>

          <div className="flex-1 bg-[#1c1b1c] border border-[#1E1E20] rounded-xl p-8">
            {q && (
              <>
                <p className="text-base font-medium text-[#e5e2e3] mb-6 leading-relaxed">{q.question}</p>
                {q.options?.map(opt => (
                  <label key={opt} className={`flex items-center gap-4 p-4 mb-2 rounded-lg cursor-pointer border transition-all ${answers[q.id] === opt ? 'bg-[#c0c1ff]/10 border-[#c0c1ff]/40 text-[#e5e2e3]' : 'bg-[#131314] border-[#1E1E20] text-[#c7c4d7] hover:border-[#353436]'}`}>
                    <div className={`w-5 h-5 rounded-full border-2 flex items-center justify-center shrink-0 ${answers[q.id] === opt ? 'border-[#c0c1ff] bg-[#c0c1ff]' : 'border-[#353436]'}`}>
                      {answers[q.id] === opt && <div className="w-2 h-2 rounded-full bg-[#1000a9]" />}
                    </div>
                    <input type="radio" name={q.id} value={opt} checked={answers[q.id] === opt} onChange={() => setAnswers(p => ({ ...p, [q.id]: opt }))} className="sr-only" />
                    <span className="text-sm">{opt}</span>
                  </label>
                ))}
                {!q.options && (
                  <textarea rows={4} placeholder="Type your answer..." value={answers[q.id] || ''} onChange={e => setAnswers(p => ({ ...p, [q.id]: e.target.value }))}
                    className="w-full bg-[#131314] border border-[#1E1E20] rounded-lg px-4 py-3 text-sm text-[#e5e2e3] placeholder-[#555] outline-none focus:border-[#c0c1ff] transition-colors" />
                )}
              </>
            )}
            <div className="flex justify-between mt-8">
              <button disabled={currentQ === 0} onClick={() => setCurrentQ(c => c - 1)}
                className="flex items-center gap-2 px-5 py-2.5 text-sm text-[#c7c4d7] hover:text-[#e5e2e3] bg-[#131314] border border-[#1E1E20] rounded-lg transition-colors disabled:opacity-30">
                <span className="material-symbols-outlined text-lg">arrow_back</span>Previous
              </button>
              {currentQ < totalQ - 1 ? (
                <button onClick={() => setCurrentQ(c => c + 1)}
                  className="flex items-center gap-2 px-5 py-2.5 text-sm font-semibold bg-[#c0c1ff] text-[#1000a9] rounded-lg hover:opacity-90 transition-opacity">
                  Next<span className="material-symbols-outlined text-lg">arrow_forward</span>
                </button>
              ) : (
                <button onClick={submitQuiz} disabled={loading || answered < totalQ}
                  className="px-6 py-2.5 text-sm font-semibold bg-[#c0c1ff] text-[#1000a9] rounded-lg hover:opacity-90 transition-opacity disabled:opacity-50">
                  {loading ? 'Submitting...' : `Submit (${answered}/${totalQ})`}
                </button>
              )}
            </div>
          </div>
        </div>
      </div>
    );
  }

  // ---- RESULTS ----
  if (result) {
    return (
      <div className="p-8 max-w-3xl mx-auto">
        <div className="bg-[#1c1b1c] border border-[#1E1E20] rounded-xl p-10 text-center mb-8">
          <div className={`text-6xl font-light tracking-tighter ${result.percentage >= 70 ? 'text-[#ffb783]' : result.percentage >= 40 ? 'text-[#c0c1ff]' : 'text-[#ffb4ab]'}`}>
            {result.percentage}%
          </div>
          <p className="text-lg text-[#e5e2e3] mt-3">{result.score} / {result.total} correct</p>
          <p className="text-sm text-[#ffb783] mt-1">+{result.xp_earned} XP earned</p>
        </div>

        <div className="space-y-2">
          {result.results?.map((r, i) => (
            <div key={r.question_id} className={`bg-[#1c1b1c] border rounded-xl p-5 ${r.is_correct ? 'border-[#c0c1ff]/30' : 'border-[#ffb4ab]/30'}`}>
              <div className="flex justify-between mb-2">
                <span className="text-sm font-medium text-[#e5e2e3]">Q{i + 1}</span>
                <span className="text-xs font-semibold">{r.is_correct ? <span className="text-[#c0c1ff]">✓ Correct</span> : <span className="text-[#ffb4ab]">✗ Incorrect</span>}</span>
              </div>
              <p className="text-sm text-[#c7c4d7]">Your answer: <span className="text-[#e5e2e3]">{r.user_answer}</span></p>
              {!r.is_correct && <p className="text-sm text-[#ffb783] mt-1">Correct: {r.correct_answer}</p>}
              {r.explanation && <p className="text-xs text-[#c7c4d7]/60 mt-2">{r.explanation}</p>}
            </div>
          ))}
        </div>

        <button onClick={() => { setActiveQuiz(null); setResult(null); }}
          className="mt-8 px-8 py-3 bg-[#c0c1ff] text-[#1000a9] rounded-lg text-sm font-semibold hover:opacity-90 transition-opacity">
          Back to Quizzes
        </button>
      </div>
    );
  }

  // ---- HOME ----
  return (
    <div className="p-8 max-w-6xl mx-auto">
      <div className="mb-10">
        <h1 className="text-xl font-semibold text-[#e5e2e3]">Quizzes</h1>
        <p className="text-sm text-[#c7c4d7] mt-1">Test your knowledge and earn XP</p>
      </div>
      {error && <div className="mb-6 px-4 py-3 bg-[#93000a]/10 border border-[#93000a]/30 rounded-lg text-sm text-[#ffb4ab]">{error}</div>}

      <div className="grid grid-cols-12 gap-6">
        <div className="col-span-12 lg:col-span-5 bg-[#1c1b1c] border border-[#1E1E20] rounded-xl p-8">
          <h3 className="text-sm font-semibold uppercase tracking-widest text-[#c7c4d7] mb-6">Generate New Quiz</h3>
          <form onSubmit={generateQuiz} className="space-y-5">
            <div>
              <label className="block text-[11px] font-medium text-[#c7c4d7] uppercase tracking-wider mb-2">Topic</label>
              <input value={genForm.topic} onChange={e => setGenForm({ ...genForm, topic: e.target.value })} placeholder="e.g. React Hooks, Python OOP" required
                className="w-full bg-[#131314] border border-[#1E1E20] rounded-lg px-4 py-3 text-sm text-[#e5e2e3] placeholder-[#555] outline-none focus:border-[#c0c1ff] transition-colors" />
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-[11px] font-medium text-[#c7c4d7] uppercase tracking-wider mb-2">Type</label>
                <select value={genForm.quiz_type} onChange={e => setGenForm({ ...genForm, quiz_type: e.target.value })}
                  className="w-full bg-[#131314] border border-[#1E1E20] rounded-lg px-4 py-3 text-sm text-[#e5e2e3] outline-none focus:border-[#c0c1ff] transition-colors">
                  <option value="mcq">Multiple Choice</option><option value="coding">Coding</option>
                  <option value="flashcard">Flashcard</option><option value="mixed">Mixed</option>
                </select>
              </div>
              <div>
                <label className="block text-[11px] font-medium text-[#c7c4d7] uppercase tracking-wider mb-2">Difficulty</label>
                <select value={genForm.difficulty} onChange={e => setGenForm({ ...genForm, difficulty: e.target.value })}
                  className="w-full bg-[#131314] border border-[#1E1E20] rounded-lg px-4 py-3 text-sm text-[#e5e2e3] outline-none focus:border-[#c0c1ff] transition-colors">
                  <option value="easy">Easy</option><option value="medium">Medium</option><option value="hard">Hard</option>
                </select>
              </div>
            </div>
            <div>
              <label className="block text-[11px] font-medium text-[#c7c4d7] uppercase tracking-wider mb-2">Questions</label>
              <div className="flex gap-2 flex-wrap">
                {QUESTION_COUNTS.map(n => (
                  <button key={n} type="button" onClick={() => setGenForm({ ...genForm, num_questions: n })}
                    className={`px-3.5 py-1.5 rounded-md text-xs font-medium transition-all ${genForm.num_questions === n ? 'bg-[#c0c1ff] text-[#1000a9]' : 'bg-[#131314] text-[#c7c4d7] border border-[#1E1E20] hover:border-[#353436]'}`}>
                    {n}
                  </button>
                ))}
              </div>
            </div>
            <button disabled={loading}
              className="w-full py-3 bg-[#c0c1ff] text-[#1000a9] rounded-lg text-sm font-semibold hover:opacity-90 transition-opacity disabled:opacity-50">
              {loading ? '🤖 Generating...' : 'Start Quiz'}
            </button>
          </form>
        </div>

        <div className="col-span-12 lg:col-span-7 bg-[#1c1b1c] border border-[#1E1E20] rounded-xl overflow-hidden">
          <div className="p-6 border-b border-[#1E1E20]">
            <h3 className="text-sm font-semibold uppercase tracking-widest text-[#c7c4d7]">Quiz History</h3>
          </div>
          <div className="p-6 space-y-3">
            {history.length === 0 ? (
              <p className="text-sm text-[#c7c4d7] font-light">No quizzes taken yet. Generate one to get started!</p>
            ) : (
              history.map(h => (
                <div key={h.quiz_id} className="flex items-center justify-between p-4 bg-[#131314] border border-[#1E1E20] rounded-lg">
                  <div>
                    <p className="text-sm font-normal text-[#e5e2e3]">{h.title}</p>
                    <p className="text-[10px] text-[#c7c4d7] mt-1">{new Date(h.completed_at).toLocaleDateString()}</p>
                  </div>
                  <div className="text-right">
                    <p className={`text-sm font-semibold ${h.percentage >= 70 ? 'text-[#ffb783]' : 'text-[#ffb4ab]'}`}>{h.percentage}%</p>
                    <p className="text-[10px] text-[#c0c1ff]">+{h.xp_earned} XP</p>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
