import { esc, exifTagValue, exifToDatetimeLocal, parseGpsCoords } from './utils.js';
import { IC } from './icons.js';
import { REVERSE_LABELS, SEARCH_ENGINE_LABELS } from './tools-config.js';
import { state } from './state.js';
import { getExifMapContainerId, getShadowMapContainerId } from './map.js';

function metaBox(entries) {
  const rows = entries
    .filter(([, v]) => v != null && v !== '')
    .map(
      ([k, v]) =>
        `<div class="meta-row"><span class="meta-key">${esc(k)}</span><span class="meta-val">${esc(v)}</span></div>`
    )
    .join('');
  return rows ? `<div class="exif-meta-box">${rows}</div>` : '';
}

function linkGrid(links, labels) {
  if (!links || typeof links !== 'object') return '';
  return `<div class="reverse-grid">${Object.entries(links)
    .map(([key, url]) => {
      const label = labels[key] || key;
      return `<a class="reverse-link" href="${esc(url)}" target="_blank" rel="noopener">${IC.ext}<span>${esc(label)}</span></a>`;
    })
    .join('')}</div>`;
}

function section(title, body) {
  if (!body) return '';
  return `<div class="section-label" style="color:var(--text3);margin-top:10px">${esc(title)}</div>${body}`;
}

function exifSubBlock(title, body) {
  if (!body) return '';
  return `<div class="exif-sub-block"><p class="exif-sub-title">${esc(title)}</p>${body}</div>`;
}

function compassFromAzimuth(deg) {
  const d = ((Number(deg) % 360) + 360) % 360;
  const names = [
    'север',
    'северо-восток',
    'восток',
    'юго-восток',
    'юг',
    'юго-запад',
    'запад',
    'северо-запад',
  ];
  return names[Math.round(d / 45) % 8];
}

function renderSunBlock(sun) {
  const az = Number(sun.azimuth);
  const el = Number(sun.elevation);
  const dir = compassFromAzimuth(az);
  const validAz = Number.isFinite(az);
  const validEl = Number.isFinite(el);
  const directionIcon = validAz ? (az >= 202.5 && az < 247.5 ? '↙️' : az >= 247.5 && az < 292.5 ? '⬅️' : '🧭') : '🧭';
  return `<div class="exif-meta-box exif-intel-sun">
    <div class="meta-row"><span class="meta-key">🧭 Направление</span><span class="meta-val">${directionIcon} ${esc(dir)}</span></div>
    <div class="meta-row"><span class="meta-key">📐 Азимут</span><span class="meta-val">${validAz ? `${az.toFixed(2)}°` : '—'}</span></div>
    <div class="meta-row"><span class="meta-key">☀️ Высота солнца</span><span class="meta-val">${validEl ? `${el.toFixed(2)}°` : '—'}</span></div>
    <div class="meta-row"><span class="meta-key">🕒 Время расчёта</span><span class="meta-val">${esc(sun.dt || '—')}</span></div>
    ${validEl ? `<div class="sun-elevation-track"><span style="width:${Math.max(0, Math.min(100, (el / 90) * 100))}%"></span></div><p class="exif-file-note">Высота над горизонтом: ${el.toFixed(1)}° из 90°</p>` : ''}
  </div>`;
}

const EXIF_LABELS = {
  Make: '🏭 Производитель', Model: '📱 Модель устройства',
  DateTime: '🕒 Дата и время', DateTimeOriginal: '📸 Дата съёмки',
  DateTimeDigitized: '💾 Дата оцифровки', Orientation: '🔄 Ориентация',
  Software: '🧩 Программное обеспечение', Artist: '👤 Автор',
  Copyright: '©️ Авторские права', LensModel: '🔭 Объектив',
  ExposureTime: '⏱️ Выдержка', FNumber: '🌗 Диафрагма',
  ISO: '🎚️ ISO', ISOSpeedRatings: '🎚️ ISO', FocalLength: '🔎 Фокусное расстояние',
  Flash: '⚡ Вспышка', WhiteBalance: '⚖️ Баланс белого',
};

function prettyExifLabel(key) {
  return EXIF_LABELS[key] || `🏷️ ${String(key).replace(/([A-Z])/g, ' $1').trim()}`;
}

