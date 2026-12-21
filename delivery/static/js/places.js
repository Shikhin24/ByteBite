// Only load Google when a verified venue enters the viewport.
(() => {
  const key = document.currentScript.dataset.key;
  let library;
  function loadPlaces() {
    if (!library)
      library = new Promise((resolve, reject) => {
        window.byteBitePlacesReady = () =>
          resolve(google.maps.importLibrary("places"));
        const script = document.createElement("script");
        const params = new URLSearchParams({
          key,
          loading: "async",
          callback: "byteBitePlacesReady",
          v: "weekly",
        });
        script.src = "https://maps.googleapis.com/maps/api/js?" + params;
        script.onerror = reject;
        document.head.append(script);
      });
    return library;
  }
  async function render(container) {
    const { Place } = await loadPlaces();
    const place = new Place({ id: container.dataset.place });
    await place.fetchFields({ fields: ["photos"] });
    const photo = place.photos?.[0];
    if (!photo) return;
    const image = new Image();
    image.src = photo.getURI({ maxWidth: 800 });
    await image.decode();
    const credit = document.getElementById(`credit-${container.dataset.venue}`);
    if (!credit) return;
    const name = container.closest("article")?.dataset.name || document.querySelector("h1")?.textContent;
    credit.textContent = name ? name + " · Google Maps" : "Google Maps";
    for (const author of photo.authorAttributions || []) {
      const link = document.createElement("a");
      link.textContent = author.displayName;
      if (author.uri?.startsWith("https://")) {
        link.href = author.uri;
        link.target = "_blank";
        link.rel = "noopener noreferrer";
      }
      credit.append(" · ", link);
    }
    credit.hidden = false;
    container.querySelector("img").replaceWith(image);
  }
  const observer = new IntersectionObserver((entries) => {
    for (const entry of entries) {
      if (!entry.isIntersecting) continue;
      observer.unobserve(entry.target);
      render(entry.target).catch(() => {
        entry.target.dataset.photoStatus = "fallback";
      });
    }
  });
  document
    .querySelectorAll("[data-place]")
    .forEach((node) => observer.observe(node));
})();
