const $ = (q) => document.querySelector(q),
  app = $("#app"),
  dlg = $("dialog");
let ru = localStorage.lang !== "en",
  t = (a, b) => (ru ? a : b),
  dark = localStorage.theme === "dark",
  hide = false,
  me,
  page,
  events,
  cards,
  days = 7,
  reg = false,
  timer,
  selected,
  slide = 0;
const esc = (x) =>
  String(x ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
const I = (n) => '<i data-lucide="' + n + '"></i>',
  icon = (n, fn, title, extra = "") =>
    `<button type="button" class="icon ${extra}" onclick="${fn}" aria-label="${title}" title="${title}">${I(n)}</button>`;
const logo =
  '<svg class="logo" viewBox="0 0 40 40"><g fill="currentColor">' +
  Array.from(
    { length: 8 },
    (_, i) =>
      `<path transform="rotate(${i * 45} 20 20)" d="M20 0L24 11L20 17L16 11Z"/>`,
  ).join("") +
  "</g></svg>";
const brand = `<div class="brand">${logo}<div>Yulduz <span>Bank</span></div></div>`;
const btn = (s, fn, n = "", style = "soft") =>
    `<button type="button" class="${style}" onclick="${fn}">${n ? I(n) : ""}${s}</button>`,
  link = (url, s, n = "", style = "link") =>
    `<a href="/${url}" class="${style}">${n ? I(n) : ""}${s}</a>`;
let fieldNumber = 0;
function input(key, label, type = "text", attrs = "") {
  const id = "field" + ++fieldNumber,
    secret = type === "password";
  const field = `<input id="${id}" name="${key}" type="${type}" aria-describedby="${id}-error" ${attrs}>`;
  return `<div class="field"><label for="${id}">${label}</label>${secret ? `<div class="password-wrap">${field}<button type="button" class="reveal" aria-label="${t("Показать пароль", "Show password")}" onclick="togglePassword(this)">${I("eye")}</button></div>` : field}<span id="${id}-error" class="field-error" role="alert"></span></div>`;
}
function togglePassword(button) {
  const field = button.previousElementSibling,
    show = field.type === "password";
  field.type = show ? "text" : "password";
  button.setAttribute(
    "aria-label",
    show
      ? t("Скрыть пароль", "Hide password")
      : t("Показать пароль", "Show password"),
  );
  button.innerHTML = I(show ? "eye-off" : "eye");
  lucide.createIcons();
  field.focus();
}
function names(person = {}) {
  return (
    input(
      "name",
      t("Имя", "First name"),
      "text",
      `required maxlength="35" autocomplete="given-name" value="${esc(person.name)}"`,
    ) +
    input(
      "surname",
      t("Фамилия", "Last name"),
      "text",
      `required maxlength="35" autocomplete="family-name" value="${esc(person.surname)}"`,
    )
  );
}
function fieldError(el, text) {
  el.setAttribute("aria-invalid", text ? "true" : "false");
  document.getElementById(el.id + "-error").textContent = text;
}
function validateProfile(f, op) {
  let first;
  for (const el of f.querySelectorAll(".field input")) {
    const s = el.value.trim(),
      letters = (s.match(/\p{L}/gu) || []).length;
    let message = "";
    if (el.name === "name" && letters < 3) message = err("name");
    if (el.name === "surname" && letters < 1) message = err("surname");
    if (el.name === "login" && [...s].length < 3) message = err("username");
    if ((op === "register" && el.name === "password") || el.name === "new") {
      const n = [...el.value].length;
      if (n < 8)
        message = t(
          "Пароль должен содержать минимум 8 символов. Сейчас " + n + ".",
          "Password must contain at least 8 characters. Current length is " +
            n +
            ".",
        );
    }
    fieldError(el, message);
    if (message && !first) first = el;
  }
  if (first) first.focus();
  return !first;
}
document.addEventListener("input", (e) => {
  const el = e.target;
  if (el.matches('.field input[aria-invalid="true"]')) fieldError(el, "");
});
const opt = (key, label) => `<option value="${key}">${esc(label)}</option>`,
  select = (key, label, html, attrs = "") =>
    `<label>${label}<select name="${key}" ${attrs}>${html}</select></label>`;
const send = (s, n = "") => `<button class="btn">${n ? I(n) : ""}${s}</button>`,
  form = (op, html) =>
    `<form class="stack" data-op="${op}" ${["profile", "register"].includes(op) ? "novalidate" : ""}>${html}<div class="error" role="alert"></div></form>`;
const money = (v, cur = "USD") =>
    hide
      ? "••••••"
      : Number(v).toLocaleString("en-US", { style: "currency", currency: cur }),
  date = (x) =>
    new Date(x).toLocaleString(t("ru-RU", "en-GB"), {
      day: "numeric",
      month: "short",
      hour: "2-digit",
      minute: "2-digit",
    });
const head = (h, b = "") => `<div class="between"><h2>${h}</h2>${b}</div>`,
  panel = (h) => `<section class="panel">${h}</section>`,
  empty = () =>
    `<div class="empty">${t("Операций пока нет", "No activity yet")}</div>`;
function refresh() {
  document.body.classList.toggle("dark", dark);
  document.documentElement.lang = t("ru", "en");
  lucide.createIcons();
}
function msg(s) {
  let el = $("#toast");
  el.textContent = s;
  clearTimeout(timer);
  timer = setTimeout(() => (el.textContent = ""), 5000);
}
function modal(title, h) {
  dlg.innerHTML =
    head(title, icon("x", "dlg.close()", t("Закрыть", "Close"))) +
    '<div class="gap">' +
    h +
    "</div>";
  if (!dlg.open) dlg.showModal();
  refresh();
}
function err(k) {
  return (
    {
      length: t(
        "Пароль должен содержать от 8 до 128 символов.",
        "Password must contain 8 to 128 characters.",
      ),
      name: t(
        "В имени должно быть минимум 3 буквы.",
        "First name must contain at least 3 letters.",
      ),
      surname: t(
        "В фамилии должна быть хотя бы одна буква.",
        "Last name must contain at least 1 letter.",
      ),
      username: t(
        "Логин должен содержать от 3 до 48 символов.",
        "Username must contain 3 to 48 characters.",
      ),
      denied: t(
        "Доступ ограничен. Обратись к администратору.",
        "Access restricted. Contact the administrator.",
      ),
      recipient: t(
        "Проверь получателя. Нужен точный логин с активной дебетовой картой или номер активной карты.",
        "Check the username or active card number.",
      ),
      self: t(
        "Для своих карт выбери перевод между картами.",
        "Select your own card in the list instead.",
      ),
      credentials: t(
        "Проверь логин и пароль",
        "Check your username and password",
      ),
      taken: t("Логин занят", "Username taken"),
      code: t(
        "Код неверен или уже использован. Дождись нового кода.",
        "Invalid or used code. Wait for the next one.",
      ),
      state: t(
        "Закрыть можно только активную карту с нулевым балансом",
        "Only an active card with zero balance can be closed",
      ),
      wait: t("Подожди минуту и попробуй снова", "Wait one minute and retry"),
      amount: t(
        "Выбери разные счета и проверь сумму",
        "Choose different accounts and check the amount",
      ),
      currency: t("Проверь валюту выплаты", "Check payout currency"),
    }[k] ||
    t(
      "Не получилось. Проверь данные и подключение.",
      "Check your input and connection.",
    )
  );
}
async function api(op, d) {
  const r = await fetch(
    "/api/" + op,
    d
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json", "X-Yulduz": "1" },
          body: JSON.stringify(d),
        }
      : {},
  );
  if (r.status === 401) {
    me = null;
    dlg.close();
    login();
    throw Error("login");
  }
  const data = await r.json();
  if (!r.ok) throw Error(data.detail);
  return data;
}
async function load() {
  me = await api("me");
  events = me.events;
  cards = Object.values(me.cards);
  draw();
}
async function action(op, d = {}) {
  try {
    let r = await api(op, d);
    dlg.close();
    if (op === "logout") {
      location.href = "/login";
      return;
    }
    if (op === "demo") {
      location.href = "/dashboard";
      return;
    }
    await load();
    return r;
  } catch (e) {
    msg(err(e.message));
  }
}
function toggleLang() {
  localStorage.lang = ru ? "en" : "ru";
  location.reload();
}
function theme() {
  dark = !dark;
  localStorage.theme = dark ? "dark" : "light";
  refresh();
  for (let x of document.querySelectorAll(".theme"))
    x.innerHTML = I(dark ? "sun" : "moon");
  refresh();
}
const prefs = () =>
  btn(t("EN", "RU"), "toggleLang()", "", "icon") +
  icon(dark ? "sun" : "moon", "theme()", t("Тема", "Theme"), "theme");
