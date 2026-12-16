/*
 * Theme table.
 *
 * Kept out of ThemeSwitcher.vue so main.ts can restore the stored choice
 * before the app paints, rather than flashing the default first.
 *
 * The firmware exposes no /api/theme handler, so the selection is held in
 * localStorage.
 */

export interface MinerTheme {
  theme: string;
  colorScheme: "light" | "dark";
  labelKey: string;
  /* dot shown beside the name in the menu */
  swatch: string;
  accentColors: Record<string, string>;
}

const STORAGE_KEY = "serpentx.theme";

/* rgb triple for the focus ring and chart wash, which need alpha */
const rgb = (hex: string): string => {
  const h = hex.replace("#", "");
  return [0, 2, 4].map((i) => parseInt(h.slice(i, i + 2), 16)).join(", ");
};

/*
 * Every dark theme shares one surface palette and differs only in accent, so
 * a new colour is one line rather than a copied block that drifts.
 */
const darkTheme = (
  name: string,
  labelKey: string,
  accent: string,
  hover: string,
  active: string
): MinerTheme => ({
  theme: name,
  colorScheme: "dark",
  labelKey,
  swatch: accent,
  accentColors: {
    "--surface-ground": "#07060c",
    "--surface-overlay": "#0c0a12",
    "--surface-card": "#120e1a",
    "--surface-border": "#3a2458",
    "--text-color": "#e7f7ff",
    "--text-color-secondary": "#8d88a8",

    "--ant-primary-color": accent,
    "--ant-primary-color-hover": hover,
    "--ant-primary-color-active": active,
    "--ant-primary-color-text": "#041016",

    "--card-border-radius": "2px",
    "--button-border-radius": "2px",
    "--input-border-radius": "2px",

    "--primary-color": accent,
    "--primary-color-text": "#041016",
    "--highlight-bg": accent,
    "--highlight-text-color": "#020617",
    "--focus-ring": `0 0 0 0.2rem rgba(${rgb(accent)}, 0.2)`,

    "--ant-menu-item-selected-bg": "linear-gradient(90deg, rgba(0, 229, 255, 0.16), transparent)",

    "--pill-bg": "linear-gradient(180deg, rgba(0, 229, 255, 0.08), rgba(12, 10, 18, 0.92) 28%)",
    "--pill-border": "rgba(0, 229, 255, 0.35)",
    "--pill-text": "#e7f7ff",
    "--pill-shadow": "0 0 0 1px rgba(255, 43, 214, 0.12), 0 10px 24px rgba(0, 0, 0, 0.35)",

    "--chart-bg": `radial-gradient(circle at top, rgba(${rgb(accent)}, 0.18), transparent 55%), linear-gradient(180deg, #120e1a, #07060c)`,
  },
});

const lightTheme: MinerTheme = {
  theme: "light-blue",
  colorScheme: "light",
  labelKey: "light_theme_default",
  swatch: "#318EFF",
  accentColors: {
    "--surface-ground": "#F2F2F2",
    "--surface-overlay": "#FFFFFF",
    "--surface-card": "#FFFFFF",
    "--surface-border": "#E9E9E9",
    "--text-color": "#000000",
    "--text-color-secondary": "#666666",

    "--ant-primary-color": "#318EFF",
    "--ant-primary-color-hover": "#58a5ff",
    "--ant-primary-color-active": "#2272d9",
    "--ant-primary-color-text": "#ffffff",

    "--card-border-radius": "14px",
    "--button-border-radius": "999px",
    "--input-border-radius": "8px",

    "--primary-color": "#318EFF",
    "--primary-color-text": "#ffffff",
    "--highlight-bg": "#318EFF",
    "--highlight-text-color": "#ffffff",
    "--focus-ring": "0 0 0 0.2rem rgba(49, 142, 255, 0.2)",

    "--pill-bg": "#ffffff",
    "--pill-border": "#e5e7eb",
    "--pill-text": "#1f2937",
    "--pill-shadow":
      "0 1px 3px 0 rgba(0, 0, 0, 0.1), 0 1px 2px -1px rgba(0, 0, 0, 0.1)",

    "--chart-bg": "#ffffff",
  },
};

export const THEMES: MinerTheme[] = [
  darkTheme("cyber", "theme_cyber", "#00e5ff", "#7af4ff", "#00b4cc"),
  darkTheme("dark-green", "theme_green", "#19e1a5", "#2fedb6", "#14b889"),
  darkTheme("dark-blue", "theme_blue", "#3b9dff", "#61b2ff", "#2179d6"),
  darkTheme("dark-red", "theme_red", "#ff4d5e", "#ff7280", "#d63a49"),
  darkTheme("dark-yellow", "theme_yellow", "#ffb81c", "#ffc94f", "#d69512"),
  lightTheme,
];

export const applyTheme = (theme: MinerTheme): void => {
  const root = document.documentElement;
  root.setAttribute(
    "style",
    `color-scheme: ${theme.colorScheme}; --theme: ${theme.theme};`
  );
  for (const [key, value] of Object.entries(theme.accentColors)) {
    root.style.setProperty(key, value);
  }
};

export const persistTheme = (theme: MinerTheme): void => {
  try {
    localStorage.setItem(STORAGE_KEY, theme.theme);
  } catch {
    /* private browsing, or storage disabled -- the theme still applied */
  }
};

/*
 * Restore the stored choice, falling back to the first theme. Any failure
 * here must not stop the app booting, so it is deliberately total.
 */
export const restoreTheme = (): void => {
  let stored: string | null = null;
  try {
    stored = localStorage.getItem(STORAGE_KEY);
  } catch {
    stored = null;
  }
  const theme = THEMES.find((t) => t.theme === stored) ?? THEMES[0];
  applyTheme(theme);
};
