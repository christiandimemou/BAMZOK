(() => {
  const root = document.documentElement;
  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const all = (s, el = document) => [...el.querySelectorAll(s)];
  const one = s => document.querySelector(s);

  // Thème clair ou sombre, mémorisé
  one('[data-theme-toggle]').addEventListener('click', () => {
    root.dataset.theme = root.dataset.theme === 'dark' ? 'light' : 'dark';
    try { localStorage.setItem('theme', root.dataset.theme); } catch (e) { /* navigation privée */ }
    dispatchEvent(new Event('themechange'));
  });

  // Menu mobile
  const burger = one('[data-menu]');
  const setMenu = open => {
    root.classList.toggle('menu-open', open);
    burger.setAttribute('aria-expanded', open);
  };
  burger.addEventListener('click', () => setMenu(!root.classList.contains('menu-open')));
  addEventListener('keydown', e => {
    if (e.key === 'Escape' && root.classList.contains('menu-open')) { setMenu(false); burger.focus(); }
  });
  matchMedia('(min-width: 1181px)').addEventListener('change', () => setMenu(false));

  // Défilement : en-tête, tige du parcours, progression de lecture
  const top = one('[data-top]'), stem = one('[data-stem]'), bar = one('[data-progress]');
  const jump = one('[data-jump]'), up = one('[data-jump-up]'), down = one('[data-jump-down]');
  let queued = false;
  const onScroll = () => {
    queued = false;
    const y = scrollY;
    top.classList.toggle('solid', y > 30);
    const end = root.scrollHeight - innerHeight;
    jump.hidden = end < 300;
    up.setAttribute('aria-disabled', y < 10);
    down.setAttribute('aria-disabled', y > end - 10);
    if (stem && !calm) {
      const box = stem.getBoundingClientRect();
      stem.style.setProperty('--grow', Math.min(1, Math.max(0, (innerHeight * .72 - box.top) / box.height)));
    }
    if (bar) bar.style.setProperty('--p', Math.min(1, y / Math.max(1, root.scrollHeight - innerHeight)));
  };
  const queue = () => { if (!queued) { queued = true; requestAnimationFrame(onScroll); } };
  addEventListener('scroll', queue, { passive: true });
  new ResizeObserver(queue).observe(document.body);
  // Flèches : tout en haut, tout en bas (défilement animé par le CSS)
  up.addEventListener('click', () => scrollTo(0, 0));
  down.addEventListener('click', () => scrollTo(0, root.scrollHeight));
  onScroll();

  // Sommaire : la partie en cours de lecture est signalée
  const toc = all('.toc a').map(a => [a, document.getElementById(a.hash.slice(1))]);
  const markToc = () => {
    if (!toc.length) return;
    const atEnd = scrollY >= root.scrollHeight - innerHeight - 4;
    let current = toc.findLastIndex(([, h]) => h.offsetParent && h.getBoundingClientRect().top < 140);
    // En bas de page, une partie courte peut ne jamais atteindre le haut : on suit alors l'adresse.
    const asked = toc.findIndex(([a]) => a.hash === location.hash);
    if (asked > current && toc[asked][1].getBoundingClientRect().bottom < innerHeight && atEnd) current = asked;
    toc.forEach(([a], i) => { if (i === current) a.setAttribute('aria-current', 'location'); else a.removeAttribute('aria-current'); });
  };
  addEventListener('scroll', markToc, { passive: true });
  addEventListener('hashchange', markToc);
  markToc();

  // Apparitions, une seule fois
  const reveal = new IntersectionObserver(entries => entries.filter(e => e.isIntersecting).forEach((e, i) => {
    e.target.style.transitionDelay = `${i * 90}ms`;
    e.target.classList.add('in');
    setTimeout(() => { e.target.style.transitionDelay = ''; }, 1000 + i * 90);
    reveal.unobserve(e.target);
  }), { rootMargin: '0px 0px -8% 0px' });
  all('[data-reveal]').forEach(el => reveal.observe(el));

  // Les illustrations ne s'animent que lorsqu'elles sont visibles
  const live = new IntersectionObserver(entries => entries.forEach(e => e.target.classList.toggle('live', e.isIntersecting)));
  all('.scene, .panels li').forEach(el => live.observe(el));

  // Livre qui suit le pointeur
  if (!calm && matchMedia('(hover: hover)').matches) all('[data-tilt]').forEach(el => {
    el.addEventListener('pointermove', e => {
      const b = el.getBoundingClientRect();
      el.style.setProperty('--rx', ((e.clientX - b.left) / b.width - .5) * 26);
      el.style.setProperty('--ry', ((e.clientY - b.top) / b.height - .5) * -14);
    });
    el.addEventListener('pointerleave', () => { el.style.removeProperty('--rx'); el.style.removeProperty('--ry'); });
  });

  // Filtres
  all('[data-filter-root]').forEach(box => {
    const buttons = all('[data-filter]', box);
    const apply = button => {
      buttons.forEach(b => b.setAttribute('aria-pressed', b === button));
      all('[data-cat]', box).forEach(el => { el.hidden = !!button.dataset.filter && el.dataset.cat !== button.dataset.filter; });
      all('.scenes', box).forEach(el => el.classList.toggle('filtered', !!button.dataset.filter));
    };
    buttons.forEach(b => b.addEventListener('click', () => {
      if (document.startViewTransition && !calm) document.startViewTransition(() => apply(b)); else apply(b);
    }));
  });

  // Questions fréquentes : recherche sans tenir compte des accents, ouverture par lien direct
  const faq = one('[data-faq]');
  if (faq && one('[data-faq-search]')) {
    const plain = s => s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[’']/g, ' ').toLowerCase();
    const items = all('.qa', faq).map(el => [el, plain(el.textContent)]);
    const groups = all('.faq-group', faq), status = one('[data-faq-status]'), input = one('#faq-q');
    one('[data-faq-search]').hidden = false;
    input.addEventListener('input', () => {
      const terms = plain(input.value).split(/\s+/).filter(Boolean);
      let found = 0;
      items.forEach(([el, text]) => { el.hidden = !terms.every(w => text.includes(w)); found += !el.hidden; });
      groups.forEach(g => {
        g.hidden = !g.querySelector('.qa:not([hidden])');
        one(`.toc a[href="#${g.querySelector('h2').id}"]`).parentElement.hidden = g.hidden;
      });
      one('[data-faq-none]').hidden = found > 0;
      one('.toc').hidden = !found;
      status.textContent = terms.length && found ? `${found} ${found > 1 ? status.dataset.many : status.dataset.one}` : '';
      markToc();
    });
    const openLinked = () => { const el = location.hash && document.getElementById(location.hash.slice(1)); if (el && el.matches('.qa')) el.open = true; };
    addEventListener('hashchange', openLinked); openLinked();
  }

  // Photos en grand
  all('[data-zoom]').forEach(link => link.addEventListener('click', e => {
    e.preventDefault();
    const box = document.createElement('dialog'), img = new Image(), close = document.createElement('button');
    box.className = 'zoom';
    img.src = link.href; img.alt = link.dataset.zoom;
    close.className = 'btn sun'; close.textContent = root.lang === 'en' ? 'Close' : 'Fermer';
    close.onclick = () => box.close();
    box.append(img, close);
    box.addEventListener('click', ev => { if (ev.target === box) box.close(); });
    box.addEventListener('close', () => box.remove());
    document.body.append(box);
    box.showModal();
  }));

  // YouTube : rien n'est chargé avant le clic
  all('[data-youtube]').forEach(b => b.addEventListener('click', () => {
    const f = document.createElement('iframe');
    f.src = `https://www.youtube-nocookie.com/embed/${encodeURIComponent(b.dataset.youtube)}?autoplay=1`;
    f.allow = 'autoplay; encrypted-media; picture-in-picture'; f.allowFullscreen = true;
    f.title = b.getAttribute('aria-label');
    b.replaceWith(f);
  }));

  // Partage natif, très utile sur mobile
  if (navigator.share) all('[data-share]').forEach(b => {
    b.hidden = false;
    b.addEventListener('click', () => navigator.share({ title: document.title, url: location.href }).catch(() => {}));
  });
  all('[data-print]').forEach(b => b.addEventListener('click', () => print()));
})();
