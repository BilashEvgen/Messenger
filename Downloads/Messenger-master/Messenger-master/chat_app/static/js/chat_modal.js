(function () {
    const chatList = document.getElementById("chat-list");
    const searchInput = document.getElementById("chat-search");

    const createButton = document.getElementById("create-chat");
    const deleteButton = document.getElementById("delete-chat");

    const createModal = document.getElementById("create-modal");
    const deleteModal = document.getElementById("delete-modal");
    const joinModal = document.getElementById("join-modal");

    // POST-запит із JSON; повертає {ok, data}
    async function postJson(url, body) {
        const response = await fetch(url, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(body || {})
        });

        let data = {};
        try {
            data = await response.json();
        } catch (error) {
            data = {};
        }

        return { ok: response.ok, data: data };
    }

    // Кнопки «Скасувати» у всіх вікнах
    document.querySelectorAll(".chat-dialog [data-close]").forEach((button) => {
        button.addEventListener("click", () => button.closest("dialog").close());
    });

    // Клік по затемненню поза вікном теж закриває його
    document.querySelectorAll(".chat-dialog").forEach((dialog) => {
        dialog.addEventListener("click", (event) => {
            if (event.target === dialog) dialog.close();
        });
    });

    function showError(id, text) {
        document.getElementById(id).textContent = text || "";
    }

    // ---------- Створення власного чату ----------
    if (createButton) {
        createButton.addEventListener("click", () => {
            document.getElementById("chat-name").value = "";
            showError("create-error", "");
            createModal.showModal();
        });
    }

    document.getElementById("create-form").addEventListener("submit", async (event) => {
        event.preventDefault();

        const title = document.getElementById("chat-name").value.trim();
        if (!title) {
            showError("create-error", "Введіть назву чату");
            return;
        }

        const result = await postJson("/chats/create", { title: title });

        if (result.ok) {
            window.location.reload();
        } else {
            showError("create-error", result.data.error || "Не вдалося створити чат");
        }
    });

    // ---------- Видалення власного чату (з підтвердженням) ----------
    if (deleteButton) {
        deleteButton.addEventListener("click", () => {
            document.getElementById("delete-title").textContent = deleteButton.dataset.title;
            showError("delete-error", "");
            deleteModal.showModal();
        });
    }

    document.getElementById("delete-form").addEventListener("submit", async (event) => {
        event.preventDefault();

        const result = await postJson(`/chats/${deleteButton.dataset.id}/delete`);

        if (result.ok) {
            // Якщо відкритий саме цей чат - повертаємось на головну
            const openedId = window.location.pathname.split("/").pop();
            if (openedId === deleteButton.dataset.id) {
                window.location.href = "/";
            } else {
                window.location.reload();
            }
        } else {
            showError("delete-error", result.data.error || "Не вдалося видалити чат");
        }
    });

        // ---------- Вихід з чату (кнопка з трьома крапками) ----------
    const leaveButton = document.getElementById("tri_poin-button");
    const leaveModal = document.getElementById("leave-modal");

    // Кнопка є лише на сторінці відкритого чату
    if (leaveButton) {
        const chatMenu = document.getElementById("chat-menu");

    function toggleMenu(open) {
        chatMenu.hidden = !open;
        leaveButton.setAttribute("aria-expanded", open);
    }

    // Три крапки лише відкривають або закривають меню
    leaveButton.addEventListener("click", () => toggleMenu(chatMenu.hidden));

    // Клік поза меню або Escape закривають його
    document.addEventListener("click", (event) => {
        if (!event.target.closest(".chat-menu-wrap")) toggleMenu(false);
    });
    document.addEventListener("keydown", (event) => {
        if (event.key === "Escape") toggleMenu(false);
    });

    // Вікно підтвердження з'являється після кліку «Вийти з чату»
    document.getElementById("leave-menu-item").addEventListener("click", () => {
        toggleMenu(false);
            const isOwner = leaveButton.dataset.owner === "true";

            document.getElementById("leave-title").textContent = leaveButton.dataset.title;
            document.getElementById("leave-text").hidden = isOwner;
            document.getElementById("leave-owner-text").hidden = !isOwner;
            document.getElementById("leave-confirm").hidden = isOwner;
            showError("leave-error", "");
            leaveModal.showModal();
        });

        document.getElementById("leave-form").addEventListener("submit", async (event) => {
            event.preventDefault();

            const result = await postJson(`/chats/${leaveButton.dataset.id}/leave`);

            if (result.ok) {
                window.location.href = "/";
            } else {
                showError("leave-error", result.data.error || "Не вдалося вийти з чату");
            }
        });
    }

    // ---------- Видалення акаунта (з підтвердженням) ----------
    document.getElementById("delete-account").addEventListener("click", () => {
        showError("delete-account-error", "");
        document.getElementById("delete-account-modal").showModal();
    });

    document.getElementById("delete-account-form").addEventListener("submit", async (event) => {
        event.preventDefault();

        const result = await postJson("/profile/delete");

        if (result.ok) {
            window.location.href = "/reg";
        } else {
            showError("delete-account-error", result.data.error || "Не вдалося видалити акаунт");
        }
    });

    // ---------- Пошук чатів за назвою ----------
    let searchTimer = null;
    let searchRequestId = 0;

    async function searchChats(query) {
        const requestId = ++searchRequestId;
        const response = await fetch("/chats/search?q=" + encodeURIComponent(query));

        // Відповідь на застарілий запит ігноруємо
        if (requestId !== searchRequestId || !response.ok) return;

        chatList.innerHTML = await response.text();
    }

    searchInput.addEventListener("input", () => {
        clearTimeout(searchTimer);
        searchTimer = setTimeout(() => searchChats(searchInput.value.trim()), 250);
    });

    // ---------- Вхід до чату з результатів пошуку ----------
    let chatToJoin = null;

    // Делегування, бо список перемальовується після кожного пошуку
    chatList.addEventListener("click", (event) => {
        const item = event.target.closest(".chat-item");
        if (!item) return;

        // Чат, де користувач уже є учасником, відкривається за посиланням
        if (item.dataset.member === "true") return;

        event.preventDefault();

        chatToJoin = item.dataset.id;
        document.getElementById("join-title").textContent = item.dataset.title;
        showError("join-error", "");
        joinModal.showModal();
    });

    document.getElementById("join-form").addEventListener("submit", async (event) => {
        event.preventDefault();

        const result = await postJson(`/chats/${chatToJoin}/join`);

        if (result.ok) {
            // Переходимо до чату - сторінка оновлюється, а чат з'являється у «своїх»
            window.location.href = "/chat/" + chatToJoin;
        } else {
            showError("join-error", result.data.error || "Не вдалося приєднатися до чату");
        }
    });
})();
