import { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import api from '../services/api';

// --- Constants ---
const DIFF_COLORS = { easy: '#c0c1ff', medium: '#ffb783', hard: '#ffb4ab' };
const RESOURCE_ICONS = {
  docs: 'menu_book',
  video: 'play_circle',
  article: 'article',
  practice: 'code',
  github: 'link',
  course: 'school',
  book: 'auto_stories',
  website: 'language',
  project: 'build',
};

// --- Animation Variants ---
const containerVariants = {
  hidden: { opacity: 0 },
  visible: {
    opacity: 1,
    transition: { staggerChildren: 0.06, delayChildren: 0.1 },
  },
};

const itemVariants = {
  hidden: { y: 20, opacity: 0 },
  visible: { y: 0, opacity: 1, transition: { type: 'spring', stiffness: 350, damping: 25 } },
};

const fadeInUp = {
  hidden: { y: 30, opacity: 0 },
  visible: { y: 0, opacity: 1, transition: { type: 'spring', stiffness: 400, damping: 30 } },
};

const expandVariants = {
  collapsed: { height: 0, opacity: 0 },
  expanded: { height: 'auto', opacity: 1, transition: { duration: 0.3, ease: 'easeInOut' } },
};

// --- Main Component ---
export default function RoadmapPage() {
  const [view, setView] = useState('list');
  const [roadmaps, setRoadmaps] = useState([]);
  const [activeRoadmap, setActiveRoadmap] = useState(null);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState('');
  const [filter, setFilter] = useState('');
  const [search, setSearch] = useState('');
  const [daySearch, setDaySearch] = useState('');
  const [hideCompleted, setHideCompleted] = useState(false);
  const [expandedDays, setExpandedDays] = useState({});
  const [lessons, setLessons] = useState({});
  const [lessonLoading, setLessonLoading] = useState({});
  const [quizModal, setQuizModal] = useState(null);
  const [quizLoading, setQuizLoading] = useState(false);
  const [activeQuiz, setActiveQuiz] = useState(null);
  const [quizAnswers, setQuizAnswers] = useState({});
  const [quizResult, setQuizResult] = useState(null);
  const [form, setForm] = useState({
    goal: '',
    skill_level: 'beginner',
    learning_style: 'structured',
    available_hours_per_week: 10,
    target_date: '',
  });

  // --- Effects & Handlers ---
  useEffect(() => { loadRoadmaps(); }, [filter]);

  const loadRoadmaps = () => {
    setLoading(true);
    const params = new URLSearchParams();
    if (filter) params.set('status', filter);
    api
      .get(`/roadmap/list?${params}`)
      .then((r) => setRoadmaps(r.data.data.items || []))
      .catch(() => setRoadmaps([]))
      .finally(() => setLoading(false));
  };

  const loadDetail = (id) => {
    setLoading(true);
    api
      .get(`/roadmap/${id}`)
      .then((r) => {
        setActiveRoadmap(r.data.data);
        setView('detail');
      })
      .catch(() => setError('Failed to load roadmap'))
      .finally(() => setLoading(false));
  };

  const generate = async (e) => {
    e.preventDefault();
    setGenerating(true);
    setError('');
    try {
      const res = await api.post('/roadmap/generate', form);
      setActiveRoadmap(res.data.data);
      setView('detail');
      loadRoadmaps();
    } catch (err) {
      setError(err.response?.data?.message || 'Generation failed');
    } finally {
      setGenerating(false);
    }
  };

  const toggleTask = async (taskId) => {
    try {
      await api.post('/progress/toggle', { task_id: taskId });
      if (activeRoadmap) loadDetail(activeRoadmap.id);
    } catch {}
  };

  const toggleDay = async (taskId) => {
    const n = !expandedDays[taskId];
    setExpandedDays((p) => ({ ...p, [taskId]: n }));
    if (n && !lessons[taskId]) {
      setLessonLoading((p) => ({ ...p, [taskId]: true }));
      try {
        const res = await api.get(`/roadmap/task/${taskId}/lesson`);
        setLessons((p) => ({ ...p, [taskId]: res.data.data }));
      } catch {}
      finally {
        setLessonLoading((p) => ({ ...p, [taskId]: false }));
      }
    }
  };

  const deleteRoadmap = async (id) => {
    if (!confirm('Delete this roadmap?')) return;
    try {
      await api.delete(`/roadmap/${id}`);
      loadRoadmaps();
      if (activeRoadmap?.id === id) {
        setActiveRoadmap(null);
        setView('list');
      }
    } catch {}
  };

  const updateRoadmap = async (id, updates) => {
    try {
      await api.patch(`/roadmap/${id}`, updates);
      loadRoadmaps();
    } catch {}
  };

  const setFormField = (key, value) => setForm((f) => ({ ...f, [key]: value }));

  const filtered = search
    ? roadmaps.filter((r) => r.title.toLowerCase().includes(search.toLowerCase()))
    : roadmaps;

  // --- Quiz Handlers ---
  const openQuizModal = (task) => {
    setQuizModal({
      task,
      numQuestions: 5,
      difficulty: task.difficulty || 'medium',
      quizType: 'mcq',
    });
  };

  const generateTaskQuiz = async () => {
    if (!quizModal) return;
    setQuizLoading(true);
    try {
      const res = await api.post(`/quiz/generate-for-task/${quizModal.task.id}`, {
        num_questions: quizModal.numQuestions,
        difficulty: quizModal.difficulty,
        quiz_type: quizModal.quizType,
        regenerate: !!quizModal.task.quiz_id,
      });
      setActiveQuiz(res.data.data);
      setQuizAnswers({});
      setQuizResult(null);
      setQuizModal(null);
    } catch (err) {
      setError(err.response?.data?.message || 'Quiz gen failed');
    } finally {
      setQuizLoading(false);
    }
  };

  const submitQuiz = async () => {
    if (!activeQuiz) return;
    setQuizLoading(true);
    try {
      const res = await api.post(`/quiz/${activeQuiz.id}/submit`, {
        answers: Object.entries(quizAnswers).map(([qid, ans]) => ({
          question_id: qid,
          answer: ans,
        })),
      });
      setQuizResult(res.data.data);
      if (activeRoadmap) loadDetail(activeRoadmap.id);
    } catch {}
    finally {
      setQuizLoading(false);
    }
  };

  // ---- RENDER: QUIZ TAKING ----
  if (activeQuiz && !quizResult) {
    const qs = activeQuiz.questions || [];
    return (
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        exit={{ opacity: 0, y: -20 }}
        className="p-8 max-w-3xl mx-auto"
      >
        <div className="flex justify-between items-center mb-6">
          <div>
            <h1 className="text-xl font-semibold text-[#e5e2e3]">{activeQuiz.title}</h1>
            <p className="text-sm text-[#c7c4d7] mt-1">{qs.length} questions</p>
          </div>
          <motion.button
            whileHover={{ scale: 1.05 }}
            whileTap={{ scale: 0.95 }}
            onClick={() => setActiveQuiz(null)}
            className="flex items-center gap-2 px-4 py-2 text-sm text-[#ffb4ab] hover:bg-[#93000a]/20 rounded-lg transition-colors"
          >
            <span className="material-symbols-outlined text-lg">close</span>Exit
          </motion.button>
        </div>

        <motion.div variants={containerVariants} initial="hidden" animate="visible" className="space-y-3">
          {qs.map((q, i) => (
            <motion.div
              key={q.id}
              variants={itemVariants}
              className="bg-[#1c1b1c] border border-[#1E1E20] rounded-xl p-6"
            >
              <p className="text-sm font-medium text-[#e5e2e3] mb-4">
                {i + 1}. {q.question}
              </p>
              {q.options?.map((opt) => (
                <motion.label
                  key={opt}
                  whileHover={{ scale: 1.01, backgroundColor: '#201f20' }}
                  className={`flex items-center gap-3 p-3 mb-1.5 rounded-lg cursor-pointer border text-sm transition-all ${
                    quizAnswers[q.id] === opt
                      ? 'bg-[#c0c1ff]/10 border-[#c0c1ff]/40 text-[#e5e2e3]'
                      : 'bg-[#131314] border-[#1E1E20] text-[#c7c4d7] hover:border-[#353436]'
                  }`}
                >
                  <input
                    type="radio"
                    name={q.id}
                    value={opt}
                    checked={quizAnswers[q.id] === opt}
                    onChange={() => setQuizAnswers((p) => ({ ...p, [q.id]: opt }))}
                    className="sr-only"
                  />
                  <div
                    className={`w-4 h-4 rounded-full border-2 flex items-center justify-center shrink-0 ${
                      quizAnswers[q.id] === opt
                        ? 'border-[#c0c1ff] bg-[#c0c1ff]'
                        : 'border-[#353436]'
                    }`}
                  >
                    {quizAnswers[q.id] === opt && (
                      <div className="w-1.5 h-1.5 rounded-full bg-[#1000a9]" />
                    )}
                  </div>
                  {opt}
                </motion.label>
              ))}
              {!q.options && (
                <textarea
                  rows={3}
                  placeholder="Your answer..."
                  value={quizAnswers[q.id] || ''}
                  onChange={(e) =>
                    setQuizAnswers((p) => ({ ...p, [q.id]: e.target.value }))
                  }
                  className="w-full bg-[#131314] border border-[#1E1E20] rounded-lg px-4 py-3 text-sm text-[#e5e2e3] placeholder-[#555] outline-none focus:border-[#c0c1ff]"
                />
              )}
            </motion.div>
          ))}
        </motion.div>

        <motion.button
          whileHover={{ scale: 1.02 }}
          whileTap={{ scale: 0.98 }}
          onClick={submitQuiz}
          disabled={quizLoading || Object.keys(quizAnswers).length < qs.length}
          className="mt-6 px-8 py-3 bg-[#c0c1ff] text-[#1000a9] rounded-lg text-sm font-semibold hover:opacity-90 disabled:opacity-50"
        >
          {quizLoading
            ? 'Submitting...'
            : `Submit (${Object.keys(quizAnswers).length}/${qs.length})`}
        </motion.button>
      </motion.div>
    );
  }

  // ---- RENDER: QUIZ RESULT ----
  if (quizResult) {
    return (
      <motion.div
        initial={{ opacity: 0, scale: 0.95 }}
        animate={{ opacity: 1, scale: 1 }}
        className="p-8 max-w-3xl mx-auto"
      >
        <div className="bg-[#1c1b1c] border border-[#1E1E20] rounded-xl p-10 text-center mb-6">
          <motion.div
            initial={{ scale: 0 }}
            animate={{ scale: 1 }}
            transition={{ type: 'spring', stiffness: 300, damping: 20 }}
            className={`text-6xl font-light ${
              quizResult.percentage >= 70 ? 'text-[#ffb783]' : 'text-[#ffb4ab]'
            }`}
          >
            {quizResult.percentage}%
          </motion.div>
          <p className="text-lg text-[#e5e2e3] mt-2">
            {quizResult.score}/{quizResult.total} correct · +{quizResult.xp_earned} XP
          </p>
        </div>

        <motion.div variants={containerVariants} initial="hidden" animate="visible" className="space-y-2">
          {quizResult.results?.map((r, i) => (
            <motion.div
              key={r.question_id}
              variants={itemVariants}
              className={`bg-[#1c1b1c] border rounded-xl p-4 ${
                r.is_correct ? 'border-[#c0c1ff]/30' : 'border-[#ffb4ab]/30'
              }`}
            >
              <div className="flex justify-between mb-1">
                <span className="text-sm font-medium text-[#e5e2e3]">Q{i + 1}</span>
                <span className="text-xs">
                  {r.is_correct ? (
                    <span className="text-[#c0c1ff]">✓ Correct</span>
                  ) : (
                    <span className="text-[#ffb4ab]">✗ Incorrect</span>
                  )}
                </span>
              </div>
              <p className="text-xs text-[#c7c4d7]">Your: {r.user_answer}</p>
              {!r.is_correct && (
                <p className="text-xs text-[#ffb783] mt-1">Correct: {r.correct_answer}</p>
              )}
              {r.explanation && (
                <p className="text-[10px] text-[#c7c4d7]/60 mt-1">{r.explanation}</p>
              )}
            </motion.div>
          ))}
        </motion.div>

        <motion.button
          whileHover={{ scale: 1.02 }}
          whileTap={{ scale: 0.98 }}
          onClick={() => {
            setQuizResult(null);
            setActiveQuiz(null);
          }}
          className="mt-6 px-6 py-3 bg-[#c0c1ff] text-[#1000a9] rounded-lg text-sm font-semibold hover:opacity-90"
        >
          Back to Roadmap
        </motion.button>
      </motion.div>
    );
  }

  // ---- RENDER: GENERATE ----
  if (view === 'generate') {
    return (
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        exit={{ opacity: 0, y: -20 }}
        className="p-8 max-w-xl mx-auto"
      >
        <div className="flex justify-between items-center mb-10">
          <div>
            <h1 className="text-xl font-semibold text-[#e5e2e3]">Generate Roadmap</h1>
            <p className="text-sm text-[#c7c4d7] mt-1">Create a personalized learning path</p>
          </div>
          <motion.button
            whileHover={{ scale: 1.05 }}
            whileTap={{ scale: 0.95 }}
            onClick={() => setView('list')}
            className="flex items-center gap-2 px-4 py-2 text-sm text-[#c7c4d7] hover:text-[#e5e2e3] bg-[#1c1b1c] border border-[#1E1E20] rounded-lg transition-colors"
          >
            <span className="material-symbols-outlined text-lg">arrow_back</span>Back
          </motion.button>
        </div>

        {error && (
          <motion.div
            initial={{ opacity: 0, y: -10 }}
            animate={{ opacity: 1, y: 0 }}
            className="mb-6 px-4 py-3 bg-[#93000a]/10 border border-[#93000a]/30 rounded-lg text-sm text-[#ffb4ab]"
          >
            {error}
          </motion.div>
        )}

        <motion.div
          initial={{ y: 30, opacity: 0 }}
          animate={{ y: 0, opacity: 1 }}
          transition={{ type: 'spring', stiffness: 400, damping: 30 }}
          className="bg-[#1c1b1c] border border-[#1E1E20] rounded-xl p-8"
        >
          <form onSubmit={generate} className="space-y-5">
            <div>
              <label className="block text-[11px] font-medium text-[#c7c4d7] uppercase tracking-wider mb-2">
                Learning Goal
              </label>
              <input
                className="w-full bg-[#131314] border border-[#1E1E20] rounded-lg px-4 py-3 text-sm text-[#e5e2e3] placeholder-[#555] outline-none focus:border-[#c0c1ff] transition-colors"
                placeholder="e.g. Master React.js"
                value={form.goal}
                onChange={(e) => setFormField('goal', e.target.value)}
                required
              />
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-[11px] font-medium text-[#c7c4d7] uppercase tracking-wider mb-2">
                  Skill Level
                </label>
                <select
                  className="w-full bg-[#131314] border border-[#1E1E20] rounded-lg px-4 py-3 text-sm text-[#e5e2e3] outline-none focus:border-[#c0c1ff]"
                  value={form.skill_level}
                  onChange={(e) => setFormField('skill_level', e.target.value)}
                >
                  <option value="beginner">Beginner</option>
                  <option value="intermediate">Intermediate</option>
                  <option value="advanced">Advanced</option>
                </select>
              </div>
              <div>
                <label className="block text-[11px] font-medium text-[#c7c4d7] uppercase tracking-wider mb-2">
                  Learning Style
                </label>
                <select
                  className="w-full bg-[#131314] border border-[#1E1E20] rounded-lg px-4 py-3 text-sm text-[#e5e2e3] outline-none focus:border-[#c0c1ff]"
                  value={form.learning_style}
                  onChange={(e) => setFormField('learning_style', e.target.value)}
                >
                  <option value="structured">Structured</option>
                  <option value="project-based">Project‑Based</option>
                  <option value="visual">Visual</option>
                  <option value="reading">Reading</option>
                  <option value="mixed">Mixed</option>
                </select>
              </div>
              <div>
                <label className="block text-[11px] font-medium text-[#c7c4d7] uppercase tracking-wider mb-2">
                  Hours/Week
                </label>
                <input
                  className="w-full bg-[#131314] border border-[#1E1E20] rounded-lg px-4 py-3 text-sm text-[#e5e2e3] outline-none focus:border-[#c0c1ff]"
                  type="number"
                  min="1"
                  max="40"
                  value={form.available_hours_per_week}
                  onChange={(e) => setFormField('available_hours_per_week', +e.target.value)}
                />
              </div>
              <div>
                <label className="block text-[11px] font-medium text-[#c7c4d7] uppercase tracking-wider mb-2">
                  Target Date
                </label>
                <input
                  className="w-full bg-[#131314] border border-[#1E1E20] rounded-lg px-4 py-3 text-sm text-[#e5e2e3] outline-none focus:border-[#c0c1ff]"
                  type="date"
                  value={form.target_date}
                  onChange={(e) => setFormField('target_date', e.target.value)}
                  required
                />
              </div>
            </div>

            <motion.button
              whileHover={{ scale: 1.02 }}
              whileTap={{ scale: 0.98 }}
              disabled={generating}
              className="w-full py-3 bg-[#c0c1ff] text-[#1000a9] rounded-lg text-sm font-semibold hover:opacity-90 disabled:opacity-50"
            >
              {generating ? '🤖 Generating with AI...' : 'Generate Roadmap'}
            </motion.button>
          </form>
        </motion.div>
      </motion.div>
    );
  }

  // ---- RENDER: DETAIL ----
  if (view === 'detail' && activeRoadmap) {
    const weeks = activeRoadmap.weeks || [];
    const allTasks = weeks.flatMap((w) => w.tasks || []);
    const total = allTasks.length;
    const done = allTasks.filter((t) => t.is_completed).length;
    const pct = total > 0 ? ((done / total) * 100).toFixed(0) : 0;

    return (
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        exit={{ opacity: 0 }}
        className="flex gap-6 p-8"
      >
        {/* Sidebar Progress */}
        <div className="w-56 shrink-0 hidden lg:block">
          <div className="bg-[#1c1b1c] border border-[#1E1E20] rounded-xl p-6 sticky top-8">
            <h4 className="text-sm font-semibold uppercase tracking-widest text-[#c7c4d7] mb-4">
              Progress
            </h4>
            <div className="text-center mb-4">
              <motion.div
                initial={{ scale: 0 }}
                animate={{ scale: 1 }}
                transition={{ type: 'spring', stiffness: 300 }}
                className="text-3xl font-light text-[#c0c1ff]"
              >
                {pct}%
              </motion.div>
              <div className="text-[10px] text-[#c7c4d7] mt-1">
                {done}/{total} tasks
              </div>
            </div>
            <div className="h-1 w-full bg-[#1E1E20] rounded-full overflow-hidden mb-4">
              <motion.div
                initial={{ width: 0 }}
                animate={{ width: `${pct}%` }}
                transition={{ duration: 1, ease: 'easeOut' }}
                className="h-full bg-[#c0c1ff]"
              />
            </div>

            {weeks.map((w) => {
              const wT = (w.tasks || []).length;
              const wD = (w.tasks || []).filter((t) => t.is_completed).length;
              const wpct = wT > 0 ? (wD / wT) * 100 : 0;
              return (
                <div key={w.id} className="mb-2">
                  <div className="flex justify-between text-[10px] text-[#c7c4d7] mb-1">
                    <span>W{w.week_number}</span>
                    <span>{wpct.toFixed(0)}%</span>
                  </div>
                  <div className="h-0.5 w-full bg-[#1E1E20] rounded-full overflow-hidden">
                    <motion.div
                      initial={{ width: 0 }}
                      animate={{ width: `${wpct}%` }}
                      transition={{ duration: 0.8 }}
                      className="h-full bg-[#c0c1ff]/50"
                    />
                  </div>
                </div>
              );
            })}

            <motion.button
              whileHover={{ scale: 1.02 }}
              whileTap={{ scale: 0.98 }}
              onClick={() => {
                setView('list');
                setActiveRoadmap(null);
              }}
              className="w-full flex items-center justify-center gap-2 mt-6 px-4 py-2 text-sm text-[#c7c4d7] hover:text-[#e5e2e3] bg-[#131314] border border-[#1E1E20] rounded-lg transition-colors"
            >
              <span className="material-symbols-outlined text-lg">arrow_back</span>Back
            </motion.button>
          </div>
        </div>

        {/* Main Content */}
        <div className="flex-1 min-w-0">
          <motion.div
            initial={{ y: -10, opacity: 0 }}
            animate={{ y: 0, opacity: 1 }}
            transition={{ type: 'spring', stiffness: 300 }}
            className="mb-8"
          >
            <h1 className="text-xl font-semibold text-[#e5e2e3]">{activeRoadmap.title}</h1>
            <p className="text-sm text-[#c7c4d7] mt-1">
              {activeRoadmap.goal} · {activeRoadmap.skill_level} · {weeks.length} weeks
            </p>
          </motion.div>

          <div className="flex gap-3 items-center mb-6">
            <input
              className="flex-1 max-w-xs bg-[#1c1b1c] border border-[#1E1E20] rounded-lg px-4 py-2.5 text-sm text-[#e5e2e3] placeholder-[#555] outline-none focus:border-[#c0c1ff]"
              placeholder="Search topics..."
              value={daySearch}
              onChange={(e) => setDaySearch(e.target.value)}
            />
            <label className="flex items-center gap-2 text-xs text-[#c7c4d7] cursor-pointer select-none">
              <input
                type="checkbox"
                checked={hideCompleted}
                onChange={(e) => setHideCompleted(e.target.checked)}
                className="accent-[#c0c1ff]"
              />
              Hide completed
            </label>
          </div>

          {/* Quiz Modal */}
          <AnimatePresence>
            {quizModal && (
              <motion.div
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0 }}
                className="fixed inset-0 bg-black/60 backdrop-blur-sm z-50 flex items-center justify-center"
                onClick={() => setQuizModal(null)}
              >
                <motion.div
                  initial={{ scale: 0.9, opacity: 0 }}
                  animate={{ scale: 1, opacity: 1 }}
                  exit={{ scale: 0.9, opacity: 0 }}
                  transition={{ type: 'spring', stiffness: 300, damping: 25 }}
                  className="bg-[#1c1b1c] border border-[#1E1E20] rounded-xl p-8 w-[420px] max-w-[90vw]"
                  onClick={(e) => e.stopPropagation()}
                >
                  <h3 className="text-base font-semibold text-[#e5e2e3] mb-6">
                    🧠 Quiz: {quizModal.task.title}
                  </h3>
                  <div className="mb-4">
                    <label className="block text-[11px] font-medium text-[#c7c4d7] uppercase tracking-wider mb-2">
                      Questions
                    </label>
                    <div className="flex gap-2">
                      {[3, 5, 10, 15].map((n) => (
                        <button
                          key={n}
                          type="button"
                          onClick={() =>
                            setQuizModal((m) => ({ ...m, numQuestions: n }))
                          }
                          className={`px-3 py-1.5 rounded-md text-xs font-medium transition-all ${
                            quizModal.numQuestions === n
                              ? 'bg-[#c0c1ff] text-[#1000a9]'
                              : 'bg-[#131314] text-[#c7c4d7] border border-[#1E1E20] hover:border-[#353436]'
                          }`}
                        >
                          {n}
                        </button>
                      ))}
                    </div>
                  </div>
                  <div className="grid grid-cols-2 gap-3 mb-6">
                    <div>
                      <label className="block text-[11px] font-medium text-[#c7c4d7] uppercase tracking-wider mb-2">
                        Difficulty
                      </label>
                      <select
                        value={quizModal.difficulty}
                        onChange={(e) =>
                          setQuizModal((m) => ({ ...m, difficulty: e.target.value }))
                        }
                        className="w-full bg-[#131314] border border-[#1E1E20] rounded-lg px-3 py-2 text-sm text-[#e5e2e3] outline-none focus:border-[#c0c1ff]"
                      >
                        <option value="easy">Easy</option>
                        <option value="medium">Medium</option>
                        <option value="hard">Hard</option>
                      </select>
                    </div>
                    <div>
                      <label className="block text-[11px] font-medium text-[#c7c4d7] uppercase tracking-wider mb-2">
                        Type
                      </label>
                      <select
                        value={quizModal.quizType}
                        onChange={(e) =>
                          setQuizModal((m) => ({ ...m, quizType: e.target.value }))
                        }
                        className="w-full bg-[#131314] border border-[#1E1E20] rounded-lg px-3 py-2 text-sm text-[#e5e2e3] outline-none focus:border-[#c0c1ff]"
                      >
                        <option value="mcq">MCQ</option>
                        <option value="coding">Coding</option>
                        <option value="flashcard">Flashcard</option>
                        <option value="mixed">Mixed</option>
                      </select>
                    </div>
                  </div>
                  <div className="flex gap-2">
                    <motion.button
                      whileHover={{ scale: 1.02 }}
                      whileTap={{ scale: 0.98 }}
                      onClick={generateTaskQuiz}
                      disabled={quizLoading}
                      className="flex-1 py-2.5 bg-[#c0c1ff] text-[#1000a9] rounded-lg text-sm font-semibold hover:opacity-90 disabled:opacity-50"
                    >
                      {quizLoading ? 'Generating...' : 'Generate'}
                    </motion.button>
                    <motion.button
                      whileHover={{ scale: 1.02 }}
                      whileTap={{ scale: 0.98 }}
                      onClick={() => setQuizModal(null)}
                      className="px-4 py-2.5 bg-[#131314] border border-[#1E1E20] rounded-lg text-sm text-[#c7c4d7] hover:text-[#e5e2e3]"
                    >
                      Cancel
                    </motion.button>
                  </div>
                </motion.div>
              </motion.div>
            )}
          </AnimatePresence>

          {/* Weeks */}
          <motion.div variants={containerVariants} initial="hidden" animate="visible">
            {weeks.map((week) => {
              let tasks = week.tasks || [];
              if (daySearch)
                tasks = tasks.filter((t) =>
                  t.title.toLowerCase().includes(daySearch.toLowerCase())
                );
              if (hideCompleted) tasks = tasks.filter((t) => !t.is_completed);
              if (!tasks.length && daySearch) return null;

              return (
                <motion.div key={week.id} variants={itemVariants} className="mb-8">
                  <div className="flex justify-between items-center mb-3">
                    <h2 className="text-sm font-semibold uppercase tracking-widest text-[#c7c4d7]">
                      Week {week.week_number}: {week.theme}
                    </h2>
                    <span className="text-[10px] text-[#c7c4d7]">
                      {tasks.filter((t) => t.is_completed).length}/{tasks.length} done
                    </span>
                  </div>

                  <div className="space-y-2">
                    {tasks.map((task) => (
                      <DayCard
                        key={task.id}
                        task={task}
                        expanded={expandedDays[task.id]}
                        lesson={lessons[task.id]}
                        lessonLoading={lessonLoading[task.id]}
                        onToggle={() => toggleDay(task.id)}
                        onComplete={() => toggleTask(task.id)}
                        onCreateQuiz={() => openQuizModal(task)}
                        onTakeQuiz={async () => {
                          if (task.quiz_id) {
                            try {
                              const res = await api.get(`/quiz/${task.quiz_id}`);
                              setActiveQuiz(res.data.data);
                              setQuizAnswers({});
                              setQuizResult(null);
                            } catch {
                              openQuizModal(task);
                            }
                          } else {
                            openQuizModal(task);
                          }
                        }}
                      />
                    ))}
                  </div>
                </motion.div>
              );
            })}
          </motion.div>
        </div>
      </motion.div>
    );
  }

  // ---- RENDER: LIST ----
  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      className="p-8 max-w-6xl mx-auto"
    >
      <div className="flex justify-between items-center mb-10">
        <div>
          <h1 className="text-xl font-semibold text-[#e5e2e3]">My Roadmaps</h1>
          <p className="text-sm text-[#c7c4d7] mt-1">Manage your learning paths</p>
        </div>
        <motion.button
          whileHover={{ scale: 1.05 }}
          whileTap={{ scale: 0.95 }}
          onClick={() => setView('generate')}
          className="flex items-center gap-2 px-5 py-2.5 bg-[#c0c1ff] text-[#1000a9] rounded-lg text-xs font-semibold hover:opacity-90"
        >
          <span className="material-symbols-outlined text-lg">add</span>New Roadmap
        </motion.button>
      </div>

      <div className="flex gap-3 mb-6 items-center">
        <input
          className="flex-1 max-w-xs bg-[#1c1b1c] border border-[#1E1E20] rounded-lg px-4 py-2.5 text-sm text-[#e5e2e3] placeholder-[#555] outline-none focus:border-[#c0c1ff]"
          placeholder="Search..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
        <div className="flex gap-1 bg-[#1c1b1c] border border-[#1E1E20] rounded-lg p-1">
          {['', 'active', 'archived', 'favorite'].map((f) => (
            <motion.button
              key={f}
              whileHover={{ scale: 1.05 }}
              whileTap={{ scale: 0.95 }}
              onClick={() => setFilter(f)}
              className={`px-3 py-1.5 rounded-md text-xs font-medium transition-all ${
                filter === f
                  ? 'bg-[#131314] text-[#c0c1ff]'
                  : 'text-[#c7c4d7] hover:text-[#e5e2e3]'
              }`}
            >
              {f === '' ? 'All' : f.charAt(0).toUpperCase() + f.slice(1)}
            </motion.button>
          ))}
        </div>
      </div>

      {loading ? (
        <div className="flex items-center justify-center min-h-[40vh]">
          <motion.div
            animate={{ rotate: 360 }}
            transition={{ repeat: Infinity, duration: 1.5, ease: 'linear' }}
            className="w-8 h-8 border-2 border-[#c0c1ff] border-t-transparent rounded-full"
          />
        </div>
      ) : filtered.length === 0 ? (
        <motion.div
          initial={{ scale: 0.9, opacity: 0 }}
          animate={{ scale: 1, opacity: 1 }}
          className="bg-[#1c1b1c] border border-[#1E1E20] rounded-xl p-16 text-center"
        >
          <span className="material-symbols-outlined text-5xl text-[#c7c4d7] opacity-20 mb-4 block">
            map
          </span>
          <p className="text-sm text-[#c7c4d7] mb-6">No roadmaps found.</p>
          <motion.button
            whileHover={{ scale: 1.05 }}
            whileTap={{ scale: 0.95 }}
            onClick={() => setView('generate')}
            className="px-6 py-3 bg-[#c0c1ff] text-[#1000a9] rounded-lg text-sm font-semibold hover:opacity-90"
          >
            Create Your First Roadmap
          </motion.button>
        </motion.div>
      ) : (
        <motion.div
          variants={containerVariants}
          initial="hidden"
          animate="visible"
          className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4"
        >
          {filtered.map((rm) => (
            <motion.div
              key={rm.id}
              variants={itemVariants}
              whileHover={{ y: -4, borderColor: '#353436' }}
              className="bg-[#1c1b1c] border border-[#1E1E20] rounded-xl p-6 transition-colors cursor-pointer"
              onClick={() => loadDetail(rm.id)}
            >
              <div className="flex justify-between items-start mb-3">
                <h3 className="text-sm font-medium text-[#e5e2e3] flex-1">{rm.title}</h3>
                <div className="flex gap-1">
                  {rm.is_favorite && <span className="text-[#ffb783]">★</span>}
                  {rm.is_active && (
                    <span className="text-[9px] px-2 py-0.5 bg-[#c0c1ff]/10 text-[#c0c1ff] rounded uppercase font-semibold">
                      Active
                    </span>
                  )}
                </div>
              </div>
              <p className="text-[11px] text-[#c7c4d7] mb-4">
                {rm.goal} · {rm.skill_level}
              </p>
              <div className="h-1 w-full bg-[#1E1E20] rounded-full overflow-hidden mb-2">
                <motion.div
                  initial={{ width: 0 }}
                  animate={{ width: `${rm.progress}%` }}
                  transition={{ duration: 1, ease: 'easeOut' }}
                  className="h-full bg-[#c0c1ff]"
                />
              </div>
              <div className="flex justify-between text-[10px] text-[#c7c4d7]">
                <span>
                  {rm.progress}% · {rm.tasks_completed}/{rm.total_tasks}
                </span>
                <span>{rm.total_weeks}w</span>
              </div>

              <div
                className="flex gap-1 mt-4 pt-4 border-t border-[#1E1E20]"
                onClick={(e) => e.stopPropagation()}
              >
                <motion.button
                  whileHover={{ scale: 1.1 }}
                  whileTap={{ scale: 0.9 }}
                  onClick={() => updateRoadmap(rm.id, { is_favorite: !rm.is_favorite })}
                  className="px-2 py-1 text-[10px] text-[#c7c4d7] hover:text-[#ffb783] rounded"
                >
                  {rm.is_favorite ? '★' : '☆'}
                </motion.button>
                {!rm.is_active && (
                  <motion.button
                    whileHover={{ scale: 1.05 }}
                    whileTap={{ scale: 0.95 }}
                    onClick={() => updateRoadmap(rm.id, { is_active: true })}
                    className="px-2 py-1 text-[10px] text-[#c7c4d7] hover:text-[#c0c1ff] rounded"
                  >
                    Set Active
                  </motion.button>
                )}
                <motion.button
                  whileHover={{ scale: 1.05 }}
                  whileTap={{ scale: 0.95 }}
                  onClick={() =>
                    updateRoadmap(rm.id, { is_archived: !rm.is_archived })
                  }
                  className="px-2 py-1 text-[10px] text-[#c7c4d7] hover:text-[#e5e2e3] rounded"
                >
                  {rm.is_archived ? 'Unarchive' : 'Archive'}
                </motion.button>
                <motion.button
                  whileHover={{ scale: 1.05 }}
                  whileTap={{ scale: 0.95 }}
                  onClick={() => deleteRoadmap(rm.id)}
                  className="px-2 py-1 text-[10px] text-[#ffb4ab] hover:text-[#ffdad6] rounded ml-auto"
                >
                  Delete
                </motion.button>
              </div>
            </motion.div>
          ))}
        </motion.div>
      )}
    </motion.div>
  );
}

