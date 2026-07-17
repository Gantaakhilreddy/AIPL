import { useState, useEffect } from 'react';
import api from '../services/api';

export default function GamificationPage() {
  const [profile, setProfile] = useState(null);
  const [leaderboard, setLeaderboard] = useState([]);
  const [loading, setLoading] = useState(true);
  const [checking, setChecking] = useState(false);

  useEffect(() => { loadData(); }, []);

  const loadData = () => {
    Promise.all([
      api.get('/gamification/profile'),
      api.get('/gamification/leaderboard')
    ]).then(([resP, resL]) => {
      setProfile(resP.data.data);
      setLeaderboard(resL.data.data.entries);
    }).finally(() => setLoading(false));
  };

  const checkAchievements = async () => {
    setChecking(true);
    try { await api.post('/gamification/check'); loadData(); } catch {}
    setChecking(false);
  };

  if (loading) return <div className="flex items-center justify-center min-h-[60vh]"><div className="w-8 h-8 border-2 border-[#c0c1ff] border-t-transparent rounded-full animate-spin" /></div>;

  return (
    <div className="p-8 max-w-6xl mx-auto">
      <div className="flex justify-between items-center mb-10">
        <div>
          <h1 className="text-xl font-semibold text-[#e5e2e3]">Gamification</h1>
          <p className="text-sm text-[#c7c4d7] mt-1">Level up your learning journey</p>
        </div>
        <button onClick={checkAchievements} disabled={checking}
          className="flex items-center gap-2 px-5 py-2.5 bg-[#c0c1ff] text-[#1000a9] rounded-lg text-xs font-semibold hover:opacity-90 transition-opacity disabled:opacity-50">
          <span className="material-symbols-outlined text-lg">refresh</span>
          {checking ? 'Checking...' : 'Check Achievements'}
        </button>
      </div>

      <div className="grid grid-cols-12 gap-6">
        {/* Left: Profile + Achievements */}
        <div className="col-span-12 lg:col-span-8 space-y-6">
          {/* Profile */}
          <div className="bg-[#1c1b1c] border border-[#1E1E20] rounded-xl p-8">
            <div className="flex items-center gap-8">
              <div>
                <p className="text-4xl font-light text-[#c0c1ff]">Lvl {profile.level}</p>
                <p className="text-sm text-[#c7c4d7] mt-1">{profile.total_xp} XP Total</p>
              </div>
              <div className="flex-1">
                <div className="flex justify-between text-[10px] text-[#c7c4d7] mb-2">
                  <span>Progress to next level</span>
                  <span>{profile.total_xp % 100}/100 XP</span>
                </div>
                <div className="h-1.5 w-full bg-[#1E1E20] rounded-full overflow-hidden">
                  <div className="h-full bg-[#c0c1ff] transition-all" style={{ width: `${profile.total_xp % 100}%` }} />
                </div>
              </div>
            </div>
          </div>

          {/* Achievements */}
          <div className="bg-[#1c1b1c] border border-[#1E1E20] rounded-xl overflow-hidden">
            <div className="p-6 border-b border-[#1E1E20]">
              <h3 className="text-sm font-semibold uppercase tracking-widest text-[#c7c4d7]">
                Achievements ({profile.achievements_unlocked}/{profile.achievements_total})
              </h3>
            </div>
            <div className="p-6 grid grid-cols-1 md:grid-cols-2 gap-3">
              {profile.achievements.map(a => (
                <div key={a.id} className={`flex items-center gap-4 p-4 rounded-xl border transition-all ${a.is_unlocked ? 'bg-[#131314] border-[#c0c1ff]/20' : 'bg-[#131314]/50 border-[#1E1E20] opacity-40'}`}>
                  <div className={`w-10 h-10 rounded-lg flex items-center justify-center shrink-0 text-lg ${a.is_unlocked ? 'bg-[#c0c1ff]/10' : 'bg-[#1E1E20]'}`}>
                    {a.icon}
                  </div>
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-medium text-[#e5e2e3] truncate">{a.name}</p>
                    <p className="text-[10px] text-[#c7c4d7] truncate">{a.description}</p>
                  </div>
                  {a.is_unlocked && <span className="text-[10px] font-semibold text-[#ffb783] shrink-0">+{a.xp_reward} XP</span>}
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* Right: Leaderboard */}
        <div className="col-span-12 lg:col-span-4 bg-[#1c1b1c] border border-[#1E1E20] rounded-xl overflow-hidden h-fit">
          <div className="p-6 border-b border-[#1E1E20] flex items-center justify-between">
            <h3 className="text-sm font-semibold uppercase tracking-widest text-[#c7c4d7]">Leaderboard</h3>
            <span className="material-symbols-outlined text-[#c7c4d7] opacity-40">leaderboard</span>
          </div>
          <div className="p-4 space-y-1">
            {leaderboard.map(entry => (
              <div key={entry.user_id} className="flex items-center gap-3 p-3 rounded-lg hover:bg-[#201f20] transition-colors">
                <div className={`w-7 h-7 rounded-full flex items-center justify-center text-xs font-bold shrink-0 ${entry.rank <= 3 ? 'bg-[#c0c1ff]/20 text-[#c0c1ff]' : 'bg-[#1E1E20] text-[#c7c4d7]'}`}>
                  {entry.rank}
                </div>
                <div className="flex-1 min-w-0">
                  <p className="text-sm text-[#e5e2e3] truncate">{entry.full_name || 'Anonymous'}</p>
                  <p className="text-[10px] text-[#c7c4d7]">Lvl {entry.level}</p>
                </div>
                <span className="text-xs font-semibold text-[#ffb783]">{entry.xp}</span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
