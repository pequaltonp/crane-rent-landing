/* Чертёж крана для прелоудера и меню.
   Рисует автокран в SVG и управляет его позой.
   createCrane(el, {axles, color, wire}) → { pose({angle, ext, load, drop, explode, spin}) }
   angle — подъём стрелы в градусах, ext — выдвижение 0…1, load — видимость груза 0…1,
   explode — разборка на узлы 0…1, spin — поворот колёс в градусах. */
export let createCrane;
{
  let uid = 0;
  const PIVOT = { x: 705, y: 168 };
  const AXLES = {
    3: [178, 690, 794], 4: [158, 262, 690, 794],
    5: [158, 262, 586, 690, 794], 6: [148, 246, 344, 598, 696, 794],
  };
  const PAINT = { yellow: ['#ffcf4a', '#f0ab1d', '#b87808'], white: ['#ffffff', '#e4e8ee', '#a3abb8'] };

  const wheel = (x) => {
    const bolts = Array.from({ length: 8 }, (_, i) => {
      const a = (i * Math.PI) / 4;
      return `<circle cx="${(Math.cos(a) * 14).toFixed(1)}" cy="${(Math.sin(a) * 14).toFixed(1)}" r="1.9" fill="#4a5160"/>`;
    }).join('');
    return `<g transform="translate(${x} 318)"><circle r="42" fill="#14161b"/><circle r="38" fill="none" stroke="#2c3038" stroke-width="5" stroke-dasharray="7 5"/>
      <g data-wheel><circle r="24" fill="#8b93a1"/><circle r="19" fill="#c3c9d2"/>${bolts}<circle r="7" fill="#5d6574"/></g></g>`;
  };

  const markup = (id, axles, wire) => {
    const y = `url(#y${id})`, d = '#1b202b', g = '#7b8493';
    const sections = [4, 3, 2, 1].map((i) => {
      const h = 50 - i * 6;
      return `<g data-section="${i}"><rect x="-600" y="${-28 + i * 3}" width="560" height="${h}" rx="3" fill="${y}"/><rect x="-600" y="${-28 + i * 3}" width="9" height="${h}" fill="${d}"/>
        ${i === 4 ? `<path d="M-600-14h-26l-16 14v14l14 6h28z" fill="${y}"/><circle cx="-630" cy="4" r="13" fill="#e9ecf1"/><circle cx="-630" cy="4" r="5" fill="${d}"/><circle cx="-612" cy="-16" r="9" fill="#e9ecf1"/>` : ''}</g>`;
    }).join('');
    return `<svg class="crane${wire ? ' is-wire' : ''}" viewBox="0 0 1000 362" aria-hidden="true">
      <defs><linearGradient id="y${id}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="var(--p1)"/><stop offset=".55" stop-color="var(--p2)"/><stop offset="1" stop-color="var(--p3)"/></linearGradient>
      <linearGradient id="g${id}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#46536b"/><stop offset=".5" stop-color="#1a2233"/><stop offset="1" stop-color="#0c111c"/></linearGradient>
      <pattern id="s${id}" width="18" height="18" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="18" height="18" fill="#f4f4f4"/><rect width="9" height="18" fill="#d02a2f"/></pattern></defs>
      <ellipse class="crane__shadow" cx="480" cy="359" rx="450" ry="7" fill="#000" opacity=".32"/>
      <g data-part="chassis">
        <path d="M150 262h730l24 14v26H150z" fill="#59616f"/><path d="M196 238h690l18 12v18H196z" fill="${y}"/>
        <path d="M196 262h708v5H196z" fill="#d8dce3"/><rect x="316" y="268" width="${axles > 5 ? 0 : 118}" height="44" rx="5" fill="${g}"/><rect x="${axles > 5 ? 402 : 446}" y="268" width="76" height="44" rx="5" fill="#3d4452"/>
        <path d="M${axles > 5 ? 412 : 456} 278h56m-56 9h56m-56 9h56" stroke="#8b93a1" stroke-width="3"/>
        <rect x="290" y="244" width="20" height="82" fill="${g}"/><rect x="282" y="324" width="36" height="9" fill="#3d4452"/><rect x="852" y="244" width="22" height="82" fill="${g}"/><rect x="844" y="324" width="38" height="9" fill="#3d4452"/>
        <rect x="856" y="250" width="14" height="50" fill="url(#s${id})"/><rect x="888" y="276" width="14" height="10" fill="#d02a2f"/>
        <path d="M330 238v-20h130v20m-86-20v20m43-20v20" fill="none" stroke="${g}" stroke-width="4"/>
      </g>
      <g data-part="wheels">${AXLES[axles].map(wheel).join('')}</g>
      <g data-part="cab">
        <path d="M52 300V226l16-62q3-10 14-10h120q10 0 10 10v112h-8a48 48 0 0 0-92 26z" fill="${y}"/>
        <path d="M66 220l13-48q2-7 9-7h32v55z" fill="url(#g${id})"/><path d="M130 165h62q8 0 8 8v47h-70z" fill="url(#g${id})"/>
        <path d="M137 172l22 0-18 42h-4z" fill="#fff" opacity=".13"/><path d="M125 160v112" stroke="#1b202b" stroke-width="2" opacity=".5"/>
        <rect x="136" y="232" width="20" height="5" rx="2" fill="${d}"/><rect x="42" y="286" width="60" height="22" rx="4" fill="#3d4452"/><rect x="50" y="250" width="17" height="24" rx="4" fill="#fdf6dc"/><rect x="50" y="277" width="13" height="6" fill="#ff8a1f"/>
        <path d="M70 172l-20 6v34" fill="none" stroke="${d}" stroke-width="4"/><rect x="43" y="188" width="12" height="30" rx="3" fill="${d}"/><rect x="146" y="145" width="18" height="10" rx="4" fill="#ff8a1f"/>
      </g>
      <g data-part="turret">
        <rect x="560" y="226" width="160" height="14" fill="#3d4452"/><path d="M524 226v-24h110l40-56h64l22 80z" fill="${y}"/>
        <path d="M476 226v-66q0-8 8-10l54-8q12-2 12 8v76z" fill="${y}"/><path d="M484 206v-42l44-8v50z" fill="url(#g${id})"/><path d="M493 164l14-3-10 42h-4z" fill="#fff" opacity=".15"/>
        <circle cx="${PIVOT.x}" cy="${PIVOT.y}" r="17" fill="${d}"/>
      </g>
      <g data-part="weight"><path d="M752 172h150q12 0 12 12v52H752z" fill="${y}"/><path d="M752 193h162m-162 21h162" stroke="#7a4f05" stroke-width="2" opacity=".55"/><rect x="892" y="180" width="16" height="52" fill="url(#s${id})"/>
        <path d="M770 172v-38h70v38m-70-19h70" fill="none" stroke="${g}" stroke-width="4"/><circle cx="776" cy="160" r="23" fill="${d}"/><circle cx="776" cy="160" r="16" fill="none" stroke="${g}" stroke-width="3"/></g>
      <g data-part="boom">
        <line data-cyl stroke="${d}" stroke-width="24"/><line data-rod stroke="#ccd2db" stroke-width="13"/>
        <g data-boom>${sections}<path d="M-600-31H30l22 16v32l-24 14H-560l-40-9z" fill="${y}"/><rect x="-600" y="-31" width="12" height="54" fill="${d}"/>
          <path d="M-560 15H20" stroke="#7a4f05" stroke-width="2" opacity=".5"/><text class="crane__name" x="-430" y="10">ВЫСОТА</text><circle r="10" fill="#ccd2db"/></g>
      </g>
      <g data-part="hook"><path data-rope stroke="#8b93a1" stroke-width="3" fill="none"/>
        <g data-hook><rect x="-13" y="0" width="26" height="34" rx="4" fill="url(#s${id})"/><path d="M0 34v10m0 0a10 10 0 1 1-10 10" fill="none" stroke="#5d6574" stroke-width="6"/>
          <g data-load><path d="M0 62-62 104M0 62 62 104" stroke="#8b93a1" stroke-width="3"/><rect x="-74" y="104" width="148" height="66" fill="#3f5f93"/><path d="M-60 112v50m20-50v50m20-50v50M0 112v50m20-50v50m20-50v50m20-50v50" stroke="#2b4570" stroke-width="5"/></g></g></g>
    </svg>`;
  };

  createCrane = function (el, opts = {}) {
    const id = ++uid;
    const axles = AXLES[opts.axles] ? opts.axles : 5;
    el.innerHTML = markup(id, axles, opts.wire);
    const svg = el.firstElementChild;
    (PAINT[opts.color] || PAINT.yellow).forEach((c, i) => svg.style.setProperty(`--p${i + 1}`, c));
    const $ = (s) => svg.querySelector(s);
    const parts = Object.fromEntries([...svg.querySelectorAll('[data-part]')].map((p) => [p.dataset.part, p]));
    const boom = $('[data-boom]'), cyl = $('[data-cyl]'), rod = $('[data-rod]'), rope = $('[data-rope]'), hook = $('[data-hook]'), loadEl = $('[data-load]');
    const sections = [...svg.querySelectorAll('[data-section]')], wheels = [...svg.querySelectorAll('[data-wheel]')];
    const line = (n, a, b) => { n.setAttribute('x1', a.x); n.setAttribute('y1', a.y); n.setAttribute('x2', b.x); n.setAttribute('y2', b.y); };
    const shift = { boom: [0, -150], weight: [90, -50], turret: [0, -62], cab: [-70, -34], wheels: [0, 34], chassis: [0, 0] };

    return {
      svg,
      pose({ angle = 0, ext = 0, load = 0, drop = 62, explode = 0, spin = 0 }) {
        const t = (angle * Math.PI) / 180, cos = Math.cos(t), sin = Math.sin(t);
        const world = (x, y) => ({ x: PIVOT.x + x * cos - y * sin, y: PIVOT.y + x * sin + y * cos });
        const step = 13 + ext * 150;
        boom.setAttribute('transform', `translate(${PIVOT.x} ${PIVOT.y}) rotate(${angle})`);
        sections.forEach((s) => s.setAttribute('transform', `translate(${-s.dataset.section * step} 0)`));
        const base = { x: 590, y: 222 }, top = world(-250, 14);
        line(rod, base, top);
        line(cyl, base, { x: base.x + (top.x - base.x) * 0.55, y: base.y + (top.y - base.y) * 0.55 });
        const tip = world(-630 - 4 * step, 4);
        tip.x -= 12;
        rope.setAttribute('d', `M${tip.x - 4} ${tip.y}V${tip.y + drop}M${tip.x + 4} ${tip.y}V${tip.y + drop}`);
        hook.setAttribute('transform', `translate(${tip.x} ${tip.y + drop})`);
        loadEl.setAttribute('opacity', load);
        parts.hook.setAttribute('opacity', Math.max(0, 1 - explode * 2));
        for (const k in shift) parts[k].setAttribute('transform', `translate(${shift[k][0] * explode} ${shift[k][1] * explode})`);
        wheels.forEach((w) => w.setAttribute('transform', `rotate(${spin})`));
      },
    };
  };
}
