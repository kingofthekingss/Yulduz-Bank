/* Staff-only UI. The server independently checks the permission for each command. */
let db,
  channel,
  connected = false,
  current,
  activeId = "",
  filterText = "",
  group = "",
  period = 7,
  speaker,
  lastFetch = 0;
dark = true;
const staffLanguage = () => btn(t("EN", "RU"), "toggleLang()", "", "icon");

const sections = {
  overview: ["layout-dashboard", t("Мониторинг", "Monitoring")],
  users: ["users", t("Клиенты", "Customers")],
  accounts: ["wallet", t("Счета и карты", "Accounts and cards")],
  funding: ["wallet", t("Пополнения", "Top-ups")],
  transactions: ["arrow-left-right", t("Все переводы", "All transfers")],
  fraud: ["shield-alert", t("Расследования", "Investigations")],
  alerts: ["bell", t("Уведомления", "Notifications")],
  developer: ["code-xml", t("Разработчик", "Developer")],
  simulate: ["flask-conical", t("Симулятор", "Simulator")],
  rules: ["sliders-horizontal", t("Правила", "Rules")],
  audit: ["scroll-text", t("Журнал", "Audit log")],
  roles: ["key-round", t("Сотрудники", "Staff")],
  presentation: ["presentation", t("Презентация", "Presentation")],
};
const roles = {
  super: "Super Admin",
  admin: t("Администратор", "Administrator"),
  security: t("Аналитик", "Analyst"),
  disabled: t("Отключён", "Disabled"),
};
const classes = {
  normal: t("Обычная", "Normal"),
  suspicious: t("Подозрительная", "Suspicious"),
  high: t("Высокий риск", "High risk"),
  fraud: t("Мошенничество", "Fraud"),
  false: t("Ложное срабатывание", "False positive"),
};
const reasons = {
  AmountLimitHandler: t("Превышен лимит", "Limit exceeded"),
  BalanceCheckHandler: t("Недостаточно средств", "Insufficient funds"),
  DeviceAndTimeHandler: t("Ночь и новое устройство", "New device at night"),
  GeoLocationHandler: t("Рискованный IP", "High-risk IP"),
  AccountAccessProxy: t("Доступ запрещён", "Access denied"),
};
const kind = {
  APPROVED: t("Перевод выполнен", "Transfer completed"),
  BLOCKED: t("Перевод отклонён", "Transfer declined"),
  REVIEW: t("Решение аналитика", "Analyst decision"),
  REPORT: t("Жалоба клиента", "Customer report"),
  SUSPEND: t("Профиль заблокирован", "Profile blocked"),
  RESTORE: t("Доступ восстановлен", "Access restored"),
  ROLE: t("Роль изменена", "Role changed"),
  FREEZE: t("Карта заморожена", "Card frozen"),
  UNFREEZE: t("Карта разморожена", "Card unfrozen"),
  RULES: t("Обновлены лимиты", "Limits updated"),
  REGISTER: t("Регистрация", "Registration"),
  JOIN: t("Новый гость", "New guest"),
  LOGIN: t("Вход", "Sign-in"),
  LOGOUT: t("Выход", "Sign-out"),
  NEW_DEVICE: t("Новое устройство", "New device"),
  STAFF_LOGIN: t("Вход сотрудника", "Staff sign-in"),
  STAFF_LOGOUT: t("Выход сотрудника", "Staff sign-out"),
  TOPUP: t("Заявка на пополнение", "Top-up request"),
  TOPUP_APPROVED: t("Пополнение одобрено", "Top-up approved"),
  TOPUP_REJECTED: t("Отказ в пополнении", "Top-up declined"),
  RECEIVED: t("Поступление", "Incoming transfer"),
  ANSWER: t("Ответ клиента", "Customer reply"),
  CASE_NOTICE: t("Статус расследования", "Case status"),
  CARD: t("Новая карта", "New card"),
  PROFILE: t("Профиль изменён", "Profile updated"),
  STATE: t("Действие с картой", "Card action"),
  READ: t("Уведомления прочитаны", "Notifications marked as read"),
  ENABLE: t("Подключена 2FA", "2FA enabled"),
  DISABLE: t("Отключена 2FA", "2FA disabled"),
  PASSWORD: t("Смена пароля", "Password change"),
  SETUP: t("Настройка 2FA", "Set up 2FA"),
};
// Translate generated labels only. Keep names, questions and comments as entered.
function logDetail(event) {
  const raw = event.detail || "";
  if (ru) return raw;
  if (event.kind === "CASE_NOTICE") return inboxStatuses.get(raw) ?? raw;
  if (event.kind === "REPORT" && raw === "Клиент сообщил о подозрительной операции")
    return "Customer reported a suspicious transfer";
  if (event.kind === "ANSWER" && raw === "Ответ клиента") return kind.ANSWER;
  const prefix = {
    APPROVED: "Перевод выполнен",
    BLOCKED: "Перевод отклонён",
    TOPUP: "Заявка на пополнение",
    TOPUP_APPROVED: "Пополнение одобрено",
    TOPUP_REJECTED: "Пополнение отклонено",
    RECEIVED: "Поступление",
  }[event.kind];
  if (!prefix || !raw.startsWith(prefix + " · ")) return raw;
  const suffix = raw.slice(prefix.length);
  return kind[event.kind] + (event.kind === "APPROVED"
    ? suffix.replace(" · зачислено на ", " · credited to ")
    : suffix);
}

function caseText(entry) {
  if (ru) return entry.text;
  if (entry.actor === "Yulduz" && entry.text === "Открыто расследование")
    return "Investigation opened";
  if (entry.actor === "Клиент") {
    if (entry.text === "Жалоба получателя") return "Recipient report";
    if (entry.text === "Жалоба клиента") return "Customer report";
    return entry.text;
  }
  return entry.text.replace(" · Вопрос: ", " · Question: ");
}

const key = (x) => encodeURIComponent(x).replaceAll("'", "%27");
const person = (login) => db.people.find((p) => p.login === login);
const who = (p) => esc(p?.name || t("Система", "System"));
const isBoss = () => db.role === "super";
const controls = (k) =>
  !["roles", "rules", "simulate", "developer", "presentation"].includes(k) ||
  isBoss();
