// Videos marked data-lazy-video (with <source data-src="...">) download only when they
// come near the screen, play while visible, and pause once scrolled away, so they don't
// slow the page. Until then their poster image shows; a poster given as data-poster is
// itself only fetched as the video approaches. Viewers whose device asks for reduced
// motion get play controls instead of autoplay.
(function () {
  var videos = document.querySelectorAll('video[data-lazy-video]');
  var reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  function showPoster(video) {
    if (video.dataset.poster) video.poster = video.dataset.poster;
  }

  function load(video) {
    if (video.dataset.loaded) return;
    video.dataset.loaded = 'true';
    showPoster(video);
    video.querySelectorAll('source[data-src]').forEach(function (s) { s.src = s.dataset.src; });
    video.load();
  }

  if (reduceMotion) {
    videos.forEach(function (v) { v.controls = true; load(v); });
    return;
  }

  if (!('IntersectionObserver' in window)) {
    videos.forEach(function (v) { load(v); v.play().catch(function () {}); });
    return;
  }

  var posterObserver = new IntersectionObserver(function (entries) {
    entries.forEach(function (e) {
      if (e.isIntersecting) { showPoster(e.target); posterObserver.unobserve(e.target); }
    });
  }, { rootMargin: '1000px' });
  videos.forEach(function (v) { if (v.dataset.poster) posterObserver.observe(v); });

  var observer = new IntersectionObserver(function (entries) {
    entries.forEach(function (e) {
      var video = e.target;
      if (e.isIntersecting) {
        load(video);
        video.play().catch(function () {});
      } else if (video.dataset.loaded) {
        video.pause();
      }
    });
  }, { rootMargin: '200px' });
  videos.forEach(function (v) { observer.observe(v); });
})();
