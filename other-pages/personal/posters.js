async function loadPosters() {
  const images = document.querySelectorAll('#latest-posters > img');
  if (!images.length) return;

  try {
    const response = await fetch('/server-scripts/posters.py', { cache: 'no-cache' });
    if (!response.ok) {
      throw new Error(`Ошибка HTTP: ${response.status}`);
    }

    const data = await response.json();
    if (!Array.isArray(data.posters)) {
      throw new Error(data.error || 'Не удалось получить постеры');
    }

    const posters = data.posters.filter(poster => poster.type === 'image').slice(0, images.length);
    images.forEach((image, index) => {
      const poster = posters[index];
      image.style.display = poster ? '' : 'none';
      if (!poster) return;

      image.onload = () => {
        image.width = image.naturalWidth;
        image.height = image.naturalHeight;
      };
      image.alt = poster.title;
      image.src = poster.src;
    });
  } catch (error) {
    console.error('Не удалось загрузить последние постеры:', error);
  }
}

loadPosters();
