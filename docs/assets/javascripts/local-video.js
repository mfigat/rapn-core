/* Optional local movies: a clean source checkout remains a complete readable page. */
(function () {
  async function attachLocalMovies() {
    for (const video of document.querySelectorAll('video[data-local-preview]')) {
      if (video.dataset.checked) continue;
      video.dataset.checked = 'true';
      const source = video.querySelector('source[data-local-src]');
      if (!source) continue;
      try {
        const response = await fetch(source.dataset.localSrc, { method: 'HEAD' });
        if (!response.ok || !response.headers.get('content-type')?.includes('video')) continue;
        source.src = source.dataset.localSrc;
        for (const track of video.querySelectorAll('track[data-local-src]')) track.src = track.dataset.localSrc;
        video.load();
      } catch (_) {
        // Missing optional local output is expected in a clean checkout.
      }
    }
  }
  if (typeof document$ !== 'undefined') document$.subscribe(attachLocalMovies);
  else if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', attachLocalMovies);
  else attachLocalMovies();
})();