// ---- DAY CARD (sub-component) ----
function DayCard({
  task,
  expanded,
  lesson,
  lessonLoading,
  onToggle,
  onComplete,
  onCreateQuiz,
  onTakeQuiz,
}) {
  return (
    <motion.div
      layout
      className={`bg-[#1c1b1c] border border-[#1E1E20] rounded-xl mb-2 overflow-hidden transition-all ${
        task.is_completed ? 'opacity-50' : ''
      }`}
    >
      <div
        className="flex items-center gap-4 px-5 py-4 cursor-pointer hover:bg-[#201f20] transition-colors"
        onClick={onToggle}
      >
        <motion.button
          whileHover={{ scale: 1.1 }}
          whileTap={{ scale: 0.9 }}
          onClick={(e) => {
            e.stopPropagation();
            onComplete();
          }}
          className={`w-5 h-5 rounded flex items-center justify-center shrink-0 ${
            task.is_completed
              ? 'bg-[#c0c1ff]'
              : 'border border-[#353436] hover:border-[#c0c1ff]'
          }`}
        >
          {task.is_completed && (
            <span className="material-symbols-outlined text-xs text-[#1000a9]">
              check
            </span>
          )}
        </motion.button>

        <div className="flex-1 min-w-0">
          <p className="text-sm font-medium text-[#e5e2e3] truncate">{task.title}</p>
          <div className="flex items-center gap-3 mt-1 flex-wrap">
            <span className="text-[10px] text-[#c7c4d7]">Day {task.day_number}</span>
            <span className="text-[10px] text-[#c7c4d7]">{task.task_type}</span>
            <span
              className="text-[9px] px-1.5 py-0.5 rounded font-medium"
              style={{
                background: `${DIFF_COLORS[task.difficulty] || DIFF_COLORS.medium}20`,
                color: DIFF_COLORS[task.difficulty] || DIFF_COLORS.medium,
              }}
            >
              {task.difficulty}
            </span>
            <span className="text-[10px] text-[#c7c4d7]">⏱ {task.estimated_hours}h</span>
            {task.quiz_id && (
              <span className="text-[9px] px-1.5 py-0.5 bg-[#c0c1ff]/10 text-[#c0c1ff] rounded font-medium">
                Quiz
              </span>
            )}
          </div>
        </div>

        <motion.span
          animate={{ rotate: expanded ? 180 : 0 }}
          transition={{ duration: 0.2 }}
          className="material-symbols-outlined text-[#c7c4d7] text-lg"
        >
          expand_more
        </motion.span>
      </div>

      <AnimatePresence initial={false}>
        {expanded && (
          <motion.div
            variants={expandVariants}
            initial="collapsed"
            animate="expanded"
            exit="collapsed"
            className="overflow-hidden"
          >
            <div className="px-5 pb-5 border-t border-[#1E1E20] pt-4 space-y-5">
              {lessonLoading && (
                <motion.div
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  className="space-y-3 py-4"
                >
                  {[80, 60, 90, 70, 50].map((w, i) => (
                    <motion.div
                      key={i}
                      initial={{ width: 0 }}
                      animate={{ width: `${w}%` }}
                      transition={{ delay: i * 0.1 }}
                      className="h-3 rounded-md bg-[#1E1E20]"
                    />
                  ))}
                  <p className="text-xs text-[#c7c4d7] mt-4">
                    🤖 Generating lesson with AI...
                  </p>
                </motion.div>
              )}

              {lesson && !lessonLoading && (
                <motion.div
                  variants={containerVariants}
                  initial="hidden"
                  animate="visible"
                  className="space-y-5"
                >
                  {lesson.overview && (
                    <Section icon="menu_book" title="Overview">
                      <p className="text-sm text-[#c7c4d7] leading-relaxed whitespace-pre-wrap">
                        {lesson.overview}
                      </p>
                    </Section>
                  )}
                  {lesson.theory && (
                    <Section icon="school" title="Theory">
                      <p className="text-sm text-[#c7c4d7] leading-relaxed whitespace-pre-wrap">
                        {lesson.theory}
                      </p>
                    </Section>
                  )}
                  {lesson.working_explanation && (
                    <Section icon="settings" title="How It Works">
                      <p className="text-sm text-[#c7c4d7] leading-relaxed whitespace-pre-wrap">
                        {lesson.working_explanation}
                      </p>
                    </Section>
                  )}
                  {lesson.working_example && (
                    <Section icon="lightbulb" title="Working Example">
                      <p className="text-sm text-[#c7c4d7] leading-relaxed whitespace-pre-wrap">
                        {lesson.working_example}
                      </p>
                    </Section>
                  )}
                  {lesson.code_examples?.length > 0 && (
                    <Section icon="code" title="Code Examples">
                      {lesson.code_examples.map((ce, i) => (
                        <motion.div
                          key={i}
                          variants={itemVariants}
                          className="mb-4"
                        >
                          <div className="flex justify-between items-center px-4 py-2 bg-[#0f0f23] rounded-t-lg border border-[#1e1e3a] border-b-0">
                            <span className="text-xs font-medium text-[#e2e8f0]">
                              {ce.title || `Example ${i + 1}`}
                            </span>
                            <span className="text-[10px] text-[#818cf8] bg-[#818cf8]/10 px-2 py-0.5 rounded">
                              {ce.language}
                            </span>
                          </div>
                          <pre className="m-0 p-4 bg-[#0a0a1a] rounded-b-lg border border-[#1e1e3a] border-t-0 text-xs font-mono text-[#e2e8f0] overflow-x-auto leading-relaxed">
                            <code>{ce.code}</code>
                          </pre>
                          {ce.explanation && (
                            <p className="text-xs text-[#c7c4d7] mt-2 pl-3 border-l-2 border-[#c0c1ff]">
                              {ce.explanation}
                            </p>
                          )}
                        </motion.div>
                      ))}
                    </Section>
                  )}
                  {lesson.expected_output && (
                    <Section icon="output" title="Expected Output">
                      <pre className="p-4 bg-[#0a0a1a] rounded-lg border border-[#1e1e3a] text-xs font-mono text-[#4ade80] overflow-x-auto">
                        {lesson.expected_output}
                      </pre>
                    </Section>
                  )}
                  {lesson.common_mistakes?.length > 0 && (
                    <Section icon="warning" title="Common Mistakes">
                      <ul className="space-y-2">
                        {lesson.common_mistakes.map((m, i) => (
                          <motion.li
                            key={i}
                            variants={itemVariants}
                            className="text-sm text-[#c7c4d7] flex gap-2"
                          >
                            <span className="text-[#ffb4ab] shrink-0">⚠</span>
                            {m}
                          </motion.li>
                        ))}
                      </ul>
                    </Section>
                  )}
                  {lesson.best_practices?.length > 0 && (
                    <Section icon="verified" title="Best Practices">
                      <ul className="space-y-2">
                        {lesson.best_practices.map((p, i) => (
                          <motion.li
                            key={i}
                            variants={itemVariants}
                            className="text-sm text-[#c7c4d7] flex gap-2"
                          >
                            <span className="text-[#c0c1ff] shrink-0">✓</span>
                            {p}
                          </motion.li>
                        ))}
                      </ul>
                    </Section>
                  )}
                  {lesson.summary && (
                    <Section icon="summarize" title="Summary">
                      <div className="p-4 bg-[#131314] border border-[#1E1E20] rounded-lg border-l-2 border-l-[#c0c1ff] text-sm text-[#c7c4d7] whitespace-pre-wrap">
                        {lesson.summary}
                      </div>
                    </Section>
                  )}
                  {lesson.practice_exercises?.length > 0 && (
                    <Section icon="fitness_center" title="Practice Exercises">
                      {lesson.practice_exercises.map((ex, i) => (
                        <motion.div
                          key={i}
                          variants={itemVariants}
                          className="p-4 bg-[#131314] border border-[#1E1E20] rounded-lg mb-2"
                        >
                          <div className="flex justify-between items-center">
                            <span className="text-sm font-medium text-[#e5e2e3]">
                              {i + 1}. {ex.title}
                            </span>
                            <span
                              className="text-[9px] px-1.5 py-0.5 rounded font-medium"
                              style={{
                                background: `${DIFF_COLORS[ex.difficulty] || DIFF_COLORS.medium}20`,
                                color: DIFF_COLORS[ex.difficulty] || DIFF_COLORS.medium,
                              }}
                            >
                              {ex.difficulty}
                            </span>
                          </div>
                          <p className="text-xs text-[#c7c4d7] mt-1">
                            {ex.description}
                          </p>
                        </motion.div>
                      ))}
                    </Section>
                  )}
                  {lesson.mini_project && (
                    <Section icon="build" title="Mini Project">
                      <div className="p-5 bg-gradient-to-br from-[#c0c1ff]/5 to-[#ffb783]/5 rounded-xl border border-[#c0c1ff]/20">
                        <h4 className="text-sm font-semibold text-[#c0c1ff] mb-2">
                          {lesson.mini_project.title}
                        </h4>
                        <p className="text-xs text-[#c7c4d7] leading-relaxed">
                          {lesson.mini_project.description}
                        </p>
                        {lesson.mini_project.requirements?.length > 0 && (
                          <div className="mt-3">
                            <p className="text-[10px] font-medium text-[#c7c4d7] uppercase tracking-wider mb-1">
                              Requirements:
                            </p>
                            <ul className="space-y-1">
                              {lesson.mini_project.requirements.map((r, i) => (
                                <li key={i} className="text-xs text-[#c7c4d7]">
                                  • {r}
                                </li>
                              ))}
                            </ul>
                          </div>
                        )}
                      </div>
                    </Section>
                  )}
                </motion.div>
              )}

              {!lesson && !lessonLoading && (
                <motion.div
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  className="space-y-5"
                >
                  {task.description && (
                    <p className="text-sm text-[#c7c4d7] leading-relaxed">
                      {task.description}
                    </p>
                  )}
                  {task.learning_objectives?.length > 0 && (
                    <Section icon="target" title="Learning Objectives">
                      <ul className="space-y-1">
                        {task.learning_objectives.map((o, i) => (
                          <li key={i} className="text-sm text-[#c7c4d7]">
                            • {o}
                          </li>
                        ))}
                      </ul>
                    </Section>
                  )}
                </motion.div>
              )}

              {(lesson?.resources || task.resources)?.length > 0 && (
                <Section icon="link" title="Resources">
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                    {(lesson?.resources || task.resources).map((r, i) => (
                      <a
                        key={i}
                        href={r.url || '#'}
                        target="_blank"
                        rel="noopener"
                        onClick={(e) => !r.url && e.preventDefault()}
                        className="flex items-center gap-3 p-3 bg-[#131314] border border-[#1E1E20] rounded-lg hover:border-[#353436] transition-colors"
                      >
                        <span className="material-symbols-outlined text-lg text-[#c0c1ff]">
                          {RESOURCE_ICONS[r.type] || 'article'}
                        </span>
                        <div className="min-w-0">
                          <p className="text-xs font-medium text-[#e5e2e3] truncate">
                            {r.title || r.name || 'Resource'}
                          </p>
                          <p className="text-[9px] text-[#c7c4d7] uppercase">{r.type}</p>
                        </div>
                      </a>
                    ))}
                  </div>
                </Section>
              )}

              <div className="flex items-center gap-3 pt-2">
                <span className="text-sm font-semibold uppercase tracking-widest text-[#c7c4d7]">
                  🧠 Quiz
                </span>
                {task.quiz_id ? (
                  <>
                    <motion.button
                      whileHover={{ scale: 1.05 }}
                      whileTap={{ scale: 0.95 }}
                      onClick={onTakeQuiz}
                      className="px-4 py-1.5 bg-[#c0c1ff] text-[#1000a9] rounded-md text-xs font-semibold hover:opacity-90"
                    >
                      Take Quiz
                    </motion.button>
                    <motion.button
                      whileHover={{ scale: 1.05 }}
                      whileTap={{ scale: 0.95 }}
                      onClick={onCreateQuiz}
                      className="px-3 py-1.5 bg-[#131314] border border-[#1E1E20] rounded-md text-xs text-[#c7c4d7] hover:text-[#e5e2e3]"
                    >
                      Regenerate
                    </motion.button>
                  </>
                ) : (
                  <motion.button
                    whileHover={{ scale: 1.05 }}
                    whileTap={{ scale: 0.95 }}
                    onClick={onCreateQuiz}
                    className="px-4 py-1.5 bg-[#c0c1ff] text-[#1000a9] rounded-md text-xs font-semibold hover:opacity-90"
                  >
                    Create Quiz
                  </motion.button>
                )}
              </div>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </motion.div>
  );
}

// ---- Section helper ----
function Section({ icon, title, children }) {
  return (
    <motion.div variants={itemVariants} className="space-y-2">
      <h4 className="flex items-center gap-2 text-sm font-semibold text-[#e5e2e3]">
        <span className="material-symbols-outlined text-lg text-[#c0c1ff]">
          {icon}
        </span>
        {title}
      </h4>
      {children}
    </motion.div>
  );
}