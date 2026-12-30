const ARTICLE_ITEM_TEMPLATE = document.getElementById('article-item-template');
const POSTER_ARTICLES_GRID = document.getElementById('poster-articles-grid');

function createArticleItem(article) {
  const item = ARTICLE_ITEM_TEMPLATE.content
    .cloneNode(true)
    .querySelector('.grid-item');

  if (article.cover) {
    item.style.backgroundImage = `url(${JSON.stringify(article.cover)})`;
  }

  item.querySelectorAll('a').forEach(link => {
    link.href = article.url;
  });
  item.querySelector('.grid-item-fill').setAttribute('aria-label', article.title);

  return item;
}

async function loadArticles() {
  try {
    const response = await fetch('/server-scripts/articles.py', { cache: 'no-cache' });
    if (!response.ok) {
      throw new Error(`Ошибка HTTP: ${response.status}`);
    }

    const articles = await response.json();
    if (articles.status !== 'ok' || !Array.isArray(articles.items)) {
      throw new Error(articles.message || 'Не удалось получить статьи');
    }

    const fragment = document.createDocumentFragment();
    articles.items
      .filter(article => Array.isArray(article.topics) && article.topics.includes('posters'))
      .forEach(article => {
        fragment.appendChild(createArticleItem(article));
      });
    POSTER_ARTICLES_GRID.replaceChildren(fragment);
  } catch (error) {
    console.error('Не удалось загрузить каталог статей:', error);
  }
}

loadArticles();
