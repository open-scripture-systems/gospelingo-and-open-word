/* The bar of main tools: always in view, one tap each. On a phone it stands at the bottom of the screen (Bible, Passage guide,
 * People and places, Search, All tools); on a wider screen it is a row above the tiles. Before it, every tool but the first
 * three lay behind the menu button, and a new reader did not find them. */
(function () {
  'use strict';
  var WS = window.WS, esc = WS.esc;
  var Q = {
    name: { en: 'Main tools', ja: '主な道具' }, bible: { en: 'Bible', ja: '聖書' }, guide: { en: 'Guide', ja: 'ガイド' }, people: { en: 'People', ja: '人物・地名' },
    search: { en: 'Find', ja: '検索' }, tools: { en: 'All tools', ja: '全部の道具' }
  };
  var ICON = {
    bible: 'M4 5c3-1 6-1 8 1 2-2 5-2 8-1v13c-3-1-6-1-8 1-2-2-5-2-8-1zM12 6v13', pguide: 'M5 4h14v16H5zM8 8h8M8 12h8M8 16h5', people: 'M12 11a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7zM5 20c.5-4 3-6 7-6s6.5 2 7 6',
    search: 'M10.5 17a6.5 6.5 0 1 0 0-13 6.5 6.5 0 0 0 0 13zM15.5 15.5L20 20', tools: 'M5 5h5v5H5zM14 5h5v5h-5zM5 14h5v5H5zM14 14h5v5h-5z'
  };
  /* [what it opens, the word under the icon on a phone, on a phone, on a wide screen] */
  var SHOW = [['bible', 'bible', 1, 0], ['pguide', 'guide', 1, 1], ['people', 'people', 1, 1], ['xrefs', '', 0, 1], ['parallel', '', 0, 1], ['search', 'search', 1, 1], ['notes', '', 0, 1], ['readplan', '', 0, 1], ['tools', 'tools', 1, 0]];
  function L(k) { return WS.pick(Q[k]); }
  var nav = document.getElementById('quick'), rail = document.getElementById('rail');
  function on(id) {
    var p = WS.dock && WS.dock.activePanel;
    return id === 'tools' ? !rail.hidden : id === 'bible' ? !!p && WS.isBible(p.id) : !!p && p.id === id;
  }
  function draw() {
    if (!WS.dock) return;
    var ph = WS.phone(), had = nav.contains(document.activeElement) && document.activeElement.dataset.quick;
    nav.setAttribute('aria-label', L('name'));
    nav.innerHTML = SHOW.filter(function (x) { return x[ph ? 2 : 3] && (Q[x[0]] || WS.item(x[0])); }).map(function (x) {
      var now = on(x[0]), word = ph ? L(x[1]) : WS.itemName(x[0]);
      return '<button type="button" data-quick="' + x[0] + '"' + (x[0] === 'tools' ? ' aria-expanded="' + now + '" aria-controls="rail"' : now ? ' aria-current="true"' : '') + '>' +
        (ph ? '<svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true" focusable="false"><path d="' + ICON[x[0]] + '"/></svg>' : '') + '<span>' + esc(word) + '</span></button>';
    }).join('');
    var back = had && nav.querySelector('[data-quick="' + had + '"]'); if (back) back.focus();
  }
  nav.addEventListener('click', function (ev) {
    var b = ev.target.closest('[data-quick]'); if (!b) return;
    var id = b.dataset.quick;
    if (id === 'tools') { document.getElementById('railToggle').click(); draw(); return; }
    if (WS.narrow() && !rail.hidden) document.getElementById('railToggle').click();
    if (id === 'bible') WS.showBible();
    else if (id === 'people') WS.who.home();
    else { var p = WS.ensurePanel(id); if (p) p.api.setActive(); }
    draw();
  });
  WS.ready.push(function () {
    draw();
    WS.dock.onDidActivePanelChange(draw);
    window.matchMedia('(max-width: 767px)').addEventListener('change', draw);
    new MutationObserver(draw).observe(rail, { attributes: true, attributeFilter: ['hidden'] });
  });
  WS.on(function (kind) { if (kind === 'lang') draw(); });
})();
