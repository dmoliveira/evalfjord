const $ = selector => document.querySelector(selector);
const all = selector => [...document.querySelectorAll(selector)];

const menu = $('.menu-button');
function toggleMenu(open) {
  menu.setAttribute('aria-expanded', open);
}
menu.addEventListener('click', () => toggleMenu(menu.getAttribute('aria-expanded') !== 'true'));
document.addEventListener('click', event => {
  if (!menu.contains(event.target)) toggleMenu(false);
});
document.addEventListener('keydown', event => {
  if (event.key === 'Escape' && menu.getAttribute('aria-expanded') === 'true') {
    toggleMenu(false);
    menu.focus();
  }
});
document.addEventListener('focusin', event => {
  if (!event.target.closest('.bar')) toggleMenu(false);
});

function setupProfiles() {
  const command = $('#plan');
  const status = $('#copy-status');
  const sampling = $('#sampling');
  let timer;

  function chooseSize() {
    const size = $('input[name="size"]:checked');
    command.textContent = `python3 scripts/plan.py ${size.value}`;
    $('#purpose').textContent = `${size.getAttribute('aria-label')} · ${size.dataset.purpose}.`;
    status.textContent = '';
  }
  $('.profiles').addEventListener('change', chooseSize);
  chooseSize();
  $('#sampling-help').addEventListener('click', () => sampling.showModal());
  $('#copy').addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText(command.textContent);
      status.textContent = 'Copied';
    } catch {
      const selection = window.getSelection();
      selection.selectAllChildren(command);
      status.textContent = 'Selected for copying';
    }
    clearTimeout(timer);
    timer = setTimeout(() => { status.textContent = ''; }, 2400);
  });
}

function setupMap() {
  const frame = $('.map-window');
  const terrain = $('.terrain');
  const [plus, minus] = all('.zoom button');
  let scale = 1;
  let drag;
  function zoom(step) {
    const pin = $('.map-pin[aria-pressed="true"]');
    const x = pin ? pin.offsetLeft : frame.scrollLeft + frame.clientWidth / 2;
    const y = pin ? pin.offsetTop : frame.scrollTop + frame.clientHeight / 2;
    const ratio = (scale + step) / scale;
    scale += step;
    terrain.style.setProperty('--zoom', scale);
    frame.scrollTo(x * ratio - frame.clientWidth / 2, y * ratio - frame.clientHeight / 2);
    frame.classList.toggle('zoomed', scale > 1);
    plus.disabled = scale === 2.5;
    minus.disabled = scale === 1;
  }
  plus.addEventListener('click', () => zoom(.5));
  minus.addEventListener('click', () => zoom(-.5));
  frame.addEventListener('pointerdown', event => {
    if (scale === 1 || event.pointerType !== 'mouse' || event.target.closest('button')) return;
    drag = {x: event.clientX + frame.scrollLeft, y: event.clientY + frame.scrollTop};
    frame.setPointerCapture(event.pointerId);
  });
  frame.addEventListener('pointermove', event => {
    if (drag) frame.scrollTo(drag.x - event.clientX, drag.y - event.clientY);
  });
  frame.addEventListener('lostpointercapture', () => { drag = null; });

  const expand = $('#family-expand');
  const more = $('#all-territories');
  const original = expand.firstElementChild.textContent;
  expand.addEventListener('click', () => {
    more.hidden = !more.hidden;
    expand.setAttribute('aria-expanded', !more.hidden);
    expand.firstElementChild.textContent = more.hidden ? original : 'Show fewer';
  });
}

