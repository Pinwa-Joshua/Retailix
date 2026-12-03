(function () {
    const root = document.documentElement;
    const toggles = document.querySelectorAll(".theme-toggle");

    function setTheme(theme) {
        root.dataset.theme = theme;
        try {
            localStorage.setItem("grocery-theme", theme);
        } catch (error) {
            // The page still works when browser storage is unavailable.
        }
        toggles.forEach(function (toggle) {
            const label = theme === "dark" ? "Switch to light mode" : "Switch to dark mode";
            toggle.setAttribute("aria-label", label);
            toggle.setAttribute("title", label);
        });
    }

    setTheme(root.dataset.theme || "dark");
    toggles.forEach(function (toggle) {
        toggle.addEventListener("click", function () {
            setTheme(root.dataset.theme === "dark" ? "light" : "dark");
        });
    });

    const saleForm = document.getElementById("sale-form");
    if (!saleForm) {
        return;
    }

    const lines = document.getElementById("sale-lines");
    const template = document.getElementById("sale-line-template");
    const totalForms = document.getElementById("id_form-TOTAL_FORMS");
    const totalPreview = document.getElementById("sale-total-preview");
    const addLineButton = document.getElementById("add-sale-line");
    let prices = {};

    const priceData = document.getElementById("product-prices");
    if (priceData) {
        JSON.parse(priceData.textContent).forEach(function (product) {
            prices[String(product.id)] = Number(product.price);
        });
    }

    function formatAmount(amount) {
        return "NGN " + amount.toLocaleString(undefined, {
            minimumFractionDigits: 2,
            maximumFractionDigits: 2
        });
    }

    function updateTotals() {
        let total = 0;
        lines.querySelectorAll(".sale-line").forEach(function (line) {
            const product = line.querySelector("select");
            const quantity = line.querySelector("input[type='number']");
            const price = prices[product ? product.value : ""] || 0;
            const amount = price * Number(quantity ? quantity.value : 0);
            total += amount;
            line.querySelector(".line-total").textContent = formatAmount(amount);
        });
        totalPreview.textContent = formatAmount(total);
    }

    function bindLine(line) {
        line.addEventListener("input", updateTotals);
        line.addEventListener("change", updateTotals);
        line.querySelector(".remove-sale-line").addEventListener("click", function () {
            if (lines.querySelectorAll(".sale-line").length > 1) {
                line.remove();
                updateTotals();
            }
        });
    }

    lines.querySelectorAll(".sale-line").forEach(bindLine);
    addLineButton.addEventListener("click", function () {
        const index = Number(totalForms.value);
        lines.insertAdjacentHTML("beforeend", template.innerHTML.replace(/__prefix__/g, index));
        totalForms.value = index + 1;
        bindLine(lines.lastElementChild);
        updateTotals();
    });
    updateTotals();
})();
