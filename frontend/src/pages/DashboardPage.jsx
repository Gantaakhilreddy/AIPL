import { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import api from '../services/api';

// --- Animation Variants ---
const containerVariants = {
  hidden: { opacity: 0 },
  visible: {
    opacity: 1,
    transition: {
      staggerChildren: 0.1,
      delayChildren: 0.2,
    },
  },
};

const itemVariants = {
  hidden: { y: 20, opacity: 0 },
  visible: { y: 0, opacity: 1, transition: { type: 'spring', stiffness: 300, damping: 24 } },
};

const cardHover = {
  hover: {
    y: -4,
    boxShadow: '0 12px 30px rgba(192, 193, 255, 0.08)',
    transition: { duration: 0.2 },
  },
};

const fadeSlide = {
  hidden: { opacity: 0, y: 30 },
  visible: { opacity: 1, y: 0, transition: { type: 'spring', stiffness: 400, damping: 30 } },
};

// --- Component ---
export default function DashboardPage() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .get('/dashboard/summary')
      .then((r) => setData(r.data.data))
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  // ----- Loading State -----
  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-screen bg-[#131314]">
        <motion.div
          animate={{ rotate: 360, scale: [1, 1.1, 1] }}
          transition={{ repeat: Infinity, duration: 2, ease: 'easeInOut' }}
          className="relative w-16 h-16"
        >
          <div className="absolute inset-0 rounded-full border-4 border-[#c0c1ff]/20" />
          <div className="absolute inset-0 rounded-full border-4 border-t-[#c0c1ff] border-r-transparent border-b-transparent border-l-transparent animate-spin" />
          <div className="absolute inset-2 rounded-full bg-[#c0c1ff]/10 blur-sm animate-pulse" />
        </motion.div>
      </div>
    );
  }

  // ----- Error State -----
  if (!data) {
    return (
      <motion.div
        initial={{ opacity: 0, scale: 0.95 }}
        animate={{ opacity: 1, scale: 1 }}
        className="flex items-center justify-center min-h-screen bg-[#131314]"
      >
        <div className="bg-[#1c1b1c] border border-[#1E1E20] p-10 rounded-2xl text-center text-[#c7c4d7] backdrop-blur-sm shadow-2xl">
          <span className="material-symbols-outlined text-5xl text-[#ffb4ab] mb-4">error</span>
          <p className="text-lg font-light">Failed to load dashboard.</p>
          <button
            onClick={() => window.location.reload()}
            className="mt-4 px-6 py-2 bg-[#c0c1ff]/10 text-[#c0c1ff] rounded-lg text-sm hover:bg-[#c0c1ff]/20 transition"
          >
            Retry
          </button>
        </div>
      </motion.div>
    );
  }

  // ----- Main Dashboard -----
  return (
    <AnimatePresence mode="wait">
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ duration: 0.5 }}
        className="min-h-screen bg-[#131314] text-[#e5e2e3] font-sans pb-20 overflow-x-hidden"
      >
        {/* ---- Header ---- */}
        <motion.header
          initial={{ y: -20, opacity: 0 }}
          animate={{ y: 0, opacity: 1 }}
          transition={{ type: 'spring', stiffness: 300, damping: 30 }}
          className="h-20 sticky top-0 z-40 bg-[#131314]/80 backdrop-blur-md border-b border-[#1E1E20] flex justify-between items-center px-6 md:px-12"
        >
          <div>
            <h2 className="text-xl font-semibold tracking-tight text-[#e5e2e3]">Overview</h2>
          </div>
          <div className="flex items-center gap-4 md:gap-6">
            <div className="flex items-center gap-1">
              <motion.button
                whileHover={{ scale: 1.1 }}
                whileTap={{ scale: 0.9 }}
                className="w-10 h-10 flex items-center justify-center text-[#c7c4d7] hover:text-[#e5e2e3] transition-colors"
              >
                <span className="material-symbols-outlined">search</span>
              </motion.button>
              <motion.button
                whileHover={{ scale: 1.1 }}
                whileTap={{ scale: 0.9 }}
                className="w-10 h-10 flex items-center justify-center text-[#c7c4d7] hover:text-[#e5e2e3] transition-colors relative"
              >
                <span className="material-symbols-outlined">notifications</span>
                <motion.span
                  initial={{ scale: 0 }}
                  animate={{ scale: 1 }}
                  className="absolute top-2.5 right-2.5 w-1.5 h-1.5 bg-[#c0c1ff] rounded-full"
                />
              </motion.button>
            </div>
            <motion.button
              whileHover={{ scale: 1.03, boxShadow: '0 0 20px rgba(192,193,255,0.3)' }}
              whileTap={{ scale: 0.95 }}
              className="px-5 py-2 bg-[#c0c1ff] text-[#1000a9] rounded text-xs font-semibold transition-shadow"
            >
              UPGRADE PRO
            </motion.button>
          </div>
        </motion.header>

        {/* ---- Main Content ---- */}
        <main className="p-6 md:p-12 max-w-7xl mx-auto space-y-12">
          <motion.div
            variants={containerVariants}
            initial="hidden"
            animate="visible"
            className="space-y-12"
          >
            {/* ---- Stats & Roadmap ---- */}
            <section className="grid grid-cols-12 gap-6 items-start">
              {/* Stats Cards */}
              <motion.div variants={containerVariants} className="col-span-12 lg:col-span-3 space-y-4">
                <motion.div
                  variants={itemVariants}
                  whileHover={{ y: -4, transition: { duration: 0.2 } }}
                  className="bg-[#1c1b1c] border border-[#1E1E20] p-6 rounded-xl"
                >
                  <p className="font-light tracking-[0.05em] uppercase text-[10px] text-[#c7c4d7] mb-1">
                    Total XP
                  </p>
                  <motion.h3
                    initial={{ scale: 0.8, opacity: 0 }}
                    animate={{ scale: 1, opacity: 1 }}
                    transition={{ type: 'spring', stiffness: 200, delay: 0.1 }}
                    className="text-4xl font-light text-[#e5e2e3] tracking-tighter"
                  >
                    {data.xp || 0}
                  </motion.h3>
                  <div className="mt-4 flex items-center gap-2 text-[10px] text-[#ffb783]">
                    <span className="material-symbols-outlined text-sm">trending_up</span>
                    <span>Active Learner</span>
                  </div>
                </motion.div>

                <div className="grid grid-cols-2 gap-4">
                  <motion.div
                    variants={itemVariants}
                    whileHover={{ y: -3 }}
                    className="bg-[#1c1b1c] border border-[#1E1E20] p-5 rounded-xl"
                  >
                    <p className="font-light tracking-[0.05em] uppercase text-[10px] text-[#c7c4d7] mb-1">
                      Level
                    </p>
                    <p className="text-2xl font-light">{data.level || 1}</p>
                  </motion.div>
                  <motion.div
                    variants={itemVariants}
                    whileHover={{ y: -3 }}
                    className="bg-[#1c1b1c] border border-[#1E1E20] p-5 rounded-xl"
                  >
                    <p className="font-light tracking-[0.05em] uppercase text-[10px] text-[#c7c4d7] mb-1">
                      Streak
                    </p>
                    <p className="text-2xl font-light">{data.current_streak || 0}</p>
                  </motion.div>
                </div>

                <motion.div
                  variants={itemVariants}
                  whileHover={{ y: -3 }}
                  className="bg-[#1c1b1c] border border-[#1E1E20] p-5 rounded-xl flex items-center justify-between"
                >
                  <div>
                    <p className="font-light tracking-[0.05em] uppercase text-[10px] text-[#c7c4d7] mb-1">
                      Learning Time
                    </p>
                    <p className="text-2xl font-light">
                      {(data.total_learning_hours || 0).toFixed(1)}h
                    </p>
                  </div>
                  <span className="material-symbols-outlined text-[#c7c4d7] opacity-20 text-4xl">
                    schedule
                  </span>
                </motion.div>
              </motion.div>

              {/* Roadmap Card */}
              <motion.div
                variants={itemVariants}
                whileHover="hover"
                className="col-span-12 lg:col-span-9 bg-[#1c1b1c] border border-[#1E1E20] p-8 md:p-10 rounded-xl relative overflow-hidden h-full flex flex-col justify-between"
              >
                {/* Glow background */}
                <div className="absolute -right-20 -top-20 w-80 h-80 bg-[#c0c1ff]/5 blur-[120px] rounded-full pointer-events-none" />

                <div className="relative z-10">
                  {data.current_roadmap_title ? (
                    <>
                      <div className="flex items-center gap-3 mb-2">
                        <motion.span
                          initial={{ opacity: 0, x: -10 }}
                          animate={{ opacity: 1, x: 0 }}
                          className="px-2 py-0.5 bg-[#c0c1ff]/10 text-[#c0c1ff] text-[10px] font-semibold rounded uppercase tracking-wider"
                        >
                          Active Path
                        </motion.span>
                      </div>
                      <motion.h2
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        transition={{ delay: 0.2 }}
                        className="text-2xl md:text-3xl font-semibold tracking-tight mb-8"
                      >
                        {data.current_roadmap_title}
                      </motion.h2>

                      <div className="space-y-6">
                        <div className="flex justify-between text-sm">
                          <span className="text-[#e5e2e3] font-normal">Course Progress</span>
                          <span className="text-[#c7c4d7] font-light">
                            {(data.completion_percentage || 0).toFixed(0)}% Complete
                          </span>
                        </div>
                        <div className="h-1 w-full bg-[#353436] rounded-full overflow-hidden">
                          <motion.div
                            initial={{ width: 0 }}
                            animate={{ width: `${data.completion_percentage || 0}%` }}
                            transition={{ duration: 1.2, ease: 'easeOut' }}
                            className="h-full bg-[#c0c1ff]"
                          />
                        </div>
                      </div>
                    </>
                  ) : (
                    <div className="text-center py-12">
                      <h2 className="text-2xl font-semibold tracking-tight mb-4">
                        No active roadmap yet.
                      </h2>
                      <p className="text-[#c7c4d7] font-light mb-8">
                        Generate your first roadmap to start tracking progress.
                      </p>
                      <Link
                        to="/roadmap"
                        className="inline-block px-8 py-3 bg-[#c0c1ff] text-[#1000a9] rounded text-sm font-semibold hover:opacity-90 transition-opacity"
                      >
                        🚀 Generate Roadmap
                      </Link>
                    </div>
                  )}
                </div>

                {data.current_roadmap_title && (
                  <motion.div
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: 0.3 }}
                    className="mt-12 flex items-center gap-4 relative z-10"
                  >
                    <Link
                      to="/roadmap"
                      className="px-8 py-3 bg-[#e5e2e3] text-[#131314] rounded text-sm font-semibold hover:bg-[#c7c4d7] transition-colors"
                    >
                      CONTINUE LEARNING
                    </Link>
                  </motion.div>
                )}
              </motion.div>
            </section>

            {/* ---- Secondary Metrics ---- */}
            <motion.section
              variants={containerVariants}
              className="grid grid-cols-4 lg:grid-cols-8 gap-4"
            >
              {[
                { label: 'Roadmaps', value: data.total_roadmaps || 0 },
                { label: 'Tasks', value: `${data.tasks_completed || 0}/${data.total_tasks || 0}` },
                { label: 'Quizzes', value: data.total_quizzes || 0 },
                { label: 'Accuracy', value: `${(data.quiz_accuracy || 0).toFixed(0)}%` },
                { label: 'Avg Score', value: `${(data.average_quiz_score || 0).toFixed(0)}%` },
                { label: 'Chats', value: data.mentor_sessions || 0 },
                { label: 'Best Streak', value: data.longest_streak || 0 },
                { label: 'Badges', value: data.badges?.length || 0 },
              ].map((stat, idx) => (
                <motion.div
                  key={idx}
                  variants={itemVariants}
                  whileHover={{ y: -2, backgroundColor: '#201f20' }}
                  className="bg-[#1c1b1c] border border-[#1E1E20] p-4 rounded-lg text-center transition-colors"
                >
                  <p className="text-lg font-light">{stat.value}</p>
                  <p className="font-light tracking-[0.05em] uppercase text-[10px] text-[#c7c4d7]">
                    {stat.label}
                  </p>
                </motion.div>
              ))}
            </motion.section>

            {/* ---- Today's Tasks & Weekly Activity ---- */}
            <section className="grid grid-cols-12 gap-6">
              {/* Today's Tasks */}
              <motion.div variants={itemVariants} className="col-span-12 lg:col-span-4 space-y-6">
                <div className="flex items-center justify-between">
                  <h4 className="text-sm font-semibold uppercase tracking-widest text-[#c7c4d7]">
                    Today's Tasks
                  </h4>
                  <button className="text-[10px] font-semibold text-[#c0c1ff] hover:underline">
                    MANAGE
                  </button>
                </div>

                <div className="space-y-2">
                  {!data.today_tasks?.length ? (
                    <p className="text-sm text-[#c7c4d7] font-light bg-[#1c1b1c] border border-[#1E1E20] p-4 rounded-xl">
                      No tasks scheduled for today.
                    </p>
                  ) : (
                    data.today_tasks.map((task, idx) => (
                      <motion.div
                        key={task.id}
                        initial={{ opacity: 0, x: -20 }}
                        animate={{ opacity: 1, x: 0 }}
                        transition={{ delay: idx * 0.05 }}
                        whileHover={{ x: 4, backgroundColor: '#201f20' }}
                        className={`bg-[#1c1b1c] border border-[#1E1E20] p-4 rounded-xl flex items-center gap-4 group transition-colors ${
                          task.is_completed ? 'opacity-40' : ''
                        }`}
                      >
                        <div
                          className={`w-5 h-5 rounded flex items-center justify-center ${
                            task.is_completed
                              ? 'bg-[#c0c1ff]'
                              : 'border border-[#1E1E20] group-hover:border-[#c0c1ff]'
                          }`}
                        >
                          {task.is_completed && (
                            <span className="material-symbols-outlined text-[12px] text-[#1000a9]">
                              check
                            </span>
                          )}
                        </div>
                        <span
                          className={`text-sm ${
                            task.is_completed ? 'font-light line-through' : 'font-normal text-[#e5e2e3]'
                          }`}
                        >
                          {task.title}
                        </span>
                      </motion.div>
                    ))
                  )}
                </div>
              </motion.div>

              {/* Weekly Activity */}
              <motion.div
                variants={itemVariants}
                className="col-span-12 lg:col-span-8 bg-[#1c1b1c] border border-[#1E1E20] p-8 rounded-xl"
              >
                <div className="flex items-center justify-between mb-12">
                  <h4 className="text-sm font-semibold uppercase tracking-widest text-[#c7c4d7]">
                    Learning Activity
                  </h4>
                  <div className="flex gap-4">
                    <div className="flex items-center gap-2">
                      <span className="w-2 h-2 rounded-full bg-[#c0c1ff]" />
                      <span className="text-[10px] font-light text-[#c7c4d7]">Tasks Completed</span>
                    </div>
                  </div>
                </div>

                <div className="h-40 flex items-end justify-between gap-1 px-4">
                  {!data.weekly_progress?.length ? (
                    <p className="text-sm text-[#c7c4d7] font-light m-auto">
                      Start learning to track progress!
                    </p>
                  ) : (
                    data.weekly_progress.map((w, i) => {
                      const maxTasks = Math.max(...data.weekly_progress.map((d) => d.tasks_completed), 1);
                      const height = Math.max((w.tasks_completed / maxTasks) * 100, 4);
                      const isMax = w.tasks_completed === maxTasks && maxTasks > 0;

                      return (
                        <div key={i} className="flex-1 flex flex-col items-center gap-3">
                          <motion.div
                            initial={{ height: 0 }}
                            animate={{ height: `${height}%` }}
                            transition={{ duration: 0.8, delay: i * 0.05, ease: 'easeOut' }}
                            className={`w-[2px] rounded-full ${
                              isMax
                                ? 'bg-[#c0c1ff] shadow-[0_0_10px_rgba(192,193,255,0.2)]'
                                : 'bg-[#1E1E20]'
                            }`}
                          />
                          <span
                            className={`text-[10px] ${
                              isMax ? 'font-semibold text-[#c0c1ff]' : 'font-light text-[#c7c4d7]'
                            }`}
                          >
                            {w.day}
                          </span>
                        </div>
                      );
                    })
                  )}
                </div>
              </motion.div>
            </section>

            {/* ---- Detailed Insights ---- */}
            <section className="grid grid-cols-12 gap-6">
              {/* Recent Activity */}
              <motion.div
                variants={itemVariants}
                className="col-span-12 lg:col-span-6 bg-[#1c1b1c] border border-[#1E1E20] rounded-xl overflow-hidden"
              >
                <div className="p-6 border-b border-[#1E1E20] flex items-center justify-between">
                  <h4 className="text-sm font-semibold uppercase tracking-widest text-[#c7c4d7]">
                    Timeline
                  </h4>
                  <span className="material-symbols-outlined text-[#c7c4d7] opacity-40">history</span>
                </div>
                <div className="p-6 space-y-6">
                  {!data.recent_activities?.length ? (
                    <p className="text-sm text-[#c7c4d7] font-light">No recent activity.</p>
                  ) : (
                    data.recent_activities.map((a, i) => (
                      <motion.div
                        key={i}
                        initial={{ opacity: 0, x: -10 }}
                        animate={{ opacity: 1, x: 0 }}
                        transition={{ delay: i * 0.05 }}
                        className="flex items-start gap-4"
                      >
                        <div className="mt-1 w-2 h-2 rounded-full bg-[#ffb783]" />
                        <div className="flex-1">
                          <p className="text-sm font-normal text-[#e5e2e3]">
                            {a.type === 'task_completed' ? '✅ ' : '↩️ '} {a.title}
                          </p>
                          {a.xp > 0 && (
                            <p className="text-[10px] text-[#c7c4d7] mt-1">
                              <span className="text-[#ffb783]">+{a.xp} XP Earned</span>
                            </p>
                          )}
                        </div>
                      </motion.div>
                    ))
                  )}
                </div>
              </motion.div>

              {/* Recent Quizzes */}
              <motion.div
                variants={itemVariants}
                className="col-span-12 lg:col-span-6 bg-[#1c1b1c] border border-[#1E1E20] rounded-xl overflow-hidden"
              >
                <div className="p-6 border-b border-[#1E1E20] flex items-center justify-between">
                  <h4 className="text-sm font-semibold uppercase tracking-widest text-[#c7c4d7]">
                    Performance
                  </h4>
                  <span className="material-symbols-outlined text-[#c7c4d7] opacity-40">
                    assignment_turned_in
                  </span>
                </div>
                <div className="p-6 space-y-5">
                  {!data.recent_quizzes?.length ? (
                    <p className="text-sm text-[#c7c4d7] font-light">No quizzes taken yet.</p>
                  ) : (
                    data.recent_quizzes.map((q, i) => (
                      <motion.div
                        key={i}
                        initial={{ opacity: 0, y: 10 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ delay: i * 0.05 }}
                        className="flex items-center justify-between"
                      >
                        <div>
                          <p className="text-sm font-normal">{q.title}</p>
                        </div>
                        <div className="text-right">
                          <p
                            className={`text-sm font-semibold ${
                              q.percentage >= 70 ? 'text-[#ffb783]' : 'text-[#ffb4ab]'
                            }`}
                          >
                            {q.percentage.toFixed(0)}%
                          </p>
                          <p className="text-[10px] text-[#c7c4d7]">
                            {q.score}/{q.total} correct
                          </p>
                        </div>
                      </motion.div>
                    ))
                  )}
                </div>
              </motion.div>
            </section>

            {/* ---- Badges & Quick Actions ---- */}
            <section className="grid grid-cols-12 gap-6 pb-20">
              {/* Badges */}
              <motion.div
                variants={itemVariants}
                whileHover="hover"
                className="col-span-12 lg:col-span-8 bg-[#1c1b1c] border border-[#1E1E20] p-8 rounded-xl relative overflow-hidden flex flex-col items-center justify-center text-center"
              >
                <div className="absolute -left-20 -bottom-20 w-64 h-64 bg-[#c0c1ff]/5 blur-[120px] rounded-full pointer-events-none" />
                <div className="relative z-10 w-full">
                  {!data.badges?.length ? (
                    <>
                      <div className="w-12 h-12 rounded-full border border-[#1E1E20] flex items-center justify-center mb-6 mx-auto bg-[#201f20]">
                        <span className="material-symbols-outlined text-[#c7c4d7] opacity-30 text-2xl">
                          military_tech
                        </span>
                      </div>
                      <h4 className="text-lg font-normal mb-2">Unlock Your First Badge</h4>
                      <p className="text-xs font-light text-[#c7c4d7] max-w-xs mx-auto leading-relaxed">
                        Consistent learning is the key to mastery. Complete 5 consecutive tasks to earn
                        the "Focus Initiate" badge.
                      </p>
                    </>
                  ) : (
                    <>
                      <h4 className="text-lg font-normal mb-6">Your Badges</h4>
                      <div className="flex flex-wrap justify-center gap-4">
                        {data.badges.map((b, i) => (
                          <motion.div
                            key={i}
                            whileHover={{ scale: 1.15, rotate: [0, -5, 5, 0] }}
                            transition={{ type: 'spring', stiffness: 400 }}
                            className="flex flex-col items-center gap-2"
                          >
                            <div className="w-14 h-14 rounded-full border border-[#c0c1ff]/30 bg-[#c0c1ff]/10 flex items-center justify-center">
                              <span className="material-symbols-outlined text-[#c0c1ff] text-2xl">
                                military_tech
                              </span>
                            </div>
                            <span className="text-[10px] font-semibold text-[#c0c1ff]">{b.name}</span>
                          </motion.div>
                        ))}
                      </div>
                    </>
                  )}
                  <button className="mt-8 text-[10px] font-semibold text-[#c0c1ff] hover:underline underline-offset-4 tracking-widest uppercase">
                    Explore All Badges
                  </button>
                </div>
              </motion.div>

              {/* Quick Actions */}
              <motion.div variants={itemVariants} className="col-span-12 lg:col-span-4 space-y-4">
                <h4 className="text-sm font-semibold uppercase tracking-widest text-[#c7c4d7] px-1">
                  Quick Actions
                </h4>
                <div className="grid grid-cols-1 gap-2">
                  {[
                    { to: '/roadmap', icon: 'map', label: 'Open Roadmap' },
                    { to: '/quiz', icon: 'quiz', label: 'Take Quiz' },
                    { to: '/mentor', icon: 'forum', label: 'AI Mentor' },
                  ].map((action, idx) => (
                    <motion.div
                      key={idx}
                      initial={{ opacity: 0, x: -20 }}
                      animate={{ opacity: 1, x: 0 }}
                      transition={{ delay: idx * 0.08 }}
                      whileHover={{ scale: 1.02, x: 6 }}
                      whileTap={{ scale: 0.98 }}
                    >
                      <Link
                        to={action.to}
                        className="w-full bg-[#1c1b1c] border border-[#1E1E20] p-4 rounded-lg flex items-center gap-4 hover:bg-[#201f20] transition-colors text-left group"
                      >
                        <span className="material-symbols-outlined text-xl group-hover:text-[#c0c1ff] transition-colors">
                          {action.icon}
                        </span>
                        <span className="text-sm font-normal">{action.label}</span>
                      </Link>
                    </motion.div>
                  ))}
                </div>
              </motion.div>
            </section>
          </motion.div>
        </main>
      </motion.div>
    </AnimatePresence>
  );
}