const badge = (v, cls = "") => `<span class="pill ${cls}">${esc(v)}</span>`;
const stat = (n, s, v) =>
  panel(
    `<div class="between"><small>${s}</small>${I(n)}</div><div class="num">${v}</div>`,
  );
const none = (s = t("Событий пока нет", "No events yet")) => `<div class="empty">${s}</div>`;
const optionList = (obj) =>
  Object.entries(obj)
    .map(([k, v]) => opt(k, v))
    .join("");
async function deskCall(k, d) {
  const r = await fetch(
    "/desk/" + k,
    d
      ? {
          method: "POST",
          headers: { "X-Yulduz": "1", "Content-Type": "application/json" },
          body: JSON.stringify(d),
        }
      : {},
  );
  if (!r.ok) {
    if (r.status === 401 && db) location.reload();
    const error = new Error(
      {
        400: t("Проверь поля и лимиты", "Check the fields and limits"),
        401: t("Проверь логин и пароль", "Check your username and password"),
        403: t("Действие недоступно", "Action unavailable"),
        409: t("Данные изменились. Открой запись заново.", "The record has changed. Open it again."),
      }[r.status] || t("Нет ответа от сервера", "Server unavailable"),
    );
    error.status = r.status;
    throw error;
  }
  return r.json();
}
async function initDesk() {
  const { setup } = await deskCall("status");
  if (!setup)
    try {
      db = await deskCall("data");
      mount();
      watchStaff();
      return;
    } catch (e) {
      if (e.status !== 401) throw e;
    }
  app.innerHTML = `<div class="login"><div class="between">${brand}<div class="row">${badge("STAFF")}${staffLanguage()}</div></div>${panel(form(setup ? "setup" : "login", "<h1>" + (setup ? t("Главный администратор", "Super Admin") : t("Вход сотрудника", "Staff sign-in")) + "</h1><p>" + (setup ? t("Первый запуск на Mac. Придумай отдельный логин и пароль от 8 символов. Сохрани их для следующих входов.", "First-time setup. Create a separate username and a password of at least 8 characters. Save them for future sign-ins.") : t("Управление учебным банком с этого компьютера.", "Manage the practice bank from this computer.")) + "</p>" + input("name", t("Логин сотрудника", "Staff username"), "text", "required minlength=3 maxlength=35 autocomplete=username") + pwd(setup) + send(setup ? t("Создать Super Admin", "Create Super Admin") : t("Войти", "Sign in"), "arrow-right") + link("dashboard", t("Клиентский кабинет", "Customer portal"), "user")))}</div>`;
  refresh();
}
function allEvents() {
  return db.people
    .flatMap((p) => p.events.map((e) => ({ ...e, p })))
    .sort((a, b) =>
      b.transaction.timestamp.localeCompare(a.transaction.timestamp),
    );
}
function isCase(e) {
  return (
    caseOf(e) ||
    !e.approved ||
    e.reported ||
    e.review ||
    e.fraud_pipeline.total_risk_score >= 50
  );
}
function classification(e) {
  return e.review?.decision || "";
}
function reason(e) {
  if (e.topup) return t("Пополнение", "Top-up");
  return (
    reasons[e.fraud_pipeline.blocked_by] ||
    (e.reported ? t("Жалоба клиента", "Customer report") : t("Проверки пройдены", "All checks passed"))
  );
}
function byRef(id) {
  return allEvents().find((e) => txid(e) === id);
}
function unreadAdmin() {
  return db.log.filter((l) => l.alert && l.seq > db.seen).length;
}
function mount() {
  if (!db) return;
  dlg.close();
  const next = location.hash.slice(1).split("/")[0] || "overview";
  if (next !== page) {
    filterText = "";
    group = "";
  }
  page = Object.hasOwn(sections, next) && controls(next) ? next : "overview";
  if (page === "presentation") {
    showSlide();
    return;
  }
  document.title = sections[page][1] + " · Yulduz Bank";
  app.innerHTML = `<aside>${brand}<div class="navlabel">${t("УПРАВЛЕНИЕ БАНКОМ", "BANK MANAGEMENT")}</div><nav>${Object.entries(
    sections,
  )
    .filter(([k]) => controls(k))
    .map(
      ([k, [n, s]]) =>
        (k === "developer" || k === "audit"
          ? '<div class="divider"></div>'
          : "") + link("admin#" + k, s, n, k === page ? "on" : ""),
    )
    .join(
      "",
    )}</nav><div class="foot"><div class="row profile"><span class="avatar">${I("shield-check")}</span><div class="grow"><b class="clip">${esc(db.login)}</b><small>${roles[db.role]}</small></div>${icon("log-out", "perform('logout')", t("Выйти", "Sign out"))}</div></div></aside>
 <main onclick="$('aside').classList.remove('show')"><div class="content"><header class="between"><div class="row">${icon("menu", "event.stopPropagation();$('aside').classList.add('show')", t("Меню", "Menu"), "menu")}<div><h1>${sections[page][1]}</h1><p>Yulduz Bank · ${t("Учебная среда", "Practice bank")}</p></div></div><div class="row"><span id="live"></span>${staffLanguage()}<a class="icon" href="/dashboard" target="_blank" title="${t("Клиентский кабинет", "Customer portal")}">${I("user")}</a>${icon(speaker ? "volume-2" : "volume-x", "sound(this)", t("Звук предупреждений", "Alert sound"))}${icon("qr-code", "pair()", t("Подключить телефон", "Connect phone"))}<a class="icon" href="#alerts" aria-label="${t("Уведомления", "Notifications")}">${I("bell")}<span id="count"></span></a></div></header><div id="body"></div></div></main>`;
  render();
  window.scrollTo(0, 0);
}
function render() {
  if (!db || page === "presentation") return;
  $("#live").innerHTML = badge(
    connected ? t("● В сети", "● Online") : t("Подключение…", "Connecting…"),
    connected ? "" : "warn",
  );
  $("#count").innerHTML = unreadAdmin()
    ? '<b class="counter">' + unreadAdmin() + "</b>"
    : "";
  if (!$("#body")) return;
  const fund = document.querySelector('nav a[href="/admin#funding"]');
  if (fund) {
    fund.querySelector("b")?.remove();
    const total = requests().filter((a) => a.status === "pending").length;
    if (total)
      fund.insertAdjacentHTML("beforeend", '<b class="pill">' + total + "</b>");
  }

  if (["rules", "roles", "simulate"].includes(page) && $("#body form")) {
    refresh();
    return;
  }
  const active = document.activeElement?.id;
  const at = active === "query" ? $("#query").selectionStart : null;
  $("#body").innerHTML = {
    overview,
    users: customers,
    accounts: allCards,
    funding: fundingDesk,
    transactions: listing,
    fraud: listing,
    developer: listing,
    alerts: () => logs(true),
    audit: () => logs(false),
    simulate: simulator,
    rules: limits,
    roles: team,
  }[page]();
  if (page === "simulate") sync();
  if (at !== null && $("#query")) {
    $("#query").focus();
    $("#query").setSelectionRange(at, at);
  }
  refresh();
}
function pairHTML() {
  return db.url
    ? `<div class="center"><img class="qr" src="data:image/svg+xml;base64,${db.qr}" alt="QR ${t("для входа гостя", "for guest access")}"><b class="address">${esc(db.url)}</b><small>${t("Одна сеть Wi-Fi с Mac. Вводи только вымышленные данные.", "Use the same Wi-Fi network as the Mac. Use fictional data only.")}</small></div>`
    : none(t("Нет адреса Wi-Fi. Подключи Mac к сети и перезапусти сервер.", "No Wi-Fi address. Connect your Mac to the network and restart the server."));
}
function pair() {
  modal(t("Подключить телефон", "Connect phone"), pairHTML());
}
function riskGroup(e) {
  if (classification(e)) return classification(e);
  const score = e.fraud_pipeline.total_risk_score;
  if (score >= 70) return "high";
  if (score >= 50 || e.reported) return "suspicious";
  return isPending(e) ? "pending" : "normal";
}

