import { parseGpsCoords } from './utils.js';

let photoMapExif = null;
let photoMapGeo = null;
let photoMapShadow = null;
let photoMapFullscreen = null;
let photoMarkerExif = null;
let photoMarkerGeo = null;
let photoMarkerFullscreen = null;

const _maplibreWaiters = [];
let _maplibreInjecting = false;
const MAPLIBRE_SCRIPT_URLS = [
  'https://unpkg.com/maplibre-gl@4.7.1/dist/maplibre-gl.js',
  'https://cdn.jsdelivr.net/npm/maplibre-gl@4.7.1/dist/maplibre-gl.js',
];
const MAPLIBRE_CSS_URLS = [
  'https://unpkg.com/maplibre-gl@4.7.1/dist/maplibre-gl.css',
  'https://cdn.jsdelivr.net/npm/maplibre-gl@4.7.1/dist/maplibre-gl.css',
];
const EXIF_MAP_ID = 'photo-leaflet-exif';
const FULLSCREEN_MAP_ID = 'photo-leaflet-fullscreen';
const PHOTO_MAP_STYLE_URL = 'https://tiles.openfreemap.org/styles/liberty';
const FALLBACK_RASTER_STYLE = {
  version: 8,
  sources: {
    'osm-raster': {
      type: 'raster',
      tiles: ['https://tile.openstreetmap.org/{z}/{x}/{y}.png'],
      tileSize: 256,
      attribution: '© OpenStreetMap contributors',
      maxzoom: 19,
    },
  },
  layers: [{ id: 'osm-raster-layer', type: 'raster', source: 'osm-raster' }],
};

function loadMapLibre(cb) {
  if (typeof maplibregl !== 'undefined') { cb(null); return; }
  _maplibreWaiters.push(cb);
  if (_maplibreInjecting) return;
  _maplibreInjecting = true;

  if (!document.querySelector('link[href*="maplibre-gl"][rel="stylesheet"]')) {
    const link = document.createElement('link');
    link.rel = 'stylesheet';
    link.crossOrigin = 'anonymous';
    let cssIndex = 0;
    const tryCss = () => {
      link.href = MAPLIBRE_CSS_URLS[cssIndex];
    };
    link.onerror = () => {
      cssIndex += 1;
      if (cssIndex < MAPLIBRE_CSS_URLS.length) tryCss();
    };
    tryCss();
    document.head.appendChild(link);
  }

  let scriptIndex = 0;
  const tryScript = () => {
    const script = document.createElement('script');
    script.src = MAPLIBRE_SCRIPT_URLS[scriptIndex];
    script.crossOrigin = 'anonymous';
    script.onload = () => {
      _maplibreInjecting = false;
      const q = _maplibreWaiters.splice(0);
      q.forEach((fn) => { try { fn(null); } catch (_) {} });
    };
    script.onerror = () => {
      script.remove();
      scriptIndex += 1;
      if (scriptIndex < MAPLIBRE_SCRIPT_URLS.length) {
        tryScript();
        return;
      }
      _maplibreInjecting = false;
      const q = _maplibreWaiters.splice(0);
      const error = new Error('Не удалось загрузить библиотеку карты с двух CDN.');
      q.forEach((fn) => { try { fn(error); } catch (_) {} });
    };
    document.head.appendChild(script);
  };
  tryScript();
}

