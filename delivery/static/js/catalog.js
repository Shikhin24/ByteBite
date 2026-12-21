(() => {
  const one = (s) => document.querySelector(s);
  const all = (s) => [...document.querySelectorAll(s)];
  const pressed = (b) => b.getAttribute("aria-pressed") === "true";
  const toggle = (b, state) => b.setAttribute("aria-pressed", String(state));
  const cards = all(".eatery");
  const search = one("#q"),
    area = one("#area"),
    saved = one("#saved"),
    rating = one("#rating");
  if (!area) return;
  let cuisine = "",
    favourites = new Set();
  try {
    favourites = new Set(JSON.parse(localStorage.bytebiteSaved || "[]"));
  } catch {}
  function filter() {
    const q = search.value.trim().toLowerCase();
    one(".catalog").classList.toggle("searching", Boolean(q || area.value));
    let count = 0;
    cards.forEach((card) => {
      const c = card.dataset;
      card.hidden =
        !c.search.toLowerCase().includes(q) ||
        (area.value && area.value !== c.area) ||
        (cuisine && cuisine !== c.group) ||
        (pressed(rating) && Number(c.rating) < 4.3) ||
        (pressed(saved) && !pressed(card.querySelector(".save")));
      if (!card.hidden) count++;
    });
    one(".results").hidden = !(
      q ||
      cuisine ||
      area.value ||
      pressed(saved) ||
      pressed(rating)
    );
    one("#near").textContent = "in " + (area.value || "Bengaluru");
    one("#resultcount").textContent =
      count +
      (count === 1 ? " restaurant" : " restaurants") +
      (cuisine ? " · " + cuisine : "");
    one(".empty").hidden = count > 0;
    one("#pick").disabled = !count;
    all(".cuisine").forEach((b) => toggle(b, b.dataset.cat === cuisine));
  }
  function clear() {
    cuisine = area.value = search.value = "";
    toggle(saved, false);
    toggle(rating, false);
    filter();
  }
  cards.forEach((card) => {
    const key = JSON.stringify([card.dataset.name, card.dataset.area]);
    const heart = card.querySelector(".save");
    toggle(heart, favourites.has(key));
    heart.onclick = () => {
      if (pressed(heart)) favourites.delete(key);
      else favourites.add(key);
      toggle(heart, favourites.has(key));
      toast(
        favourites.has(key)
          ? "Restaurant saved"
          : "Removed from saved restaurants",
      );
      try {
        localStorage.bytebiteSaved = JSON.stringify([...favourites]);
      } catch {
        toast("Saved for this visit only.");
      }
      filter();
    };
  });
  one("#sort").onchange = (e) => {
    const sorted = [...cards];
    if (e.target.value === "name")
      sorted.sort((a, b) => a.dataset.name.localeCompare(b.dataset.name));
    one(".places").append(...sorted);
  };
  search.oninput = area.onchange = filter;
  search.onkeydown = (e) => {
    if (e.key === "Enter") one("#restaurants").scrollIntoView();
  };
  [saved, rating].forEach(
    (b) =>
      (b.onclick = () => {
        toggle(b, !pressed(b));
        filter();
      }),
  );
  all(".reset").forEach((b) => (b.onclick = clear));
  all(".cuisine").forEach(
    (b) =>
      (b.onclick = () => {
        cuisine = cuisine === b.dataset.cat ? "" : b.dataset.cat;
        filter();
        one("#restaurants").scrollIntoView({ block: "start" });
      }),
  );
  const dialog = one("#pick-dialog");
  let lastPick;
  function suggest() {
    const shown = cards.filter((card) => !card.hidden);
    const options = shown.filter(
      (card) => card !== lastPick || shown.length === 1,
    );
    const card = options[Math.floor(Math.random() * options.length)];
    if (!card) return;
    lastPick = card;
    const photo = card.querySelector(".shot").cloneNode(true);
    photo.querySelector("img").loading = "eager";
    one(".picked-photo").replaceChildren(photo);
    one("#picked-name").textContent = card.dataset.name;
    one("#picked-details").textContent =
      card.dataset.area +
      " · " +
      card.dataset.group +
      " · ★ " +
      card.dataset.rating;
    one(".picked-info a").href = card.querySelector(".venue-link").href;
    one("#again").hidden = shown.length < 2;
    if (!dialog.open) dialog.showModal();
  }
  one("#pick").onclick = one("#again").onclick = suggest;
  one(".dismiss").onclick = () => dialog.close();
  dialog.onclick = (e) => {
    if (e.target === dialog) dialog.close();
  };
  const strip = one(".strip");
  all("[data-shift]").forEach(
    (b) =>
      (b.onclick = () =>
        strip.scrollBy({
          left: Number(b.dataset.shift) * strip.clientWidth * 0.6,
          behavior: matchMedia("(prefers-reduced-motion:reduce)").matches
            ? "instant"
            : "smooth",
        })),
  );
  const arrows = () =>
    (one(".arrows").hidden = strip.scrollWidth <= strip.clientWidth);
  window.addEventListener("resize", arrows);
  arrows();
  const copy = {
    Pizza: ["Pizza night,", "done right.", "Explore pizza"],
    Burgers: ["Stacked high,", "full of flavour.", "Explore burgers"],
    "South Indian": ["Crisp dosas,", "local legends.", "Explore South Indian"],
  };
  const cover = one("#cover"),
    original = cover.src,
    sizes = cover.srcset;
  const slides = all(".slides button");
  slides.forEach(
    (b) =>
      (b.onclick = () => {
        slides.forEach((t) => toggle(t, b === t));
        const group = b.dataset.group;
        cover.srcset = group === "Pizza" ? sizes : "";
        cover.src = group === "Pizza" ? original : b.dataset.img;
        [
          one(".feature h1 span").textContent,
          one(".feature em").textContent,
          one("#explore span").textContent,
        ] = copy[group];
      }),
  );
  const hero = one(".feature");
  let start;
  hero.addEventListener(
    "touchstart",
    (e) => {
      start = e.touches[0];
    },
    { passive: true },
  );
  hero.addEventListener(
    "touchend",
    (e) => {
      if (!start || slides.length < 2) return;
      const end = e.changedTouches[0];
      const dx = end.clientX - start.clientX;
      if (
        Math.abs(dx) > 55 &&
        Math.abs(dx) > Math.abs(end.clientY - start.clientY) * 1.5
      ) {
        slides[
          (slides.findIndex(pressed) + (dx < 0 ? 1 : -1) + slides.length) %
            slides.length
        ].click();
      }
      start = null;
    },
    { passive: true },
  );
  if (!slides.some(pressed)) {
    if (slides.length) slides[0].click();
    else one(".feature").hidden = true;
  }
  one("#explore").onclick = () => {
    clear();
    cuisine = slides.find(pressed)?.dataset.group || "";
    filter();
  };
  filter();
})();
