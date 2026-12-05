import { parseGpsCoords } from './utils.js';

let photoMapExif = null;
let photoMapGeo = null;
let photoMapShadow = null;
let photoMapFullscreen = null;
let photoMarkerExif = null;
let photoMarkerGeo = null;
let photoMarkerFullscreen = null;
let _leafletLoading = false;
const _leafletWaiters = [];
const EXIF_MAP_ID = 'photo-leaflet-exif';
const FULLSCREEN_MAP_ID = 'photo-leaflet-fullscreen';
const SHADOW_MAP_ID = 'gh-shadow-locus-map';
let _shadowMapKey = '';

function showMapNotice(el, message, isError = false) {
  if (!el) return;
  let notice = el.querySelector('.photo-map-notice');
  if (!notice) {
    notice = document.createElement('div');
    notice.className = 'photo-map-notice';
    notice.setAttribute('role', 'status');
    el.appendChild(notice);
  }
  notice.classList.toggle('is-error', Boolean(isError));
  notice.textContent = message;
}

function loadLeaflet(callback) {
  if (window.L?.map) { callback(); return; }
  _leafletWaiters.push(callback);
  if (_leafletLoading) return;
  _leafletLoading = true;

  const cssUrls = [
    'https://unpkg.com/leaflet@1.9.4/dist/leaflet.css',
    'https://cdn.jsdelivr.net/npm/leaflet@1.9.4/dist/leaflet.css',
  ];
  const jsUrls = [
    'https://unpkg.com/leaflet@1.9.4/dist/leaflet.js',
    'https://cdn.jsdelivr.net/npm/leaflet@1.9.4/dist/leaflet.js',
  ];

  if (!document.querySelector('link[data-photo-leaflet]')) {
    const link = document.createElement('link');
    let cssAttempt = 0;
    link.rel = 'stylesheet';
    link.href = cssUrls[cssAttempt];
    link.dataset.photoLeaflet = 'true';
    link.onerror = () => {
      cssAttempt += 1;
      if (cssAttempt < cssUrls.length) {
        link.href = cssUrls[cssAttempt];
      } else {
        link.remove();
        document.querySelectorAll('.photo-leaflet-root').forEach((el) => {
          showMapNotice(el, 'Не удалось загрузить стили карты. Проверьте подключение к CDN.', true);
        });
      }
    };
    document.head.appendChild(link);
  }

  let attempt = 0;
  const tryNext = () => {
    if (window.L?.map) {
      _leafletLoading = false;
      const waiters = _leafletWaiters.splice(0);
      waiters.forEach((fn) => { try { fn(); } catch (error) { console.error(error); } });
      return;
    }
    if (attempt >= jsUrls.length) {
      _leafletLoading = false;
      _leafletWaiters.length = 0;
      document.querySelectorAll('script[data-photo-leaflet]').forEach((node) => node.remove());
      document.querySelectorAll('.photo-leaflet-root').forEach((el) => {
        showMapNotice(el, 'Не удалось загрузить библиотеку карты. Проверьте подключение к интернету.', true);
      });
      return;
    }
    const script = document.createElement('script');
    script.src = jsUrls[attempt++];
    script.async = true;
    script.crossOrigin = 'anonymous';
    script.dataset.photoLeaflet = 'true';
    script.onload = tryNext;
    script.onerror = () => { script.remove(); tryNext(); };
    document.head.appendChild(script);
  };
  tryNext();
}

function pinIcon() {
  return L.divIcon({
    className: 'photo-map-leaflet-marker',
    html: '<span class="photo-map-pin"><span class="photo-map-pin-core"></span><span class="photo-map-pin-pulse"></span><span class="photo-map-pin-ring"></span></span>',
    iconSize: [52, 52],
    iconAnchor: [26, 26],
  });
}

function createOsmMap(el, lat, lon, zoom = 15.35) {
  const map = L.map(el, {
    center: [lat, lon],
    zoom,
    zoomControl: false,
    scrollWheelZoom: true,
    attributionControl: true,
    preferCanvas: true,
  });
  L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    subdomains: 'abc',
    minZoom: 0,
    maxZoom: 19,
    maxNativeZoom: 19,
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap contributors</a>',
    crossOrigin: true,
    updateWhenIdle: true,
    keepBuffer: 3,
  }).addTo(map);
  L.control.zoom({ position: 'topright' }).addTo(map);
  map.on('tileerror', () => {
    showMapNotice(el, 'OpenStreetMap не загрузил часть тайлов. Проверьте доступ к tile.openstreetmap.org.', true);
  });
  map.on('tileload', () => {
    const notice = el.querySelector('.photo-map-notice');
    if (notice && notice.classList.contains('is-error')) notice.remove();
  });
  return map;
}

function addFullscreenControl(map, el) {
  const Control = L.Control.extend({
    options: { position: 'topright' },
    onAdd() {
      const button = L.DomUtil.create('button', 'leaflet-bar photo-map-fullscreen-control');
      button.type = 'button';
      button.title = 'На весь экран';
      button.setAttribute('aria-label', 'На весь экран');
      button.innerHTML = '<span aria-hidden="true">⛶</span>';
      L.DomEvent.disableClickPropagation(button);
      L.DomEvent.on(button, 'click', () => {
        const target = el.closest('.gps-map') || el;
        if (document.fullscreenElement) {
          document.exitFullscreen?.();
        } else {
          target.requestFullscreen?.().catch(() => showMapNotice(el, 'Полноэкранный режим недоступен в этом браузере.'));
        }
        setTimeout(() => map.invalidateSize(), 250);
      });
      return button;
    },
  });
  map.addControl(new Control());
}

