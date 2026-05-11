import React, { ChangeEvent, DragEvent, FormEvent, useState } from 'react';
import apiClient from '../services/api';

interface DetectionResult {
  is_deepfake: boolean;
  confidence: number;
  risk_level: string;
  details: any;
  processing_time: number;
}

const FILE_TYPES = [
  { id: 'image', label: 'Image', icon: '🖼', accept: 'image/*',  hint: 'JPG, PNG, WEBP, GIF' },
  { id: 'video', label: 'Video', icon: '🎬', accept: 'video/*',  hint: 'MP4, MOV, AVI, MKV'  },
] as const;
type FileType = typeof FILE_TYPES[number]['id'];

const RISK = {
  high:    { color: '#ef4444', bg: '#fef2f2', border: '#fecaca', label: 'High Risk'   },
  medium:  { color: '#f59e0b', bg: '#fffbeb', border: '#fde68a', label: 'Medium Risk' },
  low:     { color: '#22c55e', bg: '#f0fdf4', border: '#bbf7d0', label: 'Low Risk'    },
  unknown: { color: '#94a3b8', bg: '#f8fafc', border: '#e2e8f0', label: 'Unknown'     },
};

const Upload: React.FC = () => {
  const [fileType,     setFileType]     = useState<FileType>('image');
  const [file,         setFile]         = useState<File | null>(null);
  const [dragOver,     setDragOver]     = useState(false);
  const [isLoading,    setIsLoading]    = useState(false);
  const [result,       setResult]       = useState<DetectionResult | null>(null);
  const [error,        setError]        = useState<string | null>(null);

  const accept = FILE_TYPES.find(t => t.id === fileType)!.accept;

  const applyFile = (f: File) => {
    setFile(f);
    setResult(null);
    setError(null);
  };

  const handleFileChange = (e: ChangeEvent<HTMLInputElement>) => {
    if (e.target.files?.[0]) applyFile(e.target.files[0]);
  };

  const handleDrop = (e: DragEvent<HTMLLabelElement>) => {
    e.preventDefault();
    setDragOver(false);
    if (e.dataTransfer.files?.[0]) applyFile(e.dataTransfer.files[0]);
  };

  const handleSubmit = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    if (!file) { setError('Please select a file first.'); return; }

    setIsLoading(true);
    setError(null);
    setResult(null);

    try {
      const fn = fileType === 'image' ? apiClient.detectImage : apiClient.detectVideo;
      const res = await fn(file);
      setResult(res.data);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Analysis failed. Please try again.');
    } finally {
      setIsLoading(false);
    }
  };

  const rs = result ? (RISK[result.risk_level as keyof typeof RISK] ?? RISK.unknown) : null;

  return (
    <div style={s.page}>
      {/* ── Header ── */}
      <div style={s.header} className="fade-in">
        <h1 style={s.pageTitle}>Deepfake Analysis</h1>
        <p style={s.pageSubtitle}>Upload a file to check authenticity with AI-powered detection</p>
      </div>

      <div style={s.layout}>
        {/* ── Left panel: Upload form ── */}
        <div className="card fade-in" style={s.formCard}>
          {/* Media type tabs */}
          <div style={s.typeTabs}>
            {FILE_TYPES.map(t => (
              <button
                key={t.id}
                type="button"
                onClick={() => { setFileType(t.id); setFile(null); setResult(null); setError(null); }}
                style={fileType === t.id ? { ...s.typeTab, ...s.typeTabActive } : s.typeTab}
              >
                <span style={s.typeTabIcon}>{t.icon}</span>
                <span>{t.label}</span>
              </button>
            ))}
          </div>

          <form onSubmit={handleSubmit}>
            {/* Drop zone */}
            <label
              htmlFor="file-input"
              onDragOver={e => { e.preventDefault(); setDragOver(true); }}
              onDragLeave={() => setDragOver(false)}
              onDrop={handleDrop}
              style={dragOver ? { ...s.dropZone, ...s.dropZoneActive } : file ? { ...s.dropZone, ...s.dropZoneFilled } : s.dropZone}
            >
              <input
                id="file-input"
                type="file"
                accept={accept}
                onChange={handleFileChange}
                style={{ display: 'none' }}
              />

              {file ? (
                <div style={s.dropContent}>
                  <div style={s.dropFileIcon}>
                    {FILE_TYPES.find(t => t.id === fileType)!.icon}
                  </div>
                  <p style={s.dropFileName}>{file.name}</p>
                  <p style={s.dropFileMeta}>
                    {(file.size / (1024 * 1024)).toFixed(2)} MB &middot; {fileType}
                  </p>
                  <span style={s.dropChangeHint}>Click to change file</span>
                </div>
              ) : (
                <div style={s.dropContent}>
                  <div style={s.dropIcon}>
                    <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
                      <polyline points="16 16 12 12 8 16"/>
                      <line x1="12" y1="12" x2="12" y2="21"/>
                      <path d="M20.39 18.39A5 5 0 0 0 18 9h-1.26A8 8 0 1 0 3 16.3"/>
                    </svg>
                  </div>
                  <p style={s.dropTitle}>Drop your file here</p>
                  <p style={s.dropHint}>or click to browse</p>
                  <p style={s.dropFormats}>{FILE_TYPES.find(t => t.id === fileType)!.hint}</p>
                </div>
              )}
            </label>

            {error && (
              <div style={s.errorBanner}>
                <span>⚠</span> {error}
              </div>
            )}

            <button
              type="submit"
              disabled={isLoading || !file}
              style={isLoading || !file ? { ...s.submitBtn, ...s.submitBtnDisabled } : s.submitBtn}
            >
              {isLoading ? (
                <span style={{ display: 'flex', alignItems: 'center', gap: 10, justifyContent: 'center' }}>
                  <span className="spinner" />
                  Analyzing…
                </span>
              ) : 'Run Detection'}
            </button>
          </form>
        </div>

        {/* ── Right panel: Result ── */}
        <div style={s.resultCol}>
          {!result && !isLoading && (
            <div className="card fade-in" style={s.emptyResult}>
              <div style={s.emptyResultIcon}>🔍</div>
              <p style={s.emptyResultTitle}>No result yet</p>
              <p style={s.emptyResultHint}>Upload a file and run detection to see analysis here.</p>
            </div>
          )}

          {isLoading && (
            <div className="card fade-in" style={s.emptyResult}>
              <div style={{ animation: 'pulse 1.5s ease-in-out infinite', fontSize: 40 }}>🧠</div>
              <p style={s.emptyResultTitle}>Analyzing…</p>
              <p style={s.emptyResultHint}>Running AI deepfake detection model</p>
            </div>
          )}

          {result && rs && (
            <div className="card slide-up" style={{ ...s.resultCard, borderTop: `3px solid ${rs.color}` }}>
              {/* Verdict */}
              <div style={{ ...s.verdictBanner, backgroundColor: rs.bg }}>
                <span style={{ fontSize: 42 }}>
                  {result.is_deepfake ? '⚠️' : '✅'}
                </span>
                <div>
                  <p style={{ ...s.verdictLabel, color: rs.color }}>
                    {result.is_deepfake ? 'Deepfake Detected' : 'Appears Authentic'}
                  </p>
                  <p style={s.verdictSub}>
                    {result.is_deepfake
                      ? 'This content shows signs of AI manipulation.'
                      : 'No significant manipulation detected.'}
                  </p>
                </div>
              </div>

              {/* Metrics */}
              <div style={s.metrics}>
                {/* Confidence */}
                <div style={s.metricBlock}>
                  <div style={s.metricHeader}>
                    <span style={s.metricName}>Confidence</span>
                    <span style={{ ...s.metricValue, color: rs.color }}>
                      {(result.confidence * 100).toFixed(1)}%
                    </span>
                  </div>
                  <div className="progress-bar">
                    <div
                      className="progress-fill"
                      style={{ width: `${result.confidence * 100}%`, background: rs.color }}
                    />
                  </div>
                </div>

                {/* Risk + Processing time row */}
                <div style={s.metricRow}>
                  <div style={s.metricPill}>
                    <span style={s.metricPillLabel}>Risk Level</span>
                    <span className={`badge badge-${result.risk_level === 'high' ? 'danger' : result.risk_level === 'medium' ? 'warning' : result.risk_level === 'low' ? 'success' : 'neutral'}`}>
                      {rs.label}
                    </span>
                  </div>
                  <div style={s.metricPill}>
                    <span style={s.metricPillLabel}>Processing Time</span>
                    <span style={s.metricPillValue}>{result.processing_time?.toFixed(2) ?? '—'}s</span>
                  </div>
                </div>
              </div>

              {/* Details */}
              {result.details && Object.keys(result.details).length > 0 && (
                <details style={s.detailsBlock}>
                  <summary style={s.detailsSummary}>Raw Analysis Data</summary>
                  <pre style={s.detailsPre}>{JSON.stringify(result.details, null, 2)}</pre>
                </details>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

const s: Record<string, React.CSSProperties> = {
  page:       { maxWidth: 1100, margin: '0 auto', padding: '40px 24px 60px' },
  header:     { textAlign: 'center', marginBottom: 40 },
  pageTitle:  { fontSize: '2rem', fontWeight: 800, letterSpacing: '-0.03em', color: 'var(--text-primary)' },
  pageSubtitle:{ fontSize: '1rem', color: 'var(--text-secondary)', marginTop: 8 },

  layout:     { display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 24, alignItems: 'start' },

  formCard:   { padding: 28 },

  typeTabs:   { display: 'flex', gap: 6, marginBottom: 24, background: 'var(--surface-3)', borderRadius: 'var(--radius)', padding: 4 },
  typeTab:    {
    flex: 1, display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 6,
    padding: '8px 12px', border: 'none', borderRadius: 8,
    background: 'transparent', color: 'var(--text-secondary)', fontSize: '0.875rem',
    fontWeight: 500, cursor: 'pointer', transition: 'all 0.15s ease',
  },
  typeTabActive:{
    background: 'var(--surface)', boxShadow: 'var(--shadow-sm)',
    color: 'var(--text-primary)', fontWeight: 600,
  },
  typeTabIcon:{ fontSize: '1.1rem' },

  dropZone:{
    display: 'block', cursor: 'pointer', border: '2px dashed var(--border-2)',
    borderRadius: 'var(--radius-md)', padding: '40px 24px',
    textAlign: 'center', transition: 'all 0.2s ease',
    backgroundColor: 'var(--surface-2)', marginBottom: 20,
  },
  dropZoneActive:{ borderColor: 'var(--primary)', backgroundColor: 'var(--primary-light)', borderStyle: 'solid' },
  dropZoneFilled:{ borderColor: 'var(--primary)', borderStyle: 'solid', backgroundColor: '#fafbff' },
  dropContent:{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 8 },
  dropIcon:   { color: 'var(--text-muted)', marginBottom: 4 },
  dropFileIcon:{ fontSize: 40, lineHeight: 1 },
  dropTitle:  { fontSize: '0.95rem', fontWeight: 600, color: 'var(--text-primary)' },
  dropHint:   { fontSize: '0.83rem', color: 'var(--text-muted)' },
  dropFormats:{ fontSize: '0.75rem', color: 'var(--text-muted)', backgroundColor: 'var(--surface-3)', padding: '4px 12px', borderRadius: 99 },
  dropFileName:{ fontSize: '0.95rem', fontWeight: 600, color: 'var(--text-primary)', maxWidth: 280, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' },
  dropFileMeta:{ fontSize: '0.8rem', color: 'var(--text-secondary)' },
  dropChangeHint:{ fontSize: '0.75rem', color: 'var(--primary)', fontWeight: 500 },

  errorBanner:{ background: 'var(--danger-light)', border: '1px solid #fecaca', color: '#991b1b', borderRadius: 'var(--radius)', padding: '10px 14px', fontSize: '0.875rem', marginBottom: 16, display: 'flex', gap: 8, alignItems: 'center' },

  submitBtn:{ width: '100%', padding: '13px 24px', background: 'linear-gradient(135deg, #6366f1, #4f46e5)', color: '#fff', border: 'none', borderRadius: 'var(--radius)', fontSize: '0.95rem', fontWeight: 700, cursor: 'pointer', boxShadow: '0 2px 8px rgba(99,102,241,0.4)', transition: 'all 0.18s ease', letterSpacing: '0.01em' },
  submitBtnDisabled:{ background: 'var(--border)', boxShadow: 'none', cursor: 'not-allowed', color: 'var(--text-muted)' },

  resultCol: { display: 'flex', flexDirection: 'column', gap: 16 },

  emptyResult:{ padding: '48px 24px', textAlign: 'center' },
  emptyResultIcon:{ fontSize: 44, marginBottom: 14, opacity: 0.5 },
  emptyResultTitle:{ fontWeight: 700, fontSize: '1.05rem', color: 'var(--text-primary)', marginBottom: 6 },
  emptyResultHint:{ fontSize: '0.865rem', color: 'var(--text-muted)', lineHeight: 1.6 },

  resultCard: { overflow: 'hidden' },
  verdictBanner: { padding: '24px', display: 'flex', gap: 18, alignItems: 'center', borderBottom: '1px solid var(--border)' },
  verdictLabel:  { fontSize: '1.25rem', fontWeight: 800, letterSpacing: '-0.02em' },
  verdictSub:    { fontSize: '0.825rem', color: 'var(--text-secondary)', marginTop: 3 },

  metrics:      { padding: '20px 24px', display: 'flex', flexDirection: 'column', gap: 16 },
  metricBlock:  { display: 'flex', flexDirection: 'column', gap: 8 },
  metricHeader: { display: 'flex', justifyContent: 'space-between', alignItems: 'center' },
  metricName:   { fontSize: '0.825rem', fontWeight: 600, color: 'var(--text-secondary)', textTransform: 'uppercase', letterSpacing: '0.06em' },
  metricValue:  { fontSize: '1rem', fontWeight: 700 },

  metricRow:    { display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 },
  metricPill:   { background: 'var(--surface-3)', border: '1px solid var(--border)', borderRadius: 'var(--radius)', padding: '10px 14px', display: 'flex', flexDirection: 'column', gap: 4 },
  metricPillLabel:{ fontSize: '0.72rem', color: 'var(--text-muted)', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.06em' },
  metricPillValue:{ fontSize: '0.9rem', fontWeight: 700, color: 'var(--text-primary)' },

  detailsBlock: { borderTop: '1px solid var(--border)', margin: '0 24px 20px' },
  detailsSummary:{ padding: '14px 0', fontSize: '0.82rem', fontWeight: 600, color: 'var(--text-secondary)', cursor: 'pointer', letterSpacing: '0.02em' },
  detailsPre:   { background: 'var(--nav-bg)', color: '#94a3b8', padding: 16, borderRadius: 'var(--radius)', fontSize: '0.75rem', overflow: 'auto', maxHeight: 220, fontFamily: '"JetBrains Mono", "Fira Code", monospace', lineHeight: 1.7 },
};

export default Upload;
