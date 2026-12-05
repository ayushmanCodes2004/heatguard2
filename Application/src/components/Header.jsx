import { useState, useEffect } from 'react';
import BrandMark from './BrandMark';

function Header({ onGetStarted }) {
  const [isScrolled, setIsScrolled] = useState(false);
  const [isMobileMenuOpen, setIsMobileMenuOpen] = useState(false);

  useEffect(() => {
    const handleScroll = () => {
      setIsScrolled(window.scrollY > 8);
    };

    window.addEventListener('scroll', handleScroll, { passive: true });
    return () => window.removeEventListener('scroll', handleScroll);
  }, []);

  useEffect(() => {
    const handleKeyDown = (event) => {
      if (event.key === 'Escape' && isMobileMenuOpen) {
        setIsMobileMenuOpen(false);
      }
    };

    document.addEventListener('keydown', handleKeyDown);
    return () => document.removeEventListener('keydown', handleKeyDown);
  }, [isMobileMenuOpen]);

  const toggleMobileMenu = () => {
    setIsMobileMenuOpen(!isMobileMenuOpen);
  };

  const closeMobileMenu = () => {
    setIsMobileMenuOpen(false);
  };

  return (
    <header className={`site-header ${isScrolled ? 'is-scrolled' : ''}`}>
      <div className="header-inner container">
        <a className="brand" href="#" aria-label="HeatGuard home">
          <BrandMark />
          <span className="brand-wordmark">HeatGuard</span>
        </a>
        <nav className="desktop-nav" aria-label="Main navigation">
          <a href="#audiences">Who it's for</a>
          <a href="#features">Features</a>
          <a href="#how-it-works">How it works</a>
          <a href="#faq">FAQ</a>
        </nav>
        <button className="button button-primary header-cta" type="button" onClick={onGetStarted}>Sign up / Log in</button>
        <button 
          className="menu-toggle" 
          type="button" 
          aria-label={isMobileMenuOpen ? "Close menu" : "Open menu"}
          aria-expanded={isMobileMenuOpen}
          aria-controls="mobile-menu"
          onClick={toggleMobileMenu}
        >
          <svg viewBox="0 0 24 24" aria-hidden="true">
            <path d="M4 5h16M4 12h16M4 19h16"/>
          </svg>
        </button>
      </div>
      <nav 
        className="mobile-menu" 
        id="mobile-menu" 
        aria-label="Mobile navigation" 
        hidden={!isMobileMenuOpen}
      >
        <a href="#audiences" onClick={closeMobileMenu}>Who it's for</a>
        <a href="#features" onClick={closeMobileMenu}>Features</a>
        <a href="#how-it-works" onClick={closeMobileMenu}>How it works</a>
        <a href="#faq" onClick={closeMobileMenu}>FAQ</a>
        <button className="mobile-auth-link" type="button" onClick={() => { closeMobileMenu(); onGetStarted?.(); }}>Sign up / Log in</button>
      </nav>
    </header>
  );
}

export default Header;
