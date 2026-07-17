import { useState } from 'react';
import { useNavigate, Navigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

export default function LoginPage() {
  const { user, login, register } = useAuth();
  const navigate = useNavigate();
  const [tab, setTab] = useState('login');
  const [form, setForm] = useState({ full_name: '', email: '', password: '' });
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [loading, setLoading] = useState(false);

  if (user) return <Navigate to="/dashboard" replace />;

  const set = (k, v) => setForm(f => ({ ...f, [k]: v }));

  const handleLogin = async (e) => {
    e.preventDefault();
    setError(''); setLoading(true);
    try {
      await login(form.email, form.password);
      navigate('/dashboard');
    } catch (err) {
      setError(err.response?.data?.detail || 'Login failed');
    } finally { setLoading(false); }
  };

  const handleRegister = async (e) => {
    e.preventDefault();
    setError(''); setSuccess(''); setLoading(true);
    try {
      await register(form.full_name, form.email, form.password);
      setSuccess('Registered! You can now login.');
      setTab('login');
    } catch (err) {
      setError(err.response?.data?.detail || 'Registration failed');
    } finally { setLoading(false); }
  };

  return (
    <div className="min-h-screen bg-[#131314] flex items-center justify-center font-['Inter',sans-serif] p-6">
      <div className="w-full max-w-md">
        {/* Brand */}
        <div className="text-center mb-12">
          <div className="w-14 h-14 bg-[#c0c1ff] rounded-xl flex items-center justify-center mx-auto mb-5">
            <span className="material-symbols-outlined text-[#1000a9] text-3xl">psychology</span>
          </div>
          <h1 className="text-2xl font-semibold tracking-tight text-[#e5e2e3]">AI Roadmap</h1>
          <p className="text-[11px] font-light text-[#c7c4d7] tracking-[0.2em] uppercase mt-1">Elite Academy</p>
        </div>

        {/* Card */}
        <div className="bg-[#1c1b1c] border border-[#1E1E20] rounded-xl p-8">
          {/* Tabs */}
          <div className="flex mb-8 bg-[#131314] rounded-lg p-1">
            <button onClick={() => { setTab('login'); setError(''); }}
              className={`flex-1 py-2.5 text-sm font-medium rounded-md transition-all ${tab === 'login' ? 'bg-[#1c1b1c] text-[#c0c1ff] shadow-sm' : 'text-[#c7c4d7] hover:text-[#e5e2e3]'}`}>
              Sign In
            </button>
            <button onClick={() => { setTab('register'); setError(''); }}
              className={`flex-1 py-2.5 text-sm font-medium rounded-md transition-all ${tab === 'register' ? 'bg-[#1c1b1c] text-[#c0c1ff] shadow-sm' : 'text-[#c7c4d7] hover:text-[#e5e2e3]'}`}>
              Register
            </button>
          </div>

          {error && (
            <div className="mb-6 px-4 py-3 bg-[#93000a]/10 border border-[#93000a]/30 rounded-lg text-sm text-[#ffb4ab]">{error}</div>
          )}
          {success && (
            <div className="mb-6 px-4 py-3 bg-[#c0c1ff]/10 border border-[#c0c1ff]/30 rounded-lg text-sm text-[#c0c1ff]">{success}</div>
          )}

          {tab === 'login' ? (
            <form onSubmit={handleLogin} className="space-y-5">
              <div>
                <label className="block text-[11px] font-medium text-[#c7c4d7] uppercase tracking-wider mb-2">Email</label>
                <input type="email" value={form.email} onChange={e => set('email', e.target.value)} required
                  className="w-full bg-[#131314] border border-[#1E1E20] rounded-lg px-4 py-3 text-sm text-[#e5e2e3] placeholder-[#555] outline-none focus:border-[#c0c1ff] transition-colors"
                  placeholder="you@example.com" />
              </div>
              <div>
                <label className="block text-[11px] font-medium text-[#c7c4d7] uppercase tracking-wider mb-2">Password</label>
                <input type="password" value={form.password} onChange={e => set('password', e.target.value)} required
                  className="w-full bg-[#131314] border border-[#1E1E20] rounded-lg px-4 py-3 text-sm text-[#e5e2e3] placeholder-[#555] outline-none focus:border-[#c0c1ff] transition-colors"
                  placeholder="••••••••" />
              </div>
              <button disabled={loading}
                className="w-full py-3 bg-[#c0c1ff] text-[#1000a9] rounded-lg text-sm font-semibold hover:opacity-90 transition-opacity disabled:opacity-50">
                {loading ? 'Signing in...' : 'Sign In'}
              </button>
            </form>
          ) : (
            <form onSubmit={handleRegister} className="space-y-5">
              <div>
                <label className="block text-[11px] font-medium text-[#c7c4d7] uppercase tracking-wider mb-2">Full Name</label>
                <input value={form.full_name} onChange={e => set('full_name', e.target.value)} required
                  className="w-full bg-[#131314] border border-[#1E1E20] rounded-lg px-4 py-3 text-sm text-[#e5e2e3] placeholder-[#555] outline-none focus:border-[#c0c1ff] transition-colors"
                  placeholder="John Doe" />
              </div>
              <div>
                <label className="block text-[11px] font-medium text-[#c7c4d7] uppercase tracking-wider mb-2">Email</label>
                <input type="email" value={form.email} onChange={e => set('email', e.target.value)} required
                  className="w-full bg-[#131314] border border-[#1E1E20] rounded-lg px-4 py-3 text-sm text-[#e5e2e3] placeholder-[#555] outline-none focus:border-[#c0c1ff] transition-colors"
                  placeholder="you@example.com" />
              </div>
              <div>
                <label className="block text-[11px] font-medium text-[#c7c4d7] uppercase tracking-wider mb-2">Password</label>
                <input type="password" value={form.password} onChange={e => set('password', e.target.value)} required minLength={8}
                  className="w-full bg-[#131314] border border-[#1E1E20] rounded-lg px-4 py-3 text-sm text-[#e5e2e3] placeholder-[#555] outline-none focus:border-[#c0c1ff] transition-colors"
                  placeholder="Minimum 8 characters" />
              </div>
              <button disabled={loading}
                className="w-full py-3 bg-[#c0c1ff] text-[#1000a9] rounded-lg text-sm font-semibold hover:opacity-90 transition-opacity disabled:opacity-50">
                {loading ? 'Creating account...' : 'Create Account'}
              </button>
            </form>
          )}
        </div>

        <p className="text-center text-[11px] text-[#c7c4d7]/40 mt-8">AI Roadmap Platform © 2026</p>
      </div>
    </div>
  );
}
