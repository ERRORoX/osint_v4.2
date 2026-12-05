import { parseGpsCoords } from './utils.js';

let photoMapExif = null;
let photoMapGeo = null;
let photoMapShadow = null;
let photoMapFullscreen = null;
let photoMapExifMarker3d = null;
let photoMapGeoMarker3d = null;
let photoMapFullscreenMarker3d = null;
let _osmbLoading = false;
const _osmbWaiters = [];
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


function loadOSMBuildings(callback) {
  if (window.OSMBuildings) { callback(); return; }
  _osmbWaiters.push(callback);
  if (_osmbLoading) return;
  _osmbLoading = true;

  if (!document.querySelector('link[data-photo-osmb]')) {
    const css = document.createElement('link');
    css.rel = 'stylesheet';
    css.href = 'https://cdn.osmbuildings.org/4.1.1/OSMBuildings.css';
    css.dataset.photoOsmb = 'true';
    document.head.appendChild(css);
  }

  const script = document.createElement('script');
  script.src = 'https://cdn.osmbuildings.org/4.1.1/OSMBuildings.js';
  script.async = true;
  script.dataset.photoOsmb = 'true';
  script.onload = () => {
    _osmbLoading = false;
    const waiters = _osmbWaiters.splice(0);
    waiters.forEach((fn) => { try { fn(); } catch (error) { console.error(error); } });
  };
  script.onerror = () => {
    _osmbLoading = false;
    script.remove();
    _osmbWaiters.length = 0;
    document.querySelectorAll('.photo-osm3d-root').forEach((el) => {
      showMapNotice(el, 'Не удалось загрузить 3D-движок OSM Buildings. Проверьте подключение к CDN.', true);
    });
  };
  document.head.appendChild(script);
}

function destroy3dMap(map, marker) {
  if (map && marker) { try { map.remove(marker); } catch (_) {} }
  if (map) { try { map.destroy(); } catch (_) {} }
}

function addPhotoMapControls(map, el, includeFullscreen) {
  let controls = el.querySelector('.photo-map-3d-controls');
  if (controls) controls.remove();
  controls = document.createElement('div');
  controls.className = 'photo-map-3d-controls';
  controls.setAttribute('aria-label', 'Управление картой');

  const makeButton = (label, title, action) => {
    const button = document.createElement('button');
    button.type = 'button';
    button.textContent = label;
    button.title = title;
    button.setAttribute('aria-label', title);
    button.addEventListener('click', (event) => {
      event.preventDefault();
      event.stopPropagation();
      action();
    });
    controls.appendChild(button);
  };

  makeButton('+', 'Увеличить масштаб', () => map.setZoom(Math.min(20, map.getZoom() + 1)));
  makeButton('−', 'Уменьшить масштаб', () => map.setZoom(Math.max(14.5, map.getZoom() - 1)));
  if (includeFullscreen) {
    makeButton('⛶', 'Полный экран', () => {
      const target = el.closest('.gps-map') || el;
      if (document.fullscreenElement) document.exitFullscreen?.();
      else target.requestFullscreen?.().catch?.(() => showMapNotice(el, 'Полноэкранный режим недоступен в этом браузере.'));
    });
  }
  el.appendChild(controls);
}

function createOsm3dMap(el, lat, lon) {
  const map = new OSMBuildings({
    container: el,
    position: { latitude: lat, longitude: lon },
    zoom: 16,
    minZoom: 14.5,
    maxZoom: 20,
    tilt: 55,
    rotation: 0,
    backgroundColor: '#0b1524',
    fogColor: '#0b1524',
    style: { color: 'rgb(105, 132, 160)' },
    attribution: '© OpenStreetMap contributors · © OSM Buildings',
  });
  map.addMapTiles('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png');
  map.addGeoJSONTiles('https://{s}.data.osmbuildings.org/0.2/anonymous/tile/{z}/{x}/{y}.json', {
    minZoom: 15,
    maxZoom: 20,
  });
  map._photoMarker = map.addMarker({ latitude: lat, longitude: lon, altitude: 0 }, { color: '#00ff88' });
  return map;
}

