import { useEffect, useRef, useState } from 'react';
import BrandMark from './BrandMark';

const WORKLOADS = [
  { value: 'light', label: 'Light' },
  { value: 'moderate', label: 'Moderate' },
  { value: 'heavy', label: 'Heavy' },
  { value: 'very_heavy', label: 'Very heavy' }
];

function DashboardHeader({
  workload,
  onWorkloadChange,
  displayName = '',
  onSignOut,
  acclimatized,
  onAcclimatizedChange,
  inShade,
  onInShadeChange
}) {
  const [menuOpen, setMenuOpen] = useState(false);
  const menuToggleRef = useRef(null);

  useEffect(() => {
    if (!menuOpen) return undefined;

    const handleDocumentClick = (event) => {
      if (!event.target.closest('.header-inner')) {
        setMenuOpen(false);
      }
    };

    const handleKeyDown = (event) => {
      if (event.key === 'Escape') {
        setMenuOpen(false);
        menuToggleRef.current?.focus();
      }
    };

    document.addEventListener('click', handleDocumentClick);
    document.addEventListener('keydown', handleKeyDown);

    return () => {
      document.removeEventListener('click', handleDocumentClick);
      document.removeEventListener('keydown', handleKeyDown);
    };
  }, [menuOpen]);

  return (
    <header className="app-header">
      <div className="header-inner">
        <a className="brand" href="#overview" aria-label="HeatGuard dashboard">
          <BrandMark />
          <span className="brand-wordmark">HeatGuard</span>
        </a>
        <span className="header-caption">{displayName ? `Hi, ${displayName.split(' ')[0]}` : 'HeatGuard dashboard'}</span>
        <button
          ref={menuToggleRef}
          className="menu-toggle"
          type="button"
          aria-label={menuOpen ? 'Close menu' : 'Open menu'}
          aria-expanded={menuOpen}
          aria-controls="app-menu"
          onClick={() => setMenuOpen((open) => !open)}
        >
          <svg viewBox="0 0 24 24" aria-hidden="true">
            <path d="M4 5h16M4 12h16M4 19h16" />
          </svg>
        </button>
        <nav className="app-menu" id="app-menu" aria-label="Assessment settings" hidden={!menuOpen}>
          <div className="app-menu-workloads" role="group" aria-label="Work intensity options">
            {WORKLOADS.map((option) => (
              <button
                key={option.value}
                className="app-menu-workload"
                type="button"
                aria-pressed={workload === option.value}
                onClick={() => onWorkloadChange(option.value)}
              >
                {option.label}
              </button>
            ))}
          </div>
          <div className="app-menu-settings" role="group" aria-label="Exposure settings">
            <label className="app-menu-checkbox">
              <input
                type="checkbox"
                checked={acclimatized}
                onChange={(event) => onAcclimatizedChange(event.target.checked)}
              />
              Acclimatized to heat
            </label>
            <label className="app-menu-checkbox">
              <input
                type="checkbox"
                checked={inShade}
                onChange={(event) => onInShadeChange(event.target.checked)}
              />
              Working in shade
            </label>
          </div>
          <button className="app-menu-signout" type="button" onClick={onSignOut}>Sign out</button>
        </nav>
      </div>
    </header>
  );
}

export default DashboardHeader;
