/*
 * Bloque «Música» de El mundo en español.
 *
 * Lee data/music-embeds.json y pinta de 1 a 3 tarjetas. El reproductor oficial
 * de Bandcamp solo se crea al pulsar «Escuchar aquí»: antes de eso la página no
 * hace ninguna petición a Bandcamp. El iframe se construye a partir de datos
 * validados (nunca se inserta HTML de la ficha) y el enlace «Abrir en Bandcamp»
 * siempre queda visible, aunque el reproductor falle o esté desactivado.
 */
(function (root) {
  'use strict';

  var MAX_RELEASES = 3;
  var EMBED_HOST = 'bandcamp.com';
  var EMBED_PATH = '/EmbeddedPlayer/';

  // Opciones del código oficial de Bandcamp que conservamos. Todo lo demás
  // (por ejemplo, cualquier intento de autoplay) se descarta.
  var COLOR = /^[0-9a-f]{6}$/i;
  var ID = /^[0-9]{1,20}$/;

  function parseUrl(value) {
    if (typeof value !== 'string' || !value.trim()) return null;
    try { return new URL(value.trim()); } catch (e) { return null; }
  }

  function isBandcampHost(host) {
    return host === EMBED_HOST || host.slice(-('.' + EMBED_HOST).length) === '.' + EMBED_HOST;
  }

  /**
   * Comprueba la dirección `src` del código oficial de Bandcamp y devuelve los
   * datos que necesitamos para reconstruirla, o null si no es válida.
   * Reglas: solo HTTPS, host exactamente bandcamp.com, ruta /EmbeddedPlayer/,
   * sin usuario, contraseña, puerto, parámetros ni fragmento.
   */
  function parseEmbedUrl(value) {
    var url = parseUrl(value);
    if (!url) return null;
    if (url.protocol !== 'https:') return null;
    if (url.hostname !== EMBED_HOST) return null;
    if (url.username || url.password || url.port) return null;
    if (url.search || url.hash) return null;
    if (url.pathname.indexOf(EMBED_PATH) !== 0) return null;

    var opts = {};
    var parts = url.pathname.slice(EMBED_PATH.length).split('/');
    for (var i = 0; i < parts.length; i++) {
      if (!parts[i]) continue;
      var eq = parts[i].indexOf('=');
      if (eq < 1) return null;
      try {
        opts[parts[i].slice(0, eq).toLowerCase()] = decodeURIComponent(parts[i].slice(eq + 1));
      } catch (e) { return null; }
    }

    var album = ID.test(opts.album || '') ? opts.album : null;
    var track = ID.test(opts.track || '') ? opts.track : null;
    if (!album && !track) return null;
    if (('album' in opts && !album) || ('track' in opts && !track)) return null;

    return {
      album: album,
      track: track,
      size: opts.size === 'small' ? 'small' : 'large',
      bgcol: COLOR.test(opts.bgcol || '') ? opts.bgcol.toLowerCase() : null,
      linkcol: COLOR.test(opts.linkcol || '') ? opts.linkcol.toLowerCase() : null,
      transparent: opts.transparent === 'true'
    };
  }

  /** Reconstruye la dirección del reproductor solo con opciones conocidas. */
  function buildEmbedSrc(p) {
    var path = [];
    if (p.album) path.push('album=' + p.album);
    path.push('size=' + p.size);
    if (p.bgcol) path.push('bgcol=' + p.bgcol);
    if (p.linkcol) path.push('linkcol=' + p.linkcol);
    if (p.size === 'large') path.push('tracklist=false', 'artwork=small');
    if (p.track) path.push('track=' + p.track);
    if (p.transparent) path.push('transparent=true');
    return 'https://' + EMBED_HOST + EMBED_PATH + path.join('/') + '/';
  }

  /** Página del lanzamiento: HTTPS en bandcamp.com o en un subdominio suyo. */
  function parseSourceUrl(value) {
    var url = parseUrl(value);
    if (!url || url.protocol !== 'https:') return null;
    if (!isBandcampHost(url.hostname)) return null;
    if (url.username || url.password || url.port) return null;
    return url.href;
  }

  function text(value, max) {
    if (typeof value !== 'string') return '';
    var t = value.replace(/\s+/g, ' ').trim();
    return t.length > max ? t.slice(0, max - 1) + '…' : t;
  }

  /**
   * Convierte una ficha del JSON en datos listos para pintar, o null si no se
   * puede mostrar (sin enlace a la fuente no hay tarjeta). Un embedUrl no válido
   * no descarta la ficha: la tarjeta sale sin botón y con el enlace a Bandcamp.
   */
  function normalizeEntry(raw) {
    if (!raw || typeof raw !== 'object') return null;
    var id = typeof raw.id === 'string' && /^[a-z0-9][a-z0-9-]{0,62}$/.test(raw.id) ? raw.id : null;
    var artist = text(raw.artist, 120);
    var title = text(raw.title, 160);
    var sourceUrl = parseSourceUrl(raw.sourceUrl);
    if (!id || !artist || !title || !sourceUrl) return null;
    var embed = parseEmbedUrl(raw.embedUrl);
    return {
      id: id,
      artist: artist,
      title: title,
      captionEs: text(raw.captionEs, 400),
      sourceUrl: sourceUrl,
      embedSrc: embed ? buildEmbedSrc(embed) : null,
      height: embed && embed.size === 'small' ? 42 : 120
    };
  }

  function normalizeList(data) {
    var list = Array.isArray(data) ? data : (data && Array.isArray(data.releases) ? data.releases : []);
    var out = [], seen = {};
    for (var i = 0; i < list.length && out.length < MAX_RELEASES; i++) {
      var entry = normalizeEntry(list[i]);
      if (!entry || seen[entry.id]) continue;
      seen[entry.id] = true;
      out.push(entry);
    }
    return out;
  }

  function el(doc, tag, className, content) {
    var node = doc.createElement(tag);
    if (className) node.className = className;
    if (content) node.textContent = content;
    return node;
  }

  function renderCard(doc, entry) {
    var card = el(doc, 'article', 'music-card');
    card.setAttribute('aria-labelledby', 'music-' + entry.id + '-title');

    var heading = el(doc, 'h4', 'music-card-title');
    heading.id = 'music-' + entry.id + '-title';
    heading.appendChild(el(doc, 'span', 'music-artist', entry.artist));
    heading.appendChild(el(doc, 'span', 'music-release', entry.title));
    card.appendChild(heading);

    if (entry.captionEs) card.appendChild(el(doc, 'p', 'music-caption', entry.captionEs));

    var actions = el(doc, 'div', 'music-actions');
    var player = el(doc, 'div', 'music-player');
    player.id = 'music-' + entry.id + '-player';
    player.hidden = true;

    if (entry.embedSrc) {
      var button = el(doc, 'button', 'music-play', 'Escuchar aquí');
      button.type = 'button';
      button.setAttribute('aria-expanded', 'false');
      button.setAttribute('aria-controls', player.id);
      button.addEventListener('click', function () {
        var open = button.getAttribute('aria-expanded') === 'true';
        if (open) {
          // Quitar el iframe también detiene el sonido.
          player.textContent = '';
          player.hidden = true;
          button.setAttribute('aria-expanded', 'false');
          button.textContent = 'Escuchar aquí';
          return;
        }
        var frame = doc.createElement('iframe');
        frame.src = entry.embedSrc;
        frame.title = 'Reproductor de Bandcamp: ' + entry.title + ', de ' + entry.artist;
        frame.className = 'music-frame';
        frame.style.height = entry.height + 'px';
        frame.setAttribute('referrerpolicy', 'strict-origin-when-cross-origin');
        player.textContent = '';
        player.appendChild(frame);
        player.hidden = false;
        button.setAttribute('aria-expanded', 'true');
        button.textContent = 'Ocultar reproductor';
      });
      actions.appendChild(button);
    } else {
      actions.appendChild(el(doc, 'p', 'music-unavailable', 'El reproductor no está disponible aquí.'));
    }

    var link = el(doc, 'a', 'music-source', 'Abrir en Bandcamp');
    link.href = entry.sourceUrl;
    link.target = '_blank';
    link.rel = 'noopener noreferrer';
    link.setAttribute('aria-label', 'Abrir «' + entry.title + '» de ' + entry.artist + ' en Bandcamp (nueva pestaña)');
    actions.appendChild(link);

    card.appendChild(actions);
    card.appendChild(player);
    return card;
  }

  function init(doc) {
    var block = doc.getElementById('mundo-musica');
    if (!block || typeof fetch !== 'function') return;
    var list = block.querySelector('.music-list');
    var src = block.getAttribute('data-src') || 'data/music-embeds.json';
    fetch(src, { cache: 'no-cache', credentials: 'same-origin' })
      .then(function (r) { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); })
      .then(function (data) {
        var entries = normalizeList(data);
        if (!entries.length) return;
        entries.forEach(function (entry) { list.appendChild(renderCard(doc, entry)); });
        block.hidden = false;
      })
      .catch(function (err) {
        if (root.console) root.console.warn('Bloque Música: no se pudo cargar ' + src, err);
      });
  }

  var api = {
    parseEmbedUrl: parseEmbedUrl,
    buildEmbedSrc: buildEmbedSrc,
    parseSourceUrl: parseSourceUrl,
    normalizeEntry: normalizeEntry,
    normalizeList: normalizeList
  };

  if (typeof module !== 'undefined' && module.exports) {
    module.exports = api;
  } else if (root.document) {
    if (root.document.readyState === 'loading') {
      root.document.addEventListener('DOMContentLoaded', function () { init(root.document); });
    } else {
      init(root.document);
    }
  }
})(typeof window !== 'undefined' ? window : globalThis);
