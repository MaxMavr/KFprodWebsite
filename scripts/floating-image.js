const IMAGE_DURATION = 60000;
const IMAGE_DURATION_STEP = 6000;
const IMAGE_DURATION_VARIANTS = 5;
const IMAGE_KEYFRAME_STEPS = 60;
const IMAGE_DRIFT = { x: 8, y: 6, depth: 18 };
const IMAGE_TILT = { x: 5, y: 9, z: 4 };
const IMAGE_MOUSE_RADIUS = 480;
const IMAGE_MOUSE_DISTANCE = 14;
const IMAGE_MOUSE_DURATION = 1200;

const floatingImageScenes = new Map();
const reducedImageMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
const floatingImagePointer = { x: 0, y: 0 };

let floatingImagePointerFrame = null;


function positionFloatingImage(image, index, count) {
  const position = count === 1 ? 0.5 : index / (count - 1);
  const imageStyle = getComputedStyle(image);
  const angleValue = imageStyle.getPropertyValue('--image-angle').trim();
  const baseAngle = angleValue ? Number(angleValue) : -16 + position * 32;

  // Keep values from the markup; calculate only missing positions and angles.
  if (!imageStyle.getPropertyValue('--image-x').trim()) {
    image.style.setProperty('--image-x', `${18 + position * 64}%`);
  }
  if (!imageStyle.getPropertyValue('--image-y').trim()) {
    image.style.setProperty('--image-y', `${64 - Math.sin(position * Math.PI) * 8}%`);
  }
  if (!angleValue) {
    image.style.setProperty('--image-angle', baseAngle);
  }

  return baseAngle;
}

function createFloatingImageKeyframes(baseAngle, index, count) {
  const phase = (index * Math.PI * 2) / count;
  const keyframes = [];

  for (let step = 0; step <= IMAGE_KEYFRAME_STEPS; step++) {
    const time = (step / IMAGE_KEYFRAME_STEPS) * Math.PI * 2;
    const sine = Math.sin(time + phase);
    const cosine = Math.cos(time + phase);
    const x = sine * IMAGE_DRIFT.x;
    const y = cosine * IMAGE_DRIFT.y;
    const depth = sine * IMAGE_DRIFT.depth;
    const tiltX = sine * IMAGE_TILT.x;
    const tiltY = cosine * IMAGE_TILT.y;
    const angle = baseAngle + sine * IMAGE_TILT.z;

    keyframes.push({
      transform: `translate(-50%, -50%) translate3d(${x}%, ${y}%, ${depth}px)
        rotateX(${tiltX}deg) rotateY(${tiltY}deg) rotateZ(${angle}deg)`
    });
  }

  return keyframes;
}

function updateFloatingImagePointer() {
  floatingImagePointerFrame = null;

  if (document.hidden || reducedImageMotion.matches) return;

  const offsets = [];

  floatingImageScenes.forEach(scene => {
    if (!scene.visible) return;

    scene.images.forEach(image => {
      const rect = image.getBoundingClientRect();
      const translate = getComputedStyle(image).translate.split(/\s+/);

      const dx = rect.left + rect.width / 2 - (parseFloat(translate[0]) || 0) - floatingImagePointer.x;
      const dy = rect.top + rect.height / 2 - (parseFloat(translate[1]) || 0) - floatingImagePointer.y;
      const distance = Math.hypot(dx, dy);
      const proximity = Math.max(0, 1 - distance / IMAGE_MOUSE_RADIUS);
      const strength = proximity * proximity * IMAGE_MOUSE_DISTANCE;

      offsets.push({
        image,
        x: (distance ? dx / distance : 1) * strength,
        y: (distance ? dy / distance : 0) * strength
      });
    });
  });

  offsets.forEach(({ image, x, y }) => {
    image.style.translate = `${x}px ${y}px`;
  });
}

function handleFloatingImagePointerMove(event) {
  if (event.pointerType !== 'mouse' || document.hidden || reducedImageMotion.matches) return;

  floatingImagePointer.x = event.clientX;
  floatingImagePointer.y = event.clientY;

  if (floatingImagePointerFrame === null) {
    floatingImagePointerFrame = requestAnimationFrame(updateFloatingImagePointer);
  }
}

function resetFloatingImagePointer() {
  if (floatingImagePointerFrame !== null) {
    cancelAnimationFrame(floatingImagePointerFrame);
    floatingImagePointerFrame = null;
  }

  floatingImageScenes.forEach(scene => {
    scene.images.forEach(image => {
      image.style.translate = '0px 0px';
    });
  });
}

function updateFloatingImages() {
  if (document.hidden || reducedImageMotion.matches) {
    resetFloatingImagePointer();
  }

  floatingImageScenes.forEach(scene => {
    const shouldPlay = scene.visible && !document.hidden && !reducedImageMotion.matches;

    scene.images.forEach(image => {
      image.style.transition = shouldPlay ? `translate ${IMAGE_MOUSE_DURATION}ms ease-out` : 'none';

      if (!shouldPlay) {
        image.style.translate = '0px 0px';
      }
    });

    scene.animations.forEach(animation => {
      if (shouldPlay) {
        animation.play();
      } else {
        animation.pause();
      }
    });
  });
}

function initFloatingImages() {
  const tiles = document.querySelectorAll('.floating-images');
  const canAnimate = Boolean(Element.prototype.animate);

  if (!tiles.length) return;

  tiles.forEach(tile => {
    const images = tile.querySelectorAll('.floating-image-scene > .floating-image');
    const animations = [];

    images.forEach((image, index) => {
      const baseAngle = positionFloatingImage(image, index, images.length);

      if (!canAnimate) return;

      const keyframes = createFloatingImageKeyframes(baseAngle, index, images.length);
      const animation = image.animate(keyframes, {
        duration: IMAGE_DURATION + (index % IMAGE_DURATION_VARIANTS) * IMAGE_DURATION_STEP,
        iterations: Infinity,
        easing: 'linear'
      });

      animation.pause();
      animations.push(animation);
    });

    floatingImageScenes.set(tile, { images, animations, visible: true });
  });

  if (!canAnimate) return;

  if ('IntersectionObserver' in window) {
    const observer = new IntersectionObserver(entries => {
      entries.forEach(entry => {
        const scene = floatingImageScenes.get(entry.target);
        scene.visible = entry.isIntersecting;
      });
      updateFloatingImages();
    });

    tiles.forEach(tile => observer.observe(tile));
  }

  document.addEventListener('visibilitychange', updateFloatingImages);
  reducedImageMotion.addEventListener('change', updateFloatingImages);
  window.addEventListener('pointermove', handleFloatingImagePointerMove, { passive: true });
  document.addEventListener('pointerleave', resetFloatingImagePointer);
  window.addEventListener('blur', resetFloatingImagePointer);
  window.addEventListener('scroll', resetFloatingImagePointer, { passive: true });
  window.addEventListener('resize', resetFloatingImagePointer);
  updateFloatingImages();
}


if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', initFloatingImages, { once: true });
} else {
  initFloatingImages();
}
