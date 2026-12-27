// Runs before the first paint, so a saved colour look never flashes white. The name matches src/lib/theme.ts.
try {
  if (localStorage.getItem('twiggy-theme') === 'colour') document.documentElement.dataset.theme = 'colour';
} catch {
  // Storage is blocked: the page opens in white.
}
