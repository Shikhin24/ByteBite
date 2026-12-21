// Keep the original select as the form value and no-script fallback.
(() => {
  let closeOpen;
  for (const select of document.querySelectorAll("select:not([multiple])")) {
    const parent = select.parentElement;
    const labelled = parent.tagName === "LABEL";
    const button = document.createElement("button");
    button.type = "button";
    button.className = "choice-button " + (select.className || "");
    const list = document.createElement("div");
    list.id = "choices-" + (select.id || select.name);
    list.className = "choice-list";
    list.setAttribute("role", "listbox");
    list.setAttribute("aria-label", select.getAttribute("aria-label"));
    list.hidden = true;
    button.setAttribute("aria-haspopup", "listbox");
    button.setAttribute("aria-controls", list.id);
    button.setAttribute("aria-expanded", "false");
    select.hidden = true;
    select.after(button);
    document.body.append(list);
    const options = [...select.options].map((opt, i) => {
      const item = document.createElement("button");
      item.type = "button";
      item.textContent = opt.text;
      item.setAttribute("role", "option");
      item.tabIndex = -1;
      item.onclick = () => {
        select.selectedIndex = i;
        select.dispatchEvent(new Event("change", { bubbles: true }));
        close(true);
      };
      list.append(item);
      return item;
    });
    function sync() {
      button.textContent = select.selectedOptions[0]?.text || "Choose";
      button.setAttribute(
        "aria-label",
        select.getAttribute("aria-label") + ", " + button.textContent,
      );
      options.forEach((item, i) =>
        item.setAttribute("aria-selected", String(i === select.selectedIndex)),
      );
    }
    function close(focus = false) {
      if (list.hidden) return;
      list.hidden = true;
      button.setAttribute("aria-expanded", "false");
      if (focus) button.focus({ preventScroll: true });
    }
    function open() {
      closeOpen?.();
      closeOpen = close;
      const rect = (labelled ? parent : button).getBoundingClientRect();
      const compact = innerWidth <= 1024;
      const width = Math.min(Math.max(compact ? 182 : 208, rect.width), innerWidth - 24);
      const above =
        innerHeight - rect.bottom < 230 && rect.top > innerHeight - rect.bottom;
      list.style.width = width + "px";
      list.style.left =
        Math.max(12, Math.min(rect.left, innerWidth - width - 12)) + "px";
      list.style.maxHeight =
        Math.min(compact ? 252 : 320, (above ? rect.top : innerHeight - rect.bottom) - 16) +
        "px";
      list.style.top = above ? "auto" : rect.bottom + 6 + "px";
      list.style.bottom = above ? innerHeight - rect.top + 6 + "px" : "auto";
      list.hidden = false;
      button.setAttribute("aria-expanded", "true");
      options[select.selectedIndex]?.focus({ preventScroll: true });
      list.scrollTop = Math.max(
        0,
        options[select.selectedIndex].offsetTop - list.clientHeight / 2,
      );
    }
    button.onclick = (e) => {
      e.preventDefault();
      list.hidden ? open() : close(true);
    };
    button.onkeydown = (e) => {
      if (["ArrowDown", "ArrowUp"].includes(e.key)) {
        e.preventDefault();
        open();
      }
    };
    let typed = "",
      reset;
    list.onkeydown = (e) => {
      const i = options.indexOf(document.activeElement);
      if (e.key === "Escape" || e.key === "Tab") {
        e.preventDefault();
        close(true);
        return;
      }
      let next = {
        ArrowDown: (i + 1) % options.length,
        ArrowUp: (i + options.length - 1) % options.length,
        Home: 0,
        End: options.length - 1,
      }[e.key];
      if (e.key.length === 1 && e.key !== " ") {
        clearTimeout(reset);
        typed += e.key.toLowerCase();
        reset = setTimeout(() => (typed = ""), 600);
        next = options.findIndex((o) =>
          o.textContent.toLowerCase().startsWith(typed),
        );
      }
      if (next >= 0) {
        e.preventDefault();
        options[next].focus();
      }
    };
    document.addEventListener("pointerdown", (e) => {
      if (!list.contains(e.target) && !button.contains(e.target)) close();
    });
    window.addEventListener("resize", () => close());
    window.addEventListener("scroll", () => close());
    select.addEventListener("change", sync);
    window.addEventListener("pageshow", sync);
    select.form?.addEventListener("reset", () => setTimeout(sync, 0));
    sync();
  }
})();
