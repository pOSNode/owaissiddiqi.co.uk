// Shared behaviour for every page: reveal on scroll, footer clock, back-to-top, still mode for motion-sensitive visitors.
(function () {
  var still = matchMedia('(prefers-reduced-motion: reduce)').matches;

  var reveals = document.querySelectorAll('.rv');
  function show(el) { el.classList.add('in'); }
  if (still || !('IntersectionObserver' in window)) {
    reveals.forEach(show);
  } else {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) { show(entry.target); io.unobserve(entry.target); }
      });
    }, { rootMargin: '0px 0px -8% 0px' });
    reveals.forEach(function (el) { io.observe(el); });
  }

  if (still) {
    document.querySelectorAll('video[autoplay]').forEach(function (v) { v.removeAttribute('autoplay'); v.pause(); });
  }

  var time = document.getElementById('clockTime');
  var date = document.getElementById('clockDate');
  if (time && date) {
    var pad = function (n) { return (n < 10 ? '0' : '') + n; };
    var tick = function () {
      var d = new Date();
      time.textContent = pad(d.getHours()) + ':' + pad(d.getMinutes()) + ':' + pad(d.getSeconds());
      date.textContent = d.toLocaleDateString('en-GB', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' }).replace(',', '');
    };
    tick();
    setInterval(tick, 1000);
  }

  var toTop = document.getElementById('toTop');
  if (toTop) {
    var onScroll = function () { toTop.classList.toggle('show', scrollY > 400); };
    addEventListener('scroll', onScroll, { passive: true });
    onScroll();
    toTop.addEventListener('click', function () { scrollTo({ top: 0, behavior: still ? 'auto' : 'smooth' }); });
  }
})();

// Post navigation at the foot of each blog post: a carousel of posts that loops round.
// Without JavaScript the plain list of links stays as it is.
(function () {
  var nav = document.querySelector('.post-nav');
  if (!nav) return;
  var list = nav.querySelector('.pagination');
  var items = [].slice.call(list.children);
  if (items.length < 4) return;
  items.shift(); items.pop(); // drop the old prev/next arrows; the carousel buttons replace them
  var still = matchMedia('(prefers-reduced-motion: reduce)').matches;

  var track = document.createElement('div');
  track.className = 'pn-track';
  var ul = document.createElement('ul');
  ul.className = 'pn-list';
  function clone(li) {
    var c = li.cloneNode(true);
    c.classList.remove('active');
    c.removeAttribute('aria-current');
    c.setAttribute('aria-hidden', 'true');
    c.querySelectorAll('a').forEach(function (a) { a.tabIndex = -1; });
    return c;
  }
  items.forEach(function (li) { ul.appendChild(clone(li)); });
  items.forEach(function (li) { ul.appendChild(li); });
  items.forEach(function (li) { ul.appendChild(clone(li)); });
  track.appendChild(ul);

  function button(dir, label) {
    var b = document.createElement('button');
    b.type = 'button';
    b.className = 'pn-btn';
    b.setAttribute('aria-label', label);
    b.innerHTML = dir < 0 ? '&lsaquo;' : '&rsaquo;';
    b.addEventListener('click', function () {
      track.scrollBy({ left: dir * track.clientWidth * 0.6, behavior: still ? 'auto' : 'smooth' });
    });
    return b;
  }
  list.replaceWith(button(-1, 'Scroll posts left'), track, button(1, 'Scroll posts right'));
  nav.classList.add('pn-ready');

  // One full set of posts is a third of the strip; keep the view inside the middle set
  function setWidth() { return ul.scrollWidth / 3; }
  function wrap() {
    var w = setWidth();
    if (track.scrollLeft < w * 0.5) track.scrollLeft += w;
    else if (track.scrollLeft > w * 1.5) track.scrollLeft -= w;
  }
  var timer;
  track.addEventListener('scroll', function () { clearTimeout(timer); timer = setTimeout(wrap, 140); }, { passive: true });

  // Start with the current post in the centre of the middle set
  function centre() {
    var cur = ul.querySelector('.active') || items[0];
    track.scrollLeft = cur.offsetLeft - (track.clientWidth - cur.offsetWidth) / 2;
  }
  centre();
  if (document.fonts) document.fonts.ready.then(centre);
})();