function transferRisk(events) {
  const groups = [
    ["normal", "#48b99b", classes.normal],
    ["pending", "#86baff", t("На проверке", "Under review")],
    ["suspicious", "#f5c267", classes.suspicious],
    ["high", "#ff9363", classes.high],
    ["fraud", "#ff657d", classes.fraud],
    ["false", "#baafff", classes.false],
  ];
  const totals = new Map();
  let exposure = 0;
  for (const e of events) {
    const group = riskGroup(e);
    totals.set(group, (totals.get(group) || 0) + 1);
    if (group === "suspicious" || group === "high") exposure += e.transaction.amount;
  }
  const stops = [];
  let offset = 0;
  const rows = groups.map(([group, color, label]) => {
    const count = totals.get(group) || 0;
    const start = offset;
    offset += count;
    if (count) stops.push(`${color} ${100 * start / events.length}% ${100 * offset / events.length}%`);
    return `<li><i style="background:${color}"></i>${label}<b>${count}</b></li>`;
  }).join("");
  const fill = stops.length ? `conic-gradient(${stops.join(",")})` : "var(--line)";
  return panel(head(t("Риски переводов", "Transfer risk"), `<small>${period} ${t("дней", "days")}</small>`) +
    `<div class="risk-chart"><div class="risk-ring" style="background:${fill}"><div><strong>${events.length}</strong><small>${t("Всего", "Total")}</small></div></div>
    <ul>${rows}</ul></div><div class="risk-sum"><small>${t("Сумма подозрительных попыток и попыток высокого риска", "Value of suspicious and high-risk attempts")}</small><strong>${money(exposure)}</strong></div>`);
}

function criticalAlerts(events) {
  const byId = new Map(events.map(e => [txid(e), e]));
  const rows = [];
  for (const log of db.log) {
    if (!log.alert && log.kind !== "REVIEW") continue;
    const e = byId.get(log.ref);
    if (!e) continue;
    const group = riskGroup(e);
    if (["normal", "false"].includes(classification(e))) continue;
    if (group !== "fraud" && group !== "high" && caseOf(e)?.priority !== "critical") continue;
    byId.delete(log.ref);
    const label = group === "fraud" ? classes.fraud : group === "high" ? classes.high : levels.critical;
    rows.push(`<button class="item" onclick="inspectTx(decodeURIComponent('${key(log.ref)}'))">
      <span class="ico bad">${I("shield-alert")}</span><div class="grow"><b class="clip">${who(e.p)}</b>
      <small>${date(log.stamp)} · ${reason(e)}</small></div><div class="right"><strong>${money(e.transaction.amount)}</strong>
      <small class="bad">${label}</small></div>${I("chevron-right")}</button>`);
    if (rows.length === 3) break;
  }
  return panel(head(t("Критические уведомления", "Critical alerts"), link("admin#alerts", t("Все →", "All →"))) +
    (rows.join("") || none(t("Критических уведомлений нет", "No critical alerts"))));
}

