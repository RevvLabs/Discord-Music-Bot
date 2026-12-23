// The bot the visitor designs. Kept in this browser only.
const BOT = { name: '', prefix: '.', color: '5CC9D6' };
try {
  const saved = JSON.parse(localStorage.getItem('bot')) || {};
  if (typeof saved.name === 'string') BOT.name = saved.name;
  if (/^[.!?-]$/.test(saved.prefix)) BOT.prefix = saved.prefix;
  if (/^[0-9A-F]{6}$/.test(saved.color)) BOT.color = saved.color;
} catch {}
// Characters that would break the quoted value in .env are dropped.
const cleanName = () => BOT.name.replace(/["\\$`\r\n]/g, '').trim().slice(0, 32);
const showBot = () => {
  document.querySelectorAll('[data-name]').forEach((e) => { e.textContent = cleanName() || 'Mewzik'; });
  document.querySelectorAll('[data-prefix]').forEach((e) => { e.textContent = BOT.prefix; });
  document.documentElement.style.setProperty('--bot', `#${BOT.color}`);
};
showBot();

const maker = document.querySelector('#maker');
if (maker) {
  maker.elements.name.value = BOT.name;
  maker.elements.prefix.value = BOT.prefix;
  maker.elements.color.value = BOT.color;
  maker.oninput = () => {
    BOT.name = maker.elements.name.value;
    BOT.prefix = maker.elements.prefix.value;
    BOT.color = maker.elements.color.value;
    showBot();
    try { localStorage.setItem('bot', JSON.stringify(BOT)); } catch {}
  };
  maker.onsubmit = (e) => { e.preventDefault(); location.href = 'host.html'; };
}

// Put those choices into the .env box of the hosting guide.
const envBox = [...document.querySelectorAll('.full')].find((f) => f.textContent.includes('BOT_NAME ='));
if (envBox && (cleanName() || BOT.prefix !== '.' || BOT.color !== '5CC9D6')) {
  const walk = document.createTreeWalker(envBox.querySelector('code'), NodeFilter.SHOW_TEXT);
  while (walk.nextNode()) {
    const n = walk.currentNode;
    n.data = n.data
      .replace(/^PREFIX = ".*"/m, () => `PREFIX = "${BOT.prefix}"`)
      .replace(/^BOT_NAME = ".*"/m, () => `BOT_NAME = "${cleanName() || 'Mewzik'}"`)
      .replace(/^EMBED_COLOR = \w+/m, () => `EMBED_COLOR = ${BOT.color}`);
  }
  const note = document.createElement('p');
  note.className = 'filled';
  note.textContent = `The name, prefix and colour you chose for ${cleanName() || 'Mewzik'} are already filled in.`;
  envBox.before(note);
}

const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;

// Inertial wheel scrolling and animated anchor jumps. Falls back to native scroll.
if (!calm && window.Lenis) {
  const lenis = new Lenis({ lerp: 0.09, anchors: { offset: -100 } });
  requestAnimationFrame(function raf(t) { lenis.raf(t); requestAnimationFrame(raf); });
}

const bar = document.querySelector('#progress');
const progress = () => {
  const max = document.documentElement.scrollHeight - innerHeight;
  bar.style.transform = `scaleX(${max > 0 ? scrollY / max : 0})`;
};
addEventListener('scroll', progress, { passive: true });
progress();

const seen = new IntersectionObserver((entries) => {
  entries.filter((e) => e.isIntersecting).forEach((e, i) => {
    e.target.style.transitionDelay = `${i * 70}ms`;
    e.target.classList.add('in');
    seen.unobserve(e.target);
    // Drop the stagger delay afterwards so hover stays instant.
    setTimeout(() => (e.target.style.transitionDelay = ''), 800 + i * 70);
  });
}, { rootMargin: '0px 0px -8% 0px' });
document.querySelectorAll('.reveal').forEach((el) => seen.observe(el));

const links = document.querySelectorAll('.toc a');
if (links.length) {
  const spy = new IntersectionObserver((entries) => {
    for (const e of entries) if (e.isIntersecting)
      links.forEach((a) => a.classList.toggle('on', a.hash === '#' + e.target.id));
  }, { rootMargin: '-25% 0px -65% 0px' });
  document.querySelectorAll('.step').forEach((s) => spy.observe(s));
}

for (const pre of document.querySelectorAll('pre')) {
  const text = pre.textContent.trim(), b = document.createElement('button');
  b.className = 'copy'; b.textContent = 'Copy';
  b.onclick = () => navigator.clipboard.writeText(text).then(() => {
    b.textContent = 'Copied'; setTimeout(() => (b.textContent = 'Copy'), 1500);
  });
  pre.appendChild(b);
}

const q = document.querySelector('#filter');
if (q) {
  const tabs = document.querySelectorAll('.chips button');
  let cat = '', opened = null;
  const apply = () => {
    const term = q.value.trim().toLowerCase().replace(/^[./]/, '');
    let shown = 0;
    for (const s of document.querySelectorAll('section.group')) {
      let any = false;
      for (const card of s.querySelectorAll('.cmd')) {
        const text = card.textContent.replace(/Copy|Usage|Example|You can also type/g, ' ').toLowerCase();
        card.hidden = (cat && s.dataset.cat !== cat) || !text.includes(term);
        if (!card.hidden) { any = true; shown++; }
      }
      s.hidden = !any;
    }
    document.querySelector('#none').hidden = shown > 0;
    // A search that leaves one command opens it. Rows opened by hand are left alone.
    opened?.removeAttribute('open'); opened = null;
    const only = shown === 1 && term && document.querySelector('section.group:not([hidden]) .cmd:not([hidden])');
    if (only && !only.open) { only.open = true; opened = only; }
  };
  q.oninput = apply;
  tabs.forEach((tab) => (tab.onclick = () => {
    cat = tab.dataset.cat;
    tabs.forEach((t) => t.setAttribute('aria-pressed', t === tab));
    apply();
    // Bring the top of the chosen list into view.
    const main = document.querySelector('.cmdmain');
    if (main.getBoundingClientRect().top < 0) main.scrollIntoView();
    tab.scrollIntoView({ block: 'nearest', inline: 'nearest' });
  }));
}
{
  document.querySelectorAll('[data-copy]').forEach((b) => (b.onclick = () =>
    navigator.clipboard.writeText(b.dataset.copy).then(() => {
      b.textContent = 'Copied'; setTimeout(() => (b.textContent = 'Copy'), 1500);
    })));
}

const root = document.documentElement;
const toggle = document.querySelector('.theme');
const system = matchMedia('(prefers-color-scheme: dark)');
const setTheme = (theme) => {
  root.dataset.theme = theme;
  toggle.setAttribute('aria-label', `Switch to ${theme === 'dark' ? 'light' : 'dark'} theme`);
  document.querySelector('meta[name=theme-color]').content = theme === 'dark' ? '#0d2b32' : '#0c343c';
};
const saved = () => { try { return localStorage.getItem('theme'); } catch { return null; } };
setTheme(root.dataset.theme);
toggle.onclick = () => {
  const next = root.dataset.theme === 'dark' ? 'light' : 'dark';
  try { localStorage.setItem('theme', next); } catch {}
  setTheme(next);
};
system.addEventListener('change', (e) => { if (!saved()) setTheme(e.matches ? 'dark' : 'light'); });

// Press / to jump to the command search.
if (q) addEventListener('keydown', (e) => {
  if (e.key !== '/' || e.ctrlKey || e.metaKey || e.altKey || /INPUT|TEXTAREA/.test(e.target.tagName)) return;
  e.preventDefault(); q.focus();
});
