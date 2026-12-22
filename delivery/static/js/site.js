(() => {
  const one = (s) => document.querySelector(s);
  let timeout;
  window.toast = (message) => {
    const box = one("#toast");
    box.textContent = message;
    box.hidden = false;
    clearTimeout(timeout);
    timeout = setTimeout(() => (box.hidden = true), 4000);
  };
  document.querySelectorAll(".theme").forEach(
    (button) =>
      (button.onclick = () => {
        const root = document.documentElement;
        root.dataset.theme = root.dataset.theme === "dark" ? "light" : "dark";
        try {
          localStorage.theme = root.dataset.theme;
        } catch {}
      }),
  );
  const reveal = one("#reveal");
  const signIn = one('.credentials input[autocomplete="current-password"]')?.form;
  if (signIn) {
    const submit = signIn.querySelector("button.btn");
    const label = submit.textContent;
    signIn.addEventListener("submit", () => {
      submit.disabled = true;
      submit.textContent = "Signing in…";
    });
    window.addEventListener("pageshow", () => {
      submit.disabled = false;
      submit.textContent = label;
    });
  }
  if (reveal)
    reveal.onclick = () => {
      const field = one("#id_password");
      const show = field.type === "password";
      field.type = show ? "text" : "password";
      reveal.textContent = show ? "Hide" : "Show";
      reveal.setAttribute("aria-pressed", String(show));
    };
  const profile = one(".usernav");
  document.addEventListener("click", (e) => {
    if (profile && !profile.contains(e.target)) profile.open = false;
  });
  document.addEventListener("keydown", (e) => {
    if (profile && e.key === "Escape") profile.open = false;
  });
  const fallback = (img) => {
    if (img.dataset.backup) {
      const backup = img.dataset.backup;
      delete img.dataset.backup;
      img.src = backup;
      return;
    }
    if (!img.dataset.failed) {
      img.dataset.failed = 1;
      img.src = img.dataset.fallback || document.body.dataset.fallback;
      const credit = document.getElementById(`credit-${img.parentElement?.dataset.venue}`);
      if (credit && !img.closest(".picked-photo")) credit.hidden = true;
    } else if (img.closest(".picked-photo")) {
      img.hidden = true;
    }
  };
  // Image errors don't bubble. Capture them for new images too, including
  // the cloned restaurant photo in the suggestion dialog.
  document.addEventListener("error", (event) => {
    const img = event.target;
    if (img instanceof HTMLImageElement && !img.closest(".photo-stage")) fallback(img);
  }, true);
  document.querySelectorAll("img:not(.photo-stage img)").forEach((img) => {
    if (img.complete && !img.naturalWidth) fallback(img);
  });
  if (document.body.dataset.server) {
    // One request per actual preview visit, never a periodic keep-alive.
    fetch(document.body.dataset.server + "/ready/", {
      mode: "no-cors",
      credentials: "omit",
    }).catch(() => {});
    return;
  }
  const badge = one("#cart-count");
  window.addEventListener("pageshow", (e) => {
    if (e.persisted) location.reload();
  });
  if (!one(".menuview")) return;
  const dishes = [...document.querySelectorAll(".dish")];
  function filter() {
    const text = one("#dish-search").value.toLowerCase().trim();
    const diet = one("#diet").value;
    dishes.forEach(
      (row) =>
        (row.hidden =
          !row.dataset.name.includes(text) ||
          (diet && row.dataset.diet !== diet)),
    );
    one(".empty").hidden = dishes.some((row) => !row.hidden);
  }
  one("#dish-search").oninput = one("#diet").onchange = filter;
  // Show taps immediately. Serialize writes so two responses never overwrite
  // the same guest session, combining repeated taps while a request is in flight.
  const steps = [...document.querySelectorAll(".steps")];
  const floating = one(".floating");
  const confirmed = new Map(steps.map(step => [step, Number(step.dataset.qty)]));
  const pending = new Map();
  let total = Number(badge.textContent);
  let saving = false;
  let destination;

  function renderCart() {
    let count = total;
    for (const step of steps) {
      const delta = pending.get(step) || 0;
      count += delta;
      const qty = confirmed.get(step) + delta;
      if (Number(step.dataset.qty) !== qty) {
        step.dataset.qty = step.querySelector("span").textContent = qty;
      }
    }
    badge.textContent = floating.querySelector("span").textContent = count;
    floating.hidden = !count;
  }

  async function saveChanges() {
    if (saving) return;
    saving = true;
    floating.setAttribute("aria-busy", "true");
    try {
      while (pending.size) {
        const [step, delta] = pending.entries().next().value;
        const response = await fetch(delta > 0 ? step.dataset.add : step.dataset.dec, {
          method: "POST",
          headers: { "X-CSRFToken": one("meta[name=csrf-token]").content },
          body: new URLSearchParams({ units: Math.abs(delta) }),
          keepalive: true,
        });
        const data = await response.json();
        if (!response.ok || !Number.isInteger(data.quantity)) {
          throw new Error(data.error || "Could not update your cart.");
        }
        confirmed.set(step, data.quantity);
        total = data.cart_count;
        // Subtract only the taps this response acknowledges.
        const remaining = (pending.get(step) || 0) - delta;
        if (remaining) pending.set(step, remaining);
        else pending.delete(step);
        renderCart();
      }
    } catch (error) {
      destination = null;
      pending.clear();
      renderCart();
      toast(error.name === "Error" ? error.message : "Cart update interrupted. Check your cart.");
      // A lost response may still have committed on the server.
      try {
        const response = await fetch(floating.dataset.status, { cache: "no-store" });
        if (!response.ok) return;
        const data = await response.json();
        total = data.total_qty;
        for (const step of steps)
          confirmed.set(step, data.quantities[step.dataset.id] || 0);
        renderCart();
      } catch {
        toast("Could not confirm your cart. Refresh before ordering.");
      }
    } finally {
      saving = false;
      floating.removeAttribute("aria-busy");
      if (pending.size) saveChanges();
      else if (destination) location.assign(destination);
    }
  }

  for (const step of steps) {
    step.addEventListener("click", (event) => {
      const button = event.target.closest("button");
      if (!button) return;
      const delta = button.classList.contains("inc") ? 1 : -1;
      const next = Number(step.dataset.qty) + delta;
      if (next < 0) return;
      if (next > 99) return toast("Choose up to 99 portions of each dish.");
      const change = (pending.get(step) || 0) + delta;
      if (change) pending.set(step, change);
      else pending.delete(step);
      renderCart();
      saveChanges();
    });
  }
  document.addEventListener("click", (event) => {
    if (!saving || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    const link = event.target.closest("a[href]");
    if (!link || link.target || link.origin !== location.origin) return;
    event.preventDefault();
    destination = link.href;
    toast("Saving your cart…");
  });
})();
