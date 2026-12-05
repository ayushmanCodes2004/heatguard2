import { useState } from 'react';
import { supabase, WORKER_PROFILES, WORKLOAD_OPTIONS } from '../utils/supabase';
import BrandMark from '../components/BrandMark';
import { clearProfileDraft, readProfileDraft } from './profileDraft';

function ProfileSetupPage({ user, onComplete, onSignOut, initialError = '', signOutError = '' }) {
  const metadataName = user?.user_metadata?.full_name || user?.user_metadata?.name || '';
  const [profileDraft] = useState(readProfileDraft);
  const [fullName, setFullName] = useState(metadataName);
  const [workerProfile, setWorkerProfile] = useState(profileDraft?.worker_profile || 'gig_worker');
  const [workload, setWorkload] = useState(profileDraft?.workload || 'moderate');
  const [error, setError] = useState(initialError);
  const [saving, setSaving] = useState(false);

  const handleSubmit = async (event) => {
    event.preventDefault();
    setError('');
    if (!supabase || !user?.id) {
      setError('Your session is unavailable. Please sign in again.');
      return;
    }
    setSaving(true);
    try {
      const profile = {
        id: user.id,
        full_name: fullName.trim(),
        worker_profile: workerProfile,
        workload
      };
      const { data, error: saveError } = await supabase
        .from('worker_profiles')
        .upsert(profile, { onConflict: 'id' })
        .select('id, full_name, worker_profile, workload')
        .single();
      if (saveError) throw saveError;
      clearProfileDraft();
      onComplete(data);
    } catch (saveError) {
      const message = saveError.message || 'Could not save your worker profile.';
      const missingTable = /worker_profiles|relation .* does not exist|schema cache/i.test(message);
      setError(missingTable
        ? 'The Supabase worker_profiles table is not ready. Run supabase/worker_profiles.sql in your Supabase SQL Editor, then try again.'
        : message);
    } finally {
      setSaving(false);
    }
  };

  return (
    <main className="profile-setup-page">
      <div className="profile-setup-card">
        <div className="profile-step-indicator"><span>STEP 2 OF 2</span><span>Account setup</span></div>
        <div className="profile-brand-line"><BrandMark /><strong className="brand-wordmark">HeatGuard</strong></div>
        <p className="auth-eyebrow">PERSONALISE YOUR CHECK-IN</p>
        <h1>What kind of work do you do?</h1>
        <p className="profile-intro">Choose the role that best describes your work so HeatGuard can tailor nearby-place searches and recommendations.</p>

        <form onSubmit={handleSubmit}>
          <label className="profile-name-label" htmlFor="profile-full-name">Your name</label>
          <input
            id="profile-full-name"
            value={fullName}
            onChange={(event) => setFullName(event.target.value)}
            maxLength={100}
            autoComplete="name"
            required
          />

          <fieldset className="worker-profile-fieldset">
            <legend>Work profile</legend>
            <div className="worker-profile-options">
              {WORKER_PROFILES.map((option) => (
                <label className={`worker-profile-option ${workerProfile === option.value ? 'is-selected' : ''}`} key={option.value}>
                  <input
                    type="radio"
                    name="worker-profile"
                    value={option.value}
                    checked={workerProfile === option.value}
                    onChange={() => setWorkerProfile(option.value)}
                  />
                  <span className="worker-profile-icon" aria-hidden="true">
                    {option.value === 'gig_worker' ? '🚴' : option.value === 'traffic_police' ? '🚦' : '🏗️'}
                  </span>
                  <span className="worker-profile-copy">
                    <strong>{option.title}</strong>
                    <small>{option.description}</small>
                  </span>
                  <span className="worker-profile-check" aria-hidden="true">✓</span>
                </label>
              ))}
            </div>
          </fieldset>

          <fieldset className="workload-fieldset">
            <legend>How physically demanding is your usual work?</legend>
            <div className="workload-options">
              {WORKLOAD_OPTIONS.map((option) => (
                <label className={`workload-option ${workload === option.value ? 'is-selected' : ''}`} key={option.value}>
                  <input
                    type="radio"
                    name="workload"
                    value={option.value}
                    checked={workload === option.value}
                    onChange={() => setWorkload(option.value)}
                  />
                  <strong>{option.title}</strong>
                  <small>{option.description}</small>
                </label>
              ))}
            </div>
          </fieldset>

          {error && <p className="auth-message auth-error" role="alert">{error}</p>}
          <button className="auth-submit-button" type="submit" disabled={saving || !fullName.trim()}>
            {saving ? 'Saving your profile…' : 'Continue to dashboard'}
          </button>
        </form>
        {signOutError && <p className="auth-message auth-error" role="alert">{signOutError}</p>}
        <button className="profile-signout-button" type="button" onClick={onSignOut}>Sign out</button>
      </div>
    </main>
  );
}

export default ProfileSetupPage;