function pinIcon() {
  return L.divIcon({
    className: 'photo-map-leaflet-marker',
    html: '<span class="photo-map-pin"><span class="photo-map-pin-core"></span><span class="photo-map-pin-pulse"></span><span class="photo-map-pin-ring"></span></span>',
    iconSize: [52, 52],
    iconAnchor: [26, 26],
  });
}

function createOsmMap(el, lat, lon, zoom = 15) {
  const map = L.map(el, {
    center: [lat, lon],
    zoom,
    zoomControl: true,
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
      const button = L.DomUtil.create('button', 'leaflet-bar photo-map-fullscreen-btn');
      button.type = 'button';
      button.title = 'Полный экран';
      button.setAttribute('aria-label', 'Полный экран');
      button.textContent = '⛶';
      L.DomEvent.disableClickPropagation(button);
      L.DomEvent.on(button, 'click', () => {
        const target = el.closest('.gps-map') || el;
        if (document.fullscreenElement) {
          document.exitFullscreen?.();
        } else {
          const request = target.requestFullscreen?.();
          request?.catch?.(() => showMapNotice(el, 'Полноэкранный режим недоступен в этом браузере.'));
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
  removeMap(photoMapShadow, null);
  removeMap(photoMapExif, photoMarkerExif);
  removeMap(photoMapGeo, photoMarkerGeo);
  removeMap(photoMapFullscreen, photoMarkerFullscreen);
  destroy3dMap(photoMapExif, photoMapExifMarker3d);
  destroy3dMap(photoMapGeo, photoMapGeoMarker3d);
  destroy3dMap(photoMapFullscreen, photoMapFullscreenMarker3d);
  photoMapExif = photoMapGeo = photoMapShadow = photoMapFullscreen = null;
  photoMapExifMarker3d = photoMapGeoMarker3d = photoMapFullscreenMarker3d = null;
  photoMarkerExif = photoMarkerGeo = photoMarkerFullscreen = null;
  _shadowMapKey = '';
}

export function resetExifInlineMap() {
  removeMap(photoMapExif, photoMarkerExif);
  destroy3dMap(photoMapExif, photoMapExifMarker3d);
  photoMapExif = photoMapExifMarker3d = null;
  photoMarkerExif = null;
}

export function mountPhotoMap(containerId, lat, lon, slot = 'exif') {
  loadLeaflet(() => {
    const el = document.getElementById(containerId);
    if (!el || !el.isConnected || !Number.isFinite(Number(lat)) || !Number.isFinite(Number(lon))) return;
    const mapKey = slot === 'geo' ? 'geo' : slot === 'fullscreen' ? 'fullscreen' : 'exif';
    let map = mapKey === 'geo' ? photoMapGeo : mapKey === 'fullscreen' ? photoMapFullscreen : photoMapExif;
    let marker = mapKey === 'geo' ? photoMarkerGeo : mapKey === 'fullscreen' ? photoMarkerFullscreen : photoMarkerExif;

    if (map && map._photoContainer === el) {
      map.setView([Number(lat), Number(lon)], 15, { animate: false });
      if (marker) marker.setLatLng([Number(lat), Number(lon)]);
      else marker = L.marker([Number(lat), Number(lon)], { icon: pinIcon() }).addTo(map);
    } else {
      if (map) removeMap(map, marker);
      el.classList.remove('photo-osm3d-root');
      el.classList.add('photo-leaflet-root');
      el.replaceChildren();
      map = createOsmMap(el, Number(lat), Number(lon), 15);
      marker = L.marker([Number(lat), Number(lon)], { icon: pinIcon() }).addTo(map);
      map._photoContainer = el;
      if (mapKey === 'fullscreen') addFullscreenControl(map, el);
      requestAnimationFrame(() => { if (map && el.isConnected) map.invalidateSize({ pan: false }); });
    }

    if (mapKey === 'geo') { photoMapGeo = map; photoMarkerGeo = marker; }
    else if (mapKey === 'fullscreen') { photoMapFullscreen = map; photoMarkerFullscreen = marker; }
    else { photoMapExif = map; photoMarkerExif = marker; }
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
  destroy3dMap(photoMapFullscreen, photoMapFullscreen?._photoMarker || photoMapFullscreenMarker3d);
  photoMapFullscreen = photoMapFullscreenMarker3d = null;
  photoMarkerFullscreen = null;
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
