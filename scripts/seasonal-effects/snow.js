const SNOW_TARGETS = [
  '.main-header .logo-cube',
  '.grid-container .grid-item',
  '.tag',
  'main .link-block[href]',
  'main .color-invert',
  'main .with-fill',
  'main .poster > img',
  'main .poster > video',
  'main pre.code-block',
  'main .button',
  'footer .button',
  'footer .logo-footer',
  'footer'
];
const SNOW_COLOR = '#edf6ff';
const SNOW_MAX_FLAKES = 380;
const SNOW_FLAKE_AREA = 3900;
const SNOW_MAX_PARTICLES = 180;
const SNOW_MAX_PIXEL_RATIO = 2;
const SNOW_FPS = 60;
const SNOW_FRAME_INTERVAL = 1000 / SNOW_FPS;
const SNOW_MAX_FRAME_TIME = 0.05;
const SNOW_DRIFT_STEP = 2;
const SNOW_SETTLE_TIME = 0.65;
const SNOW_VISIBLE_DEPTH = 0.05;
const SNOW_POINTER_RADIUS = 145;
const SNOW_CLEAR_RADIUS = 56;
const SNOW_MAX_GUST = 700;

const snowFlakes = [];
const snowParticles = [];
const snowDrifts = new WeakMap();
const snowCubeGeometry = new WeakMap();
const visibleSnowElements = new Set();
const reducedSnowMotion = window.matchMedia('(prefers-reduced-motion: reduce)');

let snowCanvas;
let snowContext;
let snowDriftCanvas;
let snowDriftContext;
let snowWidth = 0;
let snowHeight = 0;
let snowFrame = null;
let snowLastTime = 0;
let snowFrameTime = 0;
let snowPointer = null;
let snowGustX = 0;
let snowGustY = 0;
let snowPulse = 0;


function randomSnowValue(min, max) {
  return min + Math.random() * (max - min);
}


function resizeSnow() {
  snowWidth = document.documentElement.clientWidth;
  snowHeight = window.innerHeight;
  const scale = Math.min(window.devicePixelRatio, SNOW_MAX_PIXEL_RATIO);
  snowCanvas.width = snowWidth * scale;
  snowCanvas.height = snowHeight * scale;
  snowContext.setTransform(scale, 0, 0, scale, 0, 0);
  snowDriftCanvas.width = snowCanvas.width;
  snowDriftCanvas.height = snowCanvas.height;
  snowDriftCanvas.style.width = `${snowWidth}px`;
  snowDriftCanvas.style.height = `${snowHeight}px`;

  const count = Math.min(SNOW_MAX_FLAKES, Math.ceil(snowWidth * snowHeight / SNOW_FLAKE_AREA));
  snowFlakes.length = Math.min(count, snowFlakes.length);

  while (snowFlakes.length < count) {
    snowFlakes.push(createSnowFlake(randomSnowValue(0, snowHeight)));
  }
}


function createSnowFlake(y) {
  const depth = Math.random();

  return {
    x: randomSnowValue(0, snowWidth),
    y,
    depth,
    phase: randomSnowValue(0, 6.28),
    velocityX: 0,
    velocityY: 0,
    speed: randomSnowValue(22, 38) + depth * 44,
    radius: 0.55 + depth ** 2 * 1.8,
    opacity: randomSnowValue(0.42, 0.9) * (0.45 + depth * 0.55)
  };
}


