import { createCrane } from './blueprint.js';

const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
const ease = (t) => t * t * (3 - 2 * t);

/* Чертежи крана: поза задаётся data-атрибутами */
$$('[data-crane]').forEach((el) => {
  const d = el.dataset;
  const crane = createCrane(el, { axles: +d.axles || 5, color: d.color, wire: !!d.wire });
  const load = +d.load || 0;
  crane.pose({ angle: +d.angle || 0, ext: +d.ext || 0, load, drop: load ? 190 : 62, explode: +d.explode || 0 });
});

/* Прелоудер ждёт фото первого экрана, затем кран выезжает (стили .hero__crane) */
{
  const root = document.documentElement;
  if (root.classList.contains('intro')) {
    const count = $('[data-count]');
    let real = 0.4, shown = 0;
    const slow = setTimeout(() => { real = 1; }, 5000); // на медленной сети страницу не держим
    $('.hero__crane img').decode().catch(() => {}).finally(() => { real = 1; clearTimeout(slow); });
    requestAnimationFrame(function tick() {
      shown = Math.min(real, shown + 0.02);
      count.textContent = Math.round(shown * 100);
      root.style.setProperty('--load', shown);
      if (shown < 1) requestAnimationFrame(tick); else root.classList.add('ready');
    });
  }
}

/* Меню */
const menu = $('[data-menu]');
$('[data-menu-open]').addEventListener('click', () => menu.showModal());
$('[data-menu-close]').addEventListener('click', () => menu.close());
$$('a', menu).forEach((a) => a.addEventListener('click', () => menu.close()));

/* Появление блоков */
const seen = new IntersectionObserver((items) => items.forEach((i) => {
  if (!i.isIntersecting) return;
  seen.unobserve(i.target);
  i.target.classList.add('is-in');
}), { threshold: 0.15 });
$$('[data-reveal]').forEach((el) => seen.observe(el));

/* Сцены, привязанные к прокрутке */
const progress = (el) => { const r = el.getBoundingClientRect(); return clamp(-r.top / Math.max(1, r.height - innerHeight)); };

/* Услуги: скролл перематывает ролик с краном, тексты появляются на своих кадрах */
const services = $('[data-services]'), film = $('[data-services-video]', services), bar = $('[data-services-bar]', services);
const wide = matchMedia('(min-width: 1024px), (orientation: landscape) and (max-height: 559.98px)'); // то же условие в global.css
const FPS = 30, last = +services.dataset.last;
const scenes = $$('[data-scene]', services).map((el) => { const [a, b] = el.dataset.scene.split(' ').map(Number); return { el, a, b }; });
let frame = -1, near = false, playing = false, source = '';
const FADE = 9;
const paintScenes = () => {
  scenes.forEach(({ el, a, b }) => {
    const show = Math.min(a <= 0 ? 1 : clamp((frame - a) / FADE), b >= last ? 1 : clamp((b - frame) / FADE));
    const away = frame < (a + b) / 2 ? 1 : -1;
    el.style.setProperty('--show', ease(show).toFixed(3));
    el.style.setProperty('--dy', `${((1 - ease(show)) * 36 * away).toFixed(1)}px`);
    el.classList.toggle('is-on', show > 0.5);
  });
  bar.style.transform = `scaleX(${(frame / last).toFixed(4)})`;
};
const seekFilm = () => {
  if (film.readyState < 1 || film.seeking) return; // пока кадр ищется, новый не просим; следующий придёт с 'seeked'
  const t = (Math.round(frame) + 0.5) / FPS;
  if (Math.abs(film.currentTime - t) > 0.5 / FPS) film.currentTime = Math.min(t, film.duration - 0.01);
};
const playServices = () => { // кадр плавно догоняет прокрутку: колесо мыши не даёт рывков
  const goal = progress(services) * last, d = goal - frame;
  frame = frame < 0 || Math.abs(d) < 0.05 || Math.abs(d) > 120 ? goal : frame + d * 0.16;
  paintScenes(); seekFilm();
  playing = near && frame !== goal;
  if (playing) requestAnimationFrame(playServices);
};
const drawServices = () => { if (near && !playing) { playing = true; requestAnimationFrame(playServices); } };
const loadFilm = async () => {
  const src = `/video/services${wide.matches ? '' : '-tall'}`;
  if (calm || !near || source === src) return;
  source = src;
  film.poster = `${src}.webp`;
  try { // целиком в память: перемотка не зависит от сети и поддержки Range на сервере
    const res = await fetch(`${src}.mp4`);
    if (!res.ok) throw new Error(res.status);
    const url = URL.createObjectURL(await res.blob());
    if (source !== src) { URL.revokeObjectURL(url); return; }
    if (film.src) URL.revokeObjectURL(film.src);
    film.src = url;
    film.load();
    await film.play().then(() => film.pause()).catch(() => {}); // iOS рисует кадры только после play()
    seekFilm();
  } catch { if (source === src) source = ''; }
};
if (!calm) {
  services.classList.add('is-scrub');
  film.addEventListener('seeked', seekFilm);
  film.addEventListener('loadeddata', seekFilm);
  wide.addEventListener('change', loadFilm);
  new IntersectionObserver(([i]) => { near = i.isIntersecting; if (near) { loadFilm(); drawServices(); } }, { rootMargin: '150% 0px' }).observe(services);
  frame = 0; paintScenes();
  services.addEventListener('focusin', (e) => { // Tab ведёт к кадрам той услуги, чья кнопка в фокусе
    const s = scenes.find(({ el }) => el.contains(e.target));
    if (!s || !e.target.matches(':focus-visible')) return;
    scrollTo({ top: services.offsetTop + ((s.a + s.b) / 2 / last) * (services.offsetHeight - innerHeight), behavior: 'instant' });
  });
}