function showMapNotice(el, message, lat, lon, isError = false) {
  let notice = el.querySelector('.photo-map-notice');
  if (!notice) {
    notice = document.createElement('div');
    notice.className = 'photo-map-notice';
    notice.setAttribute('role', 'status');
    el.appendChild(notice);
  }
  notice.classList.toggle('is-error', isError);
  const coordsLink = Number.isFinite(lat) && Number.isFinite(lon)
    ? ` <a href="https://www.openstreetmap.org/?mlat=${lat}&mlon=${lon}#map=16/${lat}/${lon}" target="_blank" rel="noopener noreferrer">Открыть координаты в OSM</a>`
    : '';
  notice.innerHTML = '';
  const label = document.createElement('span');
  label.textContent = message;
  notice.appendChild(label);
  if (coordsLink) {
    const link = document.createElement('a');
    link.href = `https://www.openstreetmap.org/?mlat=${lat}&mlon=${lon}#map=16/${lat}/${lon}`;
    link.target = '_blank';
    link.rel = 'noopener noreferrer';
    link.textContent = 'Открыть координаты в OSM';
    notice.appendChild(link);
  }
}

function clearMapNotice(el) {
  const notice = el?.querySelector('.photo-map-notice');
  if (notice) notice.remove();
}

function pinEl() {
  const wrap = document.createElement('div');
  wrap.className = 'photo-map-pin';
  wrap.setAttribute('aria-hidden', 'true');
  wrap.innerHTML =
    '<span class="photo-map-pin-core"></span><span class="photo-map-pin-pulse"></span><span class="photo-map-pin-ring"></span>';
  return wrap;
}

/** Тот же mount, что mountPhotoCyberMap в эталонном GeoHunter. */
export function mountPhotoMap(containerId, lat, lon, slot = 'exif') {
  loadMapLibre((loadError) => {
    const el = document.getElementById(containerId);
    if (!el) return;
    if (loadError || typeof maplibregl === 'undefined') {
      showMapNotice(el, 'Библиотека карты недоступна. Проверьте подключение к интернету.', lat, lon, true);
      return;
    }

    const prevMap =
      slot === 'geo' ? photoMapGeo : slot === 'fullscreen' ? photoMapFullscreen : photoMapExif;
    const prevMarker =
      slot === 'geo' ? photoMarkerGeo : slot === 'fullscreen' ? photoMarkerFullscreen : photoMarkerExif;
    if (prevMarker) { try { prevMarker.remove(); } catch (_) {} }
    if (prevMap) { try { prevMap.remove(); } catch (_) {} }
    if (slot === 'geo') { photoMapGeo = null; photoMarkerGeo = null; }
    else if (slot === 'fullscreen') { photoMapFullscreen = null; photoMarkerFullscreen = null; }
    else { photoMapExif = null; photoMarkerExif = null; }

    clearMapNotice(el);
    showMapNotice(el, 'Загружаем карту и отмечаем GPS-координаты…', lat, lon);
    let fallbackApplied = false;
    let markerAdded = false;
    let fallbackTimer = null;

    let map;
    try {
      map = new maplibregl.Map({
        container: el,
        style: PHOTO_MAP_STYLE_URL,
        center: [lon, lat],
        zoom: 15.35,
        pitch: 0,
        bearing: 0,
        attributionControl: true,
        maxPitch: 0,
        antialias: true,
        cooperativeGestures: true,
      });
    } catch (error) {
      showMapNotice(el, 'Не удалось создать карту: ' + (error?.message || 'ошибка MapLibre'), lat, lon, true);
      return;
    }

    map.addControl(new maplibregl.NavigationControl({ showCompass: true }), 'top-right');
    map.addControl(new maplibregl.FullscreenControl({ container: el }), 'top-right');

    if (slot === 'geo') photoMapGeo = map;
    else if (slot === 'fullscreen') photoMapFullscreen = map;
    else photoMapExif = map;

    const applyRasterFallback = (reason) => {
      if (fallbackApplied) {
        showMapNotice(el, 'Не удалось загрузить карту. Координаты GPS сохранены; откройте их в OpenStreetMap.', lat, lon, true);
        return;
      }
      fallbackApplied = true;
      if (fallbackTimer) clearTimeout(fallbackTimer);
      showMapNotice(el, 'Основная карта недоступна. Переключаемся на резервную карту OpenStreetMap…', lat, lon);
      try {
        map.setStyle(FALLBACK_RASTER_STYLE);
        map.once('idle', () => clearMapNotice(el));
      } catch (_) {
        showMapNotice(el, 'Не удалось загрузить карту. Откройте координаты в OpenStreetMap.', lat, lon, true);
      }
    };

    map.on('error', (event) => {
      console.warn('GeoHunter map error:', event?.error || event);
      if (!fallbackApplied && (event?.sourceId || !map.isStyleLoaded())) {
        applyRasterFallback(event?.error?.message || 'style/tile error');
      } else if (fallbackApplied && event?.sourceId) {
        showMapNotice(el, 'Резервные картографические тайлы недоступны. Откройте координаты в OpenStreetMap.', lat, lon, true);
      }
    });

    fallbackTimer = setTimeout(() => {
      if (!map.isStyleLoaded()) applyRasterFallback('style loading timeout');
    }, 10000);

    map.once('load', () => {
      if (fallbackTimer) clearTimeout(fallbackTimer);
      const active =
        slot === 'geo' ? photoMapGeo : slot === 'fullscreen' ? photoMapFullscreen : photoMapExif;
      if (active !== map || markerAdded) return;
      markerAdded = true;
      const marker = new maplibregl.Marker({ element: pinEl(), anchor: 'center' })
        .setLngLat([lon, lat])
        .addTo(map);
      if (slot === 'geo') photoMarkerGeo = marker;
      else if (slot === 'fullscreen') photoMarkerFullscreen = marker;
      else photoMarkerExif = marker;
      try { map.resize(); } catch (_) {}
      if (!fallbackApplied) clearMapNotice(el);
    });

    requestAnimationFrame(() => { try { map.resize(); } catch (_) {} });
    setTimeout(() => { try { map.resize(); } catch (_) {} }, 280);
    setTimeout(() => { try { map.resize(); map.setCenter([lon, lat]); } catch (_) {} }, 900);
  });
}

