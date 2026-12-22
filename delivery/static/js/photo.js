(() => {
  const picker = document.querySelector(".photo-picker");
  const stage = picker.querySelector(".photo-stage");
  const img = stage.querySelector("img");
  const status = stage.querySelector("span");
  const file = picker.querySelector("[type=file]");
  const url = picker.querySelector("[type=url]");
  let objectURL, timer;
  // Mirror photo_address() for a preview without a server round trip.
  function photoAddress(value) {
    const parsed = new URL(value);
    if (!["maps.app.goo.gl", "goo.gl", "google.com", "www.google.com", "maps.google.com"].includes(parsed.hostname))
      return value;
    for (const [, encoded] of parsed.pathname.matchAll(/!6s([^!]+)/g)) {
      const match = decodeURIComponent(encoded).match(
        /^(https:\/\/lh[1-6]\.googleusercontent\.com\/(?:gps-cs-s|p|gps-proxy)\/[\w-]+)(?:=[a-zA-Z0-9_-]+)?$/,
      );
      if (match) return match[1] + "=w960-h720-k-no";
    }
    return "";
  }
  const notify = (text) => {
    status.textContent = text;
    status.hidden = !text;
    img.hidden = Boolean(text);
  };
  function update() {
    const source = picker.querySelector("[name=photo_source]:checked")?.value;
    picker.querySelectorAll("[data-mode]").forEach((panel) => {
      panel.hidden = panel.dataset.mode !== source;
      panel.querySelector("input").disabled = panel.hidden;
    });
    clearTimeout(timer);
    url.setCustomValidity("");
    img.onload = img.onerror = null;
    if (objectURL) URL.revokeObjectURL(objectURL);
    img.removeAttribute("src");
    let src = stage.dataset.current;
    if (source === "upload") {
      const selected = file.files[0];
      if (!selected) return notify("Choose a photo to preview it here");
      if (selected.size > 5 * 1024 * 1024)
        return notify("Choose a photo under 5 MB.");
      if (!["image/jpeg", "image/png", "image/webp"].includes(selected.type))
        return notify("Choose a JPEG, PNG or WebP photo.");
      src = objectURL = URL.createObjectURL(selected);
    }
    if (source === "url") {
      src = url.value.trim();
      if (!src.startsWith("https://") || !url.validity.valid)
        return notify("Paste an HTTPS image address to preview it.");
      try {
        src = photoAddress(src);
      } catch {
        src = "";
      }
      if (!src) {
        const message = "Open a photo in Google Maps and copy its full browser URL, or upload an image.";
        url.setCustomValidity(message);
        return notify(message);
      }
    }
    if (!src) return;
    notify("Loading preview…");
    timer = setTimeout(
      () => {
        img.onload = () => notify("");
        img.onerror = () =>
          notify(
            "Couldn’t load the photo. Try a direct image link or upload a file.",
          );
        img.src = src;
      },
      source === "url" ? 350 : 0,
    );
  }
  picker.addEventListener("input", update);
  update();
})();