const pwd = (creating = false) =>
    input(
      "password",
      t("Пароль", "Password"),
      "password",
      creating
        ? `required maxlength="128" autocomplete="new-password" placeholder="${t("От 8 символов", "At least 8 characters")}"`
        : "required maxlength=128 autocomplete=current-password",
    ),
  codeField = () =>
    input(
      "code",
      t(
        "Код из приложения или резервный код",
        "Authenticator or recovery code",
      ),
      "text",
      "required autocomplete=one-time-code",
    );
const office = location.pathname === "/admin",
  guestPath =
    location.pathname === "/join" ||
    !["localhost", "127.0.0.1"].includes(location.hostname);
function login() {
  if (guestPath) {
    app.innerHTML = `<div class="login">${brand}${panel(form("join", "<h1>" + t("Гостевой вход", "Guest access") + "</h1><p>" + t("Учебный банк в сети Wi-Fi. Используй вымышленное имя. Виртуальные деньги и история доступны в этом браузере до выхода.", "Local Wi-Fi simulator. Use a fictional name. This browser keeps your practice account until sign-out.") + "</p>" + names() + send(t("Открыть учебный счёт", "Open practice account"), "arrow-right")))}</div>`;
    refresh();
    return;
  }

  app.innerHTML = `<div class="login"><div class="between">${brand}<div class="row">${prefs()}</div></div>${panel('<div class="stack"><h1>' + (reg ? t("Регистрация", "Create profile") : t("Вход в банк", "Sign in")) + "</h1><p>" + t("Учебный банк с виртуальными деньгами.", "Practice banking with virtual money.") + "</p>" + form(reg ? "register" : "login", (reg ? names() : "") + input("login", t("Логин", "Username"), "text", "required minlength=3 maxlength=48") + pwd(reg) + '<div id="challenge" class="hide"></div>' + send(reg ? t("Создать профиль", "Register") : t("Войти", "Sign in"))) + btn(reg ? t("Уже есть профиль", "Back to sign in") : t("Создать профиль", "Create profile"), "reg=!reg;login()", "", "link") + btn(t("Войти в демо", "Explore demo"), "action('demo')", "play") + "</div>")}</div>`;
  refresh();
}
function navs() {
  return {
    dashboard: ["layout-dashboard", t("Обзор", "Overview")],
    accounts: ["wallet", t("Мои карты", "My cards")],
    funding: ["wallet", t("Пополнение", "Top up")],
    transfers: ["arrow-left-right", t("Переводы", "Transfers")],
    history: ["history", t("История", "History")],
    security: ["shield-check", t("Безопасность", "Security")],
    notifications: ["bell", t("Уведомления", "Notifications")],

    settings: ["settings-2", t("Настройки", "Settings")],
  };
}
const unread = () => me.inbox?.filter((n) => !n.read).length || 0;
function draw() {
  if (!me) return login();
  page = location.pathname.slice(1) || "dashboard";

  if (!Object.hasOwn(navs(), page)) page = "dashboard";
  const nav = navs(),
    name = esc(me.name),
    title = nav[page][1],
    isDemo = me.login === "demo";
  document.title = title + " · Yulduz Bank";
  app.innerHTML = `<aside>${brand}<div class="navlabel">${t("МЕНЮ", "MENU")}</div><nav>${Object.entries(
    nav,
  )
    .map(
      ([k, [n, s]]) =>
        (k === "developer" ? '<div class="divider"></div>' : "") +
        link(k, s, n, k === page ? "on" : ""),
    )
    .join(
      "",
    )}</nav><div class="foot"><div class="row profile"><a href="/settings" class="grow"><span class="avatar">${esc(me.name.slice(0, 1).toUpperCase())}</span><div class="grow"><b class="clip">${name}</b><small class="clip">${isDemo ? t("Демопрофиль", "Demo profile") : esc(me.login)}</small></div></a>${btn("", "action('logout')", "log-out", "mut")}</div></div></aside>
 <main onclick="$('aside').classList.remove('show')"><div class="content"><header class="between"><div class="row">${icon("menu", "event.stopPropagation();$('aside').classList.add('show')", "Menu", "menu")}<div><h1>${page === "dashboard" ? t("Привет, ", "Welcome, ") + esc(me.name.split(" ")[0]) + "!" : title}</h1><p>${new Date().toLocaleDateString(t("ru-RU", "en-GB"), { weekday: "long", month: "long", day: "numeric", year: "numeric" })}</p></div></div><div class="row"><span class="pill">${I("flask-conical")}${t("Учебный банк", "Practice bank")}</span>${prefs()}<a class="icon" href="/notifications" aria-label="${nav.notifications[1]}">${I("bell")}${unread() ? '<b class="counter">' + unread() + "</b>" : ""}</a></div></header><div id="view"></div></div></main>`;
  $("#view").innerHTML = {
    dashboard,
    accounts,
    transfers,
    funding,
    history: historyPage,
    security,
    notifications,

    settings,
  }[page]();
  if (page === "transfers") sync();
  refresh();
}
const types = () => ({
  debit: t("Дебетовая", "Debit"),
  credit: t("Кредитная", "Credit"),
  multicurrency: t("Мультивалютная", "Multi-currency"),
});
const cid = (c) => c.account_id,
  tail = (c) => cid(c).slice(-4),
  type = (c) => types()[c.account_type],
  cardName = (c) => type(c) + " • " + tail(c),
  color = (c) => (c.status === "ACTIVE" ? c.account_type : "locked");
const waves =
  '<svg class="waves" viewBox="-200 -200 400 400" fill="none" stroke="#b9ffe1" stroke-width=".85">' +
  Array.from(
    { length: 46 },
    (_, i) =>
      `<rect x="-128" y="-128" width="256" height="256" rx="${14 + i * 0.9}" transform="rotate(${i * 2.3}) scale(${0.26 + i * 0.023})"/>`,
  ).join("") +
  "</svg>";
