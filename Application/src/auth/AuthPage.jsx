import { useEffect, useRef, useState } from 'react';
import { isSupabaseConfigured, supabase, WORKER_PROFILES } from '../utils/supabase';
import BrandMark from '../components/BrandMark';
import { readProfileDraft, saveProfileDraft } from './profileDraft';

function GoogleMark() {
  return (
    <svg className="auth-google-mark" viewBox="0 0 48 48" aria-hidden="true">
      <path fill="#4285F4" d="M43.6 24.5c0-1.6-.1-3.1-.4-4.5H24v8.5h11.1c-.5 2.7-2 5-4.3 6.5l6.9 5.4c4-3.7 5.9-9.2 5.9-15.9Z" />
      <path fill="#34A853" d="M24 44c5.5 0 10.1-1.8 13.5-4.9l-6.9-5.4c-1.9 1.3-4.1 2-6.6 2-5.1 0-9.5-3.4-11-8.1l-7.1 5.5C9.3 39.6 16.2 44 24 44Z" />
      <path fill="#FBBC05" d="M13 27.6a12 12 0 0 1 0-7.2l-7.1-5.5a21.6 21.6 0 0 0 0 18.2l7.1-5.5Z" />
      <path fill="#EA4335" d="M24 12.3c3 0 5.7 1 7.8 3l5.8-5.8C34.1 6.2 29.5 4 24 4 16.2 4 9.3 8.4 5.9 14.9l7.1 5.5c1.5-4.7 5.9-8.1 11-8.1Z" />
    </svg>
  );
}

function AuthPage({ onBack, initialError = '' }) {
  const [error, setError] = useState(initialError);
  const [loading, setLoading] = useState(false);
  const [profileMenuOpen, setProfileMenuOpen] = useState(false);
  const profileMenuRef = useRef(null);
  const profileMenuToggleRef = useRef(null);
  const [workerProfile, setWorkerProfile] = useState(() => {
    try {
      return readProfileDraft()?.worker_profile || '';
    } catch {
      return '';
    }
  });
  const selectedWorkerProfile = WORKER_PROFILES.find((option) => option.value === workerProfile);

  useEffect(() => {
    if (!profileMenuOpen) return undefined;

    const handleDocumentClick = (event) => {
      if (!profileMenuRef.current?.contains(event.target)) {
        setProfileMenuOpen(false);
      }
    };

    const handleKeyDown = (event) => {
      if (event.key === 'Escape') {
        setProfileMenuOpen(false);
        profileMenuToggleRef.current?.focus();
      }
    };

    document.addEventListener('click', handleDocumentClick);
    document.addEventListener('keydown', handleKeyDown);

    return () => {
      document.removeEventListener('click', handleDocumentClick);
      document.removeEventListener('keydown', handleKeyDown);
    };
  }, [profileMenuOpen]);

  const resetMessages = () => {
    setError('');
  };

  const handleGoogle = async () => {
    resetMessages();
    if (!supabase) {
      setError('Add your Supabase project URL and publishable key to Application/.env first.');
      return;
    }
    if (!workerProfile) {
      setError('Select your work profile before continuing with Google.');
      return;
    }
    setLoading(true);
    try {
      saveProfileDraft({ worker_profile: workerProfile });
      const { error: authError } = await supabase.auth.signInWithOAuth({
        provider: 'google',
        options: {
          redirectTo: `${window.location.origin}${window.location.pathname}?page=auth`
        }
      });
      if (authError) throw authError;
    } catch (authError) {
      setError(authError.message || 'Google sign-in failed. Please try again.');
      setLoading(false);
    }
  };

  return (
    <main className="auth-page">
      <section className="auth-welcome-panel">
        <div className="auth-welcome-top">
          <button className="auth-brand" type="button" onClick={onBack} aria-label="HeatGuard home">
            <BrandMark />
            <span className="brand-wordmark">HeatGuard</span>
          </button>
        </div>
        <div className="auth-welcome-copy">
          <p className="auth-eyebrow">YOUR SAFETY, IN YOUR HANDS</p>
          <h1>Make every hot day a safer one.</h1>
          <p className="auth-welcome-description">Get clear, local heat guidance and nearby cooling options for your working day.</p>
          <ul className="auth-benefits">
            <li><span>☀</span> Check your local heat risk</li>
            <li><span>◉</span> Get a clear next-step recommendation</li>
            <li><span>⌖</span> Find nearby water and cooling places</li>
          </ul>
        </div>
        <p className="auth-panel-note">Built for people who work outdoors.</p>
        <span className="auth-sun-accent" aria-hidden="true" />
      </section>

      <section className="auth-form-panel" aria-labelledby="auth-heading">
        <div className="auth-card">
          <p className="auth-eyebrow">GET STARTED FOR FREE</p>
          <h2 id="auth-heading">Sign in or sign up</h2>
          <p className="auth-form-intro">Choose your work profile to continue securely with Google.</p>

          <div className="auth-profile-fields">
            <div className="auth-profile-field">
              <span>Work profile</span>
              <div className="auth-profile-selector" ref={profileMenuRef}>
                <button
                  ref={profileMenuToggleRef}
                  className="auth-profile-menu-toggle"
                  type="button"
                  aria-label={selectedWorkerProfile ? `Work profile: ${selectedWorkerProfile.title}` : 'Choose work profile'}
                  aria-expanded={profileMenuOpen}
                  aria-controls="auth-worker-profile-options"
                  onClick={() => setProfileMenuOpen((open) => !open)}
                  disabled={loading}
                >
                  <span>{selectedWorkerProfile?.title || 'Select your work profile'}</span>
                  <svg viewBox="0 0 24 24" aria-hidden="true">
                    <path d="M4 5h16M4 12h16M4 19h16" />
                  </svg>
                </button>
                <div
                  className="auth-profile-menu"
                  id="auth-worker-profile-options"
                  role="group"
                  aria-label="Work profile options"
                  hidden={!profileMenuOpen}
                >
                  {WORKER_PROFILES.map((option) => (
                    <button
                      key={option.value}
                      className="app-menu-workload"
                      type="button"
                      aria-pressed={workerProfile === option.value}
                      disabled={loading}
                      onClick={() => {
                        setWorkerProfile(option.value);
                        setProfileMenuOpen(false);
                        profileMenuToggleRef.current?.focus();
                      }}
                    >
                      {option.title}
                    </button>
                  ))}
                </div>
              </div>
            </div>
          </div>

          <button className="auth-google-button" type="button" onClick={handleGoogle} disabled={loading || !workerProfile || !isSupabaseConfigured}>
            <GoogleMark />
            {loading ? 'Connecting to Google…' : 'Continue with Google'}
          </button>

          {error && <p className="auth-message auth-error" role="alert">{error}</p>}
          {!isSupabaseConfigured && (
            <p className="auth-config-note">Supabase setup required: add your project URL and a valid publishable key (or legacy anon key) to <code>Application/.env</code>.</p>
          )}
          <p className="auth-privacy-note">Your account is secured by Google and stored in your HeatGuard profile.</p>
        </div>
      </section>
    </main>
  );
}

export default AuthPage;