function getSnowDrift(element, rect) {
  let drift = snowDrifts.get(element);
  const size = Math.ceil(rect.width / SNOW_DRIFT_STEP);

  if (!drift) {
    drift = {
      level: new Float64Array(size),
      pending: new Float64Array(size),
      coverage: new Float32Array(size),
      edge: new Float64Array(size),
      width: 0,
      height: 0,
      step: 0,
      fixed: Boolean(element.closest('.main-header')),
      phase: randomSnowValue(0, 6.28)
    };
    snowDrifts.set(element, drift);
  } else if (Math.abs(drift.level.length - size) > 4) {
    for (const key of ['level', 'pending']) {
      const previous = drift[key];
      drift[key] = Float64Array.from({ length: size }, (_, i) =>
        previous[Math.floor((i + 0.5) * previous.length / size)]);
    }
    drift.coverage = new Float32Array(size);
    drift.edge = new Float64Array(size);
  }

  if (drift.width !== rect.width || drift.height !== rect.height) {
    const borderRadius = parseFloat(getComputedStyle(element).borderTopLeftRadius) || 0;
    const radius = Math.min(borderRadius, rect.height / 2, rect.width / 2);
    const step = rect.width / drift.level.length;

    // Keep the contour in local coordinates so scrolling only changes its position.
    for (let i = 0; i < drift.level.length; i++) {
      const local = (i + 0.5) * step;
      const corner = Math.max(0, radius - Math.min(local, rect.width - local));
      drift.edge[i] = radius - Math.sqrt(radius ** 2 - corner ** 2);
      // Fade snow on rounded edges; slopes of 45 degrees or more stay clear.
      const taper = radius ? Math.max(0, 1 - corner / (radius * Math.SQRT1_2)) : 1;
      drift.coverage[i] = taper * taper * (3 - 2 * taper);
    }

    drift.width = rect.width;
    drift.height = rect.height;
    drift.step = step;
  }

  return drift;
}


function measureCubeSnowSurface(element, rect) {
  let geometry = snowCubeGeometry.get(element);
  if (!geometry) {
    const cube = element.querySelector('.cube');
    if (!cube) return;
    geometry = { cube };
    snowCubeGeometry.set(element, geometry);
  }

  const transform = geometry.cube.style.transform;
  const perspective = element.style.perspective;
  if (geometry.transform !== transform || geometry.perspective !== perspective ||
      geometry.width !== rect.width || geometry.height !== rect.height) {
    const cubeStyle = getComputedStyle(geometry.cube);
    const logoStyle = getComputedStyle(element);
    const width = parseFloat(cubeStyle.width);
    const height = parseFloat(cubeStyle.height);
    const origin = cubeStyle.transformOrigin.split(' ').map(Number.parseFloat);
    const perspectiveOrigin = logoStyle.perspectiveOrigin.split(' ').map(Number.parseFloat);
    const distance = parseFloat(logoStyle.perspective);
    const matrix = new DOMMatrix(cubeStyle.transform === 'none' ? undefined : cubeStyle.transform);
    const points = [];

    // Project the eight cube corners using the same transform and perspective as CSS.
    for (const x of [0, width]) {
      for (const y of [0, height]) {
        for (const z of [0, -height]) {
          const point = matrix.transformPoint(new DOMPoint(x - origin[0], y - origin[1], z - origin[2]));
          const scale = distance / (distance - point.z - origin[2]);
          points.push({
            x: perspectiveOrigin[0] + (point.x + origin[0] - perspectiveOrigin[0]) * scale,
            y: perspectiveOrigin[1] + (point.y + origin[1] - perspectiveOrigin[1]) * scale
          });
        }
      }
    }

    points.sort((a, b) => a.x - b.x || a.y - b.y);
    const outline = [];
    for (let i = 0; i < points.length; i++) {
      const point = points[i];
      if (i > 0 && point.x === points[i - 1].x) continue;

      // The upper convex outline excludes edges hidden inside the cube's silhouette.
      while (outline.length > 1) {
        const a = outline[outline.length - 2];
        const b = outline[outline.length - 1];
        const turn = (b.x - a.x) * (point.y - a.y) - (b.y - a.y) * (point.x - a.x);
        if (turn > 0) break;
        outline.pop();
      }
      outline.push(point);
    }

    const left = outline[0].x;
    const top = Math.min(...points.map(point => point.y));
    const drift = getSnowDrift(element, {
      width: outline[outline.length - 1].x - left,
      height: Math.max(...points.map(point => point.y)) - top
    });

    let segment = 0;
    for (let i = 0; i < drift.level.length; i++) {
      const x = left + (i + 0.5) * drift.step;
      while (segment < outline.length - 2 && x > outline[segment + 1].x) segment++;
      const a = outline[segment];
      const b = outline[segment + 1];
      const slope = (b.y - a.y) / (b.x - a.x);
      drift.edge[i] = a.y + (x - a.x) * slope - top;
      const taper = Math.max(0, 1 - Math.abs(slope) / Math.hypot(1, slope) / Math.SQRT1_2);
      drift.coverage[i] = taper * taper * (3 - 2 * taper);
    }

    Object.assign(geometry, { transform, perspective, width: rect.width, height: rect.height, left, top, drift });
  }

  return {
    ...geometry.drift,
    left: rect.left + geometry.left,
    top: rect.top + geometry.top,
    hovering: Boolean(snowPointer && element.matches(':hover'))
  };
}


