export function apiOrigin(): string | undefined {
  const setting = import.meta.env.VITE_API_BASE_URL;
  const base = setting === "same-origin" ? window.location.origin : setting;
  if (
    base &&
    URL.canParse(base) &&
    new URL(base).origin === base &&
    /^https?:/.test(base)
  )
    return base;
}
