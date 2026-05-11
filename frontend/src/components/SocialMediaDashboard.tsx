import React, { useState, useEffect } from 'react';
import apiClient from '../services/api';

interface MediaItem {
  id: number;
  platform: string;
  author: string;
  caption: string;
  media_type: string;
  media_url: string;
  local_url: string | null;
  is_deepfake: boolean | null;
  confidence: number | null;
  risk_level: string;
  created_at: string | null;
}

interface Search {
  id: number;
  platform: string;
  search_query: string;
  search_type: string;
  total_media_found: number;
  created_at: string;
}

interface Statistics {
  total_searches: number;
  total_media_collected: number;
  total_deepfakes_detected: number;
  detection_rate: string;
  total_alerts: number;
  platform_breakdown: { [key: string]: number };
}

const PLATFORM_ICONS: Record<string, string> = {
  unsplash: '📷', pexels: '🎞', pixabay: '🖼',
  dailymotion: '▶️', rumble: '🎥',
};

const RISK = {
  high:    { color: '#ef4444', bg: '#fef2f2', border: '#fecaca', dot: '#ef4444' },
  medium:  { color: '#f59e0b', bg: '#fffbeb', border: '#fde68a', dot: '#f59e0b' },
  low:     { color: '#22c55e', bg: '#f0fdf4', border: '#bbf7d0', dot: '#22c55e' },
  unknown: { color: '#94a3b8', bg: '#f8fafc', border: '#e2e8f0', dot: '#94a3b8' },
} as const;