function measureSnowSurface(element) {
  const rect = element.getBoundingClientRect();
  if (!rect.width || !rect.height || rect.top < -8 || rect.top > snowHeight + 12 ||
      rect.right <= 0 || rect.left >= snowWidth) return;

  if (element.matches('.main-header .logo-cube')) return measureCubeSnowSurface(element, rect);

  const drift = getSnowDrift(element, rect);
  const { level, pending, coverage, phase, edge, step, fixed } = drift;
  const hovering = Boolean(snowPointer && element.matches(':hover'));

  return { level, pending, coverage, phase, edge, step, fixed, left: rect.left, top: rect.top, hovering };
}


function scatterSnow(x, y, velocity) {
  if (snowParticles.length >= SNOW_MAX_PARTICLES) return;

  snowParticles.push({
    x,
    y,
    velocityX: velocity + randomSnowValue(-28, 28),
    velocityY: randomSnowValue(-48, -12),
    life: 1,
    radius: randomSnowValue(0.7, 2)
  });
}


function updateSnowDrift(surface, deltaTime) {
  const { level, pending, edge, step, left, top, hovering } = surface;
  const settle = 1 - Math.exp(-deltaTime / SNOW_SETTLE_TIME);
  const remaining = Math.exp(-deltaTime * (4 + snowPulse * 24 + Math.abs(snowGustX) / 100));

  for (let i = 0; i < level.length; i++) {
    const x = left + (i + 0.5) * step;
    const y = top + edge[i];
    const settledNow = pending[i] * settle;
    level[i] += settledNow;
    pending[i] -= settledNow;
    if (!snowPointer) continue;
    const dy = Math.max(0, y - level[i] - snowPointer.y, snowPointer.y - y);
    if (hovering || Math.hypot(snowPointer.x - x, dy) < SNOW_CLEAR_RADIUS + snowPulse * 75) {
      if (level[i] > 0.65 && Math.random() < deltaTime * (4 + snowPulse * 18)) {
        scatterSnow(x, y - level[i], Math.sign(x - snowPointer.x) * (54 + 95 * snowPulse) + snowGustX * 0.2);
      }
      level[i] *= remaining;
      pending[i] *= remaining;
    }
  }
}


function landSnowFlake(flake, previousY, surfaces) {
  for (const { left, top, step, level, pending, coverage, edge, phase, hovering } of surfaces) {
    const i = Math.floor((flake.x - left) / step);
    if (i < 0 || i >= level.length || hovering || !coverage[i]) continue;
    const snowTop = top + edge[i] - level[i] * coverage[i];
    if (previousY > snowTop || flake.y < snowTop || Math.random() > 0.86) continue;
    const spread = randomSnowValue(3.5, 8);
    for (let j = Math.max(0, i - 12); j <= Math.min(level.length - 1, i + 12); j++) {
      const distance = (j - i) * step;
      const depth = level[j] + pending[j];
      const packed = 1 + (depth / (12 + 3 * Math.sin(j / 13 + phase))) ** 2;
      const taper = Math.min(1, (j + 1) / 4, (level.length - j) / 4);
      const deposit = flake.radius * 1.14 * Math.exp(-0.5 * (distance / spread) ** 2);
      pending[j] += deposit * taper * coverage[j] / packed;
    }
    return true;
  }
  return false;
}


