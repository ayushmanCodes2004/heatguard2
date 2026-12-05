import { WORKER_PROFILES } from '../utils/supabase';

const PROFILE_DRAFT_KEY = 'heatguard.profile-draft';

export function saveProfileDraft(profileDraft) {
  window.sessionStorage.setItem(PROFILE_DRAFT_KEY, JSON.stringify(profileDraft));
}

export function readProfileDraft() {
  const savedDraft = window.sessionStorage.getItem(PROFILE_DRAFT_KEY);
  if (!savedDraft) return null;

  let profileDraft;
  try {
    profileDraft = JSON.parse(savedDraft);
  } catch (error) {
    if (error instanceof SyntaxError) return null;
    throw error;
  }

  if (!profileDraft || typeof profileDraft !== 'object') return null;
  const validWorkerProfile = WORKER_PROFILES.some((option) => option.value === profileDraft.worker_profile);
  if (!validWorkerProfile) return null;

  return {
    worker_profile: profileDraft.worker_profile
  };
}

export function clearProfileDraft() {
  window.sessionStorage.removeItem(PROFILE_DRAFT_KEY);
}
