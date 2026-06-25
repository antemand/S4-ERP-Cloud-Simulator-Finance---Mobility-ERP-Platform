import { create } from "zustand";
import { persist } from "zustand/middleware";
import type { AuthTokens, User } from "@/types";
import { authApi } from "@/api/endpoints";

interface AuthState {
  token: string | null;
  user: User | null;
  loading: boolean;
  error: string | null;
  login: (email: string, password: string) => Promise<void>;
  fetchMe: () => Promise<void>;
  logout: () => void;
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set) => ({
      token: null,
      user: null,
      loading: false,
      error: null,
      login: async (email, password) => {
        set({ loading: true, error: null });
        try {
          const tokens: AuthTokens = await authApi.login(email, password);
          set({ token: tokens.access_token });
          // fetch user
          const me = await authApi.me();
          set({ user: me, loading: false });
        } catch (e: unknown) {
          const msg = e instanceof Error ? e.message : "Login failed";
          set({ error: msg, loading: false });
          throw e;
        }
      },
      fetchMe: async () => {
        try {
          const me = await authApi.me();
          set({ user: me });
        } catch {
          set({ user: null, token: null });
        }
      },
      logout: () => set({ token: null, user: null }),
    }),
    { name: "erp-s4-auth" }
  )
);