function orientationDescription(value) {
  const n = Number(Array.isArray(value) ? value[0] : value);
  const labels = {
    1: 'Без поворота',
    2: 'Отражение по горизонтали',
    3: 'Поворот на 180°',
    4: 'Отражение по вертикали',
    5: 'Отражение и поворот на 270°',
    6: 'Поворот на 90° по часовой стрелке',
    7: 'Отражение и поворот на 90°',
    8: 'Поворот на 270° по часовой стрелке',
  };
  return labels[n] ? `${n} — ${labels[n]}` : String(value);
}

function renderHashBlock(hashes) {
  const entries = Object.entries(hashes).filter(([, value]) => value != null && value !== '');
  if (!entries.length) return '';
  return `<div class="exif-meta-box exif-hash-list">${entries.map(([key, value]) => {
    const hash = String(value);
    return `<div class="meta-row exif-hash-row"><span class="meta-key">🔐 ${esc(key.toUpperCase())}</span><span class="meta-val exif-hash-value">${esc(hash)}</span><button type="button" class="upload-toggle" data-gh="copy-text" data-copy="${esc(hash)}" aria-label="Скопировать ${esc(key)}">⧉</button></div>`;
  }).join('')}</div>`;
}

export function getToolCardSummary(id, d) {
  if (!d || d.error) return '';
  switch (id) {
    case 'exif': {
      const c = parseGpsCoords(d.gps);
      if (c) {
        return `${c.lat.toFixed(5)}, ${c.lon.toFixed(5)}`;
      }
      return d.has_metadata === false ? 'нет метаданных' : 'нет GPS';
    }
    case 'shadows': {
      if (d.elevation == null) return '';
      const ang = `${Number(d.elevation).toFixed(1)}°`;
      const lat = d.latitude_summary;
      if (lat && !lat.startsWith('Нет')) {
        const short = lat.replace(/с\.ш\.|ю\.ш\./g, '').trim();
        return `${ang} · ${short.slice(0, 24)}`;
      }
      return ang;
    }
    case 'ocr':
      return d.fullText ? `${(d.fullText.match(/\S+/g) || []).length} слов` : d.emails?.length ? `${d.emails.length} email` : '';
    case 'qr': {
      const n = d.items?.length || d.decoded?.length || 0;
      return n ? `${n} код` : '—';
    }
    case 'forensics':
      return d.ela_image ? 'ELA' : '';
    case 'noise':
      return d.noise_image ? 'карта' : '';
    case 'stego':
      return d.verdict ? String(d.verdict).slice(0, 36) : d.chi_square_score != null ? `χ² ${d.chi_square_score}` : '';
    case 'faces':
      return d.face_count != null ? `${d.face_count} лиц` : '';
    case 'reverse':
      return d.mode === 'url' ? 'URL' : d.uploadPages ? 'загрузка' : '';
    case 'websearch': {
      const n = (d.results || []).length;
      return n ? `${n} запр.` : '';
    }
    default:
      return '';
  }
}

const ADDR_FIELDS = [
  ['road', '🛣️ Улица'], ['house_number', '🏠 Дом'], ['suburb', '📍 Район'],
  ['city_district', '🏘️ Городской район'], ['city', '🏙️ Город'], ['town', '🏙️ Город'],
  ['village', '🏡 Населённый пункт'], ['state', '🗺️ Регион'], ['country', '🌍 Страна'],
  ['postcode', '📮 Индекс'],
];

function formatAddressRows(addr) {
  if (!addr || typeof addr !== 'object') return '';
  const seen = new Set();
  const rows = ADDR_FIELDS.map(([key, label]) => {
    const value = addr[key];
    if (!value || seen.has(String(value))) return '';
    seen.add(String(value));
    return `<div class="geo-address-field"><dt>${esc(label)}</dt><dd>${esc(value)}</dd></div>`;
  }).filter(Boolean).join('');
  return rows ? `<dl class="geo-address-grid">${rows}</dl>` : '';
}

