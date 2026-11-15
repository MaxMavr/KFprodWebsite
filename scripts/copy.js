const copyToClipboard = async (text) => {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch (error) {
    console.error('Ошибка копирования:', error);
    return false;
  }
};


const initCopyButtons = () => {
  const copyButtons = document.querySelectorAll('.copy-button');
  
  copyButtons.forEach((button) => {
    const textToCopy = button.dataset.copyText;
    
    if (!textToCopy) {
      console.warn('Кнопка копирования без data-copy-text:', button);
      return;
    }
    
    button.addEventListener('pointerup', async () => {
      const success = await copyToClipboard(textToCopy);
      button.dispatchEvent(new CustomEvent('copy-result', { detail: { success } }));
    });
  });
};


document.addEventListener('DOMContentLoaded', initCopyButtons);