/** Как initPhotoCyberMaps() в эталонном GeoHunter. */
export function initPhotoCyberMaps(exifResult) {
  const gps = exifResult?.gps;
  const coords = parseGpsCoords(gps);
  if (!coords) return;
  const el = document.getElementById(EXIF_MAP_ID);
  if (!el || !el.isConnected) return;
  mountPhotoMap(EXIF_MAP_ID, coords.lat, coords.lon, 'exif');
}

export function getExifMapContainerId() {
  return EXIF_MAP_ID;
}

/** @deprecated используйте initPhotoCyberMaps */
export function remountExifMapFromState(exifResult) {
  initPhotoCyberMaps(exifResult);
}

export function openFullscreenMap(lat, lon) {
  const box = document.getElementById('map-container');
  if (box) box.style.display = 'block';
  mountPhotoMap(FULLSCREEN_MAP_ID, lat, lon, 'fullscreen');
}

export function closeFullscreenMap(exifResult) {
  const box = document.getElementById('map-container');
  if (box) box.style.display = 'none';
  if (photoMarkerFullscreen) { try { photoMarkerFullscreen.remove(); } catch (_) {} photoMarkerFullscreen = null; }
  if (photoMapFullscreen) { try { photoMapFullscreen.remove(); } catch (_) {} photoMapFullscreen = null; }
  initPhotoCyberMaps(exifResult);
}

const SHADOW_MAP_ID = 'gh-shadow-locus-map';
let _shadowMapKey = '';

export function getShadowMapContainerId() {
  return SHADOW_MAP_ID;
}

function boundsFromGeoJson(geojson) {
  const coords = [];
  for (const f of geojson?.features || []) {
    const g = f.geometry;
    if (g?.type === 'LineString') coords.push(...g.coordinates);
  }
  if (!coords.length) return null;
  let minLon = 180;
  let maxLon = -180;
  let minLat = 90;
  let maxLat = -90;
  for (const [lon, lat] of coords) {
    minLon = Math.min(minLon, lon);
    maxLon = Math.max(maxLon, lon);
    minLat = Math.min(minLat, lat);
    maxLat = Math.max(maxLat, lat);
  }
  return [
    [minLon, minLat],
    [maxLon, maxLat],
  ];
}

