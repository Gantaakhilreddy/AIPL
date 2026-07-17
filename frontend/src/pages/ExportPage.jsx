import { useState, useEffect } from 'react';
import api from '../services/api';

export default function ExportPage() {
  const [roadmaps, setRoadmaps] = useState([]);
  const [selectedId, setSelectedId] = useState('');
  const [loading, setLoading] = useState(true);
  const [exporting, setExporting] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    api.get('/roadmap/list')
      .then(res => { const items = res.data.data.items || []; setRoadmaps(items); if (items.length > 0) setSelectedId(items[0].id); })
      .catch(() => {}).finally(() => setLoading(false));
  }, []);

  const downloadPDF = async (type) => {
    if (!selectedId) return;
    setExporting(type); setError('');
    try {
      const res = await api.get(`/export/${type}/${selectedId}/pdf`, { responseType: 'blob' });
      const blob = new Blob([res.data], { type: 'application/pdf' });
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a'); a.href = url; a.download = `${type}_${selectedId}.pdf`;
      document.body.appendChild(a); a.click(); document.body.removeChild(a);
      window.URL.revokeObjectURL(url);
    } catch (err) {
      setError(err.response?.status === 404 ? 'Roadmap not found.' : 'Failed to export PDF.');
    } finally { setExporting(''); }
  };

  if (loading) return <div className="flex items-center justify-center min-h-[60vh]"><div className="w-8 h-8 border-2 border-[#c0c1ff] border-t-transparent rounded-full animate-spin" /></div>;

  const selected = roadmaps.find(r => r.id === selectedId);

  return (
    <div className="p-8 max-w-2xl mx-auto">
      <div className="mb-10">
        <h1 className="text-xl font-semibold text-[#e5e2e3]">Export</h1>
        <p className="text-sm text-[#c7c4d7] mt-1">Download your learning data as PDF</p>
      </div>

      {error && <div className="mb-6 px-4 py-3 bg-[#93000a]/10 border border-[#93000a]/30 rounded-lg text-sm text-[#ffb4ab]">{error}</div>}

      <div className="bg-[#1c1b1c] border border-[#1E1E20] rounded-xl p-8">
        {roadmaps.length === 0 ? (
          <div className="text-center py-12">
            <span className="material-symbols-outlined text-4xl text-[#c7c4d7] opacity-20 mb-4 block">description</span>
            <p className="text-sm text-[#c7c4d7] font-light">No roadmaps available. Generate one first.</p>
          </div>
        ) : (
          <>
            <div className="mb-6">
              <label className="block text-[11px] font-medium text-[#c7c4d7] uppercase tracking-wider mb-2">Select Roadmap</label>
              <select value={selectedId} onChange={e => setSelectedId(e.target.value)}
                className="w-full bg-[#131314] border border-[#1E1E20] rounded-lg px-4 py-3 text-sm text-[#e5e2e3] outline-none focus:border-[#c0c1ff] transition-colors">
                {roadmaps.map(r => <option key={r.id} value={r.id}>{r.title} ({r.progress}%)</option>)}
              </select>
            </div>

            {selected && (
              <div className="mb-6 p-4 bg-[#131314] border border-[#1E1E20] rounded-lg">
                <p className="text-sm font-medium text-[#e5e2e3]">{selected.title}</p>
                <p className="text-[10px] text-[#c7c4d7] mt-1">{selected.total_weeks} weeks · {selected.tasks_completed}/{selected.total_tasks} tasks · {selected.progress}%</p>
              </div>
            )}

            <div className="space-y-3">
              <div className="flex items-center justify-between p-5 bg-[#131314] border border-[#1E1E20] rounded-xl">
                <div className="flex items-center gap-4">
                  <span className="material-symbols-outlined text-2xl text-[#c0c1ff]">description</span>
                  <div>
                    <p className="text-sm font-medium text-[#e5e2e3]">Full Roadmap PDF</p>
                    <p className="text-[11px] text-[#c7c4d7]">Cover page, weekly plans, resources, notes</p>
                  </div>
                </div>
                <button onClick={() => downloadPDF('roadmap')} disabled={!!exporting}
                  className="flex items-center gap-2 px-5 py-2.5 bg-[#c0c1ff] text-[#1000a9] rounded-lg text-xs font-semibold hover:opacity-90 transition-opacity disabled:opacity-50">
                  <span className="material-symbols-outlined text-sm">download</span>
                  {exporting === 'roadmap' ? 'Exporting...' : 'Download'}
                </button>
              </div>

              <div className="flex items-center justify-between p-5 bg-[#131314] border border-[#1E1E20] rounded-xl">
                <div className="flex items-center gap-4">
                  <span className="material-symbols-outlined text-2xl text-[#ffb783]">assessment</span>
                  <div>
                    <p className="text-sm font-medium text-[#e5e2e3]">Progress Report PDF</p>
                    <p className="text-[11px] text-[#c7c4d7]">Stats summary, progress bars, achievements</p>
                  </div>
                </div>
                <button onClick={() => downloadPDF('progress')} disabled={!!exporting}
                  className="flex items-center gap-2 px-5 py-2.5 bg-[#131314] text-[#e5e2e3] border border-[#1E1E20] rounded-lg text-xs font-semibold hover:bg-[#201f20] transition-colors disabled:opacity-50">
                  <span className="material-symbols-outlined text-sm">download</span>
                  {exporting === 'progress' ? 'Exporting...' : 'Download'}
                </button>
              </div>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
