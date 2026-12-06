/**
 * GeoHunter — точка входа раздела «Фото» (ES modules).
 */
import { API } from './modules/api.js';
import { state, resetAnalysis, hasImg } from './modules/state.js';
import {
  closeFullscreenMap,
  destroyPhotoMaps,
  openFullscreenMap,
  initPhotoCyberMaps,
} from './modules/map.js';
import {
  setRender,
  rerunTool,
  runExif,
  loadExiftoolFull,
  runAllTools,
} from './modules/tool-runners.js';
import { renderAll, scheduleRender } from './modules/ui-render.js';
import { isHttpUrl } from './modules/utils.js';

setRender(scheduleRender);

async function inspectUploadedFile(file) {
  const bytes = new Uint8Array(await file.arrayBuffer());
  const starts = (...values) => values.every((v, i) => bytes[i] === v);
  const ascii = (start, length) => String.fromCharCode(...bytes.slice(start, start + length));
  let format = 'Не определён';
  if (starts(0xff, 0xd8, 0xff)) format = 'JPEG';
  else if (starts(0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a)) format = 'PNG';
  else if (ascii(0, 4) === 'RIFF' && ascii(8, 4) === 'WEBP') format = 'WebP';
  else if (ascii(4, 4) === 'ftyp') format = 'HEIF/HEIC или MP4-контейнер';
  const latin = new TextDecoder('latin1').decode(bytes.subarray(0, Math.min(bytes.length, 2 * 1024 * 1024)));
  const exifMarker = format === 'JPEG' ? latin.includes('Exif' + String.fromCharCode(0, 0))
    : format === 'PNG' ? latin.includes('eXIf')
    : format === 'WebP' ? latin.includes('EXIF') : false;
  let width = null, height = null;
  try {
    const bitmap = await createImageBitmap(file);
    width = bitmap.width;
    height = bitmap.height;
    bitmap.close?.();
  } catch (_) {}
  return {
    name: file.name || 'Без имени',
    declaredMime: file.type || 'не указан браузером',
    detectedFormat: format,
    sizeBytes: file.size,
    sizeLabel: file.size >= 1048576
      ? (file.size / 1048576).toFixed(2) + ' МБ'
      : (file.size / 1024).toFixed(1) + ' КБ',
    lastModified: file.lastModified ? new Date(file.lastModified).toLocaleString() : 'не указано',
    width, height, exifMarker,
    exifMarkerLabel: exifMarker ? 'сигнатура EXIF найдена в исходных байтах' : 'сигнатура EXIF не найдена быстрым сканированием',
  };
}

function onFile(file) {
  if (!file) return;
  state.uploadFileName = file.name;
  state.uploadDiagnostics = {
    name: file.name || 'Без имени',
    declaredMime: file.type || 'не указан браузером',
    detectedFormat: 'Проверка…',
    sizeBytes: file.size,
    sizeLabel: (file.size / 1024).toFixed(1) + ' КБ',
    width: null, height: null, exifMarker: null,
    exifMarkerLabel: 'Проверка исходного файла…',
  };
  void inspectUploadedFile(file).then((info) => {
    state.uploadDiagnostics = info;
    renderAll();
  }).catch((error) => {
    state.uploadDiagnostics.exifMarkerLabel = 'Не удалось прочитать файл: ' + (error.message || error);
    renderAll();
  });
  const reader = new FileReader();
  reader.onload = (e) => {
    state.imgSrc = e.target.result;
    state.imgB64 = e.target.result.split(',')[1];
    state.imgUrl = '';
    state.urlMode = false;
    resetAnalysis();
    renderAll();

    // Отправляем на сервер исходные байты выбранного файла без Canvas/сжатия.
    void runAllTools();
  };
  reader.onerror = () => {
    state.uploadDiagnostics.exifMarkerLabel = 'Ошибка чтения исходного файла браузером';
    renderAll();
  };
  reader.readAsDataURL(file);
}

function loadFromUrl() {
  const input = document.getElementById('imageUrlInput');
  const url = (input?.value || '').trim();
  if (!isHttpUrl(url)) {
    alert('Укажите корректный http(s) URL изображения');
    return;
  }
  state.imgUrl = url;
  state.imgSrc = url;
  state.imgB64 = null;
  state.urlMode = true;
  state.uploadFileName = null;
  resetAnalysis();
  renderAll();
  // URL selection only prepares the image; each analysis is user-triggered.
}

function clearAll() {
  state.imgSrc = null;
  state.imgB64 = null;
  state.imgUrl = '';
  state.uploadFileName = null;
  state.urlMode = false;
  resetAnalysis();
  destroyPhotoMaps();
  const urlInput = document.getElementById('imageUrlInput');
  if (urlInput) urlInput.value = '';
  renderAll();
}

async function downloadCleanImage() {
  if (!state.imgB64) {
    alert('Нужен загруженный файл (не URL).');
    return;
  }
  try {
    const r = await fetch(`${API}/api/geohunter/exif/strip`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ imageBase64: state.imgB64 }),
    });
    if (!r.ok) {
      const j = await r.json().catch(() => ({}));
      throw new Error(j.error || 'Ошибка');
    }
    const blob = await r.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = blob.type === 'image/jpeg' ? 'clean.jpg' : 'clean.png';
    a.click();
    URL.revokeObjectURL(url);
  } catch (e) {
    alert('Не удалось удалить метаданные: ' + (e.message || e));
  }
}

