import { useState } from 'react';
import { NavLink } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

const links = [
  { to: '/dashboard', icon: 'dashboard', label: 'Dashboard' },
  { to: '/roadmap', icon: 'map', label: 'Roadmap' },
  { to: '/mentor', icon: 'psychology', label: 'AI Mentor' },
  { to: '/quiz', icon: 'quiz', label: 'Quizzes' },
  { to: '/analytics', icon: 'analytics', label: 'Analytics' },
  { to: '/calendar', icon: 'calendar_month', label: 'Calendar' },
  { to: '/gamification', icon: 'military_tech', label: 'Gamification' },
  { to: '/export', icon: 'picture_as_pdf', label: 'Export PDF' },
];

export default function Sidebar() {
  const { user, logout } = useAuth();
  const [mobileOpen, setMobileOpen] = useState(false);

  const sidebarContent = (
    <>
      {/* Brand Header */}
      <div className="px-8 mb-12 flex items-center gap-4">
        <div className="w-8 h-8 bg-[#c0c1ff] rounded flex items-center justify-center shrink-0">
          <span className="material-symbols-outlined text-[#1000a9] text-xl">psychology</span>
        </div>
        <div>
          <h1 className="text-lg font-semibold tracking-tight text-[#e5e2e3]">AI Roadmap</h1>
          <p className="text-[10px] font-light text-[#c7c4d7] tracking-widest uppercase">Elite Academy</p>
        </div>
      </div>

      {/* Navigation */}
      <nav className="flex-1 px-4 space-y-1 overflow-y-auto">
        {links.map((l) => (
          <div key={l.to}>
            {l.label === 'Gamification' && <div className="h-px bg-[#1E1E20] my-6 mx-4" />}
            <NavLink to={l.to} onClick={() => setMobileOpen(false)}
              className={({ isActive }) =>
                `flex items-center gap-3 px-4 py-2.5 rounded-lg text-sm transition-all duration-200 ${isActive
                  ? 'text-[#c0c1ff] bg-[#1c1b1c]'
                  : 'text-[#c7c4d7] hover:text-[#e5e2e3] hover:bg-[#201f20]'
                }`
              }>
              <span className="material-symbols-outlined text-xl">{l.icon}</span>
              <span className="font-normal">{l.label}</span>
            </NavLink>
          </div>
        ))}
      </nav>

      {/* Footer */}
      <div className="px-6 mt-auto space-y-2 pb-2">
        <button onClick={logout}
          className="w-full flex items-center gap-3 px-4 py-2 text-sm text-[#ffb4ab] hover:text-[#ffdad6] hover:bg-[#93000a]/20 rounded-lg transition-colors text-left">
          <span className="material-symbols-outlined text-xl">logout</span>
          <span className="font-normal">Sign Out</span>
        </button>
        <div className="flex items-center gap-3 p-3 rounded-xl bg-[#1c1b1c] border border-[#1E1E20]">
          <div className="w-8 h-8 rounded-full bg-[#2a2a2b] flex items-center justify-center border border-[#353436] shrink-0">
            <span className="material-symbols-outlined text-sm text-[#c7c4d7]">person</span>
          </div>
          <div className="overflow-hidden">
            <p className="text-xs font-semibold truncate text-[#e5e2e3]">{user?.full_name || user?.email || 'Student'}</p>
            <p className="text-[10px] text-[#c7c4d7] uppercase tracking-wider">Standard Tier</p>
          </div>
        </div>
      </div>
    </>
  );

  return (
    <>
      {/* Mobile hamburger */}
      <button onClick={() => setMobileOpen(true)}
        className="lg:hidden fixed top-4 left-4 z-[60] w-10 h-10 bg-[#1c1b1c] border border-[#1E1E20] rounded-lg flex items-center justify-center text-[#c7c4d7] hover:text-[#e5e2e3]">
        <span className="material-symbols-outlined">menu</span>
      </button>

      {/* Mobile overlay */}
      {mobileOpen && (
        <div className="lg:hidden fixed inset-0 bg-black/60 z-[55]" onClick={() => setMobileOpen(false)} />
      )}

      {/* Sidebar — desktop: always visible, mobile: drawer */}
      <aside className={`
        w-72 h-screen fixed left-0 top-0 bg-[#0e0e0f] border-r border-[#1E1E20]
        flex flex-col py-10 z-[56] font-['Inter',sans-serif]
        transition-transform duration-300 ease-in-out
        ${mobileOpen ? 'translate-x-0' : '-translate-x-full'}
        lg:translate-x-0
      `}>
        {sidebarContent}
      </aside>
    </>
  );
}