function renderLocationMapBlock(gps) {
  const coords = parseGpsCoords(gps);
  if (!coords) return '';
  const { lat, lon } = coords;
  const lat6 = lat.toFixed(6);
  const lon6 = lon.toFixed(6);
  const mapId = getExifMapContainerId();
  const gMaps = gps.googleMapsUrl || `https://www.google.com/maps?q=${lat},${lon}`;
  const yMaps = gps.yandexMapsUrl || `https://yandex.ru/maps/?pt=${lon},${lat}&z=15&l=map`;
  const osm = gps.openStreetMapUrl || `https://www.openstreetmap.org/?mlat=${lat}&mlon=${lon}#map=15/${lat}/${lon}`;
  return `<div class="gps-box gps-box-map-slot geo-location-map-card">
    <div class="geo-location-map-heading"><span class="gps-coord-key">🛰️ GEOINT / WGS84</span><span class="geo-location-map-status">📡 GPS координаты</span></div>
    <div class="gps-map photo-cyber-map photo-map--exif" aria-label="Карта местоположения"><div id="${mapId}" class="photo-leaflet-root"></div></div>
    <div class="geo-map-toolbar">
      <span class="gps-coord-val">${lat6}, ${lon6}</span>
      <button type="button" class="upload-toggle" data-gh="copy-text" data-copy="${lat6}, ${lon6}">Копировать</button>
      <button type="button" class="upload-toggle" data-gh="open-full-map" data-lat="${lat}" data-lon="${lon}">На весь экран</button>
    </div>
    <div class="gps-links geo-map-links">
      <a href="${esc(gMaps)}" target="_blank" rel="noopener">${IC.ext} Google Maps</a>
      <a href="${esc(yMaps)}" target="_blank" rel="noopener">${IC.ext} Яндекс</a>
      <a href="${esc(osm)}" target="_blank" rel="noopener">${IC.ext} OpenStreetMap</a>
    </div>
  </div>`;
}

function renderLocationAddressCol(gps) {
  const coords = parseGpsCoords(gps);
  const addr = gps?.address || {};
  const fullAddress = gps?.display_name || gps?.offline_location || '';
  const hasAddr = !!(fullAddress || Object.values(addr).some(Boolean));
  const source = gps?.source || gps?.geocoder || '';
  const sourceLabel = /nominatim|openstreetmap|osm/i.test(String(source)) ? 'OpenStreetMap / Nominatim' :
    source ? String(source) : 'Обратное геокодирование';
  const status = coords ? 'Координаты получены' : 'Координаты отсутствуют';
  const addressRows = formatAddressRows(addr);
  const lat = coords?.lat;
  const lon = coords?.lon;
  const links = coords ? `<div class="geo-address-actions">
    <button type="button" class="upload-toggle" data-gh="copy-text" data-copy="${lat.toFixed(6)}, ${lon.toFixed(6)}">Копировать координаты</button>
    <button type="button" class="upload-toggle" data-gh="copy-address">Копировать адрес</button>
  </div>` : '';
  if (!hasAddr && !coords) {
    const hint = gps?.note ? esc(String(gps.note)) : 'В EXIF не обнаружены GPS-координаты';
    return `<div class="no-gps">${IC.info}<span>${hint}</span></div>`;
  }
  return `<section class="gps-box gps-box--col geo-address-card">
    <div class="geo-address-card-head">
      <div><p class="gps-address-title">🌐 Определённое местоположение</p><span class="geo-address-source">🔎 Источник: ${esc(sourceLabel)}</span></div>
      <span class="geo-address-state">${status}</span>
    </div>
    ${fullAddress ? `<div class="geo-address-primary"><span class="geo-address-primary-label">📍 Полный адрес</span><span>${esc(fullAddress)}</span><button type="button" class="upload-toggle geo-copy-full-address" data-gh="copy-text" data-copy="${esc(fullAddress)}" aria-label="Скопировать полный адрес">⧉ Копировать</button></div>` : ''}
    ${addressRows || (!fullAddress ? '<p class="gps-geocode-miss">Адрес не получен. Доступны только координаты.</p>' : '')}
    ${gps?.note ? `<p class="gps-geocode-miss">${esc(String(gps.note))}</p>` : ''}
    ${links}
  </section>`;
}

