import React, { FormEvent, useState } from 'react';
import apiClient from '../services/api';

interface DetectionResult {
  media_id: number;
  url: string;
  media_type: string;
  platform: string;
  author: string;
  caption: string;
  is_deepfake: boolean;
  confidence: number;
  risk_level: string;
  filepath: string | null;
}

interface SearchResponse {
  status: string;
  search_id: number;
  platform: string;
  search_query: string;
  media_count: number;
  deepfakes_detected: number;
  detection_rate: string;
  message: string;
  results: DetectionResult[];
}

interface Props {
  onSearchComplete?: () => void;
}

type Platform = 'unsplash' | 'pexels' | 'pixabay' | 'dailymotion' | 'rumble';

const PLATFORMS: { id: Platform; label: string; icon: string; type: string }[] = [
  { id: 'unsplash',     label: 'Unsplash',     icon: '📷', type: 'Images' },
  { id: 'pexels',       label: 'Pexels Photos', icon: '🎞', type: 'Images' },
  { id: 'pixabay',      label: 'Pixabay Photos', icon: '🖼', type: 'Images' },
  { id: 'dailymotion',  label: 'Dailymotion',  icon: '▶️',  type: 'Videos' },
  { id: 'rumble',       label: 'Rumble',        icon: '🎥', type: 'Videos' },
];

const RISK = {
  high:    { color: '#ef4444', bg: '#fef2f2', border: '#fecaca', dot: '#ef4444', label: 'HIGH'    },
  medium:  { color: '#f59e0b', bg: '#fffbeb', border: '#fde68a', dot: '#f59e0b', label: 'MEDIUM'  },
  low:     { color: '#22c55e', bg: '#f0fdf4', border: '#bbf7d0', dot: '#22c55e', label: 'LOW'     },
  unknown: { color: '#94a3b8', bg: '#f8fafc', border: '#e2e8f0', dot: '#94a3b8', label: 'UNKNOWN' },
} as const;

