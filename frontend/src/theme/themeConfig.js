import { theme } from "antd";

// One place for the app's look: every antd component and the custom chat styles read from here.
const sharedToken = {
  colorPrimary: "#1f5f8b",
  colorInfo: "#1f5f8b",
  borderRadius: 10,
  fontFamily:
    "-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif",
  fontSize: 15,
};

export const THEME_OPTIONS = [
  { value: "system", label: "System" },
  { value: "light", label: "Light" },
  { value: "dark", label: "Dark" },
];

export function getThemeConfig(isDark) {
  return {
    algorithm: isDark ? theme.darkAlgorithm : theme.defaultAlgorithm,
    token: {
      ...sharedToken,
      colorBgLayout: isDark ? "#141414" : "#ffffff",
    },
    components: {
      Layout: {
        siderBg: isDark ? "#0f0f0f" : "#f7f7f8",
        bodyBg: isDark ? "#141414" : "#ffffff",
      },
      Button: { primaryShadow: "none", defaultShadow: "none" },
      // Neutral highlight for the selected sidebar item, as in common chat apps.
      Menu: {
        itemSelectedBg: isDark ? "rgba(255, 255, 255, 0.08)" : "rgba(0, 0, 0, 0.06)",
        itemSelectedColor: isDark ? "rgba(255, 255, 255, 0.92)" : "rgba(0, 0, 0, 0.88)",
        itemHoverBg: isDark ? "rgba(255, 255, 255, 0.05)" : "rgba(0, 0, 0, 0.04)",
      },
    },
  };
}
