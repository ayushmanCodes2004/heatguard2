import { useState, useEffect, useRef } from 'react';

function HowItWorks() {
  const [scrollY, setScrollY] = useState({ x: 0, rotation: 0 });
  const phoneRef = useRef(null);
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
          // Calculate how much of the section is visible (0 to 1)
          const visibleRatio = Math.max(0, Math.min(1, (windowHeight - sectionTop) / (windowHeight + sectionHeight)));
          // Rotation from 15 degrees to 0 degrees (clamped to prevent going negative/left)
          const rotationAngle = Math.max(0, (0.5 - visibleRatio) * 15); // Clamp to 0 minimum, no left rotation
          setScrollY({ x: 0, rotation: rotationAngle }); // No X movement, only rotation
        }
      }
    };

    window.addEventListener('scroll', handleScroll, { passive: true });
    handleScroll(); // Initial call
    
    return () => window.removeEventListener('scroll', handleScroll);
  }, []);

  return (
    <section className="section how-it-works" id="how-it-works" ref={sectionRef}>
      <div className="container how-grid">
        <div className="how-copy">
          <p className="eyebrow">How it works</p>
          <h2>From sign-up to safer shifts in three steps</h2>
          <ol className="steps">
            <li>
              <span className="step-number">1</span>
              <div>
                <h3>Set your role</h3>
                <p>Tell HeatGuard what work you do so alerts match how much heat you face.</p>
              </div>
            </li>
            <li>
              <span className="step-number">2</span>
              <div>
                <h3>Get live heat risk</h3>
                <p>See a simple heat gauge for where you are right now, updated as conditions change.</p>
              </div>
            </li>
            <li>
              <span className="step-number">3</span>
              <div>
                <h3>Act on prompts</h3>
                <p>Follow short prompts to drink, rest or move to shade before heat becomes a problem.</p>
              </div>
            </li>
          </ol>
        </div>
        <div 
          className="phone-stage" 
          aria-label="Example HeatGuard mobile app screen"
          ref={phoneRef}
          style={{
            transform: `translateX(${scrollY.x}px) rotateZ(${scrollY.rotation}deg)`,
            transition: 'transform 0.1s ease-out'
          }}
        >
          <div className="phone">
            <div className="phone-screen">
              <div className="phone-camera-notch"></div>
              <div className="phone-status">
                <span className="status-time">9:41</span>
                <span className="status-icons" aria-hidden="true">
                  {/* Cellular Signal - all bars filled black */}
                  <svg className="signal-icon" viewBox="0 0 17 11" fill="none">
                    <rect x="0" y="8" width="3" height="3" rx="0.5" fill="#111827"/>
                    <rect x="4" y="5.5" width="3" height="5.5" rx="0.5" fill="#111827"/>
                    <rect x="8" y="3" width="3" height="8" rx="0.5" fill="#111827"/>
                    <rect x="12" y="0.5" width="3" height="10.5" rx="0.5" fill="#111827"/>
                  </svg>
                  {/* Battery Icon */}
                  <svg className="battery-icon" viewBox="0 0 25 12" fill="none">
                    <rect x="0" y="0" width="21" height="12" rx="2.6" stroke="currentColor" strokeWidth="1" strokeOpacity="0.35"/>
                    <rect x="1.5" y="1.5" width="17" height="9" rx="1.3" fill="currentColor"/>
                    <path d="M23 4C23.5523 4 24 4.44772 24 5V7C24 7.55228 23.5523 8 23 8V4Z" fill="currentColor" fillOpacity="0.4"/>
                  </svg>
                </span>
              </div>
              <div className="phone-content">
                <div className="phone-app-header">
                  <svg className="phone-logo-app" viewBox="0 0 32 36" aria-hidden="true">
                    <path d="M16 1.5 29 6v10.5c0 8.3-5.3 14.2-13 18C8.3 30.7 3 24.8 3 16.5V6L16 1.5Z" fill="currentColor"/>
                    <circle cx="16" cy="17" r="4.3" fill="#ff8a00"/>
                    <path d="M16 8.3v3M16 22.7v3M7.3 17h3m11.4 0h3m-15-6.2 2.2 2.2m8.2 8.2 2.2 2.2m0-12.6-2.2 2.2m-8.2 8.2-2.2 2.2" stroke="#ff8a00" strokeWidth="1.8" strokeLinecap="round"/>
                  </svg>
                  <svg className="menu-icon-app" viewBox="0 0 24 24" fill="none" stroke="currentColor">
                    <line x1="3" y1="6" x2="21" y2="6" strokeWidth="2" strokeLinecap="round"/>
                    <line x1="3" y1="12" x2="21" y2="12" strokeWidth="2" strokeLinecap="round"/>
                    <line x1="3" y1="18" x2="21" y2="18" strokeWidth="2" strokeLinecap="round"/>
                  </svg>
                </div>
                <div className="phone-divider"></div>
                <div className="phone-risk">
                  <p>
                    <svg viewBox="0 0 24 24" aria-hidden="true">
                      <circle cx="12" cy="12" r="4"/>
                      <path d="M12 2v2m0 16v2M2 12h2m16 0h2"/>
                    </svg>
                    Heat index now
                  </p>
                  <div className="phone-risk-reading">
                    <strong>104°F</strong>
                    <span>High risk</span>
                  </div>
                  <div className="phone-gauge" aria-hidden="true"></div>
                </div>
                <div className="phone-metrics">
                  <div>
                    <span>
                      <svg viewBox="0 0 24 24" aria-hidden="true">
                        <path d="M12 3v18m0-18 6 6m-6-6L6 9"/>
                      </svg>
                      Temperature
                    </span>
                    <b>97°F</b>
                  </div>
                  <div>
                    <span>
                      <svg viewBox="0 0 24 24" aria-hidden="true">
                        <path d="M12 3s7 8 7 12a7 7 0 0 1-14 0c0-4 7-12 7-12Z"/>
                      </svg>
                      Humidity
                    </span>
                    <b>58%</b>
                  </div>
                </div>
                <div className="rest-card">
                  <div className="mini-map">
                    <svg className="map-art" viewBox="0 0 260 144" aria-hidden="true">
                      {/* Base map background */}
                      <rect width="260" height="144" fill="#e8ebf0"/>
                      
                      {/* Green park/rest area */}
                      <rect x="150" y="14" width="86" height="52" fill="#d4e8d4" stroke="#b8d4b8" strokeWidth="1"/>
                      
                      {/* Buildings */}
                      <rect x="12" y="84" width="60" height="44" fill="#dfe3ea" stroke="#c5cad3" strokeWidth="0.5"/>
                      <rect x="92" y="84" width="40" height="44" fill="#dfe3ea" stroke="#c5cad3" strokeWidth="0.5"/>
                      <rect x="24" y="14" width="70" height="46" fill="#dfe3ea" stroke="#c5cad3" strokeWidth="0.5"/>
                      <rect x="180" y="84" width="50" height="38" fill="#dfe3ea" stroke="#c5cad3" strokeWidth="0.5"/>
                      
                      {/* Main roads - white base */}
                      <path d="M0 74h260M118 0v144M200 70v74" stroke="#fff" strokeWidth="11"/>
                      
                      {/* Road lines - dashed gray */}
                      <path d="M0 74h260M118 0v144M200 70v74" fill="none" stroke="#bfc5d0" strokeDasharray="6 8" strokeWidth="1.5"/>
                      
                      {/* Route path - orange dotted line */}
                      <path d="M54 74h64V40h52" fill="none" stroke="#ff8a00" strokeDasharray="2 6" strokeLinecap="round" strokeLinejoin="round" strokeWidth="2.5"/>
                      
                      {/* Current location - blue circle */}
                      <circle cx="54" cy="74" r="10" fill="#3b82f6" fillOpacity=".15"/>
                      <circle cx="54" cy="74" r="6" fill="#3b82f6" fillOpacity=".3"/>
                      <circle cx="54" cy="74" r="3.5" fill="#3b82f6" stroke="#fff" strokeWidth="2"/>
                    </svg>
                    
                    {/* Destination marker with tooltip */}
                    <span className="map-marker">
                      <span className="map-pin-destination">
                        <svg viewBox="0 0 24 24" aria-hidden="true" fill="#ff8a00">
                          <path d="M12 2C8.13 2 5 5.13 5 9c0 5.25 7 13 7 13s7-7.75 7-13c0-3.87-3.13-7-7-7zm0 9.5c-1.38 0-2.5-1.12-2.5-2.5s1.12-2.5 2.5-2.5 2.5 1.12 2.5 2.5-1.12 2.5-2.5 2.5z"/>
                        </svg>
                      </span>
                      <span className="map-tooltip">Shaded rest zone</span>
                    </span>
                    
                    <span className="map-label">Nearest rest zone</span>
                  </div>
                  <div className="rest-details">
                    <div>
                      <b>0.2 mi away</b>
                      <span>About a 4 minute walk</span>
                    </div>
                    <a href="https://maps.google.com/?q=shaded+rest+zone" target="_blank" rel="noreferrer">
                      Directions 
                      <svg viewBox="0 0 24 24" aria-hidden="true">
                        <path d="m3 11 19-9-9 19-2-8-8-2Z"/>
                        <path d="m11 13 4-4"/>
                      </svg>
                    </a>
                  </div>
                </div>
              </div>
              {/* iPhone-style Navigation Bar */}
              <div className="phone-nav-bar">
                <div className="nav-indicator"></div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}

export default HowItWorks;
