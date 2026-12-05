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
const OSM_TILE_URL = 'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png';
let _shadowMapKey = '';

function loadLeaflet(callback) {
  if (window.L) { callback(); return; }
  _leafletWaiters.push(callback);
  if (_leafletLoading) return;
  _leafletLoading = true;
  const css = document.createElement('link');
  css.rel = 'stylesheet';
  css.href = 'https://unpkg.com/leaflet@1.9.4/dist/leaflet.css';
  css.onerror = () => console.warn('Не удалось загрузить стили Leaflet');
  document.head.appendChild(css);
  const script = document.createElement('script');
  script.src = 'https://unpkg.com/leaflet@1.9.4/dist/leaflet.js';
  script.onload = () => {
    _leafletLoading = false;
    _leafletWaiters.splice(0).forEach(fn => { try { fn(); } catch (e) { console.error(e); } });
  };
  script.onerror = () => {
    _leafletLoading = false;
    console.error('Leaflet не загрузился. Проверьте подключение к CDN.');
  };
  document.head.appendChild(script);
}

function createOsmMap(el, lat, lon, zoom = 15) {
  const map = L.map(el, { zoomControl: true, attributionControl: true, scrollWheelZoom: true })
    .setView([lat, lon], zoom);
  L.tileLayer(OSM_TILE_URL, {
    minZoom: 0, maxZoom: 19, attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
    subdomains: 'abc', crossOrigin: true
  }).addTo(map);
  return map;
}

function pinIcon(slot) {
  const color = slot === 'geo' ? '#fb7185' : '#00ff88';
  return L.divIcon({
    className: 'photo-leaflet-marker',
    html: '<span class="photo-map-pin" style="--photo-map-acc:' + color + ';--photo-map-acc-glow:' + color + '66;--photo-map-acc-dim:' + color + '88"><span class="photo-map-pin-core"></span><span class="photo-map-pin-pulse"></span><span class="photo-map-pin-ring"></span></span>',
    iconSize: [52, 52], iconAnchor: [26, 26]
  });
}

function removeMap(map, marker) {
  if (marker) { try { map?.removeLayer(marker); } catch (_) {} }
  if (map) { try { map.remove(); } catch (_) {} }
}

export function destroyPhotoMaps() {
  removeMap(photoMapExif, photoMarkerExif); removeMap(photoMapGeo, photoMarkerGeo);
  removeMap(photoMapShadow, null); removeMap(photoMapFullscreen, photoMarkerFullscreen);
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
    if (!el || !window.L) return;
    const oldMap = slot === 'geo' ? photoMapGeo : slot === 'fullscreen' ? photoMapFullscreen : photoMapExif;
    const oldMarker = slot === 'geo' ? photoMarkerGeo : slot === 'fullscreen' ? photoMarkerFullscreen : photoMarkerExif;
    removeMap(oldMap, oldMarker);
    if (slot === 'geo') photoMapGeo = photoMarkerGeo = null;
    else if (slot === 'fullscreen') photoMapFullscreen = photoMarkerFullscreen = null;
    else photoMapExif = photoMarkerExif = null;

    const map = createOsmMap(el, lat, lon, 15);
    const marker = L.marker([lat, lon], { icon: pinIcon(slot), title: 'GPS-координаты фотографии' }).addTo(map);
    if (slot === 'geo') { photoMapGeo = map; photoMarkerGeo = marker; }
    else if (slot === 'fullscreen') { photoMapFullscreen = map; photoMarkerFullscreen = marker; }
    else { photoMapExif = map; photoMarkerExif = marker; }

    if (slot === 'fullscreen') {
      const control = L.control({ position: 'topright' });
      control.onAdd = () => {
        const button = L.DomUtil.create('button', 'leaflet-bar photo-map-fullscreen-btn');
        button.type = 'button'; button.title = 'Полный экран'; button.textContent = '⛶';
        L.DomEvent.disableClickPropagation(button);
        L.DomEvent.on(button, 'click', () => {
          const target = el.closest('.gps-map') || el;
          if (document.fullscreenElement) document.exitFullscreen?.();
          else target.requestFullscreen?.();
          setTimeout(() => map.invalidateSize(), 200);
        });
        return button;
      };
      control.addTo(map);
    }
    requestAnimationFrame(() => map.invalidateSize());
    setTimeout(() => map.invalidateSize(), 250);
  });
}

export function initPhotoCyberMaps(exifResult) {
  const coords = parseGpsCoords(exifResult?.gps);
  if (!coords) return;
  const el = document.getElementById(EXIF_MAP_ID);
  if (el?.isConnected) mountPhotoMap(EXIF_MAP_ID, coords.lat, coords.lon, 'exif');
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

export function getShadowMapContainerId() { return SHADOW_MAP_ID; }

function boundsFromGeoJson(geojson) {
  const points = [];
  for (const feature of geojson?.features || []) {
    const geometry = feature.geometry;
    if (geometry?.type === 'LineString') points.push(...geometry.coordinates.map(([lon, lat]) => [lat, lon]));
    else if (geometry?.type === 'MultiLineString') geometry.coordinates.forEach(line => points.push(...line.map(([lon, lat]) => [lat, lon])));
  }
  return points.length ? L.latLngBounds(points) : null;
}

export function mountShadowLocusMap(containerId, geojson) {
  if (!geojson?.features?.length) return;
  loadLeaflet(() => {
    const el = document.getElementById(containerId);
    if (!el || !window.L) return;
    removeMap(photoMapShadow, null);
    const map = createOsmMap(el, 20, 0, 2);
    photoMapShadow = map;
    const lines = [];
    for (const feature of geojson.features) {
      const geometry = feature.geometry;
      if (geometry?.type === 'LineString') lines.push(geometry.coordinates.map(([lon, lat]) => [lat, lon]));
      if (geometry?.type === 'MultiLineString') geometry.coordinates.forEach(line => lines.push(line.map(([lon, lat]) => [lat, lon])));
    }
    if (lines.length) {
      L.polyline(lines, { color: '#f59e0b', weight: 7, opacity: 0.2 }).addTo(map);
      L.polyline(lines, { color: '#f59e0b', weight: 2.5, opacity: 0.95 }).addTo(map);
      const bounds = boundsFromGeoJson(geojson);
      if (bounds?.isValid()) map.fitBounds(bounds, { padding: [36, 36], maxZoom: 4 });
    }
    requestAnimationFrame(() => map.invalidateSize());
    setTimeout(() => map.invalidateSize(), 250);
  });
}

export function remountShadowMapFromState(shadowResult) {
  const geojson = shadowResult?.geojson;
  if (!geojson) return;
  let key = '';
  try { key = JSON.stringify(geojson); } catch (_) { key = String(Date.now()); }
  if (key === _shadowMapKey && photoMapShadow) return;
  _shadowMapKey = key;
  requestAnimationFrame(() => setTimeout(() => {
    const el = document.getElementById(SHADOW_MAP_ID);
    if (el && el.offsetParent !== null) mountShadowLocusMap(SHADOW_MAP_ID, geojson);
  }, 120));
}
