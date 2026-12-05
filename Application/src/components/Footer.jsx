import BrandMark from './BrandMark';

function Footer() {
  return (
    <footer className="site-footer inverse">
      <div className="container footer-grid">
        <div className="footer-brand">
          <a className="brand" href="#">
            <BrandMark />
            <span className="brand-wordmark">HeatGuard</span>
          </a>
          <p>Heat safety for the people who work outside.</p>
        </div>
        <nav className="footer-nav" aria-label="Footer navigation">
          <a href="#audiences">Who it's for</a>
          <a href="#features">Features</a>
          <a href="#how-it-works">How it works</a>
          <a href="#faq">FAQ</a>
          <a href="#contact">Contact</a>
        </nav>
        <ul className="footer-contact">
          <li>
            <svg viewBox="0 0 24 24" aria-hidden="true">
              <path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.4 19.4 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7l.5 3.2a2 2 0 0 1-.6 1.7L7.7 9.9a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 1.7-.6l3.2.5a2 2 0 0 1 2.1 2.4Z"/>
            </svg>
            <a href="tel:(555)010-0142">(555) 010-0142</a>
          </li>
          <li>
            <svg viewBox="0 0 24 24" aria-hidden="true">
              <rect x="3" y="5" width="18" height="14" rx="2"/>
              <path d="m3 7 9 6 9-6"/>
            </svg>
            <a href="mailto:hello@heatguard.example">hello@heatguard.example</a>
          </li>
        </ul>
      </div>
      <div className="copyright-wrap">
        <div className="container copyright">© 2026 HeatGuard</div>
      </div>
    </footer>
  );
}

export default Footer;
