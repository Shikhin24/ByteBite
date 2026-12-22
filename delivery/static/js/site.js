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
      if (credit) credit.hidden = true;
    }
  };
  document.querySelectorAll("img:not(.photo-stage img)").forEach((img) => {
    img.onerror = () => fallback(img);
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
  document.querySelectorAll(".steps button").forEach(
    (button) =>
      (button.onclick = async () => {
        const step = button.parentNode;
        const controls = document.querySelectorAll(".steps button");
        controls.forEach((b) => (b.disabled = true));
        try {
          const path = button.classList.contains("inc")
            ? step.dataset.add
            : step.dataset.dec;
          const response = await fetch(path, {
            method: "POST",
            headers: { "X-CSRFToken": one("meta[name=csrf-token]").content },
          });
          const data = await response.json();
          if (!response.ok)
            return toast(data.error || "Could not update the cart.");
          step.dataset.qty = step.querySelector("span").textContent =
            data.quantity;
          badge.textContent = one(".floating span").textContent =
            data.cart_count;
          one(".floating").hidden = !data.cart_count;
        } catch {
          toast("Could not reach the kitchen. Refresh and try again.");
        } finally {
          controls.forEach((b) => (b.disabled = false));
        }
      }),
  );
})();
