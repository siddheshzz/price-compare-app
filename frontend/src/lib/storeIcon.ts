/** Favicon for a store's website via Google's public favicon service.
 * Returns null when the store has no known website (the UI shows a letter). */
export const faviconUrl = (website: string | null | undefined, size = 32): string | null =>
  website ? `https://www.google.com/s2/favicons?domain=${encodeURIComponent(website)}&sz=${size}` : null;
