async function loadRelatedArticle() {
  const card = document.querySelector('div.related-page');
  if (!card) return;

  try {
    const response = await fetch('/server-scripts/articles.py', { cache: 'no-cache' });
    if (!response.ok) {
      throw new Error(`Ошибка HTTP: ${response.status}`);
    }

    const articles = await response.json();
    if (articles.status !== 'ok' || !Array.isArray(articles.items)) {
      throw new Error(articles.message || 'Не удалось получить статьи');
    }

    const currentPath = location.pathname.replace(/\/index\.html$/, '/').replace(/\/+$/, '') + '/';
    const currentArticle = articles.items.find(article => article.url === currentPath);
    if (!currentArticle || !Array.isArray(currentArticle.topics)) return;

    const relatedArticles = articles.items.filter(article =>
      Array.isArray(article.topics) && article.topics.some(topic => currentArticle.topics.includes(topic))
    );
    const currentIndex = relatedArticles.indexOf(currentArticle);
    if (currentIndex === -1) return;
    if (relatedArticles.length < 2) {
      card.remove();
      return;
    }

    const nextArticle = relatedArticles[(currentIndex + 1) % relatedArticles.length];
    card.style.backgroundImage = nextArticle.cover ? `url(${JSON.stringify(nextArticle.cover)})` : '';
    card.querySelectorAll('a').forEach(link => {
      link.href = nextArticle.url;
      link.setAttribute('aria-label', nextArticle.title);
    });
  } catch (error) {
    console.error('Не удалось загрузить следующую статью:', error);
  }
}

loadRelatedArticle();