/* Подвал: кран проезжает вдоль названия */
const road = $('[data-road]'), truck = $('[data-truck]');
const drawRoad = () => {
  const r = road.getBoundingClientRect();
  if (!truck || calm || r.top > innerHeight) return;
  const p = clamp((innerHeight - r.top) / Math.min(innerHeight * 0.8, r.height + 350));
  truck.style.transform = `translateX(${(p - 1) * 90}vw)`;
};

/* Шапка прячется при прокрутке вниз */
const header = $('[data-header]');
let lastY = scrollY, queued = false;
const draw = () => {
  queued = false;
  const y = scrollY;
  header.classList.toggle('is-solid', y > 40);
  if (Math.abs(y - lastY) > 4) { header.classList.toggle('is-hidden', y > lastY && y > 200); lastY = y; }
  drawServices(); drawRoad();
};
const ask = () => { if (!queued) { queued = true; requestAnimationFrame(draw); } };
addEventListener('scroll', ask, { passive: true });
addEventListener('resize', ask);
draw();

/* Форма. Кнопки «обсудить» подставляют тему в сообщение */
const form = $('[data-form]'), status = $('[data-status]', form), message = form.elements.message;
const grow = () => { message.style.height = 'auto'; message.style.height = `${message.scrollHeight + 1}px`; };
message.addEventListener('input', grow);
$$('[data-request]').forEach((a) => a.addEventListener('click', () => {
  if (!message.value || message.dataset.auto === message.value) { message.value = message.dataset.auto = a.dataset.request; grow(); }
}));
const check = (f) => {
  const v = f.value.trim();
  let err = '';
  if (f.type === 'checkbox') err = f.checked ? '' : 'Нужно согласие';
  else if (!v) err = 'Заполните поле';
  else if (f.name === 'email' && !/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(v)) err = 'Проверьте адрес почты';
  else if (f.name === 'phone' && !/^\d{10,15}$/.test(v.replace(/[\s()+-]/g, ''))) err = 'Проверьте номер телефона';
  $(`#e-${f.name}`).textContent = err;
  f.setAttribute('aria-invalid', !!err);
  return !err;
};
const required = $$('[required]', form);
required.forEach((f) => f.addEventListener(f.type === 'checkbox' ? 'change' : 'input', () => f.hasAttribute('aria-invalid') && check(f)));
form.addEventListener('submit', async (e) => {
  e.preventDefault();
  status.textContent = '';
  const bad = required.filter((f) => !check(f));
  if (bad.length) { bad[0].focus(); return; }
  if (form.elements.website.value) return;
  if (!form.dataset.endpoint) { status.textContent = 'Это демо: поля заполнены верно, но заявка никуда не отправлена.'; return; }
  const button = $('button[type=submit]', form);
  button.disabled = true;
  try {
    const { website, agree, ...data } = Object.fromEntries(new FormData(form));
    const res = await fetch(form.dataset.endpoint, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data) });
    if (!res.ok) throw new Error(res.status);
    form.reset(); grow();
    status.textContent = 'Спасибо! Заявка отправлена.';
  } catch { status.textContent = 'Не получилось отправить. Попробуйте ещё раз или позвоните нам.'; }
  button.disabled = false;
});
