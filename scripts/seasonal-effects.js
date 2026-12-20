const SEASONAL_EFFECTS = [
  { enabled: true, src: './seasonal-effects/snow.js' },
];


function initSeasonalEffects() {
  SEASONAL_EFFECTS.forEach((effect) => {
    if (!effect.enabled) return;

    import(effect.src).catch((error) => {
      console.error(`Не удалось загрузить сезонный эффект: ${effect.src}`, error);
    });
  });
}


initSeasonalEffects();
