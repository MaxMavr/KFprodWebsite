const snake = document.getElementById("snake");
let svg = null;
let eyes = [];
let pointer = null;

function updateEyes() {
  if (!svg || !pointer) return;

  const matrix = svg.getScreenCTM();
  if (!matrix) return;

  const bounds = snake.getBoundingClientRect();
  const localPointer = new DOMPoint(
    pointer.x - bounds.left,
    pointer.y - bounds.top
  ).matrixTransform(matrix.inverse());

  eyes.forEach(({ element, x, y, radius }) => {
    const dx = localPointer.x - x;
    const dy = localPointer.y - y;
    const distance = Math.hypot(dx, dy);
    const scale = distance > 0 ? Math.min(1, radius * 3 / distance) : 0;

    element.style.transform = `translate(${dx * scale}px, ${dy * scale}px)`;

    const center = new DOMPoint(x, y).matrixTransform(matrix);
    const isNear = Math.abs(pointer.x - bounds.left - center.x) < 50 &&
                   Math.abs(pointer.y - bounds.top - center.y) < 50;
    element.setAttribute("ry", isNear ? 0 : radius);
  });
}

function trackPointer(event, fromSvg = false) {
  const bounds = snake.getBoundingClientRect();
  pointer = {
    x: event.clientX + (fromSvg ? bounds.left : 0),
    y: event.clientY + (fromSvg ? bounds.top : 0),
  };
  updateEyes();
}

function initializeEyes() {
  const svgDocument = snake.contentDocument;
  if (svgDocument?.readyState !== "complete") return;

  const loadedSvg = svgDocument.querySelector("svg");
  if (!loadedSvg || loadedSvg === svg) return;

  svg = loadedSvg;
  eyes = Array.from(svg.querySelectorAll(".eye"), (element) => ({
    element,
    x: element.cx.baseVal.value,
    y: element.cy.baseVal.value,
    radius: element.ry.baseVal.value,
  }));

  svg.ownerDocument.addEventListener("pointermove", (event) => trackPointer(event, true));
  updateEyes();
}

snake.addEventListener("load", initializeEyes);
initializeEyes();

window.addEventListener("pointermove", trackPointer);
window.addEventListener("scroll", updateEyes, { passive: true });
window.addEventListener("resize", updateEyes);
new ResizeObserver(updateEyes).observe(snake);
document.fonts.ready.then(updateEyes);
