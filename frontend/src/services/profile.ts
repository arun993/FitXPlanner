import { api } from '@/services/api'
import type { Profile, ProfileUpdate } from '@/types/api'

export function getProfile(signal?: AbortSignal): Promise<Profile> {
  return api.get<Profile>('/profile', { signal })
}

/** Creates the profile (onboarding) or replaces it completely (profile page). */
export function saveProfile(profile: ProfileUpdate): Promise<Profile> {
  return api.put<Profile>('/profile', profile)
}