function updateSnowFlakes(deltaTime, time, surfaces) {
  const damping = Math.exp(-3 * deltaTime);
  const wind = 9 * Math.sin(time * 0.37);
  for (let i = 0; i < snowFlakes.length; i++) {
    const flake = snowFlakes[i];
    const previousY = flake.y;
    if (snowPointer) {
      const dx = flake.x - snowPointer.x;
      const dy = flake.y - snowPointer.y;
      const distance = Math.hypot(dx, dy);
      const reach = SNOW_POINTER_RADIUS + snowPulse * 95;
      if (distance < reach) {
        const force = (1 - distance / reach) ** 2 * deltaTime;
        flake.velocityX += ((dx - dy * 0.9) * (28 + snowPulse * 110) + snowGustX * 4) * force;
        flake.velocityY += ((dy + dx * 0.9) * (28 + snowPulse * 110) + snowGustY * 4) * force;
      }
    }
    if (flake.y < -15) flake.y = -10;
    flake.velocityX *= damping;
    flake.velocityY *= damping;
    flake.x += (flake.velocityX + 14 * Math.sin(time * 0.65 + flake.phase) + wind) * deltaTime;
    flake.y += (flake.velocityY + flake.speed) * deltaTime;
    if (flake.x < -5) flake.x += snowWidth + 10;
    if (flake.x > snowWidth + 5) flake.x -= snowWidth + 10;
    if (flake.y > snowHeight + 5) {
      snowFlakes[i] = createSnowFlake(-4);
      continue;
    }
    if (flake.depth > 0.17 && flake.depth < 0.94 && landSnowFlake(flake, previousY, surfaces)) {
      flake.x = (flake.x + randomSnowValue(-64, 64) + snowWidth) % snowWidth;
      flake.y += 14;
      flake.velocityX = flake.velocityY = 0;
      flake.phase = randomSnowValue(0, 6.28);
      flake.fade = 0;
      continue;
    }
    flake.fade = Math.min(1, (flake.fade ?? 1) + deltaTime * 3);
  }
}


function updateSnowParticles(deltaTime) {
  for (let i = snowParticles.length - 1; i >= 0; i--) {
    const particle = snowParticles[i];
    particle.life -= deltaTime * 1.2;
    if (particle.life <= 0) {
      snowParticles.splice(i, 1);
      continue;
    }
    particle.velocityY += 220 * deltaTime;
    particle.x += particle.velocityX * deltaTime;
    particle.y += particle.velocityY * deltaTime;
  }
}


function drawSnowDot(x, y, radius, opacity) {
  snowContext.globalAlpha = opacity;
  snowContext.beginPath();
  snowContext.arc(x, y, radius, 0, Math.PI * 2);
  snowContext.fill();
}


function drawSnowFlakes(time) {
  for (const flake of snowFlakes) {
    if (!flake.fade) continue;
    if (flake.depth > 0.9) drawSnowDot(flake.x, flake.y, flake.radius * 1.8, flake.opacity * flake.fade * 0.12);
    drawSnowDot(flake.x, flake.y, flake.radius, flake.opacity * flake.fade * (0.85 + 0.15 * Math.sin(time + flake.phase)));
  }
}


function drawSnowDrift({ left, top, step, level, coverage, edge, fixed }) {
  const context = fixed ? snowContext : snowDriftContext;

  for (let i = 0; i < level.length; i++) {
    const amount = level[i] * coverage[i];
    if (amount < SNOW_VISIBLE_DEPTH) continue;
    const x = left + (i + 0.5) * step;
    context.globalAlpha = Math.min(0.96, amount * 0.85);
    context.beginPath();
    context.ellipse(x, top + edge[i] - amount / 2 + 0.25, step, amount / 2 + 0.4, 0, 0, 2 * Math.PI);
    context.fill();
  }
}


function drawSnowParticles() {
  for (const particle of snowParticles) {
    drawSnowDot(particle.x, particle.y, particle.radius, particle.life);
  }
}


function clearSnowCanvases() {
  snowContext.clearRect(0, 0, snowWidth, snowHeight);
  snowContext.fillStyle = SNOW_COLOR;

  const pageBottom = document.body.getBoundingClientRect().bottom;
  const layerTop = Math.max(0, Math.min(scrollY, scrollY + pageBottom - snowHeight));
  snowDriftCanvas.style.top = `${layerTop}px`;
  snowDriftContext.resetTransform();
  const scale = snowDriftCanvas.width / snowWidth;
  snowDriftContext.scale(scale, scale);
  snowDriftContext.clearRect(0, 0, snowWidth, snowHeight);
  snowDriftContext.translate(0, scrollY - layerTop);
  snowDriftContext.fillStyle = SNOW_COLOR;
}


