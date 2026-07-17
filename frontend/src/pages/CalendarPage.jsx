import { useState, useEffect } from 'react';
import api from '../services/api';

export default function CalendarPage() {
  const [schedule, setSchedule] = useState(null);
  const [reminders, setReminders] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      api.get('/calendar/daily'),
      api.get('/calendar/reminders')
    ]).then(([resS, resR]) => {
      setSchedule(resS.data.data);
      setReminders(resR.data.data.reminders);
    }).finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="flex items-center justify-center min-h-[60vh]"><div className="w-8 h-8 border-2 border-[#c0c1ff] border-t-transparent rounded-full animate-spin" /></div>;

  return (
    <div className="p-8 max-w-6xl mx-auto">
      <div className="mb-10">
        <h1 className="text-xl font-semibold text-[#e5e2e3]">Calendar</h1>
        <p className="text-sm text-[#c7c4d7] mt-1">Today's schedule and reminders</p>
      </div>

      <div className="grid grid-cols-12 gap-6">
        {/* Today's Tasks */}
        <div className="col-span-12 lg:col-span-8 bg-[#1c1b1c] border border-[#1E1E20] rounded-xl overflow-hidden">
          <div className="p-6 border-b border-[#1E1E20] flex items-center justify-between">
            <h3 className="text-sm font-semibold uppercase tracking-widest text-[#c7c4d7]">
              Today's Tasks {schedule?.date && <span className="font-light ml-2">({schedule.date})</span>}
            </h3>
            <span className="material-symbols-outlined text-[#c7c4d7] opacity-40">today</span>
          </div>
          <div className="p-6 space-y-2">
            {schedule?.events.length === 0 ? (
              <div className="text-center py-12">
                <span className="material-symbols-outlined text-4xl text-[#c7c4d7] opacity-20 mb-4 block">event_available</span>
                <p className="text-sm text-[#c7c4d7] font-light">No tasks scheduled for today.</p>
              </div>
            ) : (
              schedule?.events.map(e => (
                <div key={e.id} className={`flex items-center gap-4 p-4 rounded-lg transition-colors ${e.is_completed ? 'opacity-40' : 'bg-[#131314] border border-[#1E1E20]'}`}>
                  <div className={`w-5 h-5 rounded flex items-center justify-center shrink-0 ${e.is_completed ? 'bg-[#c0c1ff]' : 'border border-[#353436]'}`}>
                    {e.is_completed && <span className="material-symbols-outlined text-xs text-[#1000a9]">check</span>}
                  </div>
                  <div className="flex-1">
                    <p className={`text-sm ${e.is_completed ? 'line-through text-[#c7c4d7]' : 'text-[#e5e2e3]'}`}>{e.title}</p>
                    <p className="text-[10px] text-[#c7c4d7] uppercase tracking-wider mt-0.5">{e.event_type}</p>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>

        {/* Reminders */}
        <div className="col-span-12 lg:col-span-4 bg-[#1c1b1c] border border-[#1E1E20] rounded-xl overflow-hidden">
          <div className="p-6 border-b border-[#1E1E20] flex items-center justify-between">
            <h3 className="text-sm font-semibold uppercase tracking-widest text-[#c7c4d7]">Reminders</h3>
            <span className="material-symbols-outlined text-[#c7c4d7] opacity-40">notifications</span>
          </div>
          <div className="p-6 space-y-3">
            {reminders.length === 0 ? (
              <div className="text-center py-8">
                <span className="material-symbols-outlined text-3xl text-[#c7c4d7] opacity-20 mb-3 block">check_circle</span>
                <p className="text-sm text-[#c7c4d7] font-light">All caught up!</p>
              </div>
            ) : (
              reminders.map((r, i) => (
                <div key={i} className={`p-4 bg-[#131314] border rounded-lg ${r.priority === 'high' ? 'border-[#ffb4ab]/30' : r.priority === 'low' ? 'border-[#c0c1ff]/20' : 'border-[#1E1E20]'}`}>
                  <p className="text-sm font-medium text-[#e5e2e3]">{r.title}</p>
                  <p className="text-[11px] text-[#c7c4d7] mt-1">{r.description}</p>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