function renderExifMetadataCol(d) {
  let html = '';
  if (d.sun && !d.sun.error) {
    html += exifSubBlock('☀️ Анализ положения солнца', renderSunBlock(d.sun));
  } else if (d.sun?.error) {
    html += `<p class="exif-file-note">${esc(d.sun.error)}</p>`;
  }
  if (d.camera && Object.keys(d.camera).length) {
    html += exifSubBlock('📷 Устройство и камера', metaBox(Object.entries(d.camera).map(([k, v]) => [prettyExifLabel(k), v])));
  }
  if (d.dates && Object.keys(d.dates).length) {
    html += exifSubBlock('🕒 Временные метки', metaBox(Object.entries(d.dates).map(([k, v]) => [prettyExifLabel(k), v])));
  }
  if (d.software && Object.keys(d.software).length) {
    html += exifSubBlock('🧩 Программное обеспечение и авторство', metaBox(Object.entries(d.software).map(([k, v]) => [prettyExifLabel(k), v])));
  }
  if (d.shooting && Object.keys(d.shooting).length) {
    html += exifSubBlock(
      '🎛️ Параметры съёмки',
      metaBox(Object.entries(d.shooting).map(([k, v]) => [prettyExifLabel(k), k === 'Orientation' ? orientationDescription(v) : Array.isArray(v) ? v.join('/') : String(v)]))
    );
  }
  if (d.hashes && typeof d.hashes === 'object') {
    html += exifSubBlock('🔐 Цифровые отпечатки файла', renderHashBlock(d.hashes));
  }
  if (d.exiftool_tag_count) {
    html += `<p class="exif-file-note">ExifTool: ${d.exiftool_tag_count} тегов</p>`;
  }
  if (d.exiftool?.error) {
    html += `<p class="exif-file-note" style="color:var(--amber)">${esc(d.exiftool.error)}</p>`;
  }
  const tags = renderExifTagsList();
  if (tags) html += exifSubBlock('ExifTool — все теги', tags);
  return html || `<p style="color:var(--text4)">Нет дополнительных метаданных</p>`;
}

function renderLocationSection(d) {
  const gps = d.gps || {};
  const hasGps = !!parseGpsCoords(gps);
  const mapBlock = hasGps
    ? renderLocationMapBlock(gps)
    : gps?.note
      ? `<p class="exif-file-note location-no-gps">${esc(String(gps.note))}</p>`
      : `<p class="exif-file-note location-no-gps">Нет координат для карты — нужны GPSLatitude/GPSLongitude в EXIF.</p>`;
  return `<div class="location-section">
    <div class="section-label location-section-title">Местоположение</div>
    ${mapBlock}
    <div class="exif-side-by-side location-split">
      <div class="exif-col location-col-address">${renderLocationAddressCol(gps)}</div>
      <div class="exif-col location-col-meta">${renderExifMetadataCol(d)}</div>
    </div>
  </div>`;
}

function renderExifTagsList() {
  if (!state.exifShowAllTags) return '';
  if (state.exiftoolFullLoading) {
    return `<p style="color:var(--text4);font-size:11px;margin-top:8px">Загрузка тегов ExifTool…</p>`;
  }
  if (state.exiftoolFullErr) {
    return `<p class="error-text">${esc(state.exiftoolFullErr)}</p>`;
  }
  const rec = state.exiftoolFull;
  if (!rec || typeof rec !== 'object') {
    return `<p style="color:var(--text4);font-size:11px;margin-top:8px">Включите «Все теги» (нужен ExifTool в системе).</p>`;
  }
  const q = (state.exiftoolFullQuery || '').trim().toLowerCase();
  const entries = Object.entries(rec).filter(([k, v]) => {
    if (!q) return true;
    return `${k} ${exifTagValue(v)}`.toLowerCase().includes(q);
  });
  const shown = entries.slice(0, 400);
  const rows = shown
    .map(
      ([k, v]) =>
        `<div class="exiftool-row"><span class="exiftool-k">${esc(k)}</span><span class="exiftool-v">${esc(exifTagValue(v))}</span></div>`
    )
    .join('');
  return `
    <div class="exiftool-search">
      <input type="search" class="exiftool-search-input" placeholder="Фильтр тегов…" value="${esc(state.exiftoolFullQuery)}" data-gh="exif-filter"/>
      <span class="exiftool-search-meta">${shown.length}/${entries.length}</span>
    </div>
    <div class="exiftool-list scroll-y">${rows || '<p style="color:var(--text4)">Нет совпадений</p>'}</div>
    ${entries.length > 400 ? `<p class="exif-file-note">Показаны первые 400 из ${entries.length} тегов.</p>` : ''}`;
}