async function exportReport() {
  if (!Object.keys(state.results).length) {
    alert('Нет данных');
    return;
  }
  let report = '# GeoHunter Report\n\n';
  for (const [id, data] of Object.entries(state.results)) {
    report += `## ${id}\n\n\`\`\`json\n${JSON.stringify(data, null, 2)}\n\`\`\`\n\n`;
  }
  const blob = new Blob([report], { type: 'text/markdown' });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = 'geohunter-report.md';
  a.click();
}

async function exportJson() {
  if (!Object.keys(state.results).length) {
    alert('Нет данных');
    return;
  }
  const payload = {
    geoHunterExport: 2,
    imageUrl: state.imgUrl,
    uploadFileName: state.uploadFileName,
    results: state.results,
    searchResults: state.searchResults,
    reverseLinks: state.results.reverse,
  };
  const blob = new Blob([JSON.stringify(payload, null, 2)], { type: 'application/json' });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = 'geohunter-export.json';
  a.click();
}

async function handleGhAction(action, el) {
  switch (action) {
    case 'toggle-exiftool':
      state.exifAdvanced = !state.exifAdvanced;
      state.exiftoolFull = null;
      await runExif();
      break;
    case 'toggle-exif-tags':
      state.exifShowAllTags = !state.exifShowAllTags;
      if (state.exifShowAllTags) await loadExiftoolFull();
      renderAll();
      break;
    case 'strip-exif':
      await downloadCleanImage();
      break;
    case 'exif-filter':
      state.exiftoolFullQuery = el.value || '';
      renderAll();
      break;
    case 'zoom-img':
      window.open(el.src, '_blank');
      break;
    case 'copy-text': {
      const value = el.dataset.copy || '';
      if (value && navigator.clipboard?.writeText) {
        try { await navigator.clipboard.writeText(value); el.textContent = 'Скопировано'; }
        catch (_) { window.prompt('Скопируйте значение:', value); }
      } else if (value) {
        window.prompt('Скопируйте значение:', value);
      }
      break;
    }
    case 'copy-address': {
      const gps = state.results.exif?.gps || {};
      const value = gps.display_name || gps.offline_location || '';
      if (value && navigator.clipboard?.writeText) {
        try { await navigator.clipboard.writeText(value); el.textContent = 'Скопировано'; }
        catch (_) { window.prompt('Скопируйте адрес:', value); }
      } else if (value) {
        window.prompt('Скопируйте адрес:', value);
      }
      break;
    }
    case 'open-full-map': {
      const lat = parseFloat(el.dataset.lat);
      const lon = parseFloat(el.dataset.lon);
      if (Number.isFinite(lat) && Number.isFinite(lon)) openFullscreenMap(lat, lon);
      break;
    }
    case 'open-google-earth': {
      const lat = Number(el.dataset.lat);
      const lon = Number(el.dataset.lon);
      if (Number.isFinite(lat) && Number.isFinite(lon) && lat >= -90 && lat <= 90 && lon >= -180 && lon <= 180) {
        const earthUrl = `https://earth.google.com/web/@${lat},${lon},1000a,0d,35y,0h,0t,0r`;
        window.open(earthUrl, '_blank', 'noopener,noreferrer');
      }
      break;
    }
    case 'clear':
      clearAll();
      break;
    case 'retry': {
      const id = el.dataset.tool;
      if (id) await rerunTool(id);
      break;
    }
    case 'collapse': {
      const id = el.dataset.tool;
      if (id) {
        if (state.collapsedSet.has(id)) state.collapsedSet.delete(id);
        else state.collapsedSet.add(id);
        renderAll();
        if (id === 'exif' && state.results.exif) {
          queueMicrotask(() => initPhotoCyberMaps(state.results.exif));
        }
      }
      break;
    }
    default:
      break;
  }
}

function bindEvents() {
  document.addEventListener('click', (e) => {
    const t = e.target.closest('[data-gh]');
    if (t) {
      e.preventDefault();
      void handleGhAction(t.dataset.gh, t);
      return;
    }
    if (e.target.closest('#dropZone') && e.target.id !== 'imageUrlInput' && e.target.id !== 'btnLoadUrl') {
      document.getElementById('fileInput')?.click();
    }
  });

  document.addEventListener('change', (e) => {
    if (e.target.id === 'fileInput' && e.target.files?.[0]) onFile(e.target.files[0]);
  });

  document.addEventListener('input', (e) => {
    if (e.target.dataset?.gh === 'exif-filter') void handleGhAction('exif-filter', e.target);
  });

  const uploadArea = document.getElementById('uploadArea');
  if (uploadArea) {
    uploadArea.addEventListener('dragover', (e) => {
      e.preventDefault();
      document.getElementById('dropZone')?.classList.add('dragging');
    });
    uploadArea.addEventListener('dragleave', () => {
      document.getElementById('dropZone')?.classList.remove('dragging');
    });
    uploadArea.addEventListener('drop', (e) => {
      e.preventDefault();
      document.getElementById('dropZone')?.classList.remove('dragging');
      if (e.dataTransfer?.files?.[0]) onFile(e.dataTransfer.files[0]);
    });
  }

  document.getElementById('btnLoadUrl')?.addEventListener('click', (e) => {
    e.preventDefault();
    loadFromUrl();
  });

  document.getElementById('btn-close-full-map')?.addEventListener('click', () => {
    closeFullscreenMap(state.results.exif);
  });
}

window.GeoHunter = {
  rerunTool,
  clearAll,
  onFile,
  exportReport,
  exportJson,
  downloadCleanImage,
  openMap: openFullscreenMap,
  render: renderAll,
  get state() {
    return state;
  },
};

document.addEventListener('DOMContentLoaded', () => {
  bindEvents();
  renderAll();
});
