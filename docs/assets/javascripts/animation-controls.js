/* GIF files are requested only after the reader selects Play animation. */
(function () {
  function attachAnimationControls() {
    for (const image of document.querySelectorAll('img.rapn-animation[data-animation]')) {
      if (image.dataset.controlsAttached) continue;
      image.dataset.controlsAttached = 'true';
      const still = image.src;
      const animated = new URL(image.dataset.animation, still).href;
      const button = document.createElement('button');
      button.type = 'button';
      button.className = 'rapn-animation-toggle';
      let playing = false;
      function update() {
        image.src = playing ? animated : still;
        button.textContent = playing ? 'Stop animation' : 'Play animation';
        button.setAttribute('aria-label', button.textContent + ': ' + image.alt);
      }
      button.addEventListener('click', () => { playing = !playing; update(); });
      image.insertAdjacentElement('afterend', button);
      update();
    }
  }
  if (typeof document$ !== 'undefined') document$.subscribe(attachAnimationControls);
  else if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', attachAnimationControls);
  else attachAnimationControls();
})();