function renderExif(d) {
  if (d.error) return `<p class="error-text">${esc(d.error)}</p>`;

  let html = `<div class="tag-list exif-toolbar" style="margin-bottom:10px">
    <button type="button" class="upload-toggle ${state.exifAdvanced ? 'active' : ''}" data-gh="toggle-exiftool">ExifTool</button>
    <button type="button" class="upload-toggle ${state.exifShowAllTags ? 'active' : ''}" data-gh="toggle-exif-tags">Все теги</button>
    <button type="button" class="upload-toggle" data-gh="strip-exif">Удалить метаданные</button>
  </div>`;

  if (d.has_metadata === false && !d.gps) {
    html += `<p style="color:var(--text4);margin-top:8px">В файле не обнаружено EXIF/GPS. Загрузите оригинал с камеры или включите ExifTool.</p>`;
  }

  if (Array.isArray(d.privacy) && d.privacy.length) {
    html += section(
      'Приватность',
      `<div class="tag-list">${d.privacy.map((x) => `<span class="tag" style="border-color:rgba(239,68,68,0.2);color:var(--red)">${esc(x)}</span>`).join('')}</div>`
    );
  }

  html += renderLocationSection(d);

  return html;
}

function renderOcr(d) {
  if (d.error) return `<p class="error-text">${esc(d.error)}</p>`;
  if (d.hint && !d.fullText) return `<p class="exif-file-note">${esc(d.hint)}</p>`;
  if (!d.fullText && !d.emails?.length && !d.phones?.length && !d.urls?.length) {
    return `<p style="color:var(--text4)">Текст не найден. Установите tesseract-ocr-rus.</p>`;
  }
  let html = '';
  if (d.fullText) {
    html += `<div class="text-box"><div class="tb-label">Текст</div><div class="tb-text scroll-y" style="max-height:120px">${esc(d.fullText)}</div></div>`;
  }
  const tags = [
    ['Email', d.emails],
    ['Телефоны', d.phones],
    ['URL', d.urls],
  ];
  for (const [label, arr] of tags) {
    if (arr?.length) {
      html += section(label, `<div class="tag-list">${arr.map((t) => `<span class="tag">${esc(t)}</span>`).join('')}</div>`);
    }
  }
  return html;
}

function renderQr(d) {
  if (d.error) return `<p class="error-text">${esc(d.error)}</p>`;
  const items = d.items?.length ? d.items : (d.decoded || []).map((s) => ({ type: 'code', data: s }));
  if (!items.length) return `<p style="color:var(--text4)">Коды не найдены</p>`;
  return metaBox(items.map((it) => [it.type || 'QR', it.data || it]));
}

function renderImageTool(d, key, label) {
  if (d.error) return `<p class="error-text">${esc(d.error)}</p>`;
  const src = d[key];
  if (!src) return `<p style="color:var(--text4)">Нет данных</p>`;
  return `<div class="ela-img-wrap" style="margin-top:12px;border-radius:10px;overflow:hidden;border:1px solid var(--border)">
    <img src="${src}" alt="${esc(label)}" style="width:100%;display:block;cursor:zoom-in" data-gh="zoom-img"/>
    ${d.note ? `<p class="exif-file-note">${esc(d.note)}</p>` : ''}
  </div>`;
}

function renderStego(d) {
  if (d.error) return `<p class="error-text">${esc(d.error)}</p>`;
  let html = '';
  if (d.verdict) {
    html += metaBox([
      ['Вердикт', d.verdict],
      ['Энтропия LSB', d.lsb_entropy != null ? String(d.lsb_entropy) : '—'],
      ['Доля единиц', d.lsb_ones_ratio != null ? String(d.lsb_ones_ratio) : '—'],
      ['χ² (LSB)', d.chi_square_score != null ? String(d.chi_square_score) : '—'],
    ]);
  }
  if (d.hidden_text_preview) {
    html += section('Фрагмент из LSB', `<pre class="stego-preview">${esc(d.hidden_text_preview)}</pre>`);
  }
  if (d.lsb_image) {
    html += renderImageTool({ ...d, note: d.note }, 'lsb_image', 'LSB');
  }
  return html || `<p style="color:var(--text4)">Нет данных</p>`;
}

function renderFaces(d) {
  if (d.error) return `<p class="error-text">${esc(d.error)}</p>`;
  const n = d.face_count != null ? String(d.face_count) : '—';
  let html = metaBox([['Найдено', n]]);
  if (d.annotated_image && d.face_count > 0) {
    html += renderImageTool({ ...d, note: '' }, 'annotated_image', 'Лица');
  } else if (!d.face_count) {
    html += `<p class="exif-file-note">${esc(d.note || '')}</p>`;
  }
  return html;
}