function bankcard(c) {
  return `<div class="bankcard ${color(c)}">${waves}<div class="between"><div class="brand">${logo}Yulduz Bank</div>${I("nfc")}</div><div><small class="row">${type(c)} · USD ${btn("", "hide=!hide;draw()", hide ? "eye-off" : "eye", "")}</small><div class="balance">${money(c.balance)}</div></div><div class="between"><div class="row"><div class="chip"></div><span class="digits">•••• ${tail(c)}</span></div><span class="tag">${c.closed ? t("ЗАКРЫТА", "CLOSED") : c.is_frozen ? t("ЗАМОРОЖЕНА", "FROZEN") : "YULDUZ"}</span></div></div>`;
}
function cardRow(c) {
  return `<button class="item" onclick="details('${cid(c)}')"><div class="mini ${color(c)}">${logo}</div><div class="grow">${type(c)}<small>•••• ${tail(c)} ${c.is_frozen ? I("snowflake") : ""}</small></div><strong>${money(c.balance)}</strong></button>`;
}
const visible = () => cards.filter((c) => !c.closed);
function dashboard() {
  let c = visible()[0];
  return `<div class="grid"><div>${c ? bankcard(c) : empty()}<div class="actions">${link("transfers", t("Перевести", "Transfer"), "send", "btn")}${link("funding", t("Пополнить", "Top up"), "plus", "soft")}</div></div><section class="panel chartpanel" id="activity">${chart()}</section></div><div class="duo gap">${panel(head(t("Последние операции", "Recent activity"), link("history", t("Все операции", "View all") + " →")) + '<div class="list">' + events.slice(0, 5).map(row).join("") + (events.length ? "" : empty()) + "</div>")}${panel(head(t("Мои карты", "My cards"), link("accounts", t("Все карты", "View all") + " →")) + '<div class="list">' + visible().slice(0, 4).map(cardRow).join("") + '</div><div class="divider"></div><small>' + t("Общий баланс", "Total balance") + '</small><div class="num">' + money(visible().reduce((s, a) => s + a.balance, 0)) + "</div>")}</div>`;
}
function chart() {
  let data = Array.from({ length: days }, (_, i) => {
    let d = new Date();
    d.setDate(d.getDate() - days + 1 + i);
    return { d, in: 0, out: 0 };
  });
  for (let e of events)
    if (e.approved) {
      let v = e.transaction,
        b = data.find(
          (b) => b.d.toDateString() === new Date(v.timestamp).toDateString(),
        );
      if (b) {
        b.in += (e.direction === "in" ? v.amount : 0) + (e.cashback || 0);
        b.out += (e.direction === "out" ? v.amount : 0) + v.fee;
      }
    }
  let max = Math.max(100, ...data.flatMap((o) => [o.in, o.out])),
    step = Math.ceil(max / 400) * 100,
    x = (i) => 42 + (i * 424) / (days - 1),
    y = (v) => 122 - (109 * v) / (4 * step);
  let grid = Array.from(
    { length: 5 },
    (_, i) =>
      `<text x="0" y="${y(step * i) + 4}">${hide ? "•" : i * step}</text><path d="M42 ${y(step * i)}H467" stroke="var(--line)" stroke-dasharray="4 4"/>`,
  ).join("");
  return (
    head(
      t("Движение денег", "Cash flow"),
      `<select aria-label="Period" class="tiny" onchange="days=+this.value;$('#activity').innerHTML=chart()">${[7, 14, 30].map((n) => `<option value="${n}" ${days === n ? "selected" : ""}>${n} ${t("дней", "days")}</option>`).join("")}</select>`,
    ) +
    `<div class="legend">${["in", "out"].map((k, i) => `<div><small>${i ? t("Расходы", "Expenses") : t("Доходы", "Income")}</small><div class="num">${money(data.reduce((s, b) => s + b[k], 0))}</div></div>`).join("")}</div><svg viewBox="0 0 482 152" preserveAspectRatio="none" class="chart">${grid}${data.map((b, i) => (i % Math.ceil(days / 7) === 0 ? `<text text-anchor="middle" x="${x(i)}" y="147">${b.d.toLocaleDateString(t("ru", "en"), days === 7 ? { weekday: "short" } : { day: "numeric", month: "numeric" })}</text>` : "")).join("")}${[
      "in",
      "out",
    ]
      .map((k, j) => {
        let col = j ? "#eba355" : "#0da27b",
          path = data
            .map((b, i) =>
              i
                ? `C${x(i - 0.5)} ${y(data[i - 1][k])} ${x(i - 0.5)} ${y(b[k])} ${x(i)} ${y(b[k])}`
                : `M42 ${y(b[k])}`,
            )
            .join("");
        return (
          `<defs><linearGradient id="${k}" x2="0" y2="1"><stop stop-color="${col}" stop-opacity=".21"/><stop offset="100%" stop-color="${col}" stop-opacity="0"/></linearGradient></defs><path d="${path}V122H42Z" fill="url(#${k})"/><path d="${path}" fill="none" stroke="${col}" stroke-width="2.8"/>` +
          data
            .map(
              (b, i) =>
                `<circle cx="${x(i)}" cy="${y(b[k])}" r="${days === 7 ? 4 : 2}" fill="${col}" stroke="var(--paper)" stroke-width="1.5"><title>${b.d.toLocaleDateString()} · ${money(b[k])}</title></circle>`,
            )
            .join("")
        );
      })
      .join("")}</svg>`
  );
}
function accounts() {
  return `<div class="between wrap"><div><small>${t("Общий баланс", "Total balance")}</small><div class="num">${money(visible().reduce((v, c) => v + c.balance, 0))}</div></div>${btn(t("Открыть карту", "Open card"), "addCard()", "plus", "btn")}</div><div class="cards gap">${cards.map((c) => panel(bankcard(c) + '<div class="actions">' + btn(t("Подробнее", "Details"), "details('" + cid(c) + "')", "info") + (c.closed ? "" : freezeBtn(c)) + "</div>")).join("")}</div>`;
}
function addCard() {
  modal(
    t("Новая карта", "New card"),
    form(
      "card",
      select(
        "kind",
        t("Тип карты", "Card type"),
        Object.entries(types())
          .map(([k, v]) => opt(k, v))
          .join(""),
      ) +
        (office
          ? input(
              "amount",
              t("Начальный баланс, USD", "Starting balance, USD"),
              "number",
              "min=0 max=1000000 required step=0.01 value=1000",
            )
          : "") +
        "<p>" +
        t(
          "Кредитная карта даёт 1% кешбэка за перевод контакту, до $20. Мультивалютная поддерживает выплату в четырёх валютах.",
          "Credit cards earn 1% cashback on contact transfers up to $20. Multi-currency cards support four payout currencies.",
        ) +
        "</p>" +
        send(t("Открыть карту", "Open card")),
    ),
  );
}
function freezeBtn(c) {
  if (c.admin_lock)
    return (
      '<span class="pill bad">' +
      t("Блокировка банка", "Locked by bank") +
      "</span>"
    );

  return btn(
    c.is_frozen ? t("Разморозить", "Unfreeze") : t("Заморозить", "Freeze"),
    "action('state',{id:'" +
      cid(c) +
      "',action:'" +
      (c.is_frozen ? "unfreeze" : "freeze") +
      "'})",
    c.is_frozen ? "sun" : "snowflake",
  );
}
function details(id) {
  let c = me.cards[id];
  modal(
    cardName(c),
    `<div class="stack">${bankcard(c)}<div class="between"><b>${esc(c.owner_name)}</b>${cid(c)}</div><div class="hint">${t("Номер для перевода", "Transfer number")} · ${cardNumber(c)}</div><p>${c.account_type === "credit" ? t("Овердрафт до $5 000. Комиссия 1% на сумму овердрафта. Кешбэк 1% до $20 за перевод контакту.", "Overdraft up to $5,000 with a 1% overdraft fee. Contact transfers earn 1% back, capped at $20.") : c.account_type === "debit" ? t("Без овердрафта и комиссий", "No overdraft or transfer fee") : t("Выплата в USD, EUR, GBP и KZT. Комиссия за обмен 1,5%.", "Payout in USD, EUR, GBP and KZT. 1.5% FX fee.")}</p>${c.closed ? "" : freezeBtn(c) + link("transfers?from=" + id, t("Перевести", "Transfer"), "send", "btn") + (c.balance === 0 && !c.is_frozen ? btn(t("Закрыть карту", "Close card"), "closeCard('" + id + "')", "trash-2", "danger") : "")}</div>`,
  );
}
function closeCard(id) {
  if (confirm(t("Закрыть карту навсегда?", "Permanently close this card?")))
    action("state", { id, action: "close" });
}
const scenarios = () => [
  t("Обычный перевод", "Normal transfer"),
  t("Превышение лимита", "Over limit"),
  t("Рискованный IP", "High-risk IP"),
  t("Ночь и новое устройство", "Night & new device"),
  t("Замороженная карта", "Frozen card"),
  t("Роль аудитора", "Read-only auditor"),
];
const amounts = [450, 12500, 800, 1200, 300, 100];
function transfers() {
  let options = visible()
    .map((c) => opt(cid(c), cardName(c) + " · " + money(c.balance)))
    .join("");
  if (!options)
    return panel(link("accounts", t("Открой карту", "Open a card")));
  return (
    '<div class="duo">' +
    panel(
      form(
        "transfer",
        "<h2>" +
          t("Новый перевод", "New transfer") +
          "</h2>" +
          select("src", t("С карты", "From"), options, 'onchange="sync()"') +
          select(
            "dst",
            t("Получатель", "To"),
            (office
              ? ""
              : opt("profile", t("По логину Yulduz", "Yulduz username")) +
                opt("number", t("По номеру карты", "Card number"))) +
              '<optgroup label="' +
              t("Учебные контакты", "Demo contacts") +
              '">' +
              Object.entries(me.contacts)
                .map(([k, v]) => opt(k, v))
                .join("") +
              '</optgroup><optgroup label="' +
              t("Свои карты", "My cards") +
              '">' +
              options +
              "</optgroup>",
            'onchange="sync()"',
          ) +
          (office
            ? ""
            : '<div id="recipientBox">' +
              input(
                "recipient",
                t("Логин получателя", "Recipient username"),
                "text",
                "maxlength=48 autocomplete=off",
              ) +
              "</div>") +
          '<div class="two">' +
          input(
            "amount",
            t("Сумма, USD", "Amount, USD"),
            "number",
            'required value="450" min=".01" max="10000000" step=".01" oninput="sync()"',
          ) +
          select(
            "fx",
            t("Валюта получения", "Payout currency"),
            Object.keys(me.rates)
              .map((k) => opt(k, k))
              .join(""),
            'onchange="sync()"',
          ) +
          '</div><small id="quote"></small>' +
          input("note", t("Сообщение", "Message"), "text", "maxlength=80") +
          (office
            ? '<details id="signals"><summary>' +
              t("Условия проверки", "Simulated risk signals") +
              '</summary><div class="two gap">' +
              ["foreign", "night", "new", "auditor"]
                .map(
                  (k, i) =>
                    `<label class="check"><input type="checkbox" name="${k}" onchange="sync()">${[t("Рискованный IP", "High-risk IP"), t("Ночь", "Night"), t("Новое устройство", "New device"), t("Аудитор", "Auditor")][i]}</label>`,
                )
                .join("") +
              '</div></details><div id="flags" class="row wrap"></div>'
            : "") +
          send(t("Проверить перевод", "Review transfer"), "arrow-right"),
      ),
    ) +
    (office
      ? panel(
          head(t("Сценарии для защиты", "Demo scenarios")) +
            '<p class="gap">' +
            t(
              "Выбери сценарий, затем подтверди перевод. Баланс меняется только при одобрении.",
              "Choose a scenario, then confirm. Only approved transfers change balances.",
            ) +
            "</p>" +
            scenarios()
              .map(
                (s, i) =>
                  `<button class="item" onclick="preset(${i})"><span class="ico">${I(["send", "gauge", "globe", "moon", "snowflake", "user-round"][i])}</span><div class="grow">${s}<small>${money(amounts[i])}</small></div>${I("chevron-right")}</button>`,
              )
              .join(""),
        )
      : '<div class="stack">' +
        receiverInfo() +
        panel(
          head(t("Последние переводы", "Recent transfers")) +
            (events
              .filter((e) => e.direction !== "in")
              .slice(0, 4)
              .map(row)
              .join("") || empty()),
        ) +
        "</div>") +
    "</div>"
  );
}
function sync() {
  let f = $('form[data-op="transfer"]');
  if (!f) return;
  if (!f.dataset.init) {
    let src = new URLSearchParams(location.search).get("from");
    if (me.cards[src] && !me.cards[src].closed) f.elements.src.value = src;
    f.dataset.init = 1;
  }
  let can =
    me.cards[f.elements.src.value]?.account_type === "multicurrency" &&
    !!me.contacts[f.elements.dst.value];
  if (!can) f.elements.fx.value = "USD";
  f.elements.fx.disabled = !can;
  let fx = f.elements.fx.value;
  $("#quote").textContent =
    t("К получению ", "Recipient gets ") +
    money(f.elements.amount.value * me.rates[fx], fx) +
    (fx === "USD"
      ? ""
      : t(" · Демо-курс ", " · Demo rate ") +
        me.rates[fx] +
        t(" · комиссия 1,5%", " · 1.5% fee"));
  if (!office) {
    const dst = f.elements.dst.value,
      el = f.elements.recipient,
      peer = dst === "profile" || dst === "number";
    $("#recipientBox").hidden = !peer;
    el.required = peer;
    el.disabled = !peer;
    $("#recipientBox label").textContent =
      dst === "number"
        ? t("Номер карты Yulduz", "Yulduz card number")
        : t("Логин получателя", "Recipient username");
    el.inputMode = dst === "number" ? "numeric" : "text";
    el.placeholder =
      dst === "number"
        ? "0000 0000 0000"
        : t("Логин в Yulduz Bank", "Yulduz username");
    return;
  }
  $("#flags").innerHTML = Array.from(
    f.querySelectorAll(":checked[type=checkbox]"),
  )
    .map(
      (c) =>
        '<span class="pill bad">' + c.parentElement.textContent + "</span>",
    )
    .join("");
}
function preset(i) {
  let f = $("form"),
    c =
      visible().find((c) =>
        i === 4 ? c.is_frozen : !c.is_frozen && c.balance >= amounts[i],
      ) || visible().find((c) => !c.is_frozen);
  if (!c || (i === 4 && !c.is_frozen))
    return msg(
      t("Сначала измени статус карты", "First change a card’s status"),
    );
  f.elements.src.value = cid(c);
  f.elements.dst.value = "DA";
  f.elements.amount.value = amounts[i];
  f.elements.fx.value = "USD";
  f.elements.foreign.checked = i === 2;
  f.elements.night.checked = f.elements.new.checked = i === 3;
  f.elements.auditor.checked = i === 5;
  $("#signals").open = [2, 3, 5].includes(i);
  sync();
  f.scrollIntoView({ block: "nearest" });
}
function funding() {
  const usable = visible().filter((c) => c.status === "ACTIVE");
  const history = (me.topups || [])
    .map(
      (a) =>
        `<div class="item"><span class="ico">${I("wallet")}</span><div class="grow">${money(a.amount)} · ${esc(a.card)}<small>${esc(a.id)} · ${date(a.created)}</small><small>${esc(a.reason)}</small></div><span class="pill ${a.status === "rejected" ? "bad" : ""}">${{ pending: t("Ожидает", "Pending"), approved: t("Одобрено", "Approved"), rejected: t("Отказ", "Rejected") }[a.status]}</span></div>`,
    )
    .join("");
  return (
    '<div class="duo">' +
    panel(
      usable.length
        ? form(
            "topup",
            head(t("Заявка на пополнение", "Request funds")) +
              "<p>" +
              t(
                "После одобрения сотрудником деньги поступят на выбранную карту.",
                "After staff approval, funds will be credited to the selected card.",
              ) +
              "</p>" +
              select(
                "card",
                t("Зачислить на", "Credit to"),
                usable
                  .map((c) =>
                    opt(cid(c), cardName(c) + " · " + money(c.balance)),
                  )
                  .join(""),
              ) +
              input(
                "amount",
                t("Сумма в USD", "Amount in USD"),
                "number",
                'min=0.01 max=1000000 step=0.01 required placeholder="0.00"',
              ) +
              send(t("Отправить заявку", "Submit request"), "plus"),
          )
        : link(
            "accounts",
            t("Нужна активная карта", "An active card is required"),
          ),
    ) +
    panel(head(t("Мои заявки", "My requests")) + (history || empty())) +
    "</div>"
  );
}
function receiverInfo() {
  return panel(
    head(t("Как получить перевод", "Receive funds")) +
      `<div class="stack gap"><div><small>${t("Твой логин", "Your username")}</small><h3>${esc(me.login)}</h3></div><p>${t("По логину деньги поступают на первую активную дебетовую карту. Для другой карты сообщи отправителю её номер.", "Your username routes funds to your first active debit card. Share a specific card number to choose another card.")}</p>${visible()
        .filter((c) => c.status === "ACTIVE")
        .map(
          (c) =>
            `<div><small>${cardName(c)}</small><h3>${cardNumber(c)}</h3></div>`,
        )
        .join("")}</div>`,
  );
}
function cardNumber(c) {
  return (me.numbers?.[cid(c)] || "").replace(/(\d{4})(?=\d)/g, "$1 ");
}
function caseNotice(e) {
  const a = me.cases?.[txid(e)];
  if (!a) return "";
  const titles = {
    open: t("Открыто", "Open"),
    investigating: t("В работе", "Under review"),
    waiting: t("Нужен ответ", "Awaiting reply"),
    fraud: t("Мошенничество", "Fraud"),
    false: t("Ложное срабатывание", "False positive"),
    closed: t("Закрыто", "Closed"),
  };
  return (
    `<div class="hint">INC-${String(a.id).padStart(6, "0")} · ${titles[a.status]}${a.question ? "<br>" + esc(a.question) : ""}</div>` +
    (a.status === "waiting"
      ? form(
          "answer",
          `<input type="hidden" name="ref" value="${txid(e)}"><input type="hidden" name="version" value="${a.version}">` +
            input(
              "answer",
              t("Ответ сотруднику", "Your response"),
              "text",
              "required maxlength=500",
            ) +
            send(t("Ответить", "Send reply"), "send"),
        )
      : "")
  );
}
function parties(e) {
  const v = e.transaction;
  return [
    e.topup
      ? t("Пополнение", "Top-up")
      : e.mirror
        ? esc(e.peer_name)
        : party(v.sender_account_id),
    e.peer_name && !e.mirror ? esc(e.peer_name) : party(v.receiver_account_id),
  ];
}

