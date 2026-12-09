// Відкриття, закриття та надсилання налаштувань
(function () {
    const modal = document.getElementById("settings-modal");
    const form = document.getElementById("settings-form");
    const date = document.getElementById("birth_date");

    function localToday() {
        const d = new Date();
        return new Date(d - d.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
    }

    // "14 квіт. 1995 (30 років)"
    window.formatBirth = function (value) {
        if (!value) return "Оберіть дату народження";
        const born = new Date(value + "T00:00:00");
        const now = new Date();
        let age = now.getFullYear() - born.getFullYear();
        if (now < new Date(now.getFullYear(), born.getMonth(), born.getDate())) age--;
        const text = born.toLocaleDateString("uk-UA", { day: "numeric", month: "short", year: "numeric" }).replace(" р.", "");
        if (age < 0) return text;
        const word = { one: "рік", few: "роки" }[new Intl.PluralRules("uk").select(age)] || "років";
        return `${text} (${age} ${word})`;
    };

    const showDate = () => document.getElementById("date-text").textContent = formatBirth(date.value);
    const clearErrors = () => form.querySelectorAll("[data-error]").forEach(el => el.textContent = "");

    date.max = localToday();
    date.addEventListener("input", showDate);
    date.addEventListener("click", () => date.showPicker && date.showPicker());

    document.getElementById("open-settings").addEventListener("click", () => {
        form.reset();  // незбережені зміни відкидаються
        clearErrors();
        showDate();
        modal.showModal();
    });
    modal.querySelectorAll("[data-close]").forEach(b => b.addEventListener("click", () => modal.close()));
    modal.addEventListener("click", e => { if (e.target === modal) modal.close(); });

    form.addEventListener("submit", async (event) => {
        event.preventDefault();
        clearErrors();
        try {
            const response = await fetch("/profile", { method: "POST", body: new FormData(form) });
            if (response.ok) return window.location.reload();
            const { errors } = await response.json();
            for (const [name, text] of Object.entries(errors)) {
                form.querySelector(`[data-error="${name}"]`).textContent = text;
            }
        } catch (error) {
            form.querySelector('[data-error="form"]').textContent = "Не вдалося зберегти. Спробуйте ще раз";
        }
    });
})();