function setupResources() {
  const dialog = $('#resource-dialog');
  if (!dialog.showModal) return;
  $('.results').addEventListener('click', event => {
    const link = event.target.closest('.link-count');
    if (!link || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    const row = link.closest('.benchmark-row');
    const benchmark = row.querySelector('.benchmark');
    const previous = dialog.querySelector('.resource-list:not([hidden])');
    if (previous) previous.hidden = true;
    $(`#links-${row.dataset.id}`).hidden = false;
    $('#resource-title').textContent = benchmark.textContent;
    $('#view-benchmark').href = benchmark.href;
    dialog.showModal();
    dialog.scrollTop = 0;
  });
}

function setupCatalogue() {
  const form = $('#filters');
  const search = $('#search');
  const fields = all('#filters select[data-key]');
  const family = $('[data-key="family"]');
  const buttons = all('[data-family-filter]');
  const results = $('.results');
  const rows = all('.benchmark-row');
  const limit = $('#page-size');
  const params = new URLSearchParams(location.search);
  const searchIndex = rows.map(row => [
    ...[...row.cells].filter(cell => !cell.classList.contains('links')).map(cell => cell.textContent.trim()),
    ...Object.values(row.dataset),
    $(`#links-${row.dataset.id}`).textContent,
  ].join(' ').toLowerCase());
  let page = Math.max(1, parseInt(params.get('page'), 10) || 1);
  let view = params.get('view') === 'grid' ? 'grid' : 'table';
  let sort = ['asc', 'desc'].includes(params.get('sort')) ? params.get('sort') : '';
  let savedOnly = false;
  let saved = new Set();
  try {
    saved = new Set(JSON.parse(localStorage.getItem('evalfjord.saved') || '[]'));
  } catch { /* Bookmarks still work for this visit without persistent storage. */ }
  for (const row of rows) {
    const button = row.querySelector('.save button');
    const id = row.dataset.id;
    button.setAttribute('aria-pressed', saved.has(id));
    button.addEventListener('click', () => {
      if (saved.has(id)) saved.delete(id);
      else saved.add(id);
      button.setAttribute('aria-pressed', saved.has(id));
      try {
        localStorage.setItem('evalfjord.saved', JSON.stringify([...saved]));
      } catch { /* Storage is optional. */ }
      if (savedOnly) render();
    });
  }

  search.value = params.get('q') || '';
  limit.value = params.get('limit') || '';
  if (limit.selectedIndex < 0) limit.selectedIndex = 0;
  for (const field of fields) {
    field.value = params.get(field.dataset.key) || '';
    if (field.selectedIndex < 0) field.selectedIndex = 0;
  }
  const extra = $('#extra-filters');
  const more = $('#more-filters');
  function showFilters(open) {
    extra.hidden = !open;
    more.setAttribute('aria-expanded', open);
  }
  more.addEventListener('click', () => showFilters(extra.hidden));
  showFilters(all('#extra-filters select').some(field => field.value));

  function updateAddress() {
    // Keep the current selection when sharing a link or returning from a task.
    const url = new URL(location.href);
    function set(key, value) {
      if (value) url.searchParams.set(key, value);
      else url.searchParams.delete(key);
    }
    for (const field of fields) set(field.dataset.key, field.value);
    set('q', search.value.trim());
    set('view', view === 'grid' ? view : '');
    set('limit', limit.value);
    set('sort', sort);
    set('page', page > 1 ? page : '');
    if (url.href !== location.href && location.protocol !== 'file:') history.replaceState(null, '', url);
  }

  function preview(key = family.value || 'code') {
    for (const button of buttons) {
      button.classList.toggle('preview', button.dataset.familyFilter === key);
    }
    const pin = $('.map-pin.preview:not([data-landmark])');
    $('#map-caption').textContent = pin ? pin.getAttribute('aria-label') : '';
  }

  function paginate(total) {
    $('#pagination').hidden = total <= 1;
    $('#previous').disabled = page === 1;
    $('#next').disabled = page === total;
    const pages = $('#pages');
    pages.replaceChildren();
    const low = Math.max(1, Math.min(page - 2, total - 4));
    for (let i = 1; i <= total; i++) {
      if (i === 1 || i === total || (i >= low && i <= low + 4)) {
        const button = document.createElement('button');
        button.type = 'button';
        button.dataset.page = i;
        button.textContent = i;
        button.setAttribute('aria-label', `Page ${i}`);
        if (page === i) button.setAttribute('aria-current', 'page');
        pages.append(button);
      } else if (i === low - 1 || i === low + 5) {
        pages.append('…');
      }
    }
  }

  function render() {
    const query = search.value.trim().toLowerCase();
    const matches = rows.filter((row, i) => (!savedOnly || saved.has(row.dataset.id)) && searchIndex[i].includes(query) &&
      fields.every(field => !field.value || row.dataset[field.dataset.key].split('|').includes(field.value)));
    if (sort) {
      matches.sort((a, b) => a.querySelector('.benchmark').textContent.localeCompare(b.querySelector('.benchmark').textContent, 'en'));
      if (sort === 'desc') matches.reverse();
    }
    $('#sort').parentElement.setAttribute('aria-sort', sort === 'asc' ? 'ascending' : sort === 'desc' ? 'descending' : 'none');
    const total = matches.length;
    const pageSize = limit.value === 'all' ? rows.length : Number(limit.value) || 4;
    const lastPage = Math.max(1, Math.ceil(total / pageSize));
    page = Math.min(lastPage, page);
    const start = (page - 1) * pageSize;
    const visible = new Set(matches.slice(start, start + pageSize));
    for (const row of rows) row.hidden = !visible.has(row);
    const body = $('tbody');
    for (const row of visible) body.append(row);
    results.dataset.view = view;
    $('#view-table').setAttribute('aria-pressed', view === 'table');
    $('#view-grid').setAttribute('aria-pressed', view === 'grid');
    $('#reset-filters').hidden = !query && !savedOnly && fields.every(field => !field.value);
    $('#saved-only').setAttribute('aria-pressed', savedOnly);
    more.classList.toggle('active', all('#extra-filters select').some(field => field.value));
    $('#no-results').hidden = total > 0;
    $('#count').textContent = total ? `Showing ${start + 1}–${start + visible.size} of ${total} ${total === 1 ? 'benchmark' : 'benchmarks'}` : '0 results';
    paginate(lastPage);

    for (const button of buttons) {
      button.setAttribute('aria-pressed', button.dataset.familyFilter === family.value);
    }
    $('#clear-family').hidden = !family.value;
    $('#show-matches').hidden = !family.value;
    $('#show-matches span').textContent = total ? `View ${total} ${total === 1 ? 'result' : 'results'}` : 'Review filters';
    preview();
    updateAddress();
  }

  function filter() {
    page = 1;
    render();
  }
  for (const button of buttons) {
    const key = button.dataset.familyFilter;
    button.addEventListener('click', () => {
      family.value = family.value === key ? '' : key;
      filter();
      if (family.value && $('.map-window').classList.contains('zoomed')) {
        const pin = $('.map-pin[aria-pressed="true"]');
        const frame = $('.map-window');
        frame.scrollTo(pin.offsetLeft - frame.clientWidth / 2, pin.offsetTop - frame.clientHeight / 2);
      }
    });
    button.addEventListener('mouseenter', () => preview(key));
    button.addEventListener('mouseleave', () => preview());
    button.addEventListener('focus', () => preview(key));
    button.addEventListener('blur', () => preview());
  }
  $('#clear-family').addEventListener('click', () => {
    family.value = '';
    filter();
  });
  $('#sort').addEventListener('click', () => {
    sort = sort === 'asc' ? 'desc' : 'asc';
    filter();
  });
  $('#saved-only').addEventListener('click', () => {
    savedOnly = !savedOnly;
    filter();
  });
  form.addEventListener('submit', event => event.preventDefault());
  form.addEventListener('reset', event => {
    event.preventDefault();
    for (const field of fields) field.value = '';
    search.value = '';
    savedOnly = false;
    filter();
    search.focus({preventScroll: true});
  });
  search.addEventListener('input', filter);
  limit.addEventListener('change', filter);
  for (const field of fields) field.addEventListener('change', filter);
  for (const name of ['table', 'grid']) {
    $(`#view-${name}`).addEventListener('click', () => {
      view = name;
      render();
    });
  }
  $('#pagination').addEventListener('click', event => {
    const button = event.target.closest('button');
    if (!button) return;
    page = Number(button.dataset.page) || page + (button.id === 'previous' ? -1 : 1);
    render();
    $('#pages [aria-current]').focus({preventScroll: true});
    $('#catalogue').scrollIntoView();
  });
  render();
}

if ($('#catalogue')) {
  setupProfiles();
  setupMap();
  setupResources();
  setupCatalogue();
}