export function mountShadowLocusMap(containerId, geojson) {
  if (!geojson?.features?.length) return;
  loadMapLibre(() => {
    const el = document.getElementById(containerId);
    if (!el || typeof maplibregl === 'undefined') return;
    if (photoMapShadow) {
      try { photoMapShadow.remove(); } catch (_) {}
      photoMapShadow = null;
    }

    const map = new maplibregl.Map({
      container: el,
      style: PHOTO_MAP_STYLE_URL,
      center: [0, 20],
      zoom: 1.2,
      attributionControl: true,
    });
    photoMapShadow = map;
    map.addControl(new maplibregl.NavigationControl({ showCompass: true }), 'top-right');

    map.once('load', () => {
      if (photoMapShadow !== map) return;
      map.addSource('shadow-locus', { type: 'geojson', data: geojson });
      map.addLayer({
        id: 'shadow-locus-glow',
        type: 'line',
        source: 'shadow-locus',
        paint: {
          'line-color': '#f59e0b',
          'line-width': 6,
          'line-opacity': 0.2,
          'line-blur': 2,
        },
      });
      map.addLayer({
        id: 'shadow-locus-line',
        type: 'line',
        source: 'shadow-locus',
        paint: {
          'line-color': '#f59e0b',
          'line-width': 2.5,
          'line-opacity': 0.9,
        },
      });
      const b = boundsFromGeoJson(geojson);
      if (b) {
        try { map.fitBounds(b, { padding: 36, maxZoom: 4, duration: 0 }); } catch (_) {}
      }
      try { map.resize(); } catch (_) {}
    });
    requestAnimationFrame(() => { try { map.resize(); } catch (_) {} });
    setTimeout(() => { try { map.resize(); } catch (_) {} }, 280);
  });
}


/**
 * Освобождает все экземпляры карт перед полной перерисовкой страницы.
 * Импортируется photo-app.js и ui-render.js.
 */
/**
 * Удаляет только встроенную EXIF-карту перед заменой карточки результата.
 */
export function resetExifInlineMap() {
  if (photoMarkerExif) {
    try { photoMarkerExif.remove(); } catch (_) {}
    photoMarkerExif = null;
  }
  if (photoMapExif) {
    try { photoMapExif.remove(); } catch (_) {}
    photoMapExif = null;
  }
}

export function destroyPhotoMaps() {
  const maps = [photoMapExif, photoMapGeo, photoMapShadow, photoMapFullscreen];
  for (const map of maps) {
    if (map) {
      try { map.remove(); } catch (_) {}
    }
  }

  const markers = [photoMarkerExif, photoMarkerGeo, photoMarkerFullscreen];
  for (const marker of markers) {
    if (marker) {
      try { marker.remove(); } catch (_) {}
    }
  }

  photoMapExif = null;
  photoMapGeo = null;
  photoMapShadow = null;
  photoMapFullscreen = null;
  photoMarkerExif = null;
  photoMarkerGeo = null;
  photoMarkerFullscreen = null;
  _shadowMapKey = '';
}

export function remountShadowMapFromState(shadowResult) {
  const geojson = shadowResult?.geojson;
  if (!geojson) return;
  let key = '';
  try { key = JSON.stringify(geojson); } catch { key = String(Date.now()); }
  if (key === _shadowMapKey && photoMapShadow) return;
  _shadowMapKey = key;
  const run = () => {
    const el = document.getElementById(SHADOW_MAP_ID);
    if (!el || el.offsetParent === null) return;
    mountShadowLocusMap(SHADOW_MAP_ID, geojson);
  };
  requestAnimationFrame(() => setTimeout(run, 120));
}
