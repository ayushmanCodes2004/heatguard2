import { useState, useEffect, useRef } from 'react';

function Hero({ onGetStarted }) {
  const [scrollY, setScrollY] = useState(0);
  const alertRef = useRef(null);
  const sectionRef = useRef(null);

  useEffect(() => {
    const handleScroll = () => {
      if (sectionRef.current) {
        const rect = sectionRef.current.getBoundingClientRect();
        const sectionTop = rect.top;
        const sectionHeight = rect.height;
        const windowHeight = window.innerHeight;
        
        // Calculate parallax only when section is in viewport
        if (sectionTop < windowHeight && sectionTop + sectionHeight > 0) {
          // Calculate scroll progress
          const scrollProgress = Math.max(0, Math.min(1, 1 - (sectionTop / windowHeight)));
          // Apply parallax effect (adjust multiplier for stronger/weaker effect)
          const parallaxOffset = scrollProgress * 80;
          setScrollY(parallaxOffset);
        }
      }
    };

    window.addEventListener('scroll', handleScroll, { passive: true });
    handleScroll(); // Initial call
    
    return () => window.removeEventListener('scroll', handleScroll);
  }, []);

  return (
    <section className="hero" ref={sectionRef}>
      <div className="container hero-inner">
        <h1>Stay safe in the heat, wherever the work is.</h1>
        <div className="hero-intro">
          <p>Live heat risk, hydration reminders and rest prompts for riders, builders and police, with one view for supervisors.</p>
          <div className="hero-actions">
            <button className="button button-primary" type="button" onClick={onGetStarted}>
              Get started free
              <svg viewBox="0 0 24 24" aria-hidden="true">
                <path d="M5 12h14m-6-6 6 6-6 6"/>
              </svg>
            </button>
            <a className="button button-outline" href="#how-it-works">See how it works</a>
          </div>
        </div>
        <div className="hero-visual">
          <div className="hero-image-frame">
            <img 
              className="hero-photo" 
              src="/unsplash-image-CXmP7Jt7A_4.webp" 
              alt="Outdoor worker working in strong sunlight"
            />
          </div>
          <div 
            className="heat-alert"
            ref={alertRef}
            style={{
              transform: `translateY(${scrollY}px)`,
              transition: 'transform 0.1s ease-out'
            }}
          >
            <div className="alert-topline">
              <span className="icon-label">
                <svg viewBox="0 0 24 24" aria-hidden="true">
                  <path d="M12 3v2m0 14v2M3 12h2m14 0h2m-15.4-6.4 1.4 1.4m10 10 1.4 1.4m0-12.8-1.4 1.4m-10 10-1.4 1.4"/>
                  <circle cx="12" cy="12" r="4"/>
                </svg>
                Heat index
              </span>
              <span className="example-label">Example alert</span>
            </div>
            <div className="alert-reading">
              <strong>104°F</strong>
              <span>High risk</span>
            </div>
            <div className="heat-gauge" role="img" aria-label="Heat index risk: high">
              <span className="heat-gauge-marker"></span>
            </div>
            <ul className="alert-list">
              <li>
                <svg viewBox="0 0 24 24" aria-hidden="true">
                  <path d="M12 3.5s-5 5.3-5 9.1a5 5 0 0 0 10 0c0-3.8-5-9.1-5-9.1Z"/>
                  <path d="M5 10c-1.6 1.8-2.5 3.5-2.5 5.1a3 3 0 0 0 3 3"/>
                </svg>
                Drink water now
              </li>
              <li>
                <svg viewBox="0 0 24 24" aria-hidden="true">
                  <circle cx="12" cy="13" r="8"/>
                  <path d="M12 9v4l3 2M9 2h6m-3 0v3"/>
                </svg>
                Take a 10 minute rest in the shade
              </li>
            </ul>
          </div>
        </div>
      </div>
    </section>
  );
}

export default Hero;
