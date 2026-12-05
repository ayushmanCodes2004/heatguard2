import { useCallback, useEffect, useRef, useState } from 'react';
import Header from './components/Header';
import Footer from './components/Footer';
import Landing from './pages/Landing';
import Dashboard from './pages/Dashboard';
import AuthPage from './auth/AuthPage';
import ProfileSetupPage from './auth/ProfileSetupPage';
import AuthLoading from './auth/AuthLoading';
import { isSupabaseConfigured, supabase } from './utils/supabase';
import { clearProfileDraft, readProfileDraft } from './auth/profileDraft';
import './App.css';

const APP_PAGES = new Set(['landing', 'auth', 'onboarding', 'dashboard']);

function getPageFromLocation() {
  const requestedPage = new URLSearchParams(window.location.search).get('page');
  return APP_PAGES.has(requestedPage) ? requestedPage : 'landing';
}

function hasOAuthCallbackParams() {
  const query = new URLSearchParams(window.location.search);
  const hash = new URLSearchParams(window.location.hash.slice(1));
  return ['code', 'error', 'error_description', 'error_code'].some((key) => query.has(key) || hash.has(key))
    || hash.has('access_token');
}

function clearOAuthCallbackParams() {
  const url = new URL(window.location.href);
  url.hash = '';
  ['code', 'state', 'error', 'error_description', 'error_code'].forEach((key) => url.searchParams.delete(key));
  window.history.replaceState(window.history.state, '', `${url.pathname}${url.search}`);
}

