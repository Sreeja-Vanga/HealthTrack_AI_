import { createContext, useContext, useEffect, useState, useCallback } from "react";
import { api, getToken, setToken } from "../services/api.js";

const Ctx = createContext(null);
export const useAuth = () => useContext(Ctx);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(!!getToken());

  useEffect(() => {
    if (!getToken()) return;
    api.profile().then(setUser).catch(() => setToken(null)).finally(() => setLoading(false));
  }, []);

  const authenticate = useCallback(async (fn, payload) => {
    const { token, user: u } = await fn(payload);
    setToken(token); setUser(u);
  }, []);
  const login = (p) => authenticate(api.login, p);
  const register = (p) => authenticate(api.register, p);
  const logout = () => { setToken(null); setUser(null); };

  return <Ctx.Provider value={{ user, setUser, loading, login, register, logout }}>{children}</Ctx.Provider>;
}