function renderShadows(d) {
  const h = Number(state.shadowParams.objectHeight) || 1;
  const l = Number(state.shadowParams.shadowLength) || 1.5;
  const dates = state.results.exif?.dates || {};
  const dtRaw =
    state.shadowDate ||
    dates.DateTimeOriginal ||
    dates.DateTime ||
    dates.DateTimeDigitized ||
    '';
  const dtLocal = exifToDatetimeLocal(dtRaw);
  const angle = d.elevation != null ? Number(d.elevation) : Math.atan2(h, l) * 180 / Math.PI;
  const angleText = Number.isFinite(angle) ? angle.toFixed(1) : '—';
  const shadowPx = Math.min(190, Math.max(28, 55 / Math.max(Math.tan(angle * Math.PI / 180), 0.08)));
  const shadowEnd = 70 + shadowPx;
  const exifSun = state.results.exif?.sun;
  const exifElevation = exifSun && !exifSun.error && exifSun.elevation != null
    ? Number(exifSun.elevation) : null;
  const diff = exifElevation != null && Number.isFinite(angle)
    ? Math.abs(exifElevation - angle) : null;
  const consistency = diff == null ? null : diff <= 3
    ? { label: 'Хорошее совпадение', tone: 'good', detail: 'Расчётный угол близок к высоте солнца по EXIF.' }
    : diff <= 8
      ? { label: 'Частичное совпадение', tone: 'warn', detail: 'Есть заметное отклонение. Проверьте размеры тени, дату и часовой пояс.' }
      : { label: 'Заметное расхождение', tone: 'bad', detail: 'Углы существенно различаются. Это повод перепроверить исходные данные, но не доказательство монтажа.' };

  let html = '';
  if (d.error) html += `<p class="error-text">${esc(d.error)}</p>`;

  html += `<div class="shadow-compact exif-meta-box">
    <div class="shadow-section-heading"><span>📐 Геометрия тени</span><span class="shadow-method-tag">atan(H / L)</span></div>
    <div class="shadow-inputs-row">
      <label class="shadow-field"><span>Объект, м</span>
        <input type="number" step="0.1" min="0.1" class="url-input shadow-input" value="${h}" data-shadow-param="h"/></label>
      <label class="shadow-field"><span>Тень, м</span>
        <input type="number" step="0.1" min="0.1" class="url-input shadow-input" value="${l}" data-shadow-param="l"/></label>
      <label class="shadow-field"><span>Дата съёмки</span>
        <input type="datetime-local" class="url-input shadow-input" value="${esc(dtLocal)}" data-shadow-param="dt"/></label>
    </div>
    <div class="shadow-diagram-wrap">
      <svg class="shadow-diagram" viewBox="0 0 320 150" role="img" aria-label="Схема объекта и отбрасываемой тени">
        <defs><marker id="shadow-arrow" markerWidth="6" markerHeight="6" refX="5" refY="3" orient="auto"><path d="M0 0 L6 3 L0 6" fill="#f59e0b"/></marker></defs>
        <line x1="22" y1="112" x2="300" y2="112" class="shadow-ground"/>
        <rect x="62" y="57" width="16" height="55" rx="2" class="shadow-object"/>
        <line x1="70" y1="112" x2="${shadowEnd.toFixed(1)}" y2="112" class="shadow-cast"/>
        <line x1="${shadowEnd.toFixed(1)}" y1="112" x2="70" y2="57" class="shadow-sun-ray" marker-end="url(#shadow-arrow)"/>
        <path d="M96 112 A26 26 0 0 0 ${(70 + 26 * Math.cos(angle * Math.PI / 180)).toFixed(1)} ${(112 - 26 * Math.sin(angle * Math.PI / 180)).toFixed(1)}" class="shadow-angle-arc"/>
        <text x="24" y="48" class="shadow-diagram-label">H = ${h} м</text>
        <text x="${Math.min(shadowEnd, 218).toFixed(1)}" y="132" text-anchor="middle" class="shadow-diagram-label">L = ${l} м</text>
        <text x="112" y="91" class="shadow-diagram-angle">${angleText}°</text>
        <text x="238" y="28" class="shadow-diagram-note">Солнце</text>
      </svg>
      <div class="shadow-angle-result"><strong>${angleText}°</strong><span>расчётная высота солнца над горизонтом</span></div>
    </div>
    <div class="shadow-metric-grid">
      <div class="shadow-metric"><span>Отношение L / H</span><strong>${(l / h).toFixed(2)}</strong></div>
      <div class="shadow-metric"><span>Возможные широты</span><strong>${esc(d.latitude_summary || '—')}</strong></div>
      <div class="shadow-metric"><span>Точки совпадения</span><strong>${Number(d.match_points || 0)}</strong></div>
    </div>`;

  if (consistency) {
    html += `<div class="shadow-consistency shadow-consistency--${consistency.tone}">
      <div class="shadow-consistency-head"><strong>🧭 Сопоставление с EXIF</strong><span>${esc(consistency.label)}</span></div>
      <div class="shadow-compare-values"><span>По тени: <b>${angleText}°</b></span><span>По EXIF: <b>${exifElevation.toFixed(1)}°</b></span><span>Δ <b>${diff.toFixed(1)}°</b></span></div>
      <p>${esc(consistency.detail)}</p>
    </div>`;
  } else {
    html += `<p class="exif-file-note">Для сравнения с EXIF нужны GPS-координаты и дата съёмки в метаданных.</p>`;
  }
  if (d.locus_quality) {
    html += `<p class="shadow-quality-note">🌐 Географический расчёт: ${esc(d.locus_quality)}. Линия показывает приблизительные совпадения при допуске ±${Number(d.tolerance_deg || 3).toFixed(1)}°.</p>`;
  }
  html += `<p class="shadow-caveat">Важно: расчёт предполагает ровную поверхность и вертикальный объект. Перспектива, неровный грунт, неточное измерение края тени и часовой пояс влияют на результат. Расхождение не доказывает редактирование снимка.</p></div>`;

  if (d.geojson) {
    const mapId = getShadowMapContainerId();
    html += `<button type="button" class="btn btn-sm shadow-map-toggle" data-gh="shadow-map-toggle">${state.shadowMapOpen ? 'Скрыть карту' : 'Показать линию возможных широт на карте'}</button>`;
    if (state.shadowMapOpen) {
      html += `<div id="${mapId}" class="gps-map shadow-locus-map shadow-locus-map--compact"></div>`;
    }
  }
  return html;
}

