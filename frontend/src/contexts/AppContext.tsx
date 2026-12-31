import React, { createContext, useContext, useEffect, useState } from "react";
import { translations, type Language, type Theme } from "@/i18n/translations";
import { setUiLanguage } from "@/i18n/uiStrings";

interface AppContextValue {
  theme: Theme;
  setTheme: (t: Theme) => void;
  toggleTheme: () => void;
  lang: Language;
  setLang: (l: Language) => void;
  toggleLang: () => void;
  isRtl: boolean;
  t: typeof translations["en"];
}

const AppContext = createContext<AppContextValue | null>(null);

export function AppProvider({ children }: { children: React.ReactNode }) {
  const [theme, setTheme] = useState<Theme>(() => {
    const saved = localStorage.getItem("smart_e3mar_theme");
    return saved === "light" || saved === "dark" ? saved : "light";
  });

  const [lang, setLang] = useState<Language>(() => {
    const saved = localStorage.getItem("smart_e3mar_lang");
    return saved === "ar" || saved === "en" ? saved : "en";
  });

  useEffect(() => {
    const root = document.documentElement;
    if (theme === "dark") {
      root.classList.add("dark");
    } else {
      root.classList.remove("dark");
    }
    localStorage.setItem("smart_e3mar_theme", theme);
  }, [theme]);

  useEffect(() => {
    const root = document.documentElement;
    root.lang = lang;
    root.dir = lang === "ar" ? "rtl" : "ltr";
    localStorage.setItem("smart_e3mar_lang", lang);
    setUiLanguage(lang);
  }, [lang]);

  const toggleTheme = () => setTheme((prev) => (prev === "dark" ? "light" : "dark"));
  const toggleLang = () => setLang((prev) => (prev === "en" ? "ar" : "en"));

  return (
    <AppContext.Provider
      value={{
        theme,
        setTheme,
        toggleTheme,
        lang,
        setLang,
        toggleLang,
        isRtl: lang === "ar",
        t: translations[lang] as unknown as typeof translations["en"],
      }}
    >
      {children}
    </AppContext.Provider>
  );
}

export function useApp() {
  const ctx = useContext(AppContext);
  if (!ctx) throw new Error("useApp must be used inside AppProvider");
  return ctx;
}
