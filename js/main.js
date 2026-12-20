/**
 * Fisio Hub Lugano — Main Frontend Script
 * Mobile menu toggle, keyboard navigation, language switch and header state on scroll.
 */
document.addEventListener("DOMContentLoaded", () => {
  const openBtn = document.getElementById("mobile-menu-open");
  const closeBtn = document.getElementById("mobile-menu-close");
  const overlay = document.getElementById("mobile-overlay");

  const setMenu = (open) => {
    if (!overlay) return;
    overlay.classList.toggle("is-open", open);
    overlay.setAttribute("aria-hidden", open ? "false" : "true");
    if (openBtn) openBtn.setAttribute("aria-expanded", open ? "true" : "false");
  };

  if (openBtn) openBtn.addEventListener("click", () => setMenu(true));
  if (closeBtn) closeBtn.addEventListener("click", () => setMenu(false));

  // Close the overlay when a link inside it is followed (e.g. same-page anchors)
  if (overlay) {
    overlay.querySelectorAll("a").forEach((a) =>
      a.addEventListener("click", () => setMenu(false))
    );
  }

  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") setMenu(false);
  });

  // Language switch: stay on the same section (#anchor) when changing language
  document.querySelectorAll(".lang-switch a").forEach((a) =>
    a.addEventListener("click", () => {
      if (window.location.hash) a.hash = window.location.hash;
    })
  );

  // Hero video: make sure it is muted and try to start it. Some phones block
  // autoplay (e.g. iPhone Low Power Mode); then the poster image stays visible
  // and we retry on the first touch / scroll, which counts as a user gesture.
  document.querySelectorAll(".hero-video").forEach((video) => {
    video.muted = true;
    video.defaultMuted = true;
    video.setAttribute("muted", "");
    const tryPlay = () => {
      const p = video.play();
      if (p && typeof p.catch === "function") p.catch(() => {});
    };
    tryPlay();
    const onGesture = () => {
      if (video.paused) tryPlay();
      ["touchstart", "click", "scroll"].forEach((ev) =>
        window.removeEventListener(ev, onGesture)
      );
    };
    ["touchstart", "click", "scroll"].forEach((ev) =>
      window.addEventListener(ev, onGesture, { passive: true })
    );
    document.addEventListener("visibilitychange", () => {
      if (!document.hidden && video.paused) tryPlay();
    });
  });

  // Solid header once the page has scrolled
  const onScroll = () => {
    document.body.classList.toggle("is-scrolled", window.scrollY > 40);
  };
  onScroll();
  window.addEventListener("scroll", onScroll, { passive: true });

  // Horizontal scroll-snap carousels (tablet/mobile equipment showcase)
  document.querySelectorAll("[data-carousel]").forEach((carousel) => {
    const track = carousel.querySelector(".tools-showcase-track");
    const prev = carousel.querySelector("[data-carousel-prev]");
    const next = carousel.querySelector("[data-carousel-next]");
    if (!track || !prev || !next) return;

    const updateButtons = () => {
      const maxScroll = track.scrollWidth - track.clientWidth - 2;
      prev.disabled = track.scrollLeft <= 2;
      next.disabled = track.scrollLeft >= maxScroll;
    };

    const stepSize = () => {
      const first = track.firstElementChild;
      if (!first) return track.clientWidth * 0.8;
      const gap = parseFloat(getComputedStyle(track).gap) || 16;
      return first.getBoundingClientRect().width + gap;
    };

    prev.addEventListener("click", () => {
      track.scrollBy({ left: -stepSize(), behavior: "smooth" });
    });
    next.addEventListener("click", () => {
      track.scrollBy({ left: stepSize(), behavior: "smooth" });
    });

    track.addEventListener("scroll", updateButtons, { passive: true });
    window.addEventListener("resize", updateButtons, { passive: true });
    updateButtons();
  });

  // Accessible fullscreen image lightbox
  const lightbox = document.getElementById("lightbox");
  if (lightbox) {
    const lbImg = lightbox.querySelector(".lightbox-img");
    const lbClose = lightbox.querySelector("[data-lightbox-close]");
    const lbPrev = lightbox.querySelector("[data-lightbox-prev]");
    const lbNext = lightbox.querySelector("[data-lightbox-next]");
    const triggers = Array.from(document.querySelectorAll("[data-lightbox-group]"));

    let activeItems = [];
    let activeIndex = 0;
    let lastFocused = null;
    let touchStartX = null;

    const renderSlide = () => {
      const item = activeItems[activeIndex];
      if (!item) return;
      lbImg.src = item.dataset.lightboxSrc || "";
      lbImg.alt = item.querySelector("img")?.alt || "";
      const multi = activeItems.length > 1;
      lbPrev.hidden = !multi;
      lbNext.hidden = !multi;
    };

    const openLightbox = (trigger) => {
      const group = trigger.dataset.lightboxGroup;
      activeItems = triggers.filter((el) => el.dataset.lightboxGroup === group);
      activeIndex = Math.max(0, activeItems.indexOf(trigger));
      lastFocused = document.activeElement;
      renderSlide();
      lightbox.classList.add("is-open");
      lightbox.setAttribute("aria-hidden", "false");
      document.body.style.overflow = "hidden";
      if (lbClose) lbClose.focus();
    };

    const closeLightbox = () => {
      if (!lightbox.classList.contains("is-open")) return;
      lightbox.classList.remove("is-open");
      lightbox.setAttribute("aria-hidden", "true");
      document.body.style.overflow = "";
      if (lastFocused && typeof lastFocused.focus === "function") lastFocused.focus();
    };

    const move = (delta) => {
      if (activeItems.length <= 1) return;
      activeIndex = (activeIndex + delta + activeItems.length) % activeItems.length;
      renderSlide();
    };

    triggers.forEach((btn) => btn.addEventListener("click", () => openLightbox(btn)));
    if (lbClose) lbClose.addEventListener("click", closeLightbox);
    if (lbPrev) lbPrev.addEventListener("click", () => move(-1));
    if (lbNext) lbNext.addEventListener("click", () => move(1));

    lightbox.addEventListener("click", (e) => {
      if (e.target === lightbox) closeLightbox();
    });

    document.addEventListener("keydown", (e) => {
      if (!lightbox.classList.contains("is-open")) return;
      if (e.key === "Escape") closeLightbox();
      else if (e.key === "ArrowLeft") move(-1);
      else if (e.key === "ArrowRight") move(1);
    });

    lightbox.addEventListener("touchstart", (e) => {
      touchStartX = e.changedTouches[0]?.clientX ?? null;
    }, { passive: true });
    lightbox.addEventListener("touchend", (e) => {
      if (touchStartX === null) return;
      const dx = (e.changedTouches[0]?.clientX ?? touchStartX) - touchStartX;
      touchStartX = null;
      if (Math.abs(dx) > 40) move(dx > 0 ? -1 : 1);
    }, { passive: true });
  }

  // Self-hosted Instagram grid "Load more" pagination
  const instaLoadBtn = document.querySelector("[data-insta-load-more]");
  const instaGrid = document.querySelector("[data-insta-grid]");
  if (instaLoadBtn && instaGrid) {
    const step = parseInt(instaLoadBtn.dataset.step || "12", 10);
    instaLoadBtn.addEventListener("click", () => {
      const hidden = Array.from(instaGrid.querySelectorAll("[data-insta-hidden][hidden]"));
      hidden.slice(0, step).forEach((card) => card.removeAttribute("hidden"));
      if (hidden.length <= step) instaLoadBtn.hidden = true;
    });
  }
});