function renderReverse(d) {
  if (d.error) return `<p class="error-text">${esc(d.error)}</p>`;
  let html = '';
  if (d.note) html += `<p class="exif-file-note">${esc(d.note)}</p>`;
  if (d.mode === 'url' && d.links) {
    html += linkGrid(d.links, REVERSE_LABELS);
  } else if (d.uploadPages) {
    html += section('Загрузить файл вручную', linkGrid(d.uploadPages, REVERSE_LABELS));
  }
  if (!state.imgUrl && state.imgB64) {
    html += `<p class="exif-file-note" style="margin-top:8px">Укажите публичный URL изображения в форме загрузки — появятся ссылки «по URL».</p>`;
  }
  return html || `<p style="color:var(--text4)">Нет ссылок</p>`;
}

function renderWebSearch(d) {
  if (d.error) return `<p class="error-text">${esc(d.error)}</p>`;
  const results = d.results || state.searchResults || [];
  if (!results.length) {
    return `<p style="color:var(--text4)">Нет запросов. Дождитесь EXIF/OCR или перезапустите инструмент.</p>`;
  }
  return results
    .map((block) => {
      const q = block.query || '';
      return `<div style="margin-bottom:12px">
        <div class="section-label" style="color:var(--text3)">${esc(q)}</div>
        ${linkGrid(block.links, SEARCH_ENGINE_LABELS)}
      </div>`;
    })
    .join('');
}

export function renderToolContent(id, d) {
  let inner;
  switch (id) {
    case 'exif':
      inner = renderExif(d);
      break;
    case 'ocr':
      inner = renderOcr(d);
      break;
    case 'qr':
      inner = renderQr(d);
      break;
    case 'forensics':
      inner = renderImageTool(d, 'ela_image', 'ELA');
      break;
    case 'noise':
      inner = renderImageTool(d, 'noise_image', 'Noise');
      break;
    case 'shadows':
      inner = renderShadows(d);
      break;
    case 'stego':
      inner = renderStego(d);
      break;
    case 'faces':
      inner = renderFaces(d);
      break;
    case 'reverse':
      inner = renderReverse(d);
      break;
    case 'websearch':
      inner = renderWebSearch(d);
      break;
    default:
      inner = `<pre style="font-size:11px;color:var(--text2);overflow:auto">${esc(JSON.stringify(d, null, 2))}</pre>`;
  }
  return `<div class="tool-content" style="margin-top:0">${inner}</div>`;
}
