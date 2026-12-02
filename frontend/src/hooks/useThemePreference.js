"use client";

import { useSyncExternalStore } from "react";

const STORAGE_KEY = "trustdoc-theme";
const DARK_QUERY = "(prefers-color-scheme: dark)";
const listeners = new Set();

// Storage can be unavailable (private windows, blocked site data); the app then follows the system.
function readPreference() {
  try {
    return localStorage.getItem(STORAGE_KEY) ?? "system";
  } catch {
    return "system";
  }
}

export function setThemePreference(value) {
  try {
    localStorage.setItem(STORAGE_KEY, value);
  } catch {
    // Keep working for this page view even if the choice cannot be remembered.
  }
  listeners.forEach((listener) => listener());
}

function subscribe(listener) {
  listeners.add(listener);
  const media = window.matchMedia(DARK_QUERY);
  media.addEventListener("change", listener);
  return () => {
    listeners.delete(listener);
    media.removeEventListener("change", listener);
  };
}

// The server cannot know the browser's preference, so it renders the light theme.
export function useThemePreference() {
  const preference = useSyncExternalStore(subscribe, readPreference, () => "system");
  const systemDark = useSyncExternalStore(
    subscribe,
    () => window.matchMedia(DARK_QUERY).matches,
    () => false
  );
  return { preference, isDark: preference === "dark" || (preference === "system" && systemDark) };
}
