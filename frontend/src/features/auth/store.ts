import { create } from 'zustand';

export type Role = 'student' | 'teacher' | 'content_reviewer' | 'admin';

export interface User {
  id: string;
  full_name: string;
  email: string;
  locale: 'uz' | 'en' | 'ru' | 'kaa';
  roles: Role[];
  email_verified: boolean;
  is_active: boolean;
  course_year: number | null;
  faculty: string | null;
  onboarding_completed: boolean;
  created_at: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: 'bearer';
  expires_in: number;
  user: User;
}

type Status = 'unknown' | 'authenticated' | 'anonymous';

interface AuthState {
  /** Access token lives only in memory (never localStorage); the refresh token is an httpOnly cookie. */
  accessToken: string | null;
  user: User | null;
  status: Status;
  setSession: (res: AuthResponse) => void;
  setUser: (user: User) => void;
  clear: () => void;
}

export const useAuthStore = create<AuthState>()((set) => ({
  accessToken: null,
  user: null,
  status: 'unknown',
  setSession: (res) =>
    set({ accessToken: res.access_token, user: res.user, status: 'authenticated' }),
  setUser: (user) => set({ user }),
  clear: () => set({ accessToken: null, user: null, status: 'anonymous' }),
}));
