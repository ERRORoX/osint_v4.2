/** Список инструментов GeoHunter (фото). */

export const TOOLS = [
  {
    id: 'exif',
    name: 'EXIF и местоположение',
    desc: 'Метаданные, GPS, адрес, карта',
    cat: 'Метаданные',
    color: 'var(--sky)',
  },
  {
    id: 'forensics',
    name: 'Криминалистика (ELA)',
    desc: 'Следы монтажа по уровню сжатия',
    cat: 'Анализ',
    color: 'var(--rose)',
  },
  {
    id: 'noise',
    name: 'Анализ шума',
    desc: 'Неестественные области шума',
    cat: 'Анализ',
    color: 'var(--pink)',
  },
  {
    id: 'shadows',
    name: 'Анализ теней',
    desc: 'Автоматический поиск теней и расчёт Солнца',
    cat: 'Анализ',
    color: 'var(--amber)',
  },
  {
    id: 'stego',
    name: 'LSB / стеганография',
    desc: 'Младшие биты и скрытые данные',
    cat: 'Анализ',
    color: 'var(--cyan)',
  },
  {
    id: 'faces',
    name: 'Лица',
    desc: 'Детекция лиц (OpenCV)',
    cat: 'Анализ',
    color: 'var(--emerald)',
  },
  {
    id: 'ocr',
    name: 'OCR / текст',
    desc: 'Распознавание текста на фото',
    cat: 'Текст',
    color: 'var(--cyan)',
  },
  {
    id: 'qr',
    name: 'QR и штрихкоды',
    desc: 'Ссылки и данные из кодов',
    cat: 'Текст',
    color: 'var(--violet)',
  },
  {
    id: 'reverse',
    name: 'Обратный поиск',
    desc: 'Где ещё встречается изображение',
    cat: 'Поиск',
    color: 'var(--violet)',
  },
  {
    id: 'websearch',
    name: 'Веб-поиск',
    desc: 'Запросы Google/Yandex по данным фото',
    cat: 'Поиск',
    color: 'var(--emerald)',
  },
];

export const CATEGORIES = [...new Set(TOOLS.map((t) => t.cat))];

export const OFFLINE_EP = {
  ocr: '/api/geohunter/ocr',
  qr: '/api/geohunter/qr-barcode',
  forensics: '/api/geohunter/forensics/ela',
  noise: '/api/geohunter/forensics/noise',
  shadows: '/api/geohunter/forensics/shadow-solve',
  stego: '/api/geohunter/forensics/stego',
  faces: '/api/geohunter/forensics/faces',
  reverse: '/api/geohunter/reverse-search',
  websearch: '/api/geohunter/search',
};

export const REVERSE_LABELS = {
  googleLens: 'Google Lens',
  yandexImages: 'Яндекс',
  bingVisual: 'Bing',
  tineye: 'TinEye',
  baidu: 'Baidu',
};

export const SEARCH_ENGINE_LABELS = {
  google: 'Google',
  yandex: 'Яндекс',
  duckduckgo: 'DuckDuckGo',
  bing: 'Bing',
};
