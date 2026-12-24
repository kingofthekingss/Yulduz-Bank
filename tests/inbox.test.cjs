const test = require("node:test");
const assert = require("node:assert/strict");
const {readFileSync} = require("node:fs");
const {join} = require("node:path");
const vm = require("node:vm");

function customerUI(lang) {
  const toast = {};
  const dom = {dataset: {}, addEventListener() {}, querySelector: q => q === "#toast" ? toast : dom};
  const ctx = vm.createContext({
    localStorage: {lang}, window: {}, document: dom,
    location: {pathname: "/admin", hostname: "localhost"},
    setTimeout() {}, clearTimeout() {},
  });
  vm.runInContext(readFileSync(join(__dirname, "../static/ui/app.js"), "utf8"), ctx);
  return {ctx, toast};
}

const raw = "Перевод выполнен · $1,000.00 · зачислено на CRD-458830";
const english = "Transfer completed · $1,000.00 · credited to CRD-458830";
for (const lang of ["en", "ru"]) {
  test("Existing inbox and live notification in " + lang, async () => {
    const {ctx, toast} = customerUI(lang);
    const expected = lang === "en" ? english : raw;
    ctx.freshProfile = {login: "demo", inbox: [{text: raw, stamp: "2026-12-18T20:39:00Z"}], cards: {}, events: []};
    vm.runInContext(`
      me = {login: "demo", inbox: []};
      cards = [];
      api = async () => freshProfile;
      WebSocket = class { constructor() { window.socket = this; } };
      draw = () => { window.html = notifications(); };
      watchCustomer();
    `, ctx);
    await ctx.window.socket.onmessage({data: '{"revision":2}'});
    assert.ok(ctx.window.html.includes(expected));
    assert.equal(toast.textContent, expected);
    assert.equal(ctx.freshProfile.inbox[0].text, raw);
  });
}
test("System labels change without translating customer or staff input", () => {
  const {ctx} = customerUI("en");
  for (const [input, expected] of [
    ["Перевод отклонён · $25.00", "Transfer declined · $25.00"],
    ["Поступление · $1.00 · Алекс", "Incoming transfer · $1.00 · Алекс"],
    ["Пополнение отклонено · $20.00 · DEB-1001 · Закрыто", "Top-up declined · $20.00 · DEB-1001 · Закрыто"],
    ["INC-000001 · Ждём клиента · Это вы?", "INC-000001 · Awaiting customer reply · Это вы?"],
    ["Проверка перевода TXN-123 · В работе", "Transfer review TXN-123 · In progress"],
    ["CRD-458830 · Карта заморожена", "CRD-458830 · Card frozen"],
    ["Ответ передан сотруднику", "Reply sent to staff"],
  ]) assert.equal(ctx.inboxText(input), expected);
});

test("A recipient report refreshes the open receipt without an inbox message", async () => {
  const {ctx} = customerUI("en");
  vm.runInContext(`
    me = {login: "demo", revision: 1, cases: {}};
    cards = [];
    dlg.open = true;
    dlg.dataset.receipt = "TXN-1";
    api = async () => ({
      login: "demo", revision: 2, cases: {"TXN-1": {version: 1}},
      cards: {}, events: [], inbox: []
    });
    WebSocket = class { constructor() { window.socket = this; } };
    draw = () => {};
    receipt = id => { window.updated = id; };
    watchCustomer();
  `, ctx);
  await ctx.window.socket.onmessage({data: '{"revision":2}'});
  assert.equal(ctx.window.updated, "TXN-1");
});
