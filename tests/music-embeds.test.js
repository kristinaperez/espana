// Pruebas del validador del bloque «Música». Ejecutar: node --test tests/
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');
const m = require('../js/music-embeds.js');

const OFFICIAL = 'https://bandcamp.com/EmbeddedPlayer/album=3325617581/size=large/bgcol=ffffff/linkcol=0687f5/tracklist=false/artwork=small/transparent=true/';

test('acepta el código oficial y lo reconstruye igual', () => {
  const p = m.parseEmbedUrl(OFFICIAL);
  assert.ok(p);
  assert.strictEqual(m.buildEmbedSrc(p), OFFICIAL);
});

test('acepta embed de pista', () => {
  const p = m.parseEmbedUrl('https://bandcamp.com/EmbeddedPlayer/track=123/size=small/');
  assert.strictEqual(m.buildEmbedSrc(p), 'https://bandcamp.com/EmbeddedPlayer/size=small/track=123/');
});

test('rechaza URL no válidas', () => {
  for (const bad of [
    'http://bandcamp.com/EmbeddedPlayer/album=1/',
    'https://evil.com/EmbeddedPlayer/album=1/',
    'https://bandcamp.com.evil.com/EmbeddedPlayer/album=1/',
    'https://artist.bandcamp.com/EmbeddedPlayer/album=1/',
    'https://bandcamp.com/album/1',
    'https://bandcamp.com/EmbeddedPlayer/album=abc/',
    'https://bandcamp.com/EmbeddedPlayer/size=large/',
    'https://bandcamp.com/EmbeddedPlayer/album=1/?x=1',
    'https://user@bandcamp.com/EmbeddedPlayer/album=1/',
    'https://bandcamp.com:8443/EmbeddedPlayer/album=1/',
    'javascript:alert(1)',
    '<iframe src="https://bandcamp.com/EmbeddedPlayer/album=1/"></iframe>',
    '', null, 42
  ]) assert.strictEqual(m.parseEmbedUrl(bad), null, String(bad));
});

test('descarta opciones desconocidas como autoplay', () => {
  const p = m.parseEmbedUrl('https://bandcamp.com/EmbeddedPlayer/album=1/autoplay=true/bgcol=red/');
  const src = m.buildEmbedSrc(p);
  assert.ok(!src.includes('autoplay'));
  assert.ok(!src.includes('bgcol'));
});

test('sourceUrl: solo https en bandcamp.com o subdominio', () => {
  assert.ok(m.parseSourceUrl('https://califato34.bandcamp.com/album/x'));
  assert.strictEqual(m.parseSourceUrl('http://califato34.bandcamp.com/album/x'), null);
  assert.strictEqual(m.parseSourceUrl('https://bandcamp.com.evil.com/'), null);
  assert.strictEqual(m.parseSourceUrl('javascript:alert(1)'), null);
});

test('ficha con embed roto se muestra solo con el enlace; sin fuente no se muestra', () => {
  const base = { id: 'a', artist: 'A', title: 'T', captionEs: 'c', sourceUrl: 'https://a.bandcamp.com/album/t' };
  assert.strictEqual(m.normalizeEntry({ ...base, embedUrl: 'https://evil.com/x' }).embedSrc, null);
  assert.strictEqual(m.normalizeEntry({ ...base, sourceUrl: 'https://evil.com/' }), null);
  assert.strictEqual(m.normalizeEntry({ ...base, id: '<b>' }), null);
});

test('como máximo 3 lanzamientos', () => {
  const e = i => ({ id: 'r' + i, artist: 'A', title: 'T', sourceUrl: 'https://a.bandcamp.com/', embedUrl: OFFICIAL });
  assert.strictEqual(m.normalizeList([1, 2, 3, 4, 5].map(e)).length, 3);
});

test('data/music-embeds.json es válido', () => {
  const data = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'data', 'music-embeds.json'), 'utf8'));
  assert.ok(data.length >= 1 && data.length <= 3);
  for (const d of data) {
    const e = m.normalizeEntry(d);
    assert.ok(e, d.id);
    assert.ok(e.embedSrc, d.id);
  }
});
