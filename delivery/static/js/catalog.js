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
  const menus = JSON.parse(one("#menu-index").textContent);
  const normalize = (value) => value.toLowerCase().replace(/['’]/g, "")
    .replace(/[^\p{L}\p{M}\p{N}]+/gu, " ").trim();
  const prices = new Intl.NumberFormat("en-IN", { maximumFractionDigits: 2 });
  const searchIndex = cards.map((card) => {
    const results = document.createElement("div");
    results.className = "dish-matches";
    card.append(results);
    const dishes = menus[card.dataset.id].map(([id, name, price]) => ({
      id, name, price, text: normalize(name),
    }));
    return { card, results, dishes, text: normalize(card.dataset.search) };
  });

  function dishLink(card, dish) {
    const link = document.createElement("a");
    const url = new URL(card.querySelector(".venue-link").href);
    if (document.body.dataset.server) url.searchParams.set("dish", dish.name);
    else url.hash = "dish-" + dish.id;
    link.href = url.href;
    const price = document.createElement("strong");
    price.textContent = "₹" + prices.format(dish.price);
    link.append(dish.name, price);
    return link;
  }
  let cuisine = "",
    favourites = new Set();
  try {
    favourites = new Set(JSON.parse(localStorage.bytebiteSaved || "[]"));
  } catch {}
  function filter() {
    const q = normalize(search.value);
    const words = q ? q.split(" ") : [];
    one(".catalog").classList.toggle("searching", Boolean(q || area.value));
    let count = 0;
    let dishCount = 0;
    searchIndex.forEach(({card, results, dishes, text}) => {
      const c = card.dataset;
      const excluded =
        (area.value && area.value !== c.area) ||
        (cuisine && cuisine !== c.group) ||
        (pressed(rating) && Number(c.rating) < 4.3) ||
        (pressed(saved) && !pressed(card.querySelector(".save")));
      const matches = !q || excluded ? [] : dishes.filter((dish) =>
        words.some(word => dish.text.includes(word)) &&
        words.every(word => dish.text.includes(word) || text.includes(word))
      );
      results.replaceChildren(...matches.map(dish => dishLink(card, dish)));
      dishCount += matches.length;
      card.hidden = excluded || (!matches.length && !words.every(word => text.includes(word)));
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
      (dishCount ? " · " + dishCount + (dishCount === 1 ? " dish" : " dishes") : "") +
      (cuisine ? " · " + cuisine : "");
    one(".empty").hidden = count > 0;
    one("#pick").disabled = !count;
    all(".cuisine").forEach((b) => toggle(b, b.dataset.cat === cuisine));
  }
  function clear() {
    cuisine = area.value = search.value = "";
    area.dispatchEvent(new Event("change"));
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
    const image = photo.querySelector("img");
    image.loading = "eager";
    image.fetchPriority = "high";
    // Keep a local dish visible while a remote restaurant photo loads.
    if (image.dataset.fallback && new URL(image.src).origin !== location.origin) {
      photo.style.backgroundImage = `url("${image.dataset.fallback}")`;
    }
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
  const slides = all(".slides [data-group]"),
    hero = one(".feature"),
    play = one("#slide-play"),
    caption = one(".copy");
  const reduced = matchMedia("(prefers-reduced-motion: reduce)");
  let paused = reduced.matches,
    index = slides.findIndex(pressed),
    timer;
  function schedule() {
    clearTimeout(timer);
    if (!paused && slides.length > 1 && !document.hidden)
      timer = setTimeout(() => {
        if (hero.offsetWidth && !hero.matches(":focus-within"))
          show(index + 1, 1);
        else schedule();
      }, 5200);
  }
  function show(next, direction) {
    const target = (next + slides.length) % slides.length;
    if (target === index) {
      schedule();
      return;
    }
    hero.querySelectorAll(".outgoing").forEach((el) => el.remove());
    const animate = index >= 0 && !reduced.matches;
    if (animate) {
      const previous = cover.cloneNode();
      previous.removeAttribute("id");
      previous.className = "outgoing";
      hero.prepend(previous);
      previous.animate(
        [
          { transform: "translateX(0)" },
          { transform: "translateX(" + direction * 100 + "%)" },
        ],
        { duration: 640, easing: "cubic-bezier(.65,0,.25,1)" },
      ).onfinish = () => previous.remove();
    }
    index = target;
    slides.forEach((s, i) => toggle(s, i === index));
    const current = slides[index],
      group = current.dataset.group;
    cover.srcset = group === "Pizza" ? sizes : "";
    cover.src = group === "Pizza" ? original : current.dataset.img;
    [
      one(".feature h1 span").textContent,
      one(".feature em").textContent,
      one("#explore span").textContent,
    ] = copy[group];
    if (animate) {
      cover.animate(
        [
          { transform: "translateX(" + -direction * 100 + "%)" },
          { transform: "translateX(0)" },
        ],
        { duration: 640, easing: "cubic-bezier(.65,0,.25,1)" },
      );
      caption.animate(
        [
          { opacity: 0, transform: "translateX(" + -direction * 30 + "px)" },
          { opacity: 1, transform: "translateX(0)" },
        ],
        { duration: 540 },
      );
    }
    schedule();
  }
  function control() {
    play.setAttribute(
      "aria-label",
      paused ? "Play slideshow" : "Pause slideshow",
    );
    play.classList.toggle("paused", paused);
    schedule();
  }
  play.onclick = () => {
    paused = !paused;
    play.blur();
    control();
  };
  reduced.addEventListener("change", () => {
    paused = reduced.matches;
    control();
  });
  document.addEventListener("visibilitychange", schedule);
  one(".slides").hidden = slides.length < 2;
  slides.forEach(
    (s, i) =>
      (s.onclick = () => {
        show(i, i < index ? -1 : 1);
        if (s.matches(":focus-visible") === false) s.blur();
      }),
  );
  let start;
  hero.addEventListener("pointerdown", (e) => {
    if (!e.target.closest("button,a")) start = e;
  });
  hero.addEventListener("pointercancel", () => (start = null));
  hero.addEventListener("pointerup", (e) => {
    if (!start || !slides.length) return;
    const dx = e.clientX - start.clientX,
      dy = e.clientY - start.clientY;
    start = null;
    if (Math.abs(dx) > 50 && Math.abs(dx) > Math.abs(dy) * 1.4)
      show(index - Math.sign(dx), Math.sign(dx));
  });
  if (!slides.length) hero.hidden = true;
  else if (index === -1) show(0, 1);
  control();
  one("#explore").onclick = () => {
    clear();
    cuisine = slides[index]?.dataset.group || "";
    filter();
  };
  // Keep searches in this tab, including on a browser Back navigation.
  function rememberSearch(event) {
    if (!event.target.closest(".venue-link, .dish-matches a, .picked-info a")) return;
    const state = {
      q: search.value, area: area.value, cuisine, sort: one("#sort").value,
      saved: pressed(saved), rating: pressed(rating),
    };
    try {
      history.replaceState({ ...history.state, catalog: state }, "");
      sessionStorage.bytebiteSearch = JSON.stringify(state);
    } catch {}
  }
  document.addEventListener("click", rememberSearch);
  let state = history.state?.catalog;
  if (location.hash === "#restaurants") {
    try {
      state ??= JSON.parse(sessionStorage.bytebiteSearch || "null");
      sessionStorage.removeItem("bytebiteSearch");
    } catch {}
  }
  if (state) {
    search.value = state.q;
    cuisine = all(".cuisine").some(b => b.dataset.cat === state.cuisine) ? state.cuisine : "";
    toggle(saved, state.saved);
    toggle(rating, state.rating);
    for (const select of [area, one("#sort")]) {
      select.value = state[select.id];
      if (select.selectedIndex < 0) select.selectedIndex = 0;
      select.dispatchEvent(new Event("change"));
    }
    history.replaceState({ ...history.state, catalog: null }, "");
  }
  filter();
})();