function animateSnow(now) {
  snowFrame = requestAnimationFrame(animateSnow);
  const elapsed = now - snowFrameTime;
  if (elapsed < SNOW_FRAME_INTERVAL - 0.1) return;

  // Keep the cadence on high refresh rate displays despite timestamp rounding.
  snowFrameTime += Math.floor((elapsed + 0.1) / SNOW_FRAME_INTERVAL) * SNOW_FRAME_INTERVAL;
  const deltaTime = Math.min(SNOW_MAX_FRAME_TIME, (now - snowLastTime) / 1000);
  snowLastTime = now;
  const time = now / 1000;
  snowGustX *= Math.exp(-7 * deltaTime);
  snowGustY *= Math.exp(-7 * deltaTime);
  snowPulse *= Math.exp(-6 * deltaTime);
  const surfaces = [];
  for (const element of visibleSnowElements) {
    const drift = measureSnowSurface(element);
    if (!drift) continue;
    updateSnowDrift(drift, deltaTime);
    surfaces.push(drift);
  }
  updateSnowFlakes(deltaTime, time, surfaces);
  updateSnowParticles(deltaTime);
  clearSnowCanvases();
  drawSnowFlakes(time);
  for (const surface of surfaces) drawSnowDrift(surface);
  drawSnowParticles();
}


function getSnowPointer(event) {
  return { x: event.clientX, y: event.clientY, time: event.timeStamp };
}


function clearSnowPointer() {
  snowPointer = null;
}


function handleSnowPointerMove(event) {
  if (!event.isPrimary) return;
  const next = getSnowPointer(event);

  if (snowPointer) {
    const deltaTime = Math.max(12, event.timeStamp - snowPointer.time);
    snowGustX = Math.max(-SNOW_MAX_GUST, Math.min(SNOW_MAX_GUST, (event.clientX - snowPointer.x) * 1000 / deltaTime));
    snowGustY = Math.max(-SNOW_MAX_GUST, Math.min(SNOW_MAX_GUST, (event.clientY - snowPointer.y) * 1000 / deltaTime));
  }

  snowPointer = next;
}


function handleSnowPointerDown(event) {
  if (!event.isPrimary) return;
  snowPointer = getSnowPointer(event);
  snowPulse = 1;
}


function handleSnowPointerUp(event) {
  if (event.pointerType === 'touch') clearSnowPointer();
}


function syncSnowAnimation() {
  cancelAnimationFrame(snowFrame);
  snowFrame = null;
  if (reducedSnowMotion.matches || document.hidden) clearSnowPointer();
  if (reducedSnowMotion.matches) {
    for (const sheet of [snowCanvas, snowDriftCanvas]) sheet.remove();
    return;
  }
  if (document.hidden) return;
  document.body.append(snowDriftCanvas, snowCanvas);
  resizeSnow();
  snowLastTime = performance.now();
  snowFrameTime = snowLastTime;
  snowFrame = requestAnimationFrame(animateSnow);
}


function initSnow() {
  snowCanvas = document.createElement('canvas');
  snowCanvas.setAttribute('aria-hidden', 'true');
  Object.assign(snowCanvas.style, {
    position: 'fixed', inset: '0', width: '100%', height: '100%',
    pointerEvents: 'none', zIndex: '90'
  });
  snowContext = snowCanvas.getContext('2d');

  snowDriftCanvas = document.createElement('canvas');
  snowDriftCanvas.setAttribute('aria-hidden', 'true');
  Object.assign(snowDriftCanvas.style, {
    position: 'absolute', left: '0', pointerEvents: 'none', zIndex: '25'
  });
  snowDriftContext = snowDriftCanvas.getContext('2d');

  if (!snowContext || !snowDriftContext) {
    console.warn('Не удалось создать Canvas для снега');
    return;
  }

  const observer = new IntersectionObserver(entries => {
    entries.forEach(entry => {
      if (entry.isIntersecting && entry.target.isConnected) {
        visibleSnowElements.add(entry.target);
      } else {
        visibleSnowElements.delete(entry.target);
      }
    });
  });
  document.querySelectorAll(SNOW_TARGETS.join(', ')).forEach(element => observer.observe(element));

  window.addEventListener('pointermove', handleSnowPointerMove, { passive: true });
  window.addEventListener('pointerdown', handleSnowPointerDown, { passive: true });
  window.addEventListener('pointerup', handleSnowPointerUp);
  window.addEventListener('pointercancel', clearSnowPointer);
  window.addEventListener('blur', clearSnowPointer);
  document.addEventListener('pointerleave', clearSnowPointer);
  window.addEventListener('resize', resizeSnow);
  document.addEventListener('visibilitychange', syncSnowAnimation);
  reducedSnowMotion.addEventListener('change', syncSnowAnimation);
  syncSnowAnimation();
}


initSnow();
