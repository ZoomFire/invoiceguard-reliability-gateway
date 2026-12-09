import {
  createContext,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";

type SessionValue = {
  apiKey: string;
  setApiKey: (key: string) => void;
  clearKey: () => void;
  theme: "light" | "dark";
  toggleTheme: () => void;
};
const SessionContext = createContext<SessionValue | null>(null);
export function SessionProvider({ children }: { children: ReactNode }) {
  const [apiKey, setApiKey] = useState("");
  const [theme, setTheme] = useState<"light" | "dark">(() =>
    document.documentElement.dataset.theme === "dark" ? "dark" : "light",
  );
  const value = useMemo(
    () => ({
      apiKey,
      setApiKey,
      clearKey: () => setApiKey(""),
      theme,
      toggleTheme: () => setTheme((x) => (x === "light" ? "dark" : "light")),
    }),
    [apiKey, theme],
  );
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
  }, [theme]);
  return (
    <SessionContext.Provider value={value}>{children}</SessionContext.Provider>
  );
}
export function useSession() {
  const value = useContext(SessionContext);
  if (!value) throw new Error("SessionProvider is missing");
  return value;
}
