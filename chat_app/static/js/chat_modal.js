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

    // ---------- Пошук повідомлень у відкритому чаті (панель під шапкою) ----------
    const messageContainer = document.getElementById("message-container");
    const messageSearchButton = document.getElementById("search-button");
    const messageSearchPanel = document.getElementById("message-search-panel");

    if (messageContainer && messageSearchButton && messageSearchPanel) {
        const input = document.getElementById("message-search-input");
        const counter = document.getElementById("message-search-counter");
        const prevBtn = document.getElementById("message-search-prev");
        const nextBtn = document.getElementById("message-search-next");

        let matches = [];   // повідомлення зі збігом, від старих до нових
        let current = -1;

        // Повертає тексту повідомлень первісний вигляд (без <mark>)
        function clearMarks() {
            messageContainer.querySelectorAll(".message p mark").forEach((mark) => mark.replaceWith(mark.textContent));
            messageContainer.querySelectorAll(".message p").forEach((p) => p.normalize());
            messageContainer.querySelectorAll(".message.search-current").forEach((m) => m.classList.remove("search-current"));
        }

        // Підсвічуємо всі входження запиту у тексті повідомлення
        function markText(p, query) {
            const text = p.textContent;
            const lower = text.toLowerCase();
            const frag = document.createDocumentFragment();
            let pos = 0, index;
            while ((index = lower.indexOf(query, pos)) !== -1) {
                frag.append(text.slice(pos, index));
                const mark = document.createElement("mark");
                mark.textContent = text.slice(index, index + query.length);
                frag.append(mark);
                pos = index + query.length;
            }
            frag.append(text.slice(pos));
            p.replaceChildren(frag);
        }

        function updateCounter() {
            const has = matches.length > 0;
            const query = input.value.trim();
            counter.textContent = has ? `${current + 1} з ${matches.length}` : (query ? "Немає" : "");
            prevBtn.disabled = nextBtn.disabled = !has;
        }

        // Перехід до збігу: виділяємо повідомлення в чаті й прокручуємо до нього
        function goTo(index) {
            if (!matches.length) return;
            if (matches[current]) matches[current].classList.remove("search-current");
            current = (index + matches.length) % matches.length;
            const message = matches[current];
            message.classList.add("search-current");
            message.scrollIntoView({ block: "center", behavior: "smooth" });
            updateCounter();
        }

        function search() {
            clearMarks();
            matches = [];
            current = -1;
            const query = input.value.trim().toLowerCase();
            if (query) {
                messageContainer.querySelectorAll(".message").forEach((message) => {
                    const p = message.querySelector("p");
                    if (!p.textContent.toLowerCase().includes(query)) return;
                    markText(p, query);
                    matches.push(message);
                });
            }
            updateCounter();
            // Як у Telegram: починаємо з найновішого збігу
            if (matches.length) goTo(matches.length - 1);
        }

        function closePanel() {
            messageSearchPanel.hidden = true;
            input.value = "";
            search();
        }

        messageSearchButton.addEventListener("click", () => {
            if (messageSearchPanel.hidden) {
                messageSearchPanel.hidden = false;
                input.focus();
            } else {
                closePanel();
            }
        });
        document.getElementById("message-search-close").addEventListener("click", closePanel);
        input.addEventListener("input", search);
        input.addEventListener("keydown", (event) => {
            if (event.key === "Escape") closePanel();
            // Enter - до старішого збігу, Shift+Enter - до новішого
            if (event.key === "Enter") {
                event.preventDefault();
                goTo(current + (event.shiftKey ? 1 : -1));
            }
        });
        prevBtn.addEventListener("click", () => goTo(current - 1));
        nextBtn.addEventListener("click", () => goTo(current + 1));
        updateCounter();
    }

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