function App() {
  const [page, setPage] = useState(getPageFromLocation);
  const [session, setSession] = useState(null);
  const [authReady, setAuthReady] = useState(false);
  const [profile, setProfile] = useState(null);
  const [profileLoading, setProfileLoading] = useState(false);
  const [profileLoadError, setProfileLoadError] = useState('');
  const [authCallbackError, setAuthCallbackError] = useState('');
  const [signOutError, setSignOutError] = useState('');
  const [workerProfileUpdateError, setWorkerProfileUpdateError] = useState('');
  const sessionUserId = useRef(null);

  const navigateTo = useCallback((nextPage, replace = false) => {
    const url = new URL(window.location.href);
    if (nextPage === 'landing') url.searchParams.delete('page');
    else url.searchParams.set('page', nextPage);
    const existingState = window.history.state;
    const nextState = existingState && typeof existingState === 'object'
      ? { ...existingState, heatguardPage: nextPage }
      : { heatguardPage: nextPage };
    const method = replace ? 'replaceState' : 'pushState';
    window.history[method](nextState, '', `${url.pathname}${url.search}${url.hash}`);
    setPage(nextPage);
  }, []);

  useEffect(() => {
    const handlePopState = () => setPage(getPageFromLocation());
    window.addEventListener('popstate', handlePopState);
    return () => window.removeEventListener('popstate', handlePopState);
  }, []);

  useEffect(() => {
    if (!isSupabaseConfigured || !supabase) {
      if (hasOAuthCallbackParams()) {
        clearOAuthCallbackParams();
        setAuthCallbackError('Google returned to HeatGuard, but the Supabase key is missing or invalid. Add the publishable/anon key from the same project as VITE_SUPABASE_URL to Application/.env, then restart Vite.');
        navigateTo('auth', true);
      }
      setAuthReady(true);
      return undefined;
    }

    let active = true;
    const oauthCallback = hasOAuthCallbackParams();
    const { data: { subscription } } = supabase.auth.onAuthStateChange((event, nextSession) => {
      if (!active) return;
      const nextUserId = nextSession?.user?.id || null;
      const userChanged = sessionUserId.current !== nextUserId;
      sessionUserId.current = nextUserId;
      setSession(nextSession || null);
      setAuthReady(true);
      if (nextSession) {
        setAuthCallbackError('');
        setSignOutError('');
      }
      else if (event === 'INITIAL_SESSION' && oauthCallback) {
        clearOAuthCallbackParams();
        setAuthCallbackError('Google returned to HeatGuard, but Supabase could not validate the sign-in. Check that the key in Application/.env belongs to the same project as VITE_SUPABASE_URL, then restart Vite.');
        navigateTo('auth', true);
      }
      if (userChanged && !nextSession) {
        setProfile(null);
        setProfileLoading(false);
        setProfileLoadError('');
        setWorkerProfileUpdateError('');
      } else if (userChanged) {
        setProfile(null);
        setProfileLoading(true);
        setProfileLoadError('');
        setWorkerProfileUpdateError('');
      }
    });

    return () => {
      active = false;
      subscription.unsubscribe();
    };
  }, [navigateTo]);

  useEffect(() => {
    if (!authReady || !session?.user?.id || !supabase) {
      if (authReady && !session?.user?.id) {
        setProfile(null);
        setProfileLoading(false);
      }
      return undefined;
    }

    let active = true;
    setProfileLoading(true);
    setProfileLoadError('');
    const loadProfile = async () => {
      try {
        const { data, error } = await supabase
          .from('worker_profiles')
          .select('id, full_name, worker_profile, workload')
          .eq('id', session.user.id)
          .maybeSingle();
        if (!active) return;
        if (error) throw error;

        if (!data) {
          setProfile(null);
          return;
        }

        let nextProfile = data;
        let profileDraft;
        try {
          profileDraft = readProfileDraft();
        } catch (draftError) {
          setWorkerProfileUpdateError(`Could not read the selected work profile: ${draftError.message}`);
          setProfile(data);
          return;
        }

        if (profileDraft && profileDraft.worker_profile !== data.worker_profile) {
          const { data: updatedProfile, error: updateError } = await supabase
            .from('worker_profiles')
            .update({ worker_profile: profileDraft.worker_profile })
            .eq('id', session.user.id)
            .select('id, full_name, worker_profile, workload')
            .single();
          if (!active) return;
          if (updateError) {
            setWorkerProfileUpdateError(`Could not save the selected work profile: ${updateError.message}`);
            setProfile(data);
            return;
          }
          nextProfile = updatedProfile;
        }

        if (profileDraft) {
          try {
            clearProfileDraft();
          } catch (draftError) {
            setWorkerProfileUpdateError(`Your work profile was saved, but the sign-in choice could not be cleared: ${draftError.message}`);
          }
        }
        setProfile(nextProfile);
      } catch (error) {
        if (active) {
          setProfile(null);
          setProfileLoadError(error.message || 'Could not load your worker profile.');
        }
      } finally {
        if (active) setProfileLoading(false);
      }
    };

    loadProfile();

    return () => { active = false; };
  }, [authReady, session?.user?.id]);

  useEffect(() => {
    if (!authReady) return;
    if (!session?.user) {
      if (page === 'dashboard' || page === 'onboarding' || page === 'loading') {
        navigateTo('landing', true);
      }
      return;
    }
    if (profileLoading) {
      if (page !== 'loading') setPage('loading');
      return;
    }
    const targetPage = profile ? 'dashboard' : 'onboarding';
    if (page === 'auth' || page === 'loading' || (page === 'dashboard' && !profile) || (page === 'onboarding' && profile)) {
      navigateTo(targetPage, true);
    }
  }, [authReady, session?.user?.id, profileLoading, profile, page, navigateTo]);

  const handleSignOut = async () => {
    setSignOutError('');
    if (!supabase) {
      setSignOutError('Sign out is unavailable because authentication is not configured.');
      return;
    }

    try {
      const { error } = await supabase.auth.signOut();
      if (error) throw error;
      setSession(null);
      setProfile(null);
      setProfileLoadError('');
      navigateTo('landing', true);
    } catch (error) {
      setSignOutError(error.message || 'Could not sign out. Please try again.');
    }
  };

  const handleProfileComplete = (savedProfile) => {
    setProfile(savedProfile);
    setProfileLoadError('');
    navigateTo('dashboard', true);
  };

  const user = session?.user;

  const handleProfileUpdate = async (updates) => {
    if (!supabase || !user?.id) return;
    const currentProfile = profile;
    setProfile((current) => ({ ...current, ...updates }));
    const { data, error } = await supabase
      .from('worker_profiles')
      .update(updates)
      .eq('id', user.id)
      .select('id, full_name, worker_profile, workload')
      .single();
    if (error) {
      setProfile(currentProfile);
      setProfileLoadError(error.message);
    } else {
      setProfile(data);
      setProfileLoadError('');
    }
  };

  const displayName = profile?.full_name
    || user?.user_metadata?.full_name
    || user?.user_metadata?.name
    || user?.email?.split('@')[0]
    || '';

  if (!authReady || page === 'loading' || (session?.user && profileLoading)) {
    return <AuthLoading />;
  }

  if (page === 'auth') {
    return <AuthPage
      initialError={authCallbackError}
      onBack={() => {
        setAuthCallbackError('');
        navigateTo('landing');
      }}
    />;
  }

  if (page === 'onboarding' && user) {
    return (
      <ProfileSetupPage
        user={user}
        onComplete={handleProfileComplete}
        onSignOut={handleSignOut}
        initialError={profileLoadError}
        signOutError={signOutError}
      />
    );
  }

  if (page === 'dashboard' && user && profile) {
    return (
      <Dashboard
        key={user.id}
        initialProfile={profile.worker_profile}
        initialWorkload={profile.workload}
        accessToken={session?.access_token}
        displayName={displayName}
        onSignOut={handleSignOut}
        onProfileUpdate={handleProfileUpdate}
        signOutError={signOutError}
        workerProfileUpdateError={workerProfileUpdateError}
      />
    );
  }

  return (
    <>
      <Header onGetStarted={() => navigateTo('auth')} />
      {signOutError && <p className="auth-message auth-error signout-feedback" role="alert">{signOutError}</p>}
      <Landing onGetStarted={() => navigateTo('auth')} />
      <Footer />
    </>
  );
}

export default App;
