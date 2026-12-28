/* La ferme de l'accueil : les quatre filières dans une même scène.
   À gauche les porcs dans leur pré et l'étang où sautent les tilapias, au centre
   les rangs d'ananas, à droite le maïs. Vent et pointeur font bouger les plantes. */
(() => {
  const canvas = document.querySelector('[data-field]');
  if (!canvas) return;
  const ctx = canvas.getContext('2d'), hero = canvas.closest('[data-hero]'), text = hero.querySelector('[data-hero-text]');
  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const PALETTES = {
    light: { hills: ['#8FBF9C', '#4F9462'], grass: ['#8DBB56', '#4F8B35'], blade: '#3C7428', soil: '#8F3A1D', row: '#A84A26', leaves: ['#1F6B3A', '#3E9A4C', '#7CC25A'], fruit: '#F6B81A', mark: '#B9661A', orb: '#F6B81A', halo: '246,184,26',
      water: ['#9BD3D6', '#1C6E7D'], bank: '#A87446', foam: '255,255,255', fish: ['#5F7F86', '#DDE7DC', '#C4573A'], pig: ['#F4B3A2', '#D98A78', '#7A3A2E'], cob: '#F2C230', tassel: '#D9B45B', cloud: '255,255,255' },
    dark: { hills: ['#173F3E', '#102F2B'], grass: ['#24482B', '#152F1D'], blade: '#2F5C38', soil: '#2B1710', row: '#3A2015', leaves: ['#123F27', '#1F6540', '#3B8A55'], fruit: '#D99A1C', mark: '#7F4A12', orb: '#F3EED6', halo: '243,238,214',
      water: ['#4C7F8A', '#0D3440'], bank: '#4A3322', foam: '215,235,235', fish: ['#6F929A', '#C9D6CF', '#B5573F'], pig: ['#C98F84', '#9C685E', '#4A231C'], cob: '#CC9C22', tassel: '#9A8040', cloud: '130,160,165' },
  };
  let far, quality = 1.75, slow = 0, previous = 0;
  let W, H, D, horizon, unit, gap, small, C, sprites, plants, pond, stars, blades, pigs, pointer = null, visible = true, frame = 0, born = 0;

  // ---------- Plantes : dessinées une fois, puis recopiées ----------
  function sheet(w, h, paint) {
    const c = document.createElement('canvas'); c.width = w; c.height = h;
    const g = c.getContext('2d'); g.translate(w / 2, h - 6); paint(g); return c;
  }
  function leaf(g, angle, length, width, color) {
    g.save(); g.rotate(angle); g.fillStyle = color; g.beginPath(); g.moveTo(-width, 0);
    g.quadraticCurveTo(-width * 1.2, -length * .6, 0, -length);
    g.quadraticCurveTo(width * 1.2, -length * .6, width, 0); g.fill(); g.restore();
  }
  const pineapple = fruit => sheet(220, 260, g => {
    for (let i = 0; i < 6; i++) leaf(g, (i % 2 ? 1 : -1) * (1.15 - i * .07), 112, 9, C.leaves[0]);
    if (fruit) {
      for (let i = -2; i <= 2; i++) { g.save(); g.translate(0, -168); leaf(g, i * .38, 62 - Math.abs(i) * 8, 7, C.leaves[2]); g.restore(); }
      g.fillStyle = C.fruit; g.beginPath(); g.ellipse(0, -124, 33, 47, 0, 0, 7); g.fill();
      g.save(); g.clip(); g.strokeStyle = C.mark; g.lineWidth = 3; g.beginPath();
      for (let k = -140; k < 160; k += 19) { g.moveTo(k - 50, -180); g.lineTo(k + 50, -66); g.moveTo(k + 50, -180); g.lineTo(k - 50, -66); }
      g.stroke(); g.restore();
    }
    for (let i = 0; i < 8; i++) leaf(g, (i % 2 ? 1 : -1) * (.95 - i * .1), 118 - i * 5, 9, C.leaves[1 + (i % 3 === 0)]);
  });
  const maize = flip => sheet(260, 440, g => {
    g.scale(flip, 1);
    g.strokeStyle = C.leaves[1]; g.lineWidth = 10; g.lineCap = 'round';
    g.beginPath(); g.moveTo(0, 0); g.quadraticCurveTo(5, -190, 0, -372); g.stroke();
    g.strokeStyle = C.tassel; g.lineWidth = 5;
    for (let i = -2; i <= 2; i++) { g.beginPath(); g.moveTo(0, -368); g.quadraticCurveTo(i * 8, -400, i * 17, -426 + Math.abs(i) * 9); g.stroke(); }
    const blade = (y, side, reach, color) => {
      g.fillStyle = color; g.beginPath(); g.moveTo(0, y);
      g.bezierCurveTo(side * reach * .3, y - 74, side * reach * .8, y - 66, side * reach, y + 14);
      g.bezierCurveTo(side * reach * .74, y - 34, side * reach * .34, y - 36, 0, y + 17); g.fill();
    };
    [[-60, 1, 112], [-100, -1, 122], [-160, 1, 124], [-206, -1, 116], [-262, 1, 98], [-304, -1, 82]].forEach(([y, s, r], i) => blade(y, s, r, C.leaves[i % 3 === 2 ? 2 : i % 2 ? 1 : 0]));
    g.save(); g.translate(12, -184); g.rotate(.32);
    g.fillStyle = C.cob; g.beginPath(); g.ellipse(0, -30, 13, 39, 0, 0, 7); g.fill();
    g.fillStyle = C.mark; for (let y = -58; y < 0; y += 9) for (let x = -7; x < 9; x += 7) g.fillRect(x, y, 2.5, 2.5);
    g.fillStyle = C.leaves[2]; g.beginPath(); g.moveTo(-15, -36); g.quadraticCurveTo(-17, 18, 0, 24); g.quadraticCurveTo(18, 14, 15, -26); g.quadraticCurveTo(4, 0, -15, -36); g.fill();
    g.restore();
  });

  // ---------- Mise en place ----------
  function setup() {
    const dpr = Math.min(devicePixelRatio || 1, quality);
    W = hero.clientWidth; H = hero.clientHeight; small = W < 700;
    canvas.width = W * dpr; canvas.height = H * dpr; ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    C = PALETTES[document.documentElement.dataset.theme] || PALETTES.light;
    const last = text.lastElementChild;
    horizon = Math.min(H - 170, Math.max(H * .58, last.offsetTop + text.offsetTop + last.offsetHeight + 34));
    D = H - horizon; gap = small ? 74 : Math.max(96, Math.min(128, W * .08)); unit = gap / 110;
    sprites = [pineapple(false), pineapple(true), maize(1), maize(-1)];
    pond = small ? { x: W * .2, y: horizon + D * .7, rx: W * .22, ry: D * .15 } : { x: W * .15, y: horizon + D * .72, rx: W * .13, ry: D * .17 };
    stars = Array.from({ length: 60 }, (_, i) => [(i * 137.5) % W, (i * 71.3) % (horizon * .85), i % 3 ? 1 : 1.7]);

    const first = small ? 0 : -3, corn = small ? 2 : 4;
    plants = [];
    for (let z = 9, r = 0; z > .8; z -= .1 + z * .085, r++) {
      const s = 1 / z, y = horizon + D * .9 * s, lastCol = Math.ceil((W / 2 + 90) / (gap * s));
      for (let i = first; i <= Math.min(lastCol, 44); i++) {
        const id = Math.abs((i * 73 + 11) ^ (r * 151)), isCorn = i >= corn;
        plants.push({ x: W / 2 + i * gap * s + (id % 7 - 3) * s * 2, y, s, id, z, r,
          img: isCorn ? sprites[2 + id % 2] : sprites[id % 4 === 0 ? 1 : 0], k: unit * s * (isCorn ? .8 : .64) });
      }
    }
    // Le lointain bouge à peine : il est peint une seule fois sur un calque.
    far = document.createElement('canvas'); far.width = canvas.width; far.height = canvas.height;
    const layer = far.getContext('2d'); layer.setTransform(dpr, 0, 0, dpr, 0, 0);
    plants = plants.filter(p => {
      if (p.s > .27) return true;
      const w = p.img.width * p.k, h = p.img.height * p.k;
      layer.drawImage(p.img, p.x - w / 2, p.y - h, w, h);
      return false;
    });
    blades = Array.from({ length: small ? 70 : 190 }, (_, i) => {
      const t = ((i * 61) % 100) / 100, y = horizon + D * (.06 + .94 * t * t), edge = fieldEdge(y);
      return { x: ((i * 97.3) % 100) / 100 * edge, y, h: 5 + 15 * (y - horizon) / D };
    }).filter(b => inPond(b.x, b.y) > 1.35);
    const lane = fieldEdge(horizon + D * .3) - 46 * unit;
    pigs = [{ y: .3, size: 1, from: .3, speed: 15, at: 0 }, { y: .24, size: .8, from: .62, speed: 11, at: 5 }, { y: .34, size: .62, from: .08, speed: 19, at: 9 }]
      .slice(0, small ? 2 : 3).map(p => ({ ...p, lane, y: horizon + D * p.y, size: p.size * (small ? .6 : unit * .92) }));
  }
  const fieldEdge = y => W / 2 + (small ? -.55 : -3.6) * gap * (y - horizon) / (D * .9);
  const inPond = (x, y) => Math.hypot((x - pond.x) / pond.rx, (y - pond.y) / pond.ry);

  // ---------- Décor ----------
  function hill(base, height, shift, color) {
    ctx.fillStyle = color; ctx.beginPath(); ctx.moveTo(0, horizon + 2);
    for (let x = 0; x <= W + 20; x += 20) ctx.lineTo(x, base - height * (.55 + .45 * Math.sin(x / 210 + shift) * Math.cos(x / 370 + shift * 2)));
    ctx.lineTo(W, horizon + 2); ctx.fill();
  }
  function sky(t, now) {
    if (C === PALETTES.dark) stars.forEach(([x, y, r], i) => { ctx.fillStyle = `rgba(240,245,225,${.35 + .3 * Math.sin(t * 1.3 + i)})`; ctx.fillRect(x, y, r, r); });
    const rise = calm ? 1 : 1 - Math.pow(1 - Math.min(1, (now - born) / 2200), 3), radius = small ? 36 : Math.min(80, W * .052);
    const sx = W * (small ? .82 : .8), sy = small ? horizon + radius * (1.1 - .9 * rise) : horizon - horizon * .5 * rise + radius * (1 - rise);
    const halo = ctx.createRadialGradient(sx, sy, radius * .8, sx, sy, radius * 3.4);
    halo.addColorStop(0, `rgba(${C.halo},.42)`); halo.addColorStop(1, `rgba(${C.halo},0)`);
    ctx.fillStyle = halo; ctx.fillRect(sx - radius * 4, sy - radius * 4, radius * 8, radius * 8);
    ctx.fillStyle = C.orb; ctx.beginPath(); ctx.arc(sx, sy, radius, 0, 7); ctx.fill();
    if (!small) [[.62, .2, 1], [.9, .36, .75], [.7, .54, .6]].forEach(([x, y, k], i) => {
      const cx = ((x * W + t * (5 + i * 2)) % (W * .62)) + W * .52, cy = horizon * y;
      ctx.fillStyle = `rgba(${C.cloud},${C === PALETTES.dark ? .1 : .62})`; ctx.beginPath();
      [[0, 0, 62, 17], [-34, 3, 36, 13], [22, -14, 34, 21], [-8, -11, 28, 18]].forEach(([dx, dy, a, b]) => { ctx.moveTo(cx + (dx + a) * k, cy + dy * k); ctx.ellipse(cx + dx * k, cy + dy * k, a * k, b * k, 0, 0, 7); });
      ctx.fill();
    });
    hill(horizon, small ? 26 : 62, 1 + scrollY / 2400, C.hills[0]);
    hill(horizon + 4, small ? 14 : 32, 3.4 + scrollY / 1400, C.hills[1]);
  }
  function ground(t) {
    const g = ctx.createLinearGradient(0, horizon, 0, H); g.addColorStop(0, C.grass[0]); g.addColorStop(1, C.grass[1]);
    ctx.fillStyle = g; ctx.fillRect(0, horizon, W, D);
    ctx.fillStyle = C.soil; ctx.beginPath(); ctx.moveTo(W / 2, horizon); ctx.lineTo(fieldEdge(H), H); ctx.lineTo(W, H); ctx.lineTo(W, horizon); ctx.fill();
    ctx.fillStyle = C.row;
    for (let i = small ? 0 : -3; i < 40; i++) { ctx.beginPath(); ctx.moveTo(W / 2, horizon); ctx.lineTo(W / 2 + (i - .27) * gap * 1.12, H); ctx.lineTo(W / 2 + (i + .27) * gap * 1.12, H); ctx.fill(); }
    ctx.strokeStyle = C.blade; ctx.lineWidth = 1.8; ctx.lineCap = 'round'; ctx.beginPath();
    blades.forEach((b, i) => { const s = calm ? 0 : Math.sin(t * 1.6 + b.x * .02) * b.h * .3; for (const k of [-1, 0, 1]) { ctx.moveTo(b.x + k * 2, b.y); ctx.lineTo(b.x + k * b.h * .35 + s, b.y - b.h * (k ? .8 : 1)); } });
    ctx.stroke();
  }

  // ---------- Étang et tilapias ----------
  function fish(x, y, angle, size, flip, wag) {
    ctx.save(); ctx.translate(x, y); ctx.rotate(angle); ctx.scale(size, size * flip);
    const body = ctx.createLinearGradient(0, -17, 0, 17); body.addColorStop(0, C.fish[0]); body.addColorStop(.75, C.fish[1]);
    ctx.fillStyle = C.fish[2]; ctx.beginPath(); ctx.moveTo(-26, 0); ctx.quadraticCurveTo(-40, -8 + wag * 6, -50, -17 + wag * 9); ctx.quadraticCurveTo(-43, wag * 7, -50, 17 + wag * 9); ctx.quadraticCurveTo(-40, 8 + wag * 6, -26, 0); ctx.fill();
    ctx.beginPath(); ctx.moveTo(16, -13); ctx.quadraticCurveTo(-4, -29, -24, -15); ctx.lineTo(-20, -7); ctx.fill();
    ctx.beginPath(); ctx.moveTo(0, 13); ctx.quadraticCurveTo(-10, 25, -20, 17); ctx.lineTo(-16, 8); ctx.fill();
    ctx.fillStyle = body; ctx.beginPath(); ctx.moveTo(35, 1); ctx.bezierCurveTo(22, -20, -10, -21, -30, -3); ctx.lineTo(-30, 4); ctx.bezierCurveTo(-10, 20, 22, 18, 35, 1); ctx.fill();
    ctx.strokeStyle = C.fish[0]; ctx.globalAlpha = .55; ctx.lineWidth = 2.4; ctx.beginPath(); for (let k = -18; k < 15; k += 8) { ctx.moveTo(k, -12); ctx.quadraticCurveTo(k + 4, -2, k, 8); } ctx.stroke(); ctx.globalAlpha = 1;
    ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.arc(24, -4, 4, 0, 7); ctx.fill(); ctx.fillStyle = '#10201A'; ctx.beginPath(); ctx.arc(24.8, -4, 2.3, 0, 7); ctx.fill();
    ctx.restore();
  }
  function ripple(x, y, age, size) {
    if (age < 0 || age > 1) return;
    ctx.strokeStyle = `rgba(${C.foam},${(1 - age) * .85})`; ctx.lineWidth = 2;
    for (const k of [1, .55]) { ctx.beginPath(); ctx.ellipse(x, y, size * (.3 + age) * k, size * (.3 + age) * k * .3, 0, 0, 7); ctx.stroke(); }
  }
  function water(t) {
    ctx.fillStyle = C.bank; ctx.beginPath(); ctx.ellipse(pond.x, pond.y + 2, pond.rx * 1.08, pond.ry * 1.15, 0, 0, 7); ctx.fill();
    const g = ctx.createLinearGradient(0, pond.y - pond.ry, 0, pond.y + pond.ry); g.addColorStop(0, C.water[0]); g.addColorStop(1, C.water[1]);
    ctx.save(); ctx.fillStyle = g; ctx.beginPath(); ctx.ellipse(pond.x, pond.y, pond.rx, pond.ry, 0, 0, 7); ctx.fill(); ctx.clip();
    for (let i = 0; i < 6; i++) { // ombres des poissons qui tournent sous la surface
      const a = t * (.22 + i * .025) + i * 1.05, x = pond.x + Math.cos(a) * pond.rx * (.38 + i * .08), y = pond.y + Math.sin(a) * pond.ry * (.34 + i * .09);
      ctx.fillStyle = `rgba(8,40,48,.35)`; ctx.beginPath(); ctx.ellipse(x, y, 17 * unit, 5 * unit, Math.atan2(Math.cos(a) * pond.ry, -Math.sin(a) * pond.rx), 0, 7); ctx.fill();
    }
    ctx.strokeStyle = `rgba(${C.foam},.45)`; ctx.lineWidth = 1.5; ctx.beginPath();
    for (let i = 0; i < 9; i++) { const y = pond.y - pond.ry + (i + .5) * pond.ry / 4.5, x = pond.x + Math.sin(i * 2.4 + t * .4) * pond.rx * .5; ctx.moveTo(x - 16 * unit, y); ctx.quadraticCurveTo(x, y - 3, x + 16 * unit, y); }
    ctx.stroke(); ctx.restore();
  }
  function leaps(t) {
    const size = small ? .62 : unit * .95;
    [[-.62, .2, 0, 5.2], [.55, -.35, 1.9, 6.4], [-.1, .62, 3.6, 7.3]].forEach(([a, b, delay, period], i) => {
      const local = calm ? (i ? 9 : .65) : (t + delay) % period, p = local / 1.3;
      const x0 = pond.x + a * pond.rx, x1 = pond.x + b * pond.rx, y = pond.y + (i - 1) * pond.ry * .3, top = Math.min(D * .52, 150 * unit);
      ripple(x0, y, local / 1.1, 34 * unit); ripple(x1, y, (local - 1.25) / 1.1, 42 * unit);
      if (p > 1) return;
      const dir = Math.sign(x1 - x0), x = x0 + (x1 - x0) * p, up = 4 * top * p * (1 - p), slope = Math.atan2(-4 * top * (1 - 2 * p), (x1 - x0));
      ctx.save(); ctx.beginPath(); ctx.rect(x - 80, 0, 160, y + 3); ctx.clip();
      fish(x, y - up + 8, slope, size, dir, calm ? 0 : Math.sin(t * 22)); ctx.restore();
      ctx.fillStyle = `rgba(${C.foam},${.9 * (1 - p)})`;
      for (let k = 0; k < 6; k++) { const q = p * 1.5; ctx.beginPath(); ctx.arc(x0 + (k - 2.5) * 13 * q * unit, y - (46 + k % 3 * 16) * q * (1.1 - q) * unit * 2, 2.6 * unit, 0, 7); ctx.fill(); }
    });
  }

  // ---------- Porcs ----------
  function pig(p, t) {
    // Aller-retour dans le pré, avec une pause pour fouiller le sol à chaque bout.
    const min = 40 * p.size, span = Math.max(40, p.lane - min - 40 * p.size), walk = span / (p.speed * (small ? .6 : 1)), rest = 3.2, cycle = 2 * (walk + rest);
    const c = calm ? walk * p.from : (t + p.at + walk * p.from) % cycle, back = c >= walk + rest, c1 = back ? c - walk - rest : c, moving = c1 < walk && !calm;
    const f = Math.min(1, c1 / walk), x = min + span * (back ? 1 - f : f), step = moving ? t * 7 + p.at : 0, snout = moving ? 0 : .2 + (calm ? 0 : Math.sin(t * 6) * .05);
    const [skin, shade, dark] = C.pig;
    ctx.fillStyle = 'rgba(10,30,15,.25)'; ctx.beginPath(); ctx.ellipse(x, p.y + 1, 44 * p.size, 6 * p.size, 0, 0, 7); ctx.fill();
    ctx.save(); ctx.translate(x, p.y - (moving ? Math.abs(Math.sin(step)) * 1.6 * p.size : 0)); ctx.scale(p.size * (back ? -1 : 1), p.size);
    const leg = (lx, phase, color) => { ctx.save(); ctx.translate(lx, -20); ctx.rotate(moving ? Math.sin(step + phase) * .42 : 0); ctx.fillStyle = color; ctx.beginPath(); ctx.moveTo(-6, -4); ctx.lineTo(6, -4); ctx.lineTo(3.8, 17); ctx.lineTo(-3.8, 17); ctx.fill(); ctx.fillStyle = dark; ctx.fillRect(-4, 16, 8, 4); ctx.restore(); };
    leg(-19, Math.PI, shade); leg(19, 0, shade);
    ctx.strokeStyle = shade; ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(-37, -42); ctx.bezierCurveTo(-50, -44, -47, -56, -41, -52); ctx.bezierCurveTo(-37, -47, -48, -45, -51, -52 + Math.sin(t * 5) * 2); ctx.stroke();
    const body = ctx.createLinearGradient(0, -62, 0, -14); body.addColorStop(0, skin); body.addColorStop(1, shade);
    ctx.fillStyle = body; ctx.beginPath(); ctx.moveTo(-39, -36); ctx.bezierCurveTo(-40, -58, -14, -62, 4, -58); ctx.bezierCurveTo(26, -60, 38, -50, 38, -36); ctx.bezierCurveTo(37, -18, 16, -14, 0, -14); ctx.bezierCurveTo(-20, -13, -38, -18, -39, -36); ctx.fill();
    ctx.fillStyle = dark; ctx.globalAlpha = .55; ctx.beginPath(); ctx.ellipse(-16, -47, 9, 6, .3, 0, 7); ctx.ellipse(8, -36, 6, 5, 0, 0, 7); ctx.fill(); ctx.globalAlpha = 1;
    leg(-26, 0, skin); leg(25, Math.PI, skin);
    ctx.save(); ctx.translate(33, -41); ctx.rotate(snout * 2.2);
    ctx.fillStyle = body; ctx.beginPath(); ctx.moveTo(-8, -16); ctx.bezierCurveTo(8, -19, 17, -9, 27, -5); ctx.lineTo(27, 8); ctx.bezierCurveTo(14, 13, 2, 16, -8, 13); ctx.fill();
    ctx.fillStyle = shade; ctx.beginPath(); ctx.ellipse(27, 1.5, 4, 7, 0, 0, 7); ctx.fill();
    ctx.fillStyle = dark; ctx.beginPath(); ctx.arc(28, -.5, 1.3, 0, 7); ctx.arc(28, 4, 1.3, 0, 7); ctx.arc(11, -6, 2.1, 0, 7); ctx.fill();
    ctx.fillStyle = shade; ctx.beginPath(); ctx.moveTo(-5, -13); ctx.quadraticCurveTo(-1, -30, 9, -25); ctx.quadraticCurveTo(12, -14, 4, -9); ctx.fill();
    ctx.restore(); ctx.restore();
  }

  function plant(p, t, now) {
    const age = calm ? 1 : Math.min(1, Math.max(0, (now - born - 200 - p.r * 45 - (p.id % 9) * 45) / 900));
    if (!age) return;
    const grow = 1 - Math.pow(1 - age, 3) + Math.sin(age * Math.PI) * .12;
    let bend = calm ? 0 : Math.sin(t * 1.1 + p.x * .006 + p.z) * .07 + Math.sin(t * 2.3 + p.id) * .015;
    if (pointer) { const dx = p.x - pointer.x, d = Math.hypot(dx, p.y - 40 - pointer.y); if (d < 190) bend += Math.sign(dx || 1) * (1 - d / 190) * .4; }
    const w = p.img.width * p.k * grow, h = p.img.height * p.k * grow;
    ctx.save(); ctx.translate(p.x, p.y); ctx.transform(1, 0, -bend, 1, 0, 0); ctx.drawImage(p.img, -w / 2, -h, w, h); ctx.restore();
  }

  function draw(now) {
    const t = now / 1000;
    ctx.clearRect(0, 0, W, H);
    sky(t, now); ground(t); water(t);
    pigs.slice().sort((a, b) => a.y - b.y).forEach(p => pig(p, t));
    ctx.globalAlpha = calm ? 1 : Math.min(1, (now - born) / 900); ctx.drawImage(far, 0, 0, W, H); ctx.globalAlpha = 1;
    plants.forEach(p => plant(p, t, now));
    leaps(t);
  }
  function loop(now) {
    frame = 0;
    // Sur un appareil lent, on réduit la définition plutôt que la fluidité.
    if (now - previous > 30 && now - previous < 200) slow++; else slow = Math.max(0, slow - 1);
    previous = now;
    if (slow > 45 && quality > .8) { quality = quality > 1 ? 1 : .75; slow = 0; setup(); }
    draw(now); play();
  }
  function play() { if (!frame && visible && !calm && !document.hidden) frame = requestAnimationFrame(loop); }
  function refresh() { setup(); draw(performance.now()); play(); }

  born = performance.now();
  refresh();
  document.fonts?.ready.then(refresh);
  new ResizeObserver(refresh).observe(hero);
  addEventListener('themechange', refresh);
  document.addEventListener('visibilitychange', play);
  new IntersectionObserver(([e]) => { visible = e.isIntersecting; play(); }).observe(hero);
  hero.addEventListener('pointermove', e => { const b = canvas.getBoundingClientRect(); pointer = { x: e.clientX - b.left, y: e.clientY - b.top }; });
  hero.addEventListener('pointerleave', () => { pointer = null; });
})();
