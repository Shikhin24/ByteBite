(() => {
  const basket = document.getElementById("basket");
  const dialog = document.getElementById("checkout");
  const form = document.getElementById("order-form");
  const csrf = basket.querySelector("[name=csrfmiddlewaretoken]").value;
  let busy = false;

  async function post(path, payload) {
    const result = await fetch(path, {
      method: "POST",
      headers: { "X-CSRFToken": csrf, "Content-Type": "application/json" },
      body: JSON.stringify(payload || {}),
      mode: "same-origin",
    });
    if (result.redirected)
      throw new Error("Please refresh the page and sign in again.");
    const data = await result.json().catch(() => null);
    if (!result.ok || !data || data.error) {
      throw new Error(
        data?.error || "Unable to save. Refresh the page and try again.",
      );
    }
    return data;
  }

  function lock(state) {
    busy = state;
    basket.setAttribute("aria-busy", String(state));
    basket
      .querySelectorAll("button")
      .forEach((button) => (button.disabled = state));
  }

  basket.addEventListener("click", async (event) => {
    const button = event.target.closest("[data-change]");
    if (!button || busy) return;
    const row = button.closest(".basket-item");
    const focusNext = row.nextElementSibling || row.previousElementSibling;
    lock(true);
    try {
      const data = await post(button.dataset.change);
      if (!data.total_qty) {
        location.reload();
        return;
      }
      if (!data.quantity) {
        row.remove();
      } else {
        row.querySelector("[data-quantity]").textContent = data.quantity;
        row.querySelector(".basket-subtotal").textContent =
          "₹" + data.line_total;
      }
      document.getElementById("basket-count").textContent =
        data.total_qty + (data.total_qty === 1 ? " item" : " items");
      document
        .querySelectorAll("[data-amount]")
        .forEach((el) => (el.textContent = "₹" + data.total_price));
      if (form) form.dataset.total = data.total_price;
      const count = document.getElementById("cart-count");
      if (count) count.textContent = data.total_qty;
    } catch (error) {
      window.toast(error.message);
    } finally {
      lock(false);
      const next = row.isConnected
        ? button
        : focusNext?.querySelector("button");
      next?.focus({ preventScroll: true });
    }
  });

  // A browser history restore may contain a cart from before a successful order.
  window.addEventListener("pageshow", (event) => {
    if (event.persisted) location.reload();
  });

  if (!form) return;
  const submit = form.querySelector("[type=submit]");
  const errorBox = document.getElementById("order-error");
  const success = document.getElementById("order-success");
  const cancel = form.querySelector("[data-cancel]");
  const checkout = document.getElementById("checkout-btn");
  checkout.addEventListener("click", () => dialog.showModal());
  cancel.addEventListener("click", () => dialog.close());
  dialog.addEventListener("cancel", (event) => {
    if (busy) event.preventDefault();
  });
  success.addEventListener("close", () =>
    location.replace(success.querySelector("a").href),
  );

  function updateLabel() {
    submit.textContent =
      form.elements.mode.value === "demo"
        ? "Place demo order"
        : "Open Razorpay test checkout";
  }
  form.addEventListener("change", updateLabel);
  updateLabel();

  async function loadGateway() {
    if (window.Razorpay) return;
    await new Promise((resolve, reject) => {
      const script = document.createElement("script");
      script.src = "https://checkout.razorpay.com/v1/checkout.js";
      script.onload = resolve;
      script.onerror = () =>
        reject(
          new Error("Razorpay is unavailable. Try the simulation instead."),
        );
      document.head.append(script);
    });
  }

  function pay(order) {
    return new Promise((resolve, reject) => {
      const gateway = new window.Razorpay({
        key: form.dataset.key,
        order_id: order.order_id,
        amount: order.amount,
        currency: "INR",
        name: "ByteBite",
        description: "Demo order",
        handler: resolve,
        modal: {
          ondismiss: () => reject(new Error("Test checkout cancelled.")),
        },
      });
      // Native dialogs sit above payment iframes and disable their input.
      dialog.close();
      gateway.open();
    });
  }

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (busy) return;
    const mode = form.elements.mode.value;
    const address = form.elements.address.value.trim();
    if (!address) {
      errorBox.textContent = "Enter a sample delivery address.";
      form.elements.address.focus();
      return;
    }
    lock(true);
    errorBox.textContent = "";
    submit.textContent = "Processing…";
    for (const input of form.elements) input.disabled = true;
    try {
      if (mode === "razorpay") await loadGateway();
      let result = await post(form.action, {
        mode,
        address,
        total: form.dataset.total,
      });
      if (mode === "razorpay" && result.status === "pending") {
        const response = await pay(result);
        dialog.showModal();
        result = await post(form.dataset.verify, response);
      }
      if (result.status !== "success")
        throw new Error("Order not confirmed. Check your order history.");
      dialog.close();
      basket.hidden = true;
      const count = document.getElementById("cart-count");
      if (count) count.textContent = "0";
      success.showModal();
    } catch (error) {
      lock(false);
      for (const input of form.elements) input.disabled = false;
      updateLabel();
      if (!dialog.open) dialog.showModal();
      errorBox.textContent = error.message;
    }
  });
})();
