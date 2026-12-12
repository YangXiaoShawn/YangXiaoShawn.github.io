/* Language toggle, mobile menu and sortable tables. No dependencies. */
(function () {
  'use strict';
  var root = document.documentElement;
  var titleEn = document.title;
  var titleZh = root.getAttribute('data-title-zh') || titleEn;

  function current() { return root.getAttribute('data-lang') === 'zh' ? 'zh' : 'en'; }

  function apply(lang) {
    root.setAttribute('data-lang', lang);
    root.lang = lang === 'zh' ? 'zh-Hans' : 'en';
    document.title = lang === 'zh' ? titleZh : titleEn;
    document.querySelectorAll('[data-lang-toggle]').forEach(function (button) {
      button.setAttribute('aria-pressed', lang === 'zh' ? 'true' : 'false');
    });
  }

  apply(current());

  document.querySelectorAll('[data-lang-toggle]').forEach(function (button) {
    button.addEventListener('click', function () {
      var next = current() === 'zh' ? 'en' : 'zh';
      try { localStorage.setItem('yx-lang', next); } catch (e) { /* private mode */ }
      apply(next);
    });
  });

  var menu = document.querySelector('[data-menu-toggle]');
  var nav = document.getElementById('site-nav');
  if (menu && nav) {
    menu.addEventListener('click', function () {
      var open = nav.classList.toggle('is-open');
      menu.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
  }

  /* Sort by the text the reader currently sees (bilingual cells hold both languages). */
  function cellText(cell) {
    var visible = cell.querySelector(current() === 'zh' ? '[lang="zh-Hans"]' : '[lang="en"]');
    return (visible || cell).textContent.trim();
  }
  function cellValue(text) {
    var cleaned = text.replace(/[−–]/g, '-').replace(/[,$%\s]|bp|pp/g, '');
    var number = parseFloat(cleaned);
    return isNaN(number) || !/^[-+]?\.?\d/.test(cleaned) ? null : number;
  }
  document.querySelectorAll('[data-sortable-table]').forEach(function (table) {
    var headers = table.querySelectorAll('th[data-sort-key]');
    headers.forEach(function (header) {
      header.setAttribute('tabindex', '0');
      header.setAttribute('aria-sort', 'none');
      function sort() {
        var index = Array.prototype.indexOf.call(header.parentNode.children, header);
        var ascending = header.getAttribute('aria-sort') !== 'ascending';
        headers.forEach(function (other) { other.setAttribute('aria-sort', 'none'); });
        header.setAttribute('aria-sort', ascending ? 'ascending' : 'descending');
        var body = table.tBodies[0];
        var rows = Array.prototype.slice.call(body.rows);
        rows.sort(function (a, b) {
          var x = cellText(a.cells[index]), y = cellText(b.cells[index]);
          var nx = cellValue(x), ny = cellValue(y);
          var order = nx !== null && ny !== null ? nx - ny : x.localeCompare(y, current() === 'zh' ? 'zh-Hans' : 'en');
          return ascending ? order : -order;
        });
        rows.forEach(function (row) { body.appendChild(row); });
      }
      header.addEventListener('click', sort);
      header.addEventListener('keydown', function (event) {
        if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); sort(); }
      });
    });
  });
})();
