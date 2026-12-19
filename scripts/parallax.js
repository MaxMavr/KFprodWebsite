const PARALLAX_AMPLITUDE = 100;
const items = document.querySelectorAll('.with-parallax');

const originalTransforms = new Map(
  [...items].map(item => {
    const transform = window.getComputedStyle(item).transform;
    return [item, transform !== 'none' ? transform : ''];
  })
);

let ticking = false;

function updateParallax() {
  const scrollRange = document.documentElement.scrollHeight - window.innerHeight;
  const progress = scrollRange > 0 ? window.scrollY / scrollRange - 0.5 : 0;
  
  items.forEach(item => {
    const depth = parseFloat(item.dataset.depth || 0);
    const offset = -progress * depth * PARALLAX_AMPLITUDE;
    const original = originalTransforms.get(item);
    item.style.transform = original ? `${original} translateY(${offset}px)` : `translateY(${offset}px)`;
  });
  
  ticking = false;
}

function handleScroll() {
  if (!ticking) {
    ticking = true;
    requestAnimationFrame(updateParallax);
  }
}

window.addEventListener('scroll', handleScroll, { passive: true });
window.addEventListener('load', updateParallax);
window.addEventListener('resize', updateParallax);
