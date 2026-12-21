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
        leaveButton.addEventListener("click", () => {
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

    // ---------- Модалка пошуку повідомлень у відкритому чаті ----------
    const messageContainer = document.getElementById("message-container");
    const messageSearchButton = document.getElementById("search-button");
    const messageSearchModal = document.getElementById("message-search-modal");

    if (messageContainer && messageSearchButton && messageSearchModal) {
        const messageSearchInput = document.getElementById("message-search-input");
        const results = document.getElementById("message-search-results");

        const BEFORE = 25, AFTER = 55, SHORT = 100;

        // Короткий текст показуємо повністю (з переносами), довгий - фрагмент навколо збігу
        function addHighlighted(parent, text, query) {
            const index = text.toLowerCase().indexOf(query);
            let start = 0, end = text.length;
            if (text.length > SHORT) {
                start = Math.max(0, index - BEFORE);
                end = Math.min(text.length, index + query.length + AFTER);
                // Не розрізаємо слова посередині
                if (start > 0) {
                    const space = text.indexOf(" ", start);
                    if (space !== -1 && space < index) start = space + 1;
                }
                if (end < text.length) {
                    const space = text.lastIndexOf(" ", end);
                    if (space > index + query.length) end = space;
                }
            }
            parent.append(document.createTextNode((start > 0 ? "… " : "") + text.slice(start, index)));
            const mark = document.createElement("mark");
            mark.textContent = text.slice(index, index + query.length);
            parent.append(mark, document.createTextNode(text.slice(index + query.length, end) + (end < text.length ? " …" : "")));
        }

        function renderResults() {
            const query = messageSearchInput.value.trim().toLowerCase();
            results.replaceChildren();
            if (!query) return;

            let found = 0;
            messageContainer.querySelectorAll(".message").forEach((message) => {
                const text = message.querySelector("p").textContent;
                if (!text.toLowerCase().includes(query)) return;
                found++;

                const item = document.createElement("button");
                item.type = "button";
                item.className = "search-result";

                const author = document.createElement("b");
                const name = message.querySelector("b");
                const time = message.querySelector("time");
                author.textContent = (name ? name.textContent : "") + " " + (time ? time.textContent : "");

                const body = document.createElement("span");
                body.className = "search-snippet";
                addHighlighted(body, text, query);
                item.append(author, body);

                // Клік - закриваємо модалку й прокручуємо чат до повідомлення
                item.addEventListener("click", () => {
                    messageSearchModal.close();
                    message.scrollIntoView({ block: "center" });
                    message.classList.remove("flash");
                    void message.offsetWidth;
                    message.classList.add("flash");
                });
                results.append(item);
            });

            if (!found) {
                const empty = document.createElement("p");
                empty.className = "search-empty";
                empty.textContent = "Нічого не знайдено";
                results.append(empty);
            }
        }

        messageSearchButton.addEventListener("click", () => {
            messageSearchInput.value = "";
            results.replaceChildren();
            messageSearchModal.showModal();
            messageSearchInput.focus();
        });
        messageSearchInput.addEventListener("input", renderResults);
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
