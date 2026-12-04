import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { getCurrentUser, loginUser, setAccessToken, setUnauthorizedHandler, type AuthUser } from "./api";

interface AuthContextValue {
  user: AuthUser | null;
  signIn: (username: string, password: string) => Promise<void>;
  signOut: () => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<AuthUser | null>(null);

  const signOut = useCallback(() => {
    setAccessToken(null);
    setUser(null);
  }, []);

  useEffect(() => {
    setUnauthorizedHandler(signOut);
    return () => setUnauthorizedHandler(null);
  }, [signOut]);

  const signIn = useCallback(async (username: string, password: string) => {
    setAccessToken(null);
    setUser(null);
    try {
      const tokens = await loginUser(username, password);
      setAccessToken(tokens.access_token);
      const profile = await getCurrentUser();
      setUser(profile);
    } catch {
      signOut();
      throw new Error("Unable to sign in. Check the username and password.");
    }
  }, [signOut]);

  const value = useMemo(() => ({ user, signIn, signOut }), [user, signIn, signOut]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const value = useContext(AuthContext);
  if (!value) throw new Error("useAuth must be rendered inside AuthProvider.");
  return value;
}