const SocialMediaSearch: React.FC<Props> = ({ onSearchComplete }) => {
  const [platform,     setPlatform]     = useState<Platform>('unsplash');
  const [searchQuery,  setSearchQuery]  = useState('');
  const [limit,        setLimit]        = useState(10);
  const [loading,      setLoading]      = useState(false);
  const [progress,     setProgress]     = useState('');
  const [response,     setResponse]     = useState<SearchResponse | null>(null);
  const [error,        setError]        = useState<string | null>(null);

  const selectedPlatform = PLATFORMS.find(p => p.id === platform)!;

  const handleSearch = async (e: FormEvent) => {
    e.preventDefault();
    if (!searchQuery.trim()) { setError('Enter a search query.'); return; }

    setLoading(true);
    setError(null);
    setResponse(null);
    setProgress(`Scraping ${selectedPlatform.label} for "${searchQuery}"…`);

    try {
      setProgress('Downloading media and running deepfake detection…');
      const res = await apiClient.searchSocialMedia({ platform, search_query: searchQuery, search_type: 'keyword', limit });
      setResponse(res.data);
      setProgress('');
      onSearchComplete?.();
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Search failed. Please try again.');
      setProgress('');
    } finally {
      setLoading(false);
    }
  };

  const rs = (level: string) => RISK[level as keyof typeof RISK] ?? RISK.unknown;

  return (
    <div style={s.page}>
      {/* Header */}
      <div style={s.header} className="fade-in">
        <h1 style={s.title}>Social Media Scanner</h1>
        <p style={s.subtitle}>Search public platforms, download media, and scan for deepfakes automatically</p>
      </div>

      {/* Search card */}
      <div className="card fade-in" style={s.searchCard}>
        <form onSubmit={handleSearch}>
          {/* Platform selector */}
          <div style={s.platformRow}>
            {PLATFORMS.map(p => (
              <button
                key={p.id}
                type="button"
                onClick={() => setPlatform(p.id)}
                style={platform === p.id ? { ...s.platformBtn, ...s.platformBtnActive } : s.platformBtn}
              >
                <span style={s.platformBtnIcon}>{p.icon}</span>
                <span style={s.platformBtnLabel}>{p.label}</span>
                <span style={{ ...s.platformBtnType, color: platform === p.id ? 'var(--primary)' : 'var(--text-muted)' }}>
                  {p.type}
                </span>
              </button>
            ))}
          </div>

          {/* Query + limit + submit */}
          <div style={s.queryRow}>
            <div style={{ flex: 1, position: 'relative' }}>
              <input
                type="text"
                value={searchQuery}
                onChange={e => setSearchQuery(e.target.value)}
                placeholder={`Search ${selectedPlatform.label}…`}
                style={s.queryInput}
                disabled={loading}
              />
              <span style={s.queryIcon}>
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
                  <circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/>
                </svg>
              </span>
            </div>

            <select
              value={limit}
              onChange={e => setLimit(Number(e.target.value))}
              style={s.limitSelect}
              disabled={loading}
            >
              {[5, 10, 15, 20].map(n => <option key={n} value={n}>{n} items</option>)}
            </select>

            <button type="submit" disabled={loading} style={loading ? { ...s.searchBtn, ...s.searchBtnLoading } : s.searchBtn}>
              {loading ? (
                <span style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                  <span className="spinner" />
                  Scanning…
                </span>
              ) : 'Search & Detect'}
            </button>
          </div>
        </form>

        {/* Progress */}
        {progress && (
          <div style={s.progressMsg}>
            <div style={s.progressDot} />
            {progress}
          </div>
        )}

        {error && (
          <div style={s.errorMsg}>
            <span>⚠</span> {error}
          </div>
        )}
      </div>

      {/* Results */}
      {response && (
        <div className="slide-up">
          {/* Summary row */}
          <div style={s.summaryRow}>
            <div className="card" style={s.statCard}>
              <span style={s.statNum}>{response.media_count}</span>
              <span style={s.statLabel}>Media Scanned</span>
            </div>
            <div className="card" style={{ ...s.statCard, borderTop: `3px solid ${response.deepfakes_detected > 0 ? '#ef4444' : '#22c55e'}` }}>
              <span style={{ ...s.statNum, color: response.deepfakes_detected > 0 ? '#ef4444' : '#22c55e' }}>
                {response.deepfakes_detected}
              </span>
              <span style={s.statLabel}>Deepfakes Found</span>
            </div>
            <div className="card" style={s.statCard}>
              <span style={s.statNum}>{response.detection_rate}</span>
              <span style={s.statLabel}>Detection Rate</span>
            </div>
            <div className="card" style={s.statCard}>
              <span style={s.statNum}>{selectedPlatform.icon}</span>
              <span style={s.statLabel}>{selectedPlatform.label}</span>
            </div>
          </div>

          {/* Grid */}
          {response.results.length === 0 ? (
            <div className="card" style={s.emptyResults}>
              <div style={{ fontSize: 40, marginBottom: 12 }}>🌐</div>
              <p style={{ fontWeight: 700, fontSize: '1.05rem', color: 'var(--text-primary)' }}>No media found</p>
              <p style={{ color: 'var(--text-muted)', marginTop: 4, fontSize: '0.875rem' }}>Try a different query or platform.</p>
            </div>
          ) : (
            <div style={s.grid}>
              {response.results.map(item => {
                const r = rs(item.risk_level);
                return (
                  <div key={item.media_id} className="card" style={{ ...s.resultCard, borderTop: `3px solid ${r.border}` }}>
                    {/* Thumbnail */}
                    <div style={s.thumb}>
                      {item.media_type === 'image' ? (
                        <img
                          src={item.url}
                          alt={item.caption || 'media'}
                          style={s.thumbImg}
                          onError={e => { (e.target as HTMLImageElement).style.display = 'none'; }}
                        />
                      ) : (
                        <div style={s.thumbPlaceholder}>
                          <span style={{ fontSize: 44 }}>🎬</span>
                        </div>
                      )}

                      {/* Overlays */}
                      <div style={{ ...s.verdictChip, background: item.is_deepfake ? 'rgba(239,68,68,0.9)' : 'rgba(34,197,94,0.9)' }}>
                        {item.is_deepfake ? '⚠ Deepfake' : '✓ Real'}
                      </div>
                      <div style={{ ...s.riskChip, backgroundColor: r.bg, color: r.color, borderColor: r.border }}>
                        <span style={{ ...s.riskDot, background: r.dot }} />
                        {r.label}
                      </div>
                    </div>

                    {/* Body */}
                    <div style={s.cardBody}>
                      <div style={s.confRow}>
                        <span style={s.confLabel}>Confidence</span>
                        <span style={{ ...s.confVal, color: r.color }}>{item.confidence}%</span>
                      </div>
                      <div className="progress-bar" style={{ marginBottom: 12 }}>
                        <div className="progress-fill" style={{ width: `${item.confidence}%`, background: r.color }} />
                      </div>
                      <div style={s.metaRow}>
                        <span style={s.metaPlatform}>
                          {PLATFORMS.find(p => p.id === item.platform)?.icon ?? '📱'}{' '}
                          {item.platform.replace(/_/g, ' ')}
                        </span>
                        {item.url && (
                          <a href={item.url} target="_blank" rel="noopener noreferrer" style={s.srcLink}>
                            Source ↗
                          </a>
                        )}
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      )}
    </div>
  );
};

const s: Record<string, React.CSSProperties> = {
  page:    { maxWidth: 1280, margin: '0 auto', padding: '40px 24px 60px' },
  header:  { textAlign: 'center', marginBottom: 36 },
  title:   { fontSize: '2rem', fontWeight: 800, letterSpacing: '-0.03em', color: 'var(--text-primary)' },
  subtitle:{ fontSize: '1rem', color: 'var(--text-secondary)', marginTop: 8 },

  searchCard: { padding: 24, marginBottom: 28 },

  platformRow: {
    display: 'flex', gap: 8, marginBottom: 20, flexWrap: 'wrap',
  },
  platformBtn: {
    display: 'flex', flexDirection: 'column', alignItems: 'flex-start',
    padding: '10px 14px', border: '1.5px solid var(--border)', borderRadius: 'var(--radius)',
    background: 'var(--surface-2)', cursor: 'pointer', gap: 2, transition: 'all 0.15s ease',
    minWidth: 110,
  },
  platformBtnActive: {
    border: '1.5px solid var(--primary)', background: 'var(--primary-light)',
    boxShadow: '0 0 0 3px var(--primary-ring)',
  },
  platformBtnIcon:  { fontSize: '1.2rem', lineHeight: 1 },
  platformBtnLabel: { fontSize: '0.8rem', fontWeight: 600, color: 'var(--text-primary)', whiteSpace: 'nowrap' },
  platformBtnType:  { fontSize: '0.7rem', fontWeight: 500 },

  queryRow:  { display: 'flex', gap: 10, alignItems: 'center', flexWrap: 'wrap' },
  queryInput:{ paddingLeft: 38 },
  queryIcon: { position: 'absolute', left: 11, top: '50%', transform: 'translateY(-50%)', color: 'var(--text-muted)', pointerEvents: 'none', display: 'flex' },
  limitSelect:{ width: 120, flexShrink: 0 },

  searchBtn: {
    padding: '10px 22px', background: 'linear-gradient(135deg, #6366f1, #4f46e5)',
    color: '#fff', border: 'none', borderRadius: 'var(--radius)', fontSize: '0.9rem',
    fontWeight: 700, cursor: 'pointer', whiteSpace: 'nowrap', flexShrink: 0,
    boxShadow: '0 2px 8px rgba(99,102,241,0.35)', height: 40,
  },
  searchBtnLoading: { background: 'var(--border)', boxShadow: 'none', cursor: 'not-allowed', color: 'var(--text-muted)' },

  progressMsg: {
    marginTop: 14, padding: '10px 14px', background: 'var(--primary-light)',
    border: '1px solid #c7d2fe', borderRadius: 'var(--radius)',
    color: 'var(--primary)', fontSize: '0.875rem', fontWeight: 500,
    display: 'flex', alignItems: 'center', gap: 10,
  },
  progressDot: {
    width: 8, height: 8, borderRadius: '50%', background: 'var(--primary)',
    flexShrink: 0, animation: 'pulse 1.2s ease-in-out infinite',
  },
  errorMsg: {
    marginTop: 12, padding: '10px 14px', background: 'var(--danger-light)',
    border: '1px solid #fecaca', borderRadius: 'var(--radius)',
    color: '#991b1b', fontSize: '0.875rem', display: 'flex', gap: 8,
  },

  summaryRow:   { display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 14, marginBottom: 24 },
  statCard:     { padding: '18px 20px', textAlign: 'center', borderTop: '3px solid var(--border)' },
  statNum:      { display: 'block', fontSize: '1.75rem', fontWeight: 800, letterSpacing: '-0.03em', color: 'var(--text-primary)' },
  statLabel:    { display: 'block', fontSize: '0.75rem', color: 'var(--text-secondary)', fontWeight: 500, marginTop: 4, textTransform: 'uppercase', letterSpacing: '0.06em' },

  emptyResults: { padding: '48px 24px', textAlign: 'center' },

  grid: { display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(210px, 1fr))', gap: 16 },

  resultCard:{ overflow: 'hidden', transition: 'box-shadow 0.2s ease' },

  thumb:        { position: 'relative', height: 160, overflow: 'hidden', background: 'var(--surface-3)' },
  thumbImg:     { width: '100%', height: '100%', objectFit: 'cover', display: 'block' },
  thumbPlaceholder: { width: '100%', height: '100%', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 8 },

  verdictChip:{ position: 'absolute', bottom: 0, left: 0, right: 0, padding: '5px 10px', color: '#fff', fontSize: '0.75rem', fontWeight: 700, textAlign: 'center' },
  riskChip:   { position: 'absolute', top: 8, right: 8, padding: '3px 8px', borderRadius: 99, fontSize: '0.68rem', fontWeight: 700, border: '1px solid', display: 'flex', alignItems: 'center', gap: 4 },
  riskDot:    { width: 5, height: 5, borderRadius: '50%', flexShrink: 0 },

  cardBody:  { padding: '12px 14px' },
  confRow:   { display: 'flex', justifyContent: 'space-between', marginBottom: 5 },
  confLabel: { fontSize: '0.72rem', color: 'var(--text-muted)', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.06em' },
  confVal:   { fontSize: '0.875rem', fontWeight: 700 },

  metaRow:      { display: 'flex', justifyContent: 'space-between', alignItems: 'center' },
  metaPlatform: { fontSize: '0.75rem', color: 'var(--text-secondary)', fontWeight: 500 },
  srcLink:      { fontSize: '0.72rem', color: 'var(--primary)', textDecoration: 'none', fontWeight: 600 },
};

export default SocialMediaSearch;
