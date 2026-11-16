document.querySelectorAll('.font-card .font-sample').forEach((sample) => {
  function updateFade() {
    const maxScroll = sample.scrollWidth - sample.clientWidth;
    sample.classList.toggle('can-scroll-left', sample.scrollLeft > 1);
    sample.classList.toggle('can-scroll-right', sample.scrollLeft < maxScroll - 1);
  }

  sample.addEventListener('scroll', updateFade, { passive: true });

  const observer = new ResizeObserver(updateFade);
  observer.observe(sample);
  sample.querySelectorAll('p').forEach((row) => observer.observe(row));

  updateFade();
});
