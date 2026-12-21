(() => {
  const picker = document.querySelector(".photo-picker");
  const stage = picker.querySelector(".photo-stage");
  const img = stage.querySelector("img");
  const status = stage.querySelector("span");
  const file = picker.querySelector("[type=file]");
  const url = picker.querySelector("[type=url]");
  let objectURL, timer;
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