function party(k) {
  return me.contacts[k] || cardName(me.cards[k]);
}
const txid = (e) => e.transaction.transaction_id;
function row(e) {
  let v = e.transaction,
    k = e.direction,
    name = parties(e)[k === "in" ? 0 : 1];
  return `<button class="item" onclick="receipt('${txid(e)}')"><span class="ico ${e.approved ? k : "bad"}">${I(!e.approved ? "shield-x" : k === "in" ? "arrow-down-left" : k === "own" ? "arrow-left-right" : "arrow-up-right")}</span><div class="grow"><span class="clip">${name}</span><small class="clip">${date(v.timestamp)} · ${k === "own" ? t("Между картами", "Own cards") : k === "in" ? t("Поступление", "Incoming") : t("Перевод", "Transfer")}</small></div><div class="right ${!e.approved ? "bad" : k === "in" ? "good" : ""}">${e.approved ? { in: "+", out: "−", own: "" }[k] : ""}${money(v.amount)}${e.approved ? "" : '<small class="bad">' + t("Отклонено", "Blocked") + "</small>"}</div></button>`;
}
function historyPage() {
  return panel(
    `<div class="two"><input id="search" oninput="filterRows()" placeholder="${t("Имя, сумма или ID", "Name, amount or ID")}"><select id="filter" onchange="filterRows()">${["all", "approved", "blocked", "in", "out", "own", "reported"].map((x, i) => opt(x, t(["Все операции", "Одобрено", "Отклонено", "Входящие", "Исходящие", "Между картами", "На проверке"], ["All", "Approved", "Blocked", "Incoming", "Outgoing", "Own cards", "Reported"])[i])).join("")}</select></div><div id="rows" class="list">${events.map(row).join("") || empty()}</div>`,
  );
}
function filterRows() {
  let k = $("#filter").value,
    s = $("#search").value.trim().toLowerCase();
  $("#rows").innerHTML =
    events
      .filter((e) => {
        let v = e.transaction;
        return (
          [v.amount, txid(e), ...parties(e), v.description]
            .join(" ")
            .toLowerCase()
            .includes(s) &&
          (["all", e.approved ? "approved" : "blocked", e.direction].includes(
            k,
          ) ||
            (k === "reported" && e.reported))
        );
      })
      .map(row)
      .join("") || empty();
  refresh();
}
function step(title, detail = "", ok = true) {
  return `<div class="step"><span class="ico ${ok ? "" : "bad"}">${I(ok ? "check" : "x")}</span><div><b>${title}</b><small>${detail}</small></div></div>`;
}
function trace(e, dev = false) {
  let p = e.fraud_pipeline;
  return p.steps
    .map((s) => {
      let label = {
        BalanceCheckHandler: t("Достаточно средств", "Available funds"),
        AmountLimitHandler:
          t("Лимит ", "Limit ") + money(e.limits?.limit ?? 10000),
        GeoLocationHandler: t("Местоположение и IP", "Location and IP"),
        DeviceAndTimeHandler: t("Устройство и время", "Device and time"),
        AccountAccessProxy: t("Доступ к карте", "Card access"),
      }[s.handler_name];
      return step(
        dev ? s.handler_name : label,
        dev
          ? esc(s.reason)
          : s.status === "PASS"
            ? t("Пройдено", "Passed")
            : {
                BalanceCheckHandler: t(
                  "Недостаточно средств",
                  "Insufficient funds",
                ),
                AmountLimitHandler: t(
                  "Сумма превышает лимит",
                  "Over transfer limit",
                ),
                GeoLocationHandler: t("IP из группы риска", "High-risk IP"),
                DeviceAndTimeHandler: t(
                  "Ночной перевод с нового устройства",
                  "Night transfer from a new device",
                ),
                AccountAccessProxy: e.auditor
                  ? t("Аудитор не может переводить", "Read-only role")
                  : t("Карта заморожена", "Card frozen"),
              }[s.handler_name],
        s.status === "PASS",
      );
    })
    .join("");
}
function receipt(id) {
  dlg.dataset.receipt = id;
  let e = events.find((e) => txid(e) === id),
    v = e.transaction;
  modal(
    e.topup
      ? t("Пополнение зачислено", "Top-up credited")
      : e.approved
        ? t("Перевод выполнен", "Transfer completed")
        : t("Перевод отклонён", "Transfer blocked"),
    `<div class="stack"><div class="between"><div class="num">${money(v.amount)}</div><span class="pill ${e.approved ? "" : "bad"}">${t("Риск", "Risk")} · ${e.fraud_pipeline.total_risk_score}</span></div><div>${parties(e).join(" → ")}<p>${date(v.timestamp)} · ${txid(e)}</p><p>${esc(v.description)}</p></div>${e.approved ? `<p>${t("Комиссия", "Fee")} ${money(v.fee)} · ${t("Кешбэк", "Cashback")} ${money(e.cashback || 0)}<br>${t("Зачислено", "Received")} ${money(e.payout, e.payout_currency)}</p>` : ""}<div>${trace(e)}</div>${caseNotice(e)}${e.reported ? t("Отмечено для проверки в демо", "Flagged for review in demo") : btn(t("Отметить как подозрительный", "Flag suspicious activity"), "action('report',{id:'" + id + "'})", "flag")}</div>`,
  );
}
function security() {
  let blocked = events.filter((e) => !e.approved),
    reported = events.filter((e) => e.reported);
  return `<div class="third">${[t("Одобрено", "Approved"), t("Отклонено", "Blocked"), t("Сумма отклонённых", "Blocked volume")].map((s, i) => panel("<p>" + s + '</p><div class="num">' + [events.length - blocked.length, blocked.length, money(blocked.reduce((v, e) => v + e.transaction.amount, 0))][i] + "</div>")).join("")}</div><div class="duo gap">${panel(head(t("Отклонённые переводы", "Blocked transfers")) + (blocked.map(row).join("") || empty()))}<div class="stack">${panel(head(t("Защита входа", "Login protection")) + '<p class="gap">' + (me.otp ? t("2FA включена", "2FA enabled") : t("2FA выключена", "2FA disabled")) + "</p>" + link("settings", t("Настроить", "Manage"), "settings"))}${panel(head(t("На проверке", "Flagged")) + (reported.map(row).join("") || empty()))}</div></div>`;
}
// Stored notifications include Russian labels. Translate only system fields,
// leaving names, staff questions, rejection reasons and IDs untouched.
const inboxLabels = new Map([
  ["Перевод выполнен", "Transfer completed"],
  ["Перевод отклонён", "Transfer declined"],
  ["Поступление", "Incoming transfer"],
  ["Заявка на пополнение", "Top-up request"],
  ["Пополнение одобрено", "Top-up approved"],
  ["Пополнение отклонено", "Top-up declined"],
  ["Вход с нового устройства", "Sign-in from a new device"],
  ["Ответ передан сотруднику", "Reply sent to staff"],
  ["Подтверждено мошенничество", "Fraud confirmed"],
  ["Проверка завершена, нарушений нет", "Review complete, no issues found"],
  ["Ложное срабатывание", "False positive"],
  ["Высокий риск, идёт проверка", "High risk, under review"],
  ["Операция на проверке", "Transfer under review"],
]);
const inboxStatuses = new Map([
  ["Карта заморожена", "Card frozen"],
  ["Карта разморожена", "Card unfrozen"],
  ["Карта закрыта", "Card closed"],
  ["Приостановлена службой безопасности", "Card suspended by the security team"],
  ["Карта разблокирована", "Card unlocked"],
  ["Открыто", "Open"],
  ["В работе", "In progress"],
  ["Ждём клиента", "Awaiting customer reply"],
  ["Мошенничество", "Fraud"],
  ["Ложное срабатывание", "False positive"],
  ["Закрыто", "Closed"],
]);