function overview() {
  const all = allEvents(),
    pending = all.filter((e) => isPending(e)),
    online = new Set(db.online.map((o) => o[0])).size;
  const bins = Array.from({ length: period }, (_, i) => {
    let d = new Date();
    d.setDate(d.getDate() - period + 1 + i);
    return { d, total: 0, blocked: 0, fraud: 0 };
  });
  const counts = {};
  const transfers = all.filter(e => !e.topup);
  const recent = [];
  for (const e of transfers) {
    let b = bins.find(
      (b) =>
        b.d.toDateString() === new Date(e.transaction.timestamp).toDateString(),
    );
    if (!b) continue;
    recent.push(e);
    b.total++;
    if (classification(e) === "fraud") b.fraud++;
    if (!e.approved) {
      b.blocked++;
      counts[reason(e)] = (counts[reason(e)] || 0) + 1;
    }
  }
  const max = Math.max(1, ...bins.map((b) => b.total)),
    sum = bins.reduce((s, b) => s + b.blocked, 0);
  const plot = `<div class="between"><h2>${t("Активность", "Activity")}</h2><select class="tiny" aria-label="${t("Период", "Period")}" onchange="period=+this.value;render()">${[7, 30].map((n) => `<option value="${n}" ${period === n ? "selected" : ""}>${n} ${t("дней", "days")}</option>`).join("")}</select></div><div class="row gap wrap">${badge(t("Всего ", "Total ") + bins.reduce((s, b) => s + b.total, 0))}${badge(t("Отклонено ", "Declined ") + sum, "bad")}${badge(t("Мошенничество ", "Fraud ") + bins.reduce((n, b) => n + b.fraud, 0), "warn")}</div><div class="bars">${bins.map((b, i) => `<div title="${b.d.toLocaleDateString(t("ru-RU", "en-GB"))} · ${t("всего", "total")} ${b.total}, ${t("отказов", "declined")} ${b.blocked}, ${t("мошенничество", "fraud")} ${b.fraud}"><span style="height:${(100 * b.total) / max}%"><b style="height:${(100 * b.blocked) / (b.total || 1)}%"></b></span><i style="height:${(100 * b.fraud) / max}%"></i><small>${period === 7 || i % 5 === 0 ? b.d.getDate() : ""}</small></div>`).join("")}</div>`;
  return `<div class="stats">${stat("users", t("Клиенты", "Customers"), db.people.length)}${stat("radio", t("Онлайн", "Online"), online)}${stat("shield-alert", t("Ждут проверки", "Awaiting review"), pending.length)}${stat("arrow-left-right", t("Оборот за всё время", "All-time volume"), money(all.reduce((n, e) => n + (e.approved ? e.transaction.amount : 0), 0)))}</div><div class="duo gap"><div class="stack">${panel(plot)}${criticalAlerts(transfers)}${panel(head(t("Лента операций", "Activity feed"), link("admin#transactions", t("Все →", "All →"))) + all.slice(0, 6).map(entry).join(""))}</div><div class="stack">${transferRisk(recent)}${panel(head(t("Подключения", "Connections")) + (db.online.map(([l, ip, d]) => `<div class="item">${I("smartphone")}<div class="grow">${who(person(l))}<small>${esc(d)} · ${esc(ip)}</small></div></div>`).join("") || none(t("Ожидаем клиента", "Waiting for a customer"))))}${panel(
    head(t("Причины отказов", "Reasons for declines")) +
      (Object.entries(counts)
        .map(
          ([k, v]) =>
            `<div class="between full gap">${k}<b>${v}</b></div><progress max="${sum}" value="${v}"></progress>`,
        )
        .join("") || none()),
  )}</div></div>`;
}
const phases = {
  open: t("Открыто", "Open"),
  investigating: t("В работе", "In progress"),
  waiting: t("Ждём клиента", "Awaiting customer"),
  fraud: t("Мошенничество", "Fraud"),
  false: t("Ложное срабатывание", "False positive"),
  closed: t("Закрыто", "Closed"),
};
const levels = {
  low: t("Низкий", "Low"),
  medium: t("Средний", "Medium"),
  high: t("Высокий", "High"),
  critical: t("Критический", "Critical"),
};
const caseId = (a) => "INC-" + String(a.id).padStart(6, "0");
const caseOf = (e) => db.cases?.[txid(e)];
const isPending = (e) => isCase(e) && caseOf(e)?.status !== "closed";
let phaseFilter = "",
  ownerFilter = "",
  priorityFilter = "";