function removeMap(map, marker) {
  if (marker) { try { marker.remove(); } catch (_) {} }
  if (map) { try { map.remove(); } catch (_) {} }
}

export function destroyPhotoMaps() {
  removeMap(photoMapExif, photoMarkerExif);
  removeMap(photoMapGeo, photoMarkerGeo);
  removeMap(photoMapShadow, null);
  removeMap(photoMapFullscreen, photoMarkerFullscreen);
  photoMapExif = photoMapGeo = photoMapShadow = photoMapFullscreen = null;
  photoMarkerExif = photoMarkerGeo = photoMarkerFullscreen = null;
  _shadowMapKey = '';
}

export function resetExifInlineMap() {
  removeMap(photoMapExif, photoMarkerExif);
  photoMapExif = photoMarkerExif = null;
}

export function mountPhotoMap(containerId, lat, lon, slot = 'exif') {
  loadLeaflet(() => {
    const el = document.getElementById(containerId);
    if (!el || !el.isConnected) return;

    const mapKey = slot === 'geo' ? 'geo' : slot === 'fullscreen' ? 'fullscreen' : 'exif';
    const oldMap = mapKey === 'geo' ? photoMapGeo : mapKey === 'fullscreen' ? photoMapFullscreen : photoMapExif;
    const oldMarker = mapKey === 'geo' ? photoMarkerGeo : mapKey === 'fullscreen' ? photoMarkerFullscreen : photoMarkerExif;
    removeMap(oldMap, oldMarker);

    const map = createOsmMap(el, lat, lon);
    const marker = L.marker([lat, lon], { icon: pinIcon(), keyboard: true, title: 'Место съёмки' }).addTo(map);
    addFullscreenControl(map, el);

    if (mapKey === 'geo') { photoMapGeo = map; photoMarkerGeo = marker; }
    else if (mapKey === 'fullscreen') { photoMapFullscreen = map; photoMarkerFullscreen = marker; }
    else { photoMapExif = map; photoMarkerExif = marker; }

    const resize = () => { if (map && el.isConnected) map.invalidateSize({ pan: false }); };
    requestAnimationFrame(resize);
    setTimeout(resize, 180);
    setTimeout(resize, 650);
  });
}

export function initPhotoCyberMaps(exifResult) {
  const coords = parseGpsCoords(exifResult?.gps);
  if (!coords) return;
  const el = document.getElementById(EXIF_MAP_ID);
  if (!el || !el.isConnected) return;
  mountPhotoMap(EXIF_MAP_ID, coords.lat, coords.lon, 'exif');
}

export function getExifMapContainerId() { return EXIF_MAP_ID; }
export function remountExifMapFromState(exifResult) { initPhotoCyberMaps(exifResult); }

export function openFullscreenMap(lat, lon) {
  const box = document.getElementById('map-container');
  if (box) box.style.display = 'block';
  mountPhotoMap(FULLSCREEN_MAP_ID, lat, lon, 'fullscreen');
}

export function closeFullscreenMap(exifResult) {
  const box = document.getElementById('map-container');
  if (box) box.style.display = 'none';
  removeMap(photoMapFullscreen, photoMarkerFullscreen);
  photoMapFullscreen = photoMarkerFullscreen = null;
  initPhotoCyberMaps(exifResult);
}

function boundsFromGeoJson(geojson) {
  const coords = [];
  for (const feature of geojson?.features || []) {
    const geometry = feature.geometry;
    if (geometry?.type === 'LineString') coords.push(...geometry.coordinates);
    if (geometry?.type === 'MultiLineString') coords.push(...geometry.coordinates.flat());
  }
  if (!coords.length) return null;
  return L.latLngBounds(coords.map(([lon, lat]) => [lat, lon]));
}

export function getShadowMapContainerId() { return SHADOW_MAP_ID; }

export function mountShadowLocusMap(containerId, geojson) {
  if (!geojson?.features?.length) return;
  loadLeaflet(() => {
    const el = document.getElementById(containerId);
    if (!el || !el.isConnected) return;
    removeMap(photoMapShadow, null);
    const map = createOsmMap(el, 20, 0, 1.2);
    const layer = L.geoJSON(geojson, {
      style: { color: '#f59e0b', weight: 2.5, opacity: 0.9 },
    }).addTo(map);
    const bounds = layer.getBounds();
    if (bounds.isValid()) map.fitBounds(bounds, { padding: [36, 36], maxZoom: 4, animate: false });
    photoMapShadow = map;
    requestAnimationFrame(() => map.invalidateSize({ pan: false }));
    setTimeout(() => map.invalidateSize({ pan: false }), 250);
  });
}

export function remountShadowMapFromState(shadowResult) {
  const geojson = shadowResult?.geojson;
  if (!geojson) return;
  let key = '';
  try { key = JSON.stringify(geojson); } catch { key = String(Date.now()); }
  if (key === _shadowMapKey && photoMapShadow) return;
  _shadowMapKey = key;
  requestAnimationFrame(() => setTimeout(() => {
    const el = document.getElementById(SHADOW_MAP_ID);
    if (el && el.offsetParent !== null) mountShadowLocusMap(SHADOW_MAP_ID, geojson);
  }, 120));
}