function inboxText(raw) {
  if (ru || !raw) return raw;
  const parts = raw.split(" · ");
  const label = parts[0];
  if (inboxLabels.has(label)) {
    parts[0] = inboxLabels.get(label);
    if (label === "Перевод выполнен" && parts[2])
      parts[2] = parts[2].replace(/^зачислено на /, "credited to ");
  } else if (parts.length > 1 && inboxStatuses.has(parts[1])) {
    parts[0] = label.replace(/^Проверка перевода /, "Transfer review ");
    parts[1] = inboxStatuses.get(parts[1]);
  }
  return parts.join(" · ");
}

function notifications() {
  return panel(
    head(
      t("Входящие", "Inbox"),
      unread()
        ? btn(
            t("Прочитано", "Mark read"),
            "action('read')",
            "check-check",
            "link",
          )
        : "",
    ) +
      "<p>" +
      t(
        "SMS, письма и обращения в службу безопасности остаются в приложении.",
        "SMS, emails and security tickets stay inside this app.",
      ) +
      "</p>" +
      (me.inbox || [])
        .map(
          (n) =>
            `<button class="item" ${n.ref ? "onclick=\"receipt('" + n.ref + "')\"" : ""}><span class="ico">${I(n.read ? "mail-open" : "bell")}</span><div class="grow">${esc(inboxText(n.text))}<small>${date(n.stamp)}</small></div>${n.read ? "" : '<span class="pill">●</span>'}</button>`,
        )
        .join("") +
      '<div class="divider"></div><h3>' +
      t("Архив SMS и писем", "SMS and email archive") +
      "</h3>" +
      (events
        .map((e) =>
          e.notifications
            .map(
              (n) =>
                `<button class="item" onclick="receipt('${txid(e)}')"><span class="ico ${n.severity === "CRITICAL" ? "bad" : ""}">${I(n.channel === "SMS" ? "message-square" : n.channel === "EMAIL" ? "mail" : "shield-alert")}</span><div class="grow">${esc(n.channel)} · ${money(e.transaction.amount)} · ${e.approved ? t("Одобрено", "Approved") : t("Отклонено", "Blocked")}<small>${date(n.timestamp)} · ${txid(e)} · ${esc(n.recipient)}</small></div></button>`,
            )
            .join(""),
        )
        .join("") || empty()),
  );
}
function settings() {
  return (
    '<div class="duo"><div class="stack">' +
    panel(
      form(
        "profile",
        "<h2>" +
          t("Профиль", "Profile") +
          "</h2><p>" +
          esc(me.login) +
          "</p>" +
          names(me) +
          send(t("Сохранить", "Save")),
      ),
    ) +
    panel(
      '<div class="stack">' +
        head(t("Оформление", "Appearance")) +
        btn(t("Сменить тему", "Change theme"), "theme()", "moon") +
        btn(
          t("Перейти на английский", "Switch to Russian"),
          "toggleLang()",
          "globe",
        ) +
        btn(t("Выйти", "Sign out"), "action('logout')", "log-out", "danger") +
        "</div>",
    ) +
    "</div>" +
    panel(
      '<div class="stack"><h2>' +
        t("Защита профиля", "Profile security") +
        "</h2>" +
        (me.guest
          ? "<p>" +
            t(
              "Гостевой профиль привязан к этой сессии. После выхода потребуется создать новый.",
              "This guest profile lasts for this session. Signing out requires a new profile.",
            ) +
            "</p>"
          : me.login === "demo"
            ? "<p>" +
              t(
                "Для настройки пароля и 2FA создай отдельный учебный профиль. Демо останется доступным.",
                "Create your own practice profile to set a password and 2FA. You can still return to the demo.",
              ) +
              "</p>" +
              btn(
                t("Создать профиль", "Register"),
                "registerNew()",
                "user-plus",
                "btn",
              )
            : "<p>" +
              t(
                "Приложение-аутентификатор генерирует новый код каждые 30 секунд.",
                "An authenticator app generates a new code every 30 seconds.",
              ) +
              "</p>" +
              form(
                me.otp ? "disable" : "setup",
                pwd() +
                  (me.otp ? codeField() : "") +
                  send(
                    me.otp
                      ? t("Отключить 2FA", "Disable 2FA")
                      : t("Подключить 2FA", "Set up 2FA"),
                    "shield-check",
                  ),
              ) +
              "<h2>" +
              t("Сменить пароль", "Change password") +
              "</h2>" +
              form(
                "password",
                pwd() +
                  input(
                    "new",
                    t("Новый пароль", "New password"),
                    "password",
                    "maxlength=128 required autocomplete=new-password",
                  ) +
                  (me.otp ? codeField() : "") +
                  send(t("Сменить пароль", "Change password")),
              )) +
        "</div>",
    ) +
    "</div>"
  );
}
async function registerNew() {
  await api("logout", {});
  me = null;
  reg = true;
  history.replaceState(null, "", "/login");
  login();
}
document.addEventListener("submit", async (ev) => {
  ev.preventDefault();
  if (office) return;
  let f = ev.target,
    op = f.dataset.op,
    d = Object.fromEntries(new FormData(f)),
    b = f.querySelector("button.btn");
  f.querySelector(".error").textContent = "";
  if (
    ["register", "join", "profile", "password"].includes(op) &&
    !validateProfile(f, op)
  )
    return;
  if (op === "transfer") {
    if (d.src === d.dst) {
      f.querySelector(".error").textContent = err("amount");
      return;
    }
    let dest;
    if (d.dst === "profile" || d.dst === "number") {
      b.disabled = true;
      try {
        const found = await api("recipient", d);
        d.number = found.number;
        dest = esc(found.name) + " · •••• " + found.number.slice(-4);
      } catch (ex) {
        f.querySelector(".error").textContent = err(ex.message);
        return;
      } finally {
        b.disabled = false;
      }
    } else dest = party(d.dst);
    selected = d;
    let fee =
      me.cards[d.src].account_type === "credit"
        ? Math.max(0, d.amount - Math.max(0, me.cards[d.src].balance)) * 0.01
        : d.fx && d.fx !== "USD"
          ? d.amount * 0.015
          : 0;
    return modal(
      t("Подтверждение", "Review"),
      form(
        "confirm",
        `<div class="num">${money(d.amount)}</div><b>${party(d.src)} → ${dest}</b><p>${$("#quote").textContent}</p><p>${t("Комиссия при одобрении", "Fee if approved")} ≈ ${money(fee)}</p><div class="hint">${t("Учебный перевод. Реальные деньги не списываются.", "Practice transfer. No real funds will move.")}</div>${send(t("Подтвердить", "Confirm"), "check")}`,
      ),
    );
  }
  b.disabled = true;
  try {
    if (op === "answer") d.version = +d.version;
    const r = await api(
      op === "confirm" ? "transfer" : op,
      op === "confirm" ? selected : d,
    );
    if (r.challenge) {
      $("#challenge").innerHTML = codeField();
      $("#challenge").className = "";
      f.elements.code.focus();
      return;
    }
    if (["login", "register", "join"].includes(op)) {
      location.href = op === "register" ? "/settings" : "/dashboard";
      return;
    }
    if (op === "setup") {
      modal(
        t("Подключение 2FA", "Set up 2FA"),
        form(
          "enable",
          `<p>${t("Сканируй QR-код в приложении-аутентификаторе или введи ключ вручную.", "Scan in an authenticator app or enter the key manually.")}</p><img style="background:white;margin:auto;width:210px" alt="QR" src="data:image/svg+xml;base64,${r.qr}"><code style="overflow-wrap:anywhere">${r.key}</code>${pwd()}${input("code", t("Код из приложения", "App code"), "text", "required maxlength=6")}${send(t("Включить", "Enable"))}`,
        ),
      );
      return;
    }
    dlg.close();
    await load();
    if (r.backup)
      modal(
        t("Сохрани резервный код", "Save your recovery code"),
        "<p>" +
          t(
            "Он сработает один раз вместо кода из приложения. Храни его отдельно.",
            "Use once in place of an app code. Store it separately.",
          ) +
          '</p><h2 class="gap">' +
          r.backup +
          "</h2>",
      );
    else if (op === "confirm") receipt(txid(r));
    else if (op === "topup") msg(t("Заявка отправлена", "Request submitted"));
    else if (op === "answer") msg(t("Ответ отправлен", "Reply sent"));
    else msg(t("Сохранено", "Saved"));
  } catch (e) {
    const key = {
      name: "name",
      surname: "surname",
      taken: "login",
      username: "login",
      length: op === "password" ? "new" : "password",
    }[e.message];
    if (key && f.elements.namedItem(key))
      fieldError(f.elements.namedItem(key), err(e.message));
    else f.querySelector(".error").textContent = err(e.message);
  } finally {
    b.disabled = false;
  }
});
const tour = [
  [
    "SFT6212 · SIS-2414 CS · IITU 2026",
    "Yulduz Bank",
    "Online Banking and Fraud Detection System",
    "Как банк проверяет переводы и выявляет мошенничество",
    "A $450 transfer passes. Why does the same card reject $1,200 at night?",
    "Почему карта пропускает $450, но отклоняет $1 200 ночью?",
    "dashboard",
  ],
  [
    "01 · Problem",
    "One transfer involves several decisions",
    "One transfer involves several decisions",
    "Один перевод требует нескольких решений",
    "The original process_transfer function combined access checks, balance updates, fraud rules and alerts. Adding a rule meant editing the same function that moved money.",
    "В старой функции process_transfer сосредоточены проверка прав, изменение баланса, антифрод и уведомления. Добавление правила затрагивало код списания денег.",
    "developer",
  ],
  [
    "01 · Factory Method",
    "",
    "Three factories open three types of cards",
    "Три фабрики создают три типа карт",
    "Debit accounts use available funds. Credit accounts allow a $5,000 overdraft. Multi-currency accounts quote simulated payouts in four currencies. Each factory returns an Account.",
    "Дебетовая карта использует собственные средства. Кредитная даёт овердрафт до $5 000. Мультивалютная поддерживает выплату в четырёх валютах. Фабрики возвращают объекты Account.",
    "accounts",
  ],
  [
    "01 · Builder",
    "",
    "The builder checks a transfer before it runs",
    "Builder проверяет перевод до запуска",
    "TransactionBuilder collects the accounts, amount, fee, device and location. The build method rejects identical accounts and nonpositive amounts.",
    "TransactionBuilder собирает счета, сумму, комиссию, устройство и геолокацию. Метод build отклоняет неположительные суммы и переводы на тот же счёт.",
    "transfers",
  ],
  [
    "02 · Facade",
    "",
    "One call coordinates the transfer",
    "Один вызов объединяет этапы перевода",
    "BankingFacade.execute_transfer coordinates the builder, access checks, fraud rules and notifications. SQLite saves the resulting balances and history together.",
    "BankingFacade.execute_transfer объединяет сборку операции, проверку прав, антифрод и уведомления. SQLite сохраняет новые балансы и историю в одной транзакции.",
    "developer",
  ],
  [
    "02 · Protection Proxy + State",
    "",
    "A frozen card stops the transfer early",
    "Замороженная карта останавливает перевод",
    "State determines whether a card can be frozen, reactivated or closed. AccountAccessProxy checks both cards and rejects a frozen card or a read-only auditor before the fraud rules run.",
    "State задаёт переходы между состояниями карты. AccountAccessProxy проверяет обе карты и отклоняет перевод с замороженной картой или ролью аудитора до проверки на мошенничество.",
    "accounts",
  ],
  [
    "02 · Refactoring & SOLID",
    "",
    "Each rule has a single responsibility",
    "Каждое правило решает одну задачу",
    "A separate handler can change without editing the balance logic. BankingFacade accepts a FraudHandler dependency, so tests can substitute another chain. The trade-off is more classes to navigate.",
    "Изменение правила не затрагивает расчёт баланса. BankingFacade принимает зависимость FraudHandler, поэтому в тестах можно подставить другую цепочку. За гибкость приходится платить большим числом классов.",
    "developer",
  ],
  [
    "03 · Chain of Responsibility",
    "",
    "The first failed check ends the chain",
    "Первая неудачная проверка останавливает цепочку",
    "The chain checks funds, the $10,000 demo limit, location and device context in order. A $1,200 transfer from a new device at night fails the fourth check.",
    "По порядку проверяются баланс, учебный лимит $10 000, местоположение и устройство. Перевод $1 200 с нового устройства ночью останавливается на четвёртом шаге.",
    "transfers",
  ],
  [
    "03 · Observer",
    "",
    "Blocked transfers trigger an extra alert",
    "Блокировка вызывает дополнительное уведомление",
    "SMS and email observers record each decision. A security observer creates a simulated ticket only for blocked transfers. All messages stay in the app.",
    "Наблюдатели SMS и email фиксируют каждое решение. Служба безопасности получает учебную заявку только при блокировке. Сообщения остаются в приложении.",
    "notifications",
  ],
  [
    "03 · Strategy + Decorator",
    "",
    "Two patterns extend the original design",
    "Два паттерна расширяют исходную архитектуру",
    "Strategy chooses the authenticator or a single-use recovery code. A cashback decorator credits 1% on approved credit card transfers to contacts, up to $20.",
    "Strategy выбирает код аутентификатора или одноразовый резервный код. Декоратор начисляет 1% кешбэка за одобренный перевод с кредитной карты контакту, максимум $20.",
    "settings",
  ],
  [
    "03 · Live demo",
    "",
    "Compare the decisions on three transfers",
    "Сравним три решения системы",
    "Send $450, then try $12,500 and a $1,200 night transfer from a new device. Compare the stopping point, balance and observer notifications in Developer mode.",
    "Переведём $450, затем попробуем $12 500 и $1 200 ночью с нового устройства. В режиме разработчика сравним этап остановки, баланс и уведомления.",
    "transfers",
  ],
  [
    "03 · Results",
    "",
    "The decision is visible at every step",
    "Решение можно проследить по шагам",
    "Ten patterns support the simulation. Command records card actions and case decisions. Every transfer keeps its decision trace. A production system would still need verified device signals, a real settlement service and independent security testing.",
    "В банке десять паттернов. Command оформляет блокировку карты и решение по операции. Для каждого перевода сохраняется ход проверки. Для реального банка потребуются проверенные данные устройств, платёжная инфраструктура и независимая проверка безопасности.",
    "security",
  ],
];
function showSlide() {
  slide =
    Math.min(
      tour.length - 1,
      Math.max(0, Number(location.hash.split("/")[1]) || 0),
    ) | 0;
  let a = tour[slide];
  const printDeck = tour
    .map(
      (s, i) =>
        `<section class="slide">${brand}<h3>${i + 1} / 12 · ${s[0]}</h3><h1>${t(s[3], s[2])}</h1><p>${t(s[5], s[4])}</p></section>`,
    )
    .join("");
  app.innerHTML = `<div class="printdeck">${printDeck}</div><div class="slide">${brand}<h3>${a[0]}</h3><h1>${t(a[3], a[2])}</h1><p>${t(a[5], a[4])}</p><div><a class="btn" href="/admin#${{ transfers: "simulate", developer: "developer", security: "fraud", accounts: "accounts" }[a[6]] || "overview"}" target="_blank" rel="noopener">${I("external-link")}${t("Показать в банке", "Live demo")}</a></div></div><div class="between slidebar">${icon("printer", "window.print()", t("Печать / PDF", "Print / PDF"))}${link("admin#overview", t("К обзору", "Overview"), "x")}<div class="row">${prefs()}</div><div class="row">${icon("arrow-left", "move(-1)", "Previous")}${slide + 1} / ${tour.length}${icon("arrow-right", "move(1)", "Next")}</div></div>`;
  refresh();
}
function move(n) {
  location.hash =
    "presentation/" + Math.max(0, Math.min(slide + n, tour.length - 1));
}
window.onhashchange = () => {
  if (office) return;
  if (page === "presentation") showSlide();
};
window.onkeydown = (e) => {
  if (page === "presentation" && ["ArrowLeft", "ArrowRight"].includes(e.key))
    move(e.key === "ArrowLeft" ? -1 : 1);
};
async function boot() {
  try {
    if (!guestPath && location.pathname === "/demo") {
      await api("demo", {});
      history.replaceState(null, "", "/dashboard");
    }
    await load();
    watchCustomer();
  } catch (e) {
    if (e.message !== "login") {
      console.error(e);
      msg(err(e.message));
    }
  }
}
if (!office) boot();
dlg.addEventListener("close", () => {
  if (!dlg.open) delete dlg.dataset.receipt;
});
function watchCustomer() {
  if (!me) return;
  const ws = new WebSocket("ws://" + location.host + "/live/client");
  ws.onmessage = async (ev) => {
    if (!me || JSON.parse(ev.data).revision === me.revision) return;
    const fresh = await api("me");
    if (!me || me.login !== fresh.login) return location.reload();
    const note = fresh.inbox?.[0];
    const changed = note && note.stamp !== me.inbox?.[0]?.stamp;
    const lock = cards.some(
      (c) => !!c.admin_lock !== !!fresh.cards[c.account_id]?.admin_lock,
    );
    const ref = dlg.dataset.receipt;
    const updateReceipt =
      dlg.open &&
      ref &&
      note?.ref === ref &&
      me.cases?.[ref]?.version !== fresh.cases?.[ref]?.version;
    me = fresh;
    cards = Object.values(me.cards);
    events = me.events;
    if (lock) dlg.close();
    if (lock || !["transfers", "settings"].includes(page)) draw();
    else {
      if (page === "transfers")
        for (const el of document.querySelectorAll(
          "select[name=src] option,select[name=dst] option",
        )) {
          const c = me.cards[el.value];
          if (c) el.textContent = cardName(c) + " · " + money(c.balance);
        }
      const bell = $("header a.icon");
      if (bell)
        bell.innerHTML =
          I("bell") +
          (unread() ? '<b class="counter">' + unread() + "</b>" : "");
      refresh();
    }
    if (updateReceipt && !lock) receipt(ref);
    if (changed) msg(inboxText(note.text));
  };
  ws.onclose = (e) => {
    if (!me) return;
    if (e.code === 4401) {
      me = null;
      dlg.close();
      login();
      msg(t("Сессия завершена", "Session ended"));
      return;
    }
    setTimeout(watchCustomer, 1800);
  };
}