function filterSelect(text, values, chosen, variable) {
  return `<select aria-label="${text}" onchange="${variable}=this.value;render()">${Object.entries(
    { "": text, ...values },
  )
    .map(
      ([k, v]) =>
        `<option value="${esc(k)}" ${chosen === k ? "selected" : ""}>${esc(v)}</option>`,
    )
    .join("")}</select>`;
}
function caseBoard() {
  let all = Object.values(db.cases || {});
  const options = Object.fromEntries((db.agents || []).map((v) => [v, v]));
  return `<div class="row wrap">${badge(t("Активные · ", "Active · ") + all.filter((c) => c.status !== "closed").length)}${badge(t("Ждём ответа · ", "Awaiting reply · ") + all.filter((c) => c.status === "waiting").length, "warn")}${badge(t("Закрыто · ", "Closed · ") + all.filter((c) => c.status === "closed").length)}</div><div class="row wrap gap">${filterSelect(t("Все статусы", "All statuses"), phases, phaseFilter, "phaseFilter")}${filterSelect(t("Все приоритеты", "All priorities"), levels, priorityFilter, "priorityFilter")}${filterSelect(t("Все сотрудники", "All staff"), { "-": t("Не назначен", "Unassigned"), ...options }, ownerFilter, "ownerFilter")}</div><br>`;
}
function caseMatch(e) {
  const a = caseOf(e);
  return (
    !!a &&
    (!phaseFilter || a.status === phaseFilter) &&
    (!priorityFilter || a.priority === priorityFilter) &&
    (!ownerFilter || (a.assignee || "-") === ownerFilter)
  );
}
function caseRow(e) {
  const a = caseOf(e);
  if (!a) return "";
  return `<div class="row wrap caseLine">${badge(caseId(a))}${badge(phases[a.status], a.status === "waiting" ? "warn" : "")}${badge(levels[a.priority], a.priority === "critical" ? "bad" : "")}<small>${esc(a.assignee || t("Без ответственного", "Unassigned"))}</small></div>`;
}
function caseForm(e) {
  const a = caseOf(e);
  const opts = (db.agents || [db.login]).map((x) => opt(esc(x), x)).join("");
  const history = (a?.history || [])
    .map(
      (h) =>
        `<div class="caseStep"><small>${date(h.stamp)} · ${esc(h.actor === "Клиент" ? t("Клиент", "Customer") : h.actor)} · ${phases[h.status]} · ${levels[h.priority] || ""} ${h.assignee ? " → " + esc(h.assignee) : ""}</small><p>${esc(caseText(h))}</p></div>`,
    )
    .join("");
  return (
    head(
      a ? caseId(a) : t("Новое расследование", "New investigation"),
      badge(phases[a?.status] || t("Новая проверка", "New review")),
    ) +
    form(
      "review",
      '<div class="two">' +
        select("assignee", t("Ответственный", "Assignee"), opts) +
        select("priority", t("Приоритет", "Priority"), optionList(levels)) +
        "</div>" +
        select(
          "status",
          t("Статус", "Status"),
          optionList(
            a?.status === "closed"
              ? { investigating: t("Возобновить расследование", "Reopen investigation") }
              : phases,
          ),
          'onchange="syncCase(this.form)"',
        ) +
        select("decision", t("Класс операции", "Classification"), "") +
        input(
          "comment",
          t("Внутренний комментарий", "Internal comment"),
          "text",
          "required maxlength=500",
        ) +
        '<div id="askClient">' +
        input("question", t("Вопрос клиенту", "Question for customer"), "text", "maxlength=300") +
        "</div>" +
        send(a?.status === "closed" ? t("Возобновить", "Reopen") : t("Сохранить", "Save"), "check"),
    ) +
    (history ? t("<h3>Хронология</h3>", "<h3>Timeline</h3>") + history : "")
  );
}
function syncCase(f, preferred) {
  const k = f.elements.status.value;
  const allowed =
    k === "closed"
      ? ["normal", "false", "fraud"]
      : ["fraud", "false"].includes(k)
        ? [k]
        : ["suspicious", "high"];
  const el = f.elements.decision;
  const last = preferred || el.value;
  el.innerHTML = allowed.map((i) => opt(i, classes[i])).join("");
  if (allowed.includes(last)) el.value = last;
  $("#askClient").hidden = k !== "waiting";
  f.elements.question.required = k === "waiting";
}
function initCase(e, f) {
  const a = caseOf(e);
  f.dataset.caseVersion = a?.version || 0;
  f.dataset.version = e.review?.version || 0;
  if (a?.assignee && db.agents.includes(a.assignee))
    f.elements.assignee.value = a.assignee;
  else f.elements.assignee.value = db.login;
  f.elements.priority.value = a?.priority || "medium";
  f.elements.status.value =
    !a || a.status === "closed" || a.status === "open"
      ? "investigating"
      : a.status;
  f.elements.question.value = a?.question || "";
  syncCase(f, e.review?.decision);
}
const fundingNames = {
  pending: t("Ожидает", "Pending"),
  approved: t("Одобрено", "Approved"),
  rejected: t("Отказ", "Declined"),
};
function requests() {
  return db.people
    .flatMap((p) => (p.topups || []).map((a) => ({ ...a, p })))
    .sort(
      (a, b) =>
        Number(b.status === "pending") - Number(a.status === "pending") ||
        b.created.localeCompare(a.created),
    );
}
function fundingDesk() {
  const rows = requests().filter(
    (a) =>
      matches(a.id, a.p.login, a.p.name, a.card) &&
      (!group || group === a.status),
  );
  return panel(
    search({ "": t("Все заявки", "All requests"), ...fundingNames }) +
      "<br>" +
      head(
        t("Ожидают решения", "Awaiting a decision"),
        badge(requests().filter((a) => a.status === "pending").length),
      ) +
      (rows
        .map(
          (a) =>
            `<div class="item wrap"><div class="grow"><b>${who(a.p)} · ${esc(a.p.login)}</b><small>${a.id} · ${a.card} · ${date(a.created)}</small>${a.actor ? "<small>" + esc(a.actor) + " · " + date(a.decided) + " · " + esc(a.reason) + "</small>" : ""}</div><b>${money(a.amount)}</b>${a.status === "pending" && db.role !== "security" ? btn(t("Рассмотреть", "Review"), "openRequest('" + a.id + "')", "arrow-right", "btn") : badge(fundingNames[a.status], a.status === "rejected" ? "bad" : "")}</div>`,
        )
        .join("") || none(t("Нет заявок", "No requests"))),
  );
}
function openRequest(id) {
  const a = requests().find((a) => a.id === id);
  if (!a) return;
  modal(
    t("Заявка ", "Request ") + id,
    form(
      "topup",
      `<input type="hidden" name="login" value="${esc(a.p.login)}"><input type="hidden" name="ref" value="${id}"><div class="num">${money(a.amount)}</div><p>${who(a.p)} · ${esc(a.p.login)} · ${a.card}</p>` +
        select(
          "status",
          t("Решение", "Decision"),
          optionList({
            approved: t("Одобрить и зачислить", "Approve and credit"),
            rejected: t("Отклонить", "Decline"),
          }),
          "onchange=\"this.form.elements.reason.required=this.value==='rejected'\"",
        ) +
        input(
          "reason",
          t("Комментарий клиенту (обязателен при отказе)", "Message to customer (required if declined)"),
          "text",
          "maxlength=300",
        ) +
        send(t("Подтвердить", "Confirm"), "check"),
    ),
  );
}

function entry(e) {
  let v = e.transaction;
  return `<button class="item" onclick="inspectTx('${txid(e)}')"><span class="ico ${e.approved ? "" : "bad"}">${I(e.approved ? "arrow-up-right" : "shield-alert")}</span><div class="grow"><b class="clip">${who(e.p)}</b>${page === "fraud" ? caseRow(e) : ""}<small>${date(v.timestamp)} · ${esc(txid(e))}</small></div><div class="desk right">${e.review ? badge(classes[classification(e)], classification(e) === "fraud" ? "bad" : "") : isCase(e) ? badge(t("На проверке", "Under review"), "warn") : ""}<small>${reason(e)}</small></div><div class="right"><strong>${money(v.amount)}</strong><small class="${e.approved ? "good" : "bad"}">${e.approved ? t("Одобрено", "Approved") : t("Отказ", "Declined")} · ${e.fraud_pipeline.total_risk_score}</small></div>${I("chevron-right")}</button>`;
}
function search(options) {
  return `<div class="row"><input id="query" type="search" placeholder="${t("Имя, логин, карта или", "Name, username, card or")} ID" value="${esc(filterText)}" oninput="filterText=this.value;render()">${
    options
      ? `<select class="tiny" aria-label="${t("Категория", "Category")}" onchange="group=this.value;render()">${Object.entries(
          options,
        )
          .map(
            ([k, v]) =>
              `<option value="${k}" ${group === k ? "selected" : ""}>${v}</option>`,
          )
          .join("")}</select>`
      : ""
  }</div>`;
}
const matches = (...a) =>
  a.join(" ").toLowerCase().includes(filterText.trim().toLowerCase());