const SocialMediaDashboard: React.FC<{ refreshKey?: number }> = ({ refreshKey = 0 }) => {
  const [searches,      setSearches]      = useState<Search[]>([]);
  const [stats,         setStats]         = useState<Statistics | null>(null);
  const [media,         setMedia]         = useState<MediaItem[]>([]);
  const [loading,       setLoading]       = useState(true);
  const [error,         setError]         = useState<string | null>(null);
  const [activeTab,     setActiveTab]     = useState<'overview' | 'gallery' | 'history'>('overview');
  const [deepfakesOnly, setDeepfakesOnly] = useState(false);
  const [platformFilter,setPlatformFilter]= useState('');

  useEffect(() => {
    loadData();
    const t = setInterval(loadData, 30000);
    return () => clearInterval(t);
  }, [refreshKey]);

  const loadData = async () => {
    setLoading(true);
    setError(null);
    try {
      const [sRes, stRes, mRes] = await Promise.all([
        apiClient.getSearchHistory(),
        apiClient.getStats(),
        apiClient.getMediaGallery({ limit: 200 }),
      ]);
      setSearches(sRes.data.searches || []);
      setStats(stRes.data.statistics || null);
      setMedia(mRes.data.media || []);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Error loading dashboard data');
    } finally {
      setLoading(false);
    }
  };

  const pIcon = (platform: string) => PLATFORM_ICONS[platform.toLowerCase()] ?? '📱';

  const fmtDate = (d: string) => {
    const dt = new Date(d);
    return dt.toLocaleDateString('en-US', { month: 'short', day: 'numeric' }) + ' · ' +
           dt.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  };

  const rs = (level: string) => RISK[level as keyof typeof RISK] ?? RISK.unknown;

  const filteredMedia = media.filter(m => {
    if (deepfakesOnly && !m.is_deepfake) return false;
    if (platformFilter && m.platform !== platformFilter) return false;
    return true;
  });

  const TABS = [
    { id: 'overview' as const, label: 'Overview',     icon: '◫' },
    { id: 'gallery'  as const, label: `Gallery (${media.length})`, icon: '🖼' },
    { id: 'history'  as const, label: 'History',      icon: '📜' },
  ];

  return (
    <div style={s.page}>
      {/* Header */}
      <div style={s.header} className="fade-in">
        <div>
          <h1 style={s.title}>Analytics Dashboard</h1>
          <p style={s.subtitle}>Monitor deepfake detections across platforms in real time</p>
        </div>
        <button onClick={loadData} style={s.refreshBtn}>
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
            <polyline points="23 4 23 10 17 10"/><polyline points="1 20 1 14 7 14"/>
            <path d="M3.51 9a9 9 0 0 1 14.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0 0 20.49 15"/>
          </svg>
          Refresh
        </button>
      </div>

      {error && (
        <div style={s.errorBanner} className="fade-in">
          <span>⚠</span> {error}
        </div>
      )}

      {/* Tabs */}
      <div style={s.tabBar} className="fade-in">
        {TABS.map(tab => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            style={activeTab === tab.id ? { ...s.tab, ...s.tabActive } : s.tab}
          >
            {tab.label}
            {activeTab === tab.id && <span style={s.tabUnderline} />}
          </button>
        ))}
        <div style={{ flex: 1 }} />
        <span style={s.autoRefresh}>auto-refreshes every 30s</span>
      </div>

      {/* ── Overview ── */}
      {activeTab === 'overview' && (
        <div className="slide-up">
          {loading && !stats ? (
            <div style={s.skeleton}>Loading…</div>
          ) : !stats ? (
            <div className="card" style={s.empty}>
              <div style={s.emptyIcon}>📭</div>
              <p style={s.emptyTitle}>No data yet</p>
              <p style={s.emptyHint}>Run a Social Search to see statistics appear here.</p>
            </div>
          ) : (
            <>
              {/* Stat cards */}
              <div style={s.statsGrid}>
                {[
                  { icon: '🔍', label: 'Total Searches',        val: stats.total_searches,            color: 'var(--primary)' },
                  { icon: '🖼', label: 'Media Analyzed',         val: stats.total_media_collected,     color: '#0ea5e9'        },
                  { icon: '⚠️', label: 'Deepfakes Detected',     val: stats.total_deepfakes_detected,  color: stats.total_deepfakes_detected > 0 ? '#ef4444' : '#22c55e' },
                  { icon: '📈', label: 'Detection Rate',         val: stats.detection_rate,            color: '#f59e0b'        },
                ].map((c, i) => (
                  <div key={i} className="card" style={s.statCard}>
                    <div style={s.statIconWrap}>
                      <span style={s.statEmoji}>{c.icon}</span>
                    </div>
                    <span style={{ ...s.statNum, color: c.color }}>{c.val}</span>
                    <span style={s.statLabel}>{c.label}</span>
                  </div>
                ))}
              </div>

              {/* Recent Searches — primary section */}
              {searches.length > 0 ? (
                <div className="card" style={s.sectionCard}>
                  <div style={s.sectionRow}>
                    <h3 style={{ ...s.sectionTitle, marginBottom: 0 }}>Recent Searches</h3>
                    <button onClick={() => setActiveTab('history')} style={s.viewAllBtn}>
                      View full history →
                    </button>
                  </div>
                  <div style={s.activityList}>
                    {searches.slice(0, 8).map(s2 => (
                      <div key={s2.id} style={s.activityRow}>
                        <span style={s.activityIcon}>{pIcon(s2.platform)}</span>
                        <div style={s.activityInfo}>
                          <span style={s.activityQuery}>"{s2.search_query}"</span>
                          <span style={s.activityPlatform}>
                            {s2.platform.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase())}
                          </span>
                        </div>
                        <div style={s.activityMeta}>
                          <span style={s.activityCount}>{s2.total_media_found} items</span>
                          <span style={s.activityDate}>{fmtDate(s2.created_at)}</span>
                        </div>
                      </div>
                    ))}
                  </div>
                  {searches.length > 8 && (
                    <div style={s.moreHint}>
                      +{searches.length - 8} more searches —{' '}
                      <button onClick={() => setActiveTab('history')} style={s.inlineLink}>
                        view in History
                      </button>
                    </div>
                  )}
                </div>
              ) : (
                <div className="card" style={s.empty}>
                  <div style={s.emptyIcon}>🔍</div>
                  <p style={s.emptyTitle}>No searches yet</p>
                  <p style={s.emptyHint}>Run a Social Search to see recent activity here.</p>
                </div>
              )}

              {/* Platform breakdown */}
              {Object.keys(stats.platform_breakdown).length > 0 && (
                <div className="card" style={s.sectionCard}>
                  <h3 style={s.sectionTitle}>Platform Breakdown</h3>
                  <div style={s.platformGrid}>
                    {Object.entries(stats.platform_breakdown).map(([plat, count]) => (
                      <div key={plat} style={s.platformItem}>
                        <span style={s.platIcon}>{pIcon(plat)}</span>
                        <div style={s.platInfo}>
                          <span style={s.platName}>
                            {plat.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase())}
                          </span>
                          <span style={s.platCount}>{count} search{count !== 1 ? 'es' : ''}</span>
                        </div>
                        <span style={s.platBadge}>{count}</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </>
          )}
        </div>
      )}

      {/* ── Gallery ── */}
      {activeTab === 'gallery' && (
        <div className="slide-up">
          {/* Filters */}
          <div className="card" style={s.filterBar}>
            <div style={s.filterGroup}>
              <span style={s.filterLabel}>Filter</span>
              <div style={s.toggleRow}>
                <button
                  onClick={() => setDeepfakesOnly(false)}
                  style={!deepfakesOnly ? { ...s.toggleBtn, ...s.toggleBtnActive } : s.toggleBtn}
                >All</button>
                <button
                  onClick={() => setDeepfakesOnly(true)}
                  style={deepfakesOnly ? { ...s.toggleBtn, ...s.toggleBtnDanger } : s.toggleBtn}
                >⚠ Deepfakes Only</button>
              </div>
            </div>
            <div style={s.filterGroup}>
              <span style={s.filterLabel}>Platform</span>
              <select
                value={platformFilter}
                onChange={e => setPlatformFilter(e.target.value)}
                style={s.platformSelect}
              >
                <option value="">All platforms</option>
                <optgroup label="Images">
                  <option value="unsplash">📷 Unsplash</option>
                  <option value="pexels">🎞 Pexels Photos</option>
                  <option value="pixabay">🖼 Pixabay Photos</option>
                </optgroup>
                <optgroup label="Videos">
                  <option value="dailymotion">▶️ Dailymotion</option>
                  <option value="rumble">🎥 Rumble</option>
                </optgroup>
              </select>
            </div>
            <span style={s.filterCount}>{filteredMedia.length} item{filteredMedia.length !== 1 ? 's' : ''}</span>
          </div>

          {filteredMedia.length === 0 ? (
            <div className="card" style={s.empty}>
              <div style={s.emptyIcon}>{deepfakesOnly ? '✅' : '🖼'}</div>
              <p style={s.emptyTitle}>{deepfakesOnly ? 'No deepfakes found' : 'No media yet'}</p>
              <p style={s.emptyHint}>
                {deepfakesOnly ? 'Great — no manipulated content detected.' : 'Run a Social Search to download and scan content.'}
              </p>
            </div>
          ) : (
            <div style={s.galleryGrid}>
              {filteredMedia.map(item => {
                const r      = rs(item.risk_level);
                const imgSrc = item.local_url || item.media_url;
                return (
                  <div key={item.id} className="card" style={{ ...s.galleryCard, borderTop: `3px solid ${item.is_deepfake ? r.border : 'var(--border)'}` }}>
                    {/* Thumbnail */}
                    <div style={s.galleryThumb}>
                      {item.media_type === 'video' ? (
                        <video src={imgSrc || undefined} style={s.mediaFill} controls muted />
                      ) : (
                        <img
                          src={imgSrc || undefined}
                          alt={item.caption || 'media'}
                          style={s.mediaFill}
                          onError={e => { (e.target as HTMLImageElement).style.display = 'none'; }}
                        />
                      )}

                      {/* Verdict */}
                      <div style={{
                        ...s.verdictStrip,
                        background: item.is_deepfake ? 'rgba(239,68,68,0.88)' : 'rgba(34,197,94,0.88)',
                      }}>
                        {item.is_deepfake ? '⚠ Deepfake' : '✓ Authentic'}
                      </div>

                      {/* Risk badge */}
                      <div style={{ ...s.riskPill, backgroundColor: r.bg, color: r.color, borderColor: r.border }}>
                        <span style={{ ...s.riskDot, background: r.dot }} />
                        {item.risk_level.toUpperCase()}
                      </div>
                    </div>

                    {/* Body */}
                    <div style={s.galleryBody}>
                      {item.confidence != null && (
                        <>
                          <div style={s.confRow}>
                            <span style={s.confLabel}>Confidence</span>
                            <span style={{ ...s.confVal, color: r.color }}>{item.confidence}%</span>
                          </div>
                          <div className="progress-bar" style={{ marginBottom: 10 }}>
                            <div className="progress-fill" style={{ width: `${item.confidence}%`, background: r.color }} />
                          </div>
                        </>
                      )}

                      <div style={s.galleryMeta}>
                        <span style={s.galleryPlatform}>{pIcon(item.platform)} {item.platform.replace(/_/g, ' ')}</span>
                        <span style={s.galleryType}>{item.media_type}</span>
                      </div>

                      <div style={s.galleryLinks}>
                        {item.local_url && (
                          <a href={item.local_url} target="_blank" rel="noopener noreferrer" style={s.galleryLink}>
                            💾 Local
                          </a>
                        )}
                        {item.media_url && (
                          <a href={item.media_url} target="_blank" rel="noopener noreferrer" style={s.galleryLink}>
                            🌐 Source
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

      {/* ── History ── */}
      {activeTab === 'history' && (
        <div className="slide-up">
          <div style={s.historyHeadRow}>
            <div>
              <h2 style={s.historyHeadTitle}>Search History</h2>
              <p style={s.historyHeadSub}>{searches.length} total search{searches.length !== 1 ? 'es' : ''} — full log</p>
            </div>
          </div>
          {searches.length === 0 ? (
            <div className="card" style={s.empty}>
              <div style={s.emptyIcon}>📜</div>
              <p style={s.emptyTitle}>No search history</p>
              <p style={s.emptyHint}>Your search sessions will appear here.</p>
            </div>
          ) : (
            <div className="card" style={{ overflow: 'hidden', padding: 0 }}>
              <div style={s.histHeader}>
                <span style={s.histHeaderCell}>Platform</span>
                <span style={s.histHeaderCell}>Query</span>
                <span style={s.histHeaderCell}>Type</span>
                <span style={s.histHeaderCell}>Results</span>
                <span style={s.histHeaderCell}>Date</span>
              </div>
              {searches.map((s2, i) => (
                <div key={s2.id} style={{ ...s.histRow, background: i % 2 === 0 ? 'var(--surface)' : 'var(--surface-2)' }}>
                  <span style={s.histCell}>
                    <span style={s.histIcon}>{pIcon(s2.platform)}</span>
                    {s2.platform.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase())}
                  </span>
                  <span style={{ ...s.histCell, fontWeight: 600 }}>"{s2.search_query}"</span>
                  <span style={s.histCell}>
                    <span style={s.histTypeBadge}>{s2.search_type}</span>
                  </span>
                  <span style={{ ...s.histCell, fontWeight: 700, color: 'var(--primary)' }}>{s2.total_media_found}</span>
                  <span style={{ ...s.histCell, color: 'var(--text-muted)' }}>{fmtDate(s2.created_at)}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
};

const s: Record<string, React.CSSProperties> = {
  page:    { maxWidth: 1280, margin: '0 auto', padding: '40px 24px 60px' },
  header:  { display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 28 },
  title:   { fontSize: '2rem', fontWeight: 800, letterSpacing: '-0.03em', color: 'var(--text-primary)' },
  subtitle:{ fontSize: '0.9rem', color: 'var(--text-secondary)', marginTop: 5 },

  refreshBtn:{
    display: 'flex', alignItems: 'center', gap: 7,
    padding: '9px 16px', background: 'var(--surface)', border: '1.5px solid var(--border)',
    borderRadius: 'var(--radius)', fontSize: '0.83rem', fontWeight: 600,
    color: 'var(--text-secondary)', cursor: 'pointer', flexShrink: 0,
    transition: 'all 0.15s ease',
  },

  errorBanner:{ padding: '10px 14px', background: 'var(--danger-light)', border: '1px solid #fecaca', borderRadius: 'var(--radius)', color: '#991b1b', fontSize: '0.875rem', marginBottom: 20, display: 'flex', gap: 8 },

  tabBar:  { display: 'flex', alignItems: 'center', gap: 0, borderBottom: '1px solid var(--border)', marginBottom: 28 },
  tab:     {
    position: 'relative', padding: '12px 20px', background: 'none', border: 'none',
    cursor: 'pointer', fontSize: '0.9rem', fontWeight: 500, color: 'var(--text-secondary)',
    transition: 'color 0.15s ease', whiteSpace: 'nowrap',
  } as React.CSSProperties,
  tabActive:{ color: 'var(--primary)', fontWeight: 700 },
  tabUnderline:{ position: 'absolute', bottom: -1, left: 0, right: 0, height: 2, background: 'var(--primary)', borderRadius: '2px 2px 0 0' } as React.CSSProperties,
  autoRefresh:{ fontSize: '0.72rem', color: 'var(--text-muted)', fontWeight: 500 },

  skeleton:{ padding: 40, textAlign: 'center', color: 'var(--text-muted)' },

  empty:     { padding: '56px 24px', textAlign: 'center' },
  emptyIcon: { fontSize: 48, marginBottom: 14, opacity: 0.5 },
  emptyTitle:{ fontSize: '1.05rem', fontWeight: 700, color: 'var(--text-primary)', marginBottom: 6 },
  emptyHint: { fontSize: '0.875rem', color: 'var(--text-muted)', lineHeight: 1.6 },

  statsGrid: { display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 16, marginBottom: 20 },
  statCard:  { padding: '22px 20px', textAlign: 'center', display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 6 },
  statIconWrap: { width: 44, height: 44, borderRadius: 12, background: 'var(--surface-3)', display: 'flex', alignItems: 'center', justifyContent: 'center', marginBottom: 4 },
  statEmoji: { fontSize: '1.4rem' },
  statNum:   { fontSize: '2rem', fontWeight: 800, letterSpacing: '-0.04em' },
  statLabel: { fontSize: '0.72rem', color: 'var(--text-secondary)', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.06em' },

  sectionCard:{ padding: 24, marginBottom: 20 },
  sectionTitle:{ fontSize: '0.9rem', fontWeight: 700, marginBottom: 16, textTransform: 'uppercase', letterSpacing: '0.06em', color: 'var(--text-secondary)' } as React.CSSProperties,

  platformGrid:{ display: 'flex', flexDirection: 'column', gap: 2 },
  platformItem:{ display: 'flex', alignItems: 'center', gap: 12, padding: '10px 12px', borderRadius: 'var(--radius)', transition: 'background 0.15s', cursor: 'default' },
  platIcon:    { fontSize: '1.4rem', flexShrink: 0 },
  platInfo:    { flex: 1, display: 'flex', flexDirection: 'column' },
  platName:    { fontSize: '0.875rem', fontWeight: 600, color: 'var(--text-primary)' },
  platCount:   { fontSize: '0.75rem', color: 'var(--text-muted)' },
  platBadge:   { padding: '2px 10px', borderRadius: 99, background: 'var(--primary-light)', color: 'var(--primary)', fontSize: '0.8rem', fontWeight: 700 },

  activityList:{ display: 'flex', flexDirection: 'column', gap: 2 },
  activityRow: { display: 'flex', alignItems: 'center', gap: 12, padding: '10px 12px', borderRadius: 'var(--radius)' },
  activityIcon:{ fontSize: '1.2rem', flexShrink: 0 },
  activityInfo:{ flex: 1, display: 'flex', flexDirection: 'column' },
  activityQuery:   { fontSize: '0.875rem', fontWeight: 600, color: 'var(--text-primary)' },
  activityPlatform:{ fontSize: '0.75rem', color: 'var(--text-muted)' },
  activityMeta:    { display: 'flex', flexDirection: 'column', alignItems: 'flex-end', gap: 2 },
  activityCount:   { padding: '2px 9px', borderRadius: 99, background: 'var(--primary-light)', color: 'var(--primary)', fontSize: '0.75rem', fontWeight: 700 },
  activityDate:    { fontSize: '0.72rem', color: 'var(--text-muted)', whiteSpace: 'nowrap' },

  sectionRow:  { display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16 },
  viewAllBtn:  { background: 'none', border: 'none', color: 'var(--primary)', fontSize: '0.8rem', fontWeight: 600, cursor: 'pointer', padding: 0 },
  moreHint:    { marginTop: 10, fontSize: '0.78rem', color: 'var(--text-muted)', textAlign: 'center' as const },
  inlineLink:  { background: 'none', border: 'none', color: 'var(--primary)', fontSize: '0.78rem', fontWeight: 600, cursor: 'pointer', padding: 0, textDecoration: 'underline' },

  historyHeadRow:  { display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 20 },
  historyHeadTitle:{ fontSize: '1.4rem', fontWeight: 800, color: 'var(--text-primary)', letterSpacing: '-0.02em' },
  historyHeadSub:  { fontSize: '0.8rem', color: 'var(--text-muted)', marginTop: 3 },

  filterBar:   { padding: '14px 20px', marginBottom: 20, display: 'flex', gap: 24, alignItems: 'center', flexWrap: 'wrap' },
  filterGroup: { display: 'flex', flexDirection: 'column', gap: 6 },
  filterLabel: { fontSize: '0.7rem', fontWeight: 700, color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.08em' },
  filterCount: { marginLeft: 'auto', fontSize: '0.8rem', fontWeight: 600, color: 'var(--text-secondary)' },
  platformSelect:{ width: 160, fontSize: '0.85rem' },

  toggleRow:   { display: 'flex', gap: 4 },
  toggleBtn:   { padding: '6px 14px', borderRadius: 'var(--radius-sm)', border: '1.5px solid var(--border)', background: 'var(--surface-2)', color: 'var(--text-secondary)', fontSize: '0.8rem', fontWeight: 600, cursor: 'pointer' },
  toggleBtnActive:{ border: '1.5px solid var(--primary)', background: 'var(--primary-light)', color: 'var(--primary)' },
  toggleBtnDanger:{ border: '1.5px solid #fecaca', background: '#fef2f2', color: '#ef4444' },

  galleryGrid: { display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(200px, 1fr))', gap: 16 },
  galleryCard: { overflow: 'hidden' },
  galleryThumb:{ position: 'relative', height: 150, background: 'var(--surface-3)', overflow: 'hidden' },
  mediaFill:   { width: '100%', height: '100%', objectFit: 'cover', display: 'block' },

  verdictStrip:{ position: 'absolute', bottom: 0, left: 0, right: 0, color: '#fff', fontSize: '0.75rem', fontWeight: 700, textAlign: 'center', padding: '5px 8px' },
  riskPill:    { position: 'absolute', top: 7, right: 7, padding: '3px 8px', borderRadius: 99, fontSize: '0.66rem', fontWeight: 700, border: '1px solid', display: 'flex', alignItems: 'center', gap: 4 },
  riskDot:     { width: 5, height: 5, borderRadius: '50%', flexShrink: 0 },

  galleryBody:    { padding: '11px 13px' },
  confRow:        { display: 'flex', justifyContent: 'space-between', marginBottom: 4 },
  confLabel:      { fontSize: '0.7rem', color: 'var(--text-muted)', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.06em' },
  confVal:        { fontSize: '0.82rem', fontWeight: 700 },
  galleryMeta:    { display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8 },
  galleryPlatform:{ fontSize: '0.73rem', color: 'var(--text-secondary)', fontWeight: 500 },
  galleryType:    { fontSize: '0.7rem', color: 'var(--text-muted)', background: 'var(--surface-3)', padding: '2px 7px', borderRadius: 4 },
  galleryLinks:   { display: 'flex', gap: 10 },
  galleryLink:    { fontSize: '0.72rem', color: 'var(--primary)', textDecoration: 'none', fontWeight: 600 },

  // History table
  histHeader:    { display: 'grid', gridTemplateColumns: '1.4fr 2fr 1fr 0.8fr 1.5fr', padding: '12px 20px', background: 'var(--surface-3)', borderBottom: '1px solid var(--border)' },
  histHeaderCell:{ fontSize: '0.7rem', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.07em', color: 'var(--text-muted)' },
  histRow:       { display: 'grid', gridTemplateColumns: '1.4fr 2fr 1fr 0.8fr 1.5fr', padding: '13px 20px', borderBottom: '1px solid var(--border)', alignItems: 'center' },
  histCell:      { fontSize: '0.85rem', color: 'var(--text-secondary)', display: 'flex', alignItems: 'center', gap: 6 },
  histIcon:      { fontSize: '1.1rem' },
  histTypeBadge: { padding: '2px 9px', borderRadius: 99, background: 'var(--surface-3)', border: '1px solid var(--border)', fontSize: '0.72rem', fontWeight: 600, color: 'var(--text-secondary)' },
};

export default SocialMediaDashboard;
