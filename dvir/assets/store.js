/* Двір — спільне сховище даних (localStorage). Кабінет мешканця і панель голови бачать ті самі дані. */
(function () {
  const KEY = 'dvir-demo-v1';
  const CATS = {
    light: { name: 'Освітлення', icon: '💡', bg: '#FFF1E0' },
    water: { name: 'Сантехніка', icon: '💧', bg: '#E6F0FC' },
    lift: { name: 'Ліфт', icon: '🛗', bg: '#F3EEFF' },
    door: { name: 'Двері й домофон', icon: '🚪', bg: '#E3F1EA' },
    clean: { name: 'Прибирання', icon: '🧹', bg: '#FDF6D8' },
    other: { name: 'Інше', icon: '🛠', bg: '#EFEDE7' },
  };
  const STATUSES = {
    new: { name: 'Нова', bg: '#FFF1E0', fg: '#B4580B' },
    work: { name: 'В роботі', bg: '#E6F0FC', fg: '#1D6FD1' },
    contractor: { name: 'Підрядник', bg: '#F3EEFF', fg: '#6B4BD6' },
    done: { name: 'Виконано', bg: '#E3F1EA', fg: '#1F7A54' },
  };
  const MASTERS = ['Олег Бойко · електрик', 'Віктор Шевчук · слюсар', 'Сервіс «Ліфт-Південь»', 'Наталія · прибирання'];

  const now = Date.now();
  const H = 3600e3, D = 24 * H;

  function rnd(seed) { let s = seed; return () => (s = (s * 16807) % 2147483647) / 2147483647; }

  function seed() {
    const r = rnd(42);
    const owners = ['Коваль', 'Мельник', 'Шевченко', 'Бондар', 'Ткаченко', 'Кравець', 'Олійник', 'Лисенко', 'Гончар', 'Савченко', 'Руденко', 'Марченко', 'Поліщук', 'Мороз', 'Кузьменко', 'Павленко'];
    const apartments = [];
    for (let n = 1; n <= 120; n++) {
      const area = Math.round(38 + r() * 58);
      const fee = Math.round(area * 14.5);
      const x = r();
      const debt = x < 0.72 ? 0 : x < 0.88 ? fee : x < 0.96 ? fee * 2 : fee * Math.round(3 + r() * 4);
      apartments.push({ n, entrance: n <= 40 ? 1 : n <= 80 ? 2 : 3, floor: ((n - 1) % 40 >> 2) + 1, owner: owners[Math.floor(r() * owners.length)] + ' ' + 'ОІНМВТАЛСД'[Math.floor(r() * 10)] + '.', area, fee, debt });
    }
    const me = apartments[40];
    me.owner = 'Коваль І.'; me.debt = me.fee;

    const requests = [
      { id: 1048, cat: 'light', title: 'Не світить лампа на 3 поверсі', text: 'Біля ліфта темно вже третій день.', apt: 41, status: 'new', master: '', created: now - 2 * H, photos: 2 },
      { id: 1047, cat: 'water', title: 'Протікає дах над 9 поверхом', text: 'Після дощу мокра стеля в коридорі.', apt: 36, status: 'work', master: MASTERS[1], created: now - 20 * H, photos: 3 },
      { id: 1046, cat: 'lift', title: 'Ліфт зупиняється між поверхами', text: 'Під\'їзд 2, двічі за вечір.', apt: 58, status: 'contractor', master: MASTERS[2], created: now - 30 * H, photos: 0 },
      { id: 1045, cat: 'door', title: 'Не зачиняються двері в під\'їзд', text: 'Доводчик слабкий, двері відкриті.', apt: 95, status: 'done', master: MASTERS[1], created: now - 2 * D, closed: now - 2 * D + 4 * H, photos: 1 },
      { id: 1044, cat: 'clean', title: 'Сміття біля контейнерів', text: 'Не вивезли після свят.', apt: 12, status: 'done', master: MASTERS[3], created: now - 3 * D, closed: now - 3 * D + 9 * H, photos: 2 },
      { id: 1043, cat: 'water', title: 'Слабкий тиск гарячої води', text: 'На 8–10 поверхах, вечорами.', apt: 72, status: 'work', master: MASTERS[1], created: now - 3 * D - 5 * H, photos: 0 },
      { id: 1042, cat: 'light', title: 'Блимає світло на сходах', text: 'Під\'їзд 3, 1 поверх.', apt: 83, status: 'done', master: MASTERS[0], created: now - 4 * D, closed: now - 4 * D + 6 * H, photos: 1 },
      { id: 1041, cat: 'door', title: 'Не працює домофон у кв. 17', text: 'Дзвінок не проходить у квартиру.', apt: 17, status: 'new', master: '', created: now - 5 * H, photos: 0 },
      { id: 1040, cat: 'other', title: 'Зламана лавка у дворі', text: 'Відірвалася дошка.', apt: 64, status: 'done', master: MASTERS[1], created: now - 6 * D, closed: now - 5 * D, photos: 2 },
      { id: 1039, cat: 'clean', title: 'Не помили сходи в під\'їзді 1', text: 'Графік — щосереди.', apt: 8, status: 'done', master: MASTERS[3], created: now - 7 * D, closed: now - 7 * D + 5 * H, photos: 0 },
    ];
    const weekly = [9, 12, 8, 14, 11, 7, 13, 10]; // заявок за тиждень, 8 тижнів
    const collected = [78, 81, 84, 80, 86, 89]; // % зібраних внесків, 6 місяців

    return {
      building: { name: 'ОСББ «Фонтанська 14»', city: 'Одеса', entrances: 3, apts: 120, chair: 'Олена Литвин' },
      me: { apt: 41, name: 'Ірина Коваль', entrance: 2 },
      apartments, requests, nextId: 1049, weekly, collected,
      announcements: [
        { id: 4, title: 'Відключення гарячої води 23 грудня', text: 'З 10:00 до 16:00 — планові роботи на тепловому пункті.', date: now - 5 * H, pinned: true, channels: ['telegram', 'viber'] },
        { id: 3, title: 'Збори мешканців 28 грудня о 18:00', text: 'Порядок денний: камери у дворі, бюджет на 2027 рік. Голосувати можна і в застосунку.', date: now - 2 * D, channels: ['telegram', 'viber', 'email'] },
        { id: 2, title: 'Новий графік прибирання', text: 'Під\'їзди миємо щосереди та щосуботи.', date: now - 6 * D, channels: ['telegram'] },
      ],
      polls: [
        { id: 2, q: 'Встановити 4 камери у дворі та біля входів?', note: '≈ 95 грн з квартири разово', options: ['Так', 'Ні', 'Утримуюсь'], votes: [61, 14, 7], my: null, ends: now + 8 * D },
        { id: 1, q: 'Колір стін під час ремонту під\'їзду 2', note: 'Завершено', options: ['Світло-сірий', 'Бежевий', 'Оливковий'], votes: [18, 9, 13], my: 0, ends: now - 3 * D },
      ],
      meters: {
        cold: [{ m: 'лип', v: 412 }, { m: 'сер', v: 419 }, { m: 'вер', v: 425 }, { m: 'жов', v: 431 }, { m: 'лис', v: 436 }],
        hot: [{ m: 'лип', v: 188 }, { m: 'сер', v: 192 }, { m: 'вер', v: 196 }, { m: 'жов', v: 201 }, { m: 'лис', v: 205 }],
      },
      payments: [
        { m: 'Листопад', sum: me.fee, paid: true, date: now - 22 * D },
        { m: 'Жовтень', sum: me.fee, paid: true, date: now - 52 * D },
        { m: 'Вересень', sum: me.fee, paid: true, date: now - 83 * D },
      ],
      log: [],
    };
  }

  function load() {
    try { const s = JSON.parse(localStorage.getItem(KEY)); if (s && s.requests) return s; } catch (e) {}
    const s = seed(); localStorage.setItem(KEY, JSON.stringify(s)); return s;
  }
  let state = load();
  const subs = [];
  function save() { localStorage.setItem(KEY, JSON.stringify(state)); subs.forEach(f => f(state)); }
  window.addEventListener('storage', e => { if (e.key === KEY) { state = load(); subs.forEach(f => f(state)); } });

  function ago(t) {
    const d = Date.now() - t;
    if (d < 0) { const days = Math.ceil(-d / D); return 'ще ' + days + ' дн.'; }
    if (d < H) return Math.max(1, Math.round(d / 60e3)) + ' хв тому';
    if (d < D) return Math.round(d / H) + ' год тому';
    const days = Math.round(d / D); return days + (days === 1 ? ' день' : days < 5 ? ' дні' : ' днів') + ' тому';
  }
  const money = n => n.toLocaleString('uk-UA').replace(/,/g, ' ') + ' грн';

  window.Dvir = {
    CATS, STATUSES, MASTERS, ago, money,
    get: () => state,
    on: f => subs.push(f),
    update(fn) { fn(state); save(); },
    reset() { state = seed(); save(); },
    toast(msg) {
      let t = document.getElementById('dv-toast');
      if (!t) { t = document.createElement('div'); t.id = 'dv-toast'; t.className = 'toast'; (document.getElementById('toast-host') || document.body).appendChild(t); }
      t.textContent = msg; t.classList.add('show');
      clearTimeout(t._h); t._h = setTimeout(() => t.classList.remove('show'), 2600);
    },
  };
})();