function listing() {
  let list = allEvents().filter(
    (e) =>
      (page !== "fraud" || caseMatch(e)) &&
      matches(
        e.p.name,
        e.p.login,
        e.peer_login,
        e.peer_name,
        caseOf(e) ? caseId(caseOf(e)) : "",
        txid(e),
        e.transaction.amount,
        e.transaction.sender_account_id,
        e.transaction.receiver_account_id,
      ) &&
      (!group ||
        [
          classification(e),
          e.approved ? "ok" : "blocked",
          e.reported ? "report" : "",
          isPending(e) ? "pending" : "",
          e.fraud_pipeline.blocked_by,
        ].includes(group)),
  );
  return panel(
    (page === "fraud" ? caseBoard() : "") +
      search({
        "": t("Все классы", "All classifications"),
        pending: t("На проверке", "Under review"),
        report: t("Жалоба", "Report"),
        ok: t("Одобрено", "Approved"),
        blocked: t("Отклонено", "Declined"),
        ...classes,
        ...reasons,
      }) +
      `<p class="gap">${t("Найдено ·", "Results ·")} ${list.length} ${page === "developer" ? t(" · Выбери операцию для разбора по паттернам", " · Select a transfer to inspect its design patterns") : ""}</p>` +
      (list.map(entry).join("") || none(t("Нет совпадений", "No matches"))),
  );
}
function manageCard(p, c) {
  if (db.role === "security" || c.closed) return "";
  const act = c.is_frozen ? "unfreeze" : "freeze";
  return btn(
    c.is_frozen ? t("Разморозить", "Unfreeze") : t("Заморозить", "Freeze"),
    `cardOp('${key(p.login)}','${cid(c)}','${act}')`,
    c.is_frozen ? "sun" : "snowflake",
    "soft",
  );
}
function cardOp(user, id, op) {
  if (
    confirm(
      (op === "freeze" ? t("Заморозить ", "Freeze ") : t("Разморозить ", "Unfreeze ")) +
        id +
        " · " +
        decodeURIComponent(user) +
        "?",
    )
  )
    perform(op, { login: decodeURIComponent(user), id });
}
function inspectTx(id) {
  const e = byRef(id);
  if (!e) return;
  activeId = id;
  const p = e.p,
    v = e.transaction,
    c = p.cards[v.sender_account_id] || p.cards[v.receiver_account_id];

  const info = `<div class="between wrap"><div class="num">${money(v.amount)}</div>${badge(e.approved ? t("Одобрено", "Approved") : t("Отклонено", "Declined"), e.approved ? "" : "bad")}${badge(t("Риск · ", "Risk · ") + e.fraud_pipeline.total_risk_score, "warn")}</div><p>${who(p)} · ${date(v.timestamp)}<br>${esc(v.sender_account_id)} → ${esc(v.receiver_account_id)} ${e.peer_name ? esc(e.peer_name) + " · " + esc(e.peer_login) : ""} · ${esc(v.description)}</p><div class="hint">${reason(e)}${e.reported ? t(" · Есть жалоба клиента", " · Customer report") : ""}<br>${esc(e.device || t("Демо", "Demo"))} · IP ${esc(e.source_ip || v.ip_address)}${v.is_night_time ? t(" · Ночь", " · Night") : ""}${v.is_new_device ? t(" · Новое устройство", " · New device") : ""}</div>`;
  const dev = isBoss()
    ? `<details ${page === "developer" ? "open" : ""}><summary>${t("Разработчик · путь операции", "Developer · transaction trace")}</summary>${step("Factory Method", esc(c.account_type) + " · " + cid(c))}${step("BankingFacade", "execute_transfer")}${step("TransactionBuilder", esc(v.ip_address) + " · " + esc(v.geolocation))}${e.fraud_pipeline.blocked_by === "AccountAccessProxy" ? "" : step("AccountAccessProxy", "CUSTOMER") + "<h3>Chain of Responsibility</h3>"}${trace(e, true)}${e.cashback ? step("Cashback · Decorator", money(e.cashback)) : ""}${step("Observer", e.notifications.map((n) => esc(n.channel)).join(" · "))}</details>`
    : "";
  modal(
    id,
    `<div class="stack">${info}${e.topup ? "" : dev}${!isBoss() ? trace(e) : ""}${caseForm(e)}${manageCard(p, c)}</div>`,
  );
  initCase(e, dlg.querySelector("form"));
}
function customers() {
  return panel(
    search() +
      db.people
        .filter((p) => matches(p.login, p.name))
        .map(
          (p) =>
            `<div class="item wrap"><span class="avatar">${esc(p.name[0])}</span><div class="grow">${who(p)}<small>${esc(p.login)} · ${p.events.length} ${t("операций", "transactions")}</small></div>${badge(p.blocked ? t("Заблокирован", "Blocked") : db.online.some((a) => a[0] === p.login) ? t("Онлайн", "Online") : t("Офлайн", "Offline"), p.blocked ? "bad" : "")}${btn(t("История", "History"), `findUser('${key(p.login)}')`, "history")}${db.role === "security" || p.login === "demo" ? "" : btn(p.blocked ? t("Вернуть доступ", "Restore access") : t("Заблокировать", "Block"), `blockUser('${key(p.login)}',${!p.blocked})`, p.blocked ? "unlock" : "lock")}</div>`,
        )
        .join(""),
  );
}
function findUser(k) {
  page = "transactions";
  filterText = decodeURIComponent(k);
  group = "";
  location.hash = "transactions";
}
function blockUser(k, blocked) {
  if (
    confirm(
      (blocked ? t("Закрыть доступ для ", "Block access for ") : t("Восстановить доступ для ", "Restore access for ")) +
        decodeURIComponent(k) +
        "?",
    )
  )
    perform("suspend", { login: decodeURIComponent(k), blocked });
}
function allCards() {
  return panel(
    search() +
      db.people
        .map((p) =>
          Object.values(p.cards)
            .filter((c) => matches(p.login, p.name, cid(c)))
            .map(
              (c) =>
                `<div class="item wrap"><span class="mini ${color(c)}">${logo}</span><div class="grow">${who(p)}<small>${cid(c)} · ${type(c)}</small></div><strong>${money(c.balance)}</strong>${badge(c.status, c.is_frozen ? "bad" : "")}${manageCard(p, c)}</div>`,
            )
            .join(""),
        )
        .join(""),
  );
}
function logs(alerts) {
  const lines = db.log.filter(
    (l) =>
      (!alerts || l.alert) &&
      matches(
        l.actor,
        l.customer,
        l.kind,
        kind[l.kind],
        l.ref,
        logDetail(l),
        person(l.customer)?.name,
      ),
  );
  return panel(
    (alerts
      ? head(
          t("Сигналы безопасности", "Security alerts"),
          btn(t("Прочитано", "Mark as read"), "perform('seen')", "check-check", "link"),
        ) + "<br>"
      : "") +
      search() +
      (lines
        .map(
          (l) =>
            `<div class="item"><div class="grow">${esc(kind[l.kind] || l.kind)} · ${esc(l.actor)} ${l.customer && l.customer !== l.actor ? " → " + esc(l.customer) : ""}<small>${date(l.stamp)} · ${esc(l.device)} · ${esc(l.ip)} · ${esc(logDetail(l))}</small></div>${l.alert && l.seq > db.seen ? badge(t("Новое", "New"), "warn") : ""}${l.ref ? btn(esc(l.ref), `inspectTx('${l.ref}')`, "arrow-up-right", "link") : ""}</div>`,
        )
        .join("") || none()),
  );
}
function limits() {
  return panel(
    form(
      "rules",
      t("<h2>Лимиты для новых операций</h2><p>Изменения применяются ко всем клиентам. История сохраняет предыдущие решения.</p>", "<h2>Limits for new transfers</h2><p>Changes apply to all customers. Previous decisions remain in the history.</p>") +
        input(
          "limit",
          t("Максимальная сумма перевода, USD", "Maximum transfer amount, USD"),
          "number",
          `required min=1 max=1000000 value="${db.rules.limit}"`,
        ) +
        input(
          "night",
          t("Порог ночного перевода с нового устройства, USD", "Night transfer threshold for a new device, USD"),
          "number",
          `required min=1 max=1000000 value="${db.rules.night}"`,
        ) +
        t("<small>Ночной порог не может быть выше общего. Сигналы устройства и ночи задаются в симуляторе.</small>", "<small>The night threshold cannot exceed the transfer limit. Set the device and time signals in the simulator.</small>") +
        send(t("Применить правила", "Apply rules"), "check"),
    ),
  );
}
function team() {
  return (
    '<div class="stack">' +
    panel(
      form(
        "role",
        t("<h2>Новый сотрудник</h2><p>Администратор управляет доступом и картами. Аналитик разбирает операции. Главный администратор также меняет роли и правила.</p>", "<h2>New staff member</h2><p>Administrators manage access and cards. Analysts review transactions. Super Admins also manage roles and rules.</p>") +
          input("name", t("Логин", "Username"), "text", "required minlength=3 maxlength=35") +
          pwd(true) +
          select(
            "role",
            t("Права", "Role"),
            optionList({ security: roles.security, admin: roles.admin }),
          ) +
          send(t("Создать", "Create"), "plus"),
      ),
    ) +
    panel(
      db.staff
        .map(
          (s) =>
            `<div class="item"><div class="grow">${esc(s.name)}<small>${roles[s.role]}</small></div>${s.role === "super" ? "" : `<select class="tiny" aria-label="${t("Права", "Role")}" onchange="changeRole('${key(s.name)}',this.value)">${["security", "admin", "disabled"].map((r) => `<option value="${r}" ${s.role === r ? "selected" : ""}>${roles[r]}</option>`).join("")}</select>`}</div>`,
        )
        .join(""),
    ) +
    "</div>"
  );
}
function changeRole(k, role) {
  if (confirm(t("Изменить права сотрудника ", "Change staff role ") + decodeURIComponent(k) + "?"))
    perform("role", { name: decodeURIComponent(k), role });
  else mount();
}
const scenarioNames = {
  normal: t("Обычный перевод", "Normal Transfer"),
  balance: t("Недостаточно средств", "Insufficient Funds"),
  limit: t("Превышение лимита", "Limit Exceeded"),
  foreign: t("Рискованный IP", "High-Risk IP"),
  night: t("Ночь и новое устройство", "Night + New Device"),
};

