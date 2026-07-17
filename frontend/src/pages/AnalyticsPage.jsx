import { useState, useEffect } from 'react';
import api from '../services/api';

export default function AnalyticsPage() {
  const [overview, setOverview] = useState(null);
  const [timeSpent, setTimeSpent] = useState(null);
  const [consistency, setConsistency] = useState(null);
  const [activities, setActivities] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      api.get('/analytics/overview').catch(() => null),
      api.get('/analytics/time-spent').catch(() => null),
      api.get('/analytics/consistency').catch(() => null),
      api.get('/analytics/activity-log?limit=10').catch(() => null),
    ]).then(([resO, resT, resC, resA]) => {
      if (resO) setOverview(resO.data.data);
      if (resT) setTimeSpent(resT.data.data);
      if (resC) setConsistency(resC.data.data);
      if (resA) setActivities(resA.data.data.activities || []);
    }).finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="flex items-center justify-center min-h-[60vh]"><div className="w-8 h-8 border-2 border-[#c0c1ff] border-t-transparent rounded-full animate-spin" /></div>;

  return (
    <div className="p-8 max-w-6xl mx-auto">
      <div className="mb-10">
        <h1 className="text-xl font-semibold text-[#e5e2e3]">Analytics</h1>
        <p className="text-sm text-[#c7c4d7] mt-1">Your learning metrics at a glance</p>
      </div>

      {/* Overview Stats */}
      {overview && (
        <div className="grid grid-cols-4 lg:grid-cols-8 gap-3 mb-8">
          {[
            { val: `${overview.total_learning_hours.toFixed(1)}h`, label: 'Total Time' },
            { val: overview.tasks_completed, label: 'Tasks Done' },
            { val: overview.total_quizzes_taken, label: 'Quizzes' },
            { val: overview.mentor_sessions, label: 'Mentor' },
            { val: overview.total_xp, label: 'Total XP' },
            { val: `Lv ${overview.level}`, label: 'Level' },
            { val: overview.current_streak, label: 'Streak' },
            { val: overview.roadmaps_created, label: 'Roadmaps' },
          ].map((s, i) => (
            <div key={i} className="bg-[#1c1b1c] border border-[#1E1E20] p-4 rounded-xl text-center">
              <p className="text-lg font-light text-[#e5e2e3]">{s.val}</p>
              <p className="font-light tracking-[0.05em] uppercase text-[10px] text-[#c7c4d7] mt-1">{s.label}</p>
            </div>
          ))}
        </div>
      )}

      <div className="grid grid-cols-12 gap-6 mb-8">
        {/* Time Spent */}
        {timeSpent && (
          <div className="col-span-12 lg:col-span-6 bg-[#1c1b1c] border border-[#1E1E20] rounded-xl p-6">
            <div className="flex items-center justify-between mb-6">
              <h3 className="text-sm font-semibold uppercase tracking-widest text-[#c7c4d7]">Time by Category</h3>
              <span className="material-symbols-outlined text-[#c7c4d7] opacity-40">pie_chart</span>
            </div>
            {timeSpent.breakdown.length === 0 ? (
              <p className="text-sm text-[#c7c4d7] font-light">No completed tasks yet.</p>
            ) : (
              <div className="space-y-4">
                {timeSpent.breakdown.map((b, i) => (
                  <div key={b.task_type}>
                    <div className="flex justify-between mb-1.5 text-xs">
                      <span className="capitalize text-[#e5e2e3]">{b.task_type}</span>
                      <span className="text-[#c7c4d7]">{b.hours.toFixed(1)}h ({b.percentage.toFixed(0)}%)</span>
                    </div>
                    <div className="h-1 w-full bg-[#1E1E20] rounded-full overflow-hidden">
                      <div className="h-full rounded-full bg-[#c0c1ff] transition-all" style={{ width: `${b.percentage}%`, opacity: 1 - i * 0.15 }} />
                    </div>
                  </div>
                ))}
                <p className="text-[10px] text-[#c7c4d7] mt-4">Total: {timeSpent.total_hours.toFixed(1)}h across {timeSpent.total_tasks} tasks</p>
              </div>
            )}
          </div>
        )}

        {/* Consistency */}
        {consistency && (
          <div className="col-span-12 lg:col-span-6 bg-[#1c1b1c] border border-[#1E1E20] rounded-xl p-6">
            <div className="flex items-center justify-between mb-6">
              <h3 className="text-sm font-semibold uppercase tracking-widest text-[#c7c4d7]">Consistency</h3>
              <span className="material-symbols-outlined text-[#c7c4d7] opacity-40">calendar_month</span>
            </div>
            <div className="flex gap-8 mb-6">
              <div>
                <p className="text-3xl font-light text-[#c0c1ff]">{consistency.consistency_score}%</p>
                <p className="text-[10px] text-[#c7c4d7] uppercase tracking-wider mt-1">Score</p>
              </div>
              <div>
                <p className="text-3xl font-light text-[#ffb783]">{consistency.active_days_last_30}</p>
                <p className="text-[10px] text-[#c7c4d7] uppercase tracking-wider mt-1">Active Days (30d)</p>
              </div>
            </div>
            <div className="flex flex-wrap gap-1">
              {consistency.active_days.map((d, i) => (
                <div key={i} className={`w-3.5 h-3.5 rounded-sm ${d.tasks_completed > 2 ? 'bg-[#c0c1ff]' : d.tasks_completed > 0 ? 'bg-[#c0c1ff]/30' : 'bg-[#1E1E20]'}`}
                  title={`${d.date}: ${d.tasks_completed} tasks`} />
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Activity Log */}
      {activities.length > 0 && (
        <div className="bg-[#1c1b1c] border border-[#1E1E20] rounded-xl overflow-hidden">
          <div className="p-6 border-b border-[#1E1E20] flex items-center justify-between">
            <h3 className="text-sm font-semibold uppercase tracking-widest text-[#c7c4d7]">Recent Activity</h3>
            <span className="material-symbols-outlined text-[#c7c4d7] opacity-40">history</span>
          </div>
          <div className="p-6 space-y-4">
            {activities.map((a, i) => (
              <div key={i} className="flex items-center justify-between">
                <div className="flex items-start gap-3">
                  <div className="mt-1.5 w-2 h-2 rounded-full bg-[#ffb783]" />
                  <div>
                    <p className="text-sm text-[#e5e2e3]">{a.type === 'task_completed' ? '✅' : '↩️'} {a.title}</p>
                    {a.detail && <p className="text-[10px] text-[#c7c4d7] mt-0.5">{a.detail}</p>}
                  </div>
                </div>
                <div className="text-right text-[10px]">
                  {a.xp > 0 && <span className="text-[#ffb783] mr-2">+{a.xp} XP</span>}
                  <span className="text-[#c7c4d7]">{new Date(a.created_at).toLocaleDateString()}</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
