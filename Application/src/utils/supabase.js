import { createClient } from '@supabase/supabase-js';

const supabaseUrl = import.meta.env.VITE_SUPABASE_URL;
const supabaseKey = import.meta.env.VITE_SUPABASE_PUBLISHABLE_KEY
  || import.meta.env.VITE_SUPABASE_ANON_KEY;

const hasSupportedKeyFormat = /^sb_publishable_[A-Za-z0-9_-]+$/.test(supabaseKey || '')
  || /^eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+$/.test(supabaseKey || '');

export const isSupabaseConfigured = Boolean(supabaseUrl && hasSupportedKeyFormat);

export const supabase = isSupabaseConfigured
  ? createClient(supabaseUrl, supabaseKey, {
    auth: {
      autoRefreshToken: true,
      persistSession: true,
      detectSessionInUrl: true
    }
  })
  : null;

export const WORKER_PROFILES = [
  {
    value: 'gig_worker',
    title: 'Delivery partner / gig worker',
    description: 'Delivery riders, couriers and rideshare workers',
    icon: 'bike'
  },
  {
    value: 'traffic_police',
    title: 'Traffic police',
    description: 'Traffic officers working at roads and intersections',
    icon: 'shield'
  },
  {
    value: 'construction_worker',
    title: 'Construction worker',
    description: 'Construction, site and outdoor manual work',
    icon: 'hard-hat'
  }
];

export const WORKLOAD_OPTIONS = [
  { value: 'light', title: 'Light', description: 'Mostly sitting or standing' },
  { value: 'moderate', title: 'Moderate', description: 'Regular walking or moving' },
  { value: 'heavy', title: 'Heavy', description: 'Frequent physical effort' },
  { value: 'very_heavy', title: 'Very heavy', description: 'Intense, continuous physical effort' }
];