function quickScenarios() {
  const options = Object.entries(scenarioNames)
    .map(([key, name]) => btn(name, "runScenarios('" + key + "')"))
    .join("");
  const runAll = btn(t("Запустить все сценарии", "Run All Scenarios"),
    "runScenarios('all')", "play", "btn");
  return panel(
    '<div class="between wrap"><h2>' + t("Быстрые сценарии", "Quick scenarios") +
    "</h2>" + runAll + "</div><p>" +
    t("Каждый запуск начинается с $15 000. Лимит перевода — $10 000, ночной порог — $500. Балансы и история не меняются.",
      "Each run starts with $15,000, a $10,000 transfer limit and a $500 night threshold. Balances and history stay unchanged.") +
    '</p><div class="scenario-options">' + options +
    '</div><div id="scenario-results" aria-live="polite"></div>',
  );
}

function scenarioResult(e, expanded) {
  const p = e.fraud_pipeline;
  const status = e.approved ? t("Одобрено", "Approved") : t("Отклонено", "Declined");
  const steps = p.steps.map((s) => step(
    esc(s.handler_name),
    (s.status === "PASS" ? t("Пройдено", "Passed") : reason(e)) +
      " · " + t("Риск", "Risk") + " " + s.risk_score,
    s.status === "PASS",
  )).join("");
  return `<details class="scenario-result" ${expanded ? "open" : ""}>
    <summary><span>${scenarioNames[e.scenario]} · ${money(e.amount)}</span>
      ${badge(status, e.approved ? "" : "bad")}
      ${badge(t("Риск · ", "Risk score · ") + p.total_risk_score, "warn")}
      <small>${reason(e)}${p.blocked_by ? " · " + esc(p.blocked_by) : ""}</small>
    </summary>${steps}</details>`;
}

