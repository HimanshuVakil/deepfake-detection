import React, { useState } from 'react';
import Upload from './components/Upload';
import SocialMediaSearch from './components/SocialMediaSearch';
import SocialMediaDashboard from './components/SocialMediaDashboard';
import './App.css';

type Page = 'upload' | 'social-search' | 'social-dashboard';

const NAV_ITEMS: { id: Page; label: string; icon: string }[] = [
  { id: 'upload',           label: 'Analyze File',   icon: '↑' },
  { id: 'social-search',   label: 'Social Search',  icon: '⊕' },
  { id: 'social-dashboard',label: 'Dashboard',      icon: '◫' },
];

export default function App() {
  const [currentPage, setCurrentPage]         = useState<Page>('upload');
  const [dashboardRefreshKey, setDashboardRefreshKey] = useState(0);

  const handleSearchComplete = () => {
    setDashboardRefreshKey(k => k + 1);
    setCurrentPage('social-dashboard');
  };

  return (
    <div className="app">
      {/* ── Navbar ───────────────────────────────────────────── */}
      <header style={nav.bar}>
        <div style={nav.inner}>
          {/* Logo */}
          <div style={nav.logo}>
            <div style={nav.logoIcon}>
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
                <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/>
                <circle cx="12" cy="12" r="3"/>
                <line x1="4.22" y1="4.22" x2="19.78" y2="19.78"/>
              </svg>
            </div>
            <span style={nav.logoText}>DeepGuard</span>
            <span style={nav.logoBadge}>AI</span>
          </div>

          {/* Nav links */}
          <nav style={nav.links}>
            {NAV_ITEMS.map(item => (
              <button
                key={item.id}
                onClick={() => setCurrentPage(item.id)}
                style={currentPage === item.id ? { ...nav.btn, ...nav.btnActive } : nav.btn}
              >
                {item.label}
                {currentPage === item.id && <span style={nav.activeUnderline} />}
              </button>
            ))}
          </nav>

          {/* Right tag */}
          <div style={nav.right}>
            <span style={nav.versionTag}>v1.0</span>
          </div>
        </div>
      </header>

      {/* ── Page content ────────────────────────────────────── */}
      <main style={{ flex: 1, backgroundColor: 'var(--bg)' }}>
        {currentPage === 'upload'            && <Upload />}
        {currentPage === 'social-search'     && <SocialMediaSearch onSearchComplete={handleSearchComplete} />}
        {currentPage === 'social-dashboard'  && <SocialMediaDashboard refreshKey={dashboardRefreshKey} />}
      </main>
    </div>
  );
}

const nav: Record<string, React.CSSProperties> = {
  bar: {
    position: 'sticky',
    top: 0,
    zIndex: 100,
    backgroundColor: 'var(--nav-bg)',
    borderBottom: '1px solid var(--nav-border)',
    backdropFilter: 'blur(12px)',
  },
  inner: {
    maxWidth: 1320,
    margin: '0 auto',
    padding: '0 24px',
    height: 60,
    display: 'flex',
    alignItems: 'center',
    gap: 32,
  },
  logo: {
    display: 'flex',
    alignItems: 'center',
    gap: 10,
    textDecoration: 'none',
    flexShrink: 0,
  },
  logoIcon: {
    width: 34,
    height: 34,
    borderRadius: 9,
    background: 'linear-gradient(135deg, #6366f1, #8b5cf6)',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    color: '#fff',
    boxShadow: '0 2px 8px rgba(99,102,241,0.45)',
  },
  logoText: {
    color: '#f8fafc',
    fontSize: '1.05rem',
    fontWeight: 700,
    letterSpacing: '-0.02em',
  },
  logoBadge: {
    fontSize: '0.62rem',
    fontWeight: 800,
    letterSpacing: '0.08em',
    color: '#818cf8',
    backgroundColor: 'rgba(99,102,241,0.18)',
    padding: '2px 6px',
    borderRadius: 4,
    border: '1px solid rgba(99,102,241,0.3)',
  },
  links: {
    display: 'flex',
    alignItems: 'center',
    gap: 2,
    flex: 1,
  },
  btn: {
    position: 'relative',
    padding: '0 16px',
    height: 60,
    background: 'transparent',
    border: 'none',
    color: '#94a3b8',
    fontSize: '0.875rem',
    fontWeight: 500,
    cursor: 'pointer',
    display: 'flex',
    alignItems: 'center',
    gap: 7,
    transition: 'color 0.15s ease',
    whiteSpace: 'nowrap',
  } as React.CSSProperties,
  btnActive: {
    color: '#f8fafc',
    fontWeight: 600,
  },
  activeUnderline: {
    position: 'absolute',
    bottom: 0,
    left: 12,
    right: 12,
    height: 2,
    borderRadius: '2px 2px 0 0',
    background: 'linear-gradient(90deg, #6366f1, #8b5cf6)',
  } as React.CSSProperties,
  right: {
    marginLeft: 'auto',
    display: 'flex',
    alignItems: 'center',
    gap: 12,
  },
  versionTag: {
    fontSize: '0.72rem',
    fontWeight: 600,
    color: '#475569',
    letterSpacing: '0.04em',
  },
};