async function runScenarios(scenario) {
  const output = $("#scenario-results");
  if (!output || output.getAttribute("aria-busy") === "true") return;
  const buttons = output.closest("section").querySelectorAll("button");
  buttons.forEach((b) => b.disabled = true);
  output.setAttribute("aria-busy", "true");
  output.textContent = t("Проверяем переводы…", "Checking transfers…");
  try {
    const results = await deskCall("scenarios", {scenario});
    output.innerHTML = results.map((e) => scenarioResult(e, results.length === 1)).join("");
    refresh();
  } catch (e) {
    output.textContent = e.message;
  } finally {
    output.setAttribute("aria-busy", "false");
    buttons.forEach((b) => b.disabled = false);
  }
}

function simulator() {
  me = {
    ...person("demo"),
    rates: { USD: 1, EUR: 0.92, KZT: 500, GBP: 0.78 },
    contacts: { DA: "Daniyar Akhmetov", EL: "Elena Kim" },
  };
  cards = Object.values(me.cards);
  events = me.events;
  return (
    quickScenarios() +
    '<br><div class="hint">' +
    t("Ручной перевод меняет данные профиля demo и использует текущие лимиты. ",
      "Manual transfers use the current rules and update the demo profile. ") +
    btn(t("Выпустить карту", "Issue card"), "addCard()", "plus", "link") +
    "</div><br>" +
    transfers()
  );
}
async function reloadDesk(notify = false) {
  const stamp = ++lastFetch,
    prev = db.revision;
  const next = await deskCall("data");
  if (stamp !== lastFetch) return;
  if (db.url !== next.url && dlg.open && dlg.querySelector(".qr")) {
    db = next;
    pair();
  }
  db = next;
  if (
    notify &&
    dlg.open &&
    dlg.querySelector('form[data-op="review"]') &&
    db.log.some(
      (l) => l.seq > prev && l.ref === activeId && l.kind === "ANSWER",
    )
  ) {
    const f = dlg.querySelector("form");
    if (!f.elements.comment.value) inspectTx(activeId);
    else
      f.querySelector(".error").textContent =
        t("Поступил ответ клиента. Сохрани текст комментария и открой дело заново.", "Customer replied. Save your draft and reopen the case.");
  }
  if (notify) {
    const fresh = db.log.filter((l) => l.seq > prev && l.alert);
    if (fresh.length) {
      let l = fresh[0];
      const toast = $("#toast");
      toast.innerHTML = `<button onclick="openSignal('${l.ref}')">${I("shield-alert")}<span>${esc(kind[l.kind])} · ${who(person(l.customer))}<br>${esc(logDetail(l))} →</span></button>`;
      toast.style.pointerEvents = "auto";
      clearTimeout(timer);
      timer = setTimeout(() => (toast.innerHTML = ""), 5000);
      beep();
    }
  }
  render();
}
function openSignal(ref) {
  $("#toast").innerHTML = "";
  if (ref) inspectTx(ref);
  else location.hash = "alerts";
}
async function perform(op, d = {}, f) {
  try {
    const answer = await deskCall(op, d);
    if (["setup", "login", "logout"].includes(op)) {
      location.href = "/admin";
      return;
    }
    dlg.close();
    await reloadDesk();
    mount();
    if (op === "review") {
      inspectTx(activeId);
      return;
    }
    if (answer.ref) inspectTx(answer.ref);
    else msg(t("Изменения сохранены", "Changes saved"));
  } catch (e) {
    if (f && f.isConnected) f.querySelector(".error").textContent = e.message;
    else msg(e.message);
  }
}
document.addEventListener("submit", async (ev) => {
  ev.preventDefault();
  const f = ev.target,
    d = Object.fromEntries(new FormData(f));
  let op = f.dataset.op;
  if (op === "review") {
    d.login = byRef(activeId).p.login;
    d.ref = activeId;
    d.version = +f.dataset.version;
    d.case_version = +f.dataset.caseVersion;
  }
  if (op === "transfer") {
    if (d.src === d.dst) {
      f.querySelector(".error").textContent = err("amount");
      return;
    }
    op = "simulate";
    d.login = "demo";
  }
  if (op === "card") {
    op = "issue";
    d.login = "demo";
  }
  const b = f.querySelector("button.btn");
  b.disabled = true;
  try {
    await perform(op, d, f);
  } finally {
    b.disabled = false;
  }
});
function sound(el) {
  if (speaker) {
    speaker.close();
    speaker = null;
  } else {
    speaker = new AudioContext();
    speaker.resume();
    beep();
  }
  el.innerHTML = I(speaker ? "volume-2" : "volume-x");
  refresh();
}
function beep() {
  if (!speaker) return;
  const o = speaker.createOscillator(),
    g = speaker.createGain();
  o.frequency.value = 740;
  o.connect(g);
  g.connect(speaker.destination);
  g.gain.value = 0.07;
  g.gain.exponentialRampToValueAtTime(0.001, speaker.currentTime + 0.34);
  o.start();
  o.stop(speaker.currentTime + 0.35);
}
function watchStaff() {
  channel = new WebSocket("ws://" + location.host + "/live/staff");
  channel.onmessage = async () => {
    connected = true;
    try {
      await reloadDesk(true);
    } catch (e) {
      msg(e.message);
    }
  };
  channel.onclose = (e) => {
    connected = false;
    if (e.code === 4401) {
      location.href = "/admin";
      return;
    }
    render();
    setTimeout(watchStaff, 1800);
  };
}
window.onhashchange = mount;
initDesk().catch((e) => msg(e.message));
