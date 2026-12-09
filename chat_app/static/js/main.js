const input = document.getElementById("input-field");
const button = document.getElementById("send-button");
const container = document.getElementById("message-container");
const panel = document.getElementById("participants-container");
const card = document.getElementById("user-card");
const me = Number(panel.dataset.me);
let selectedId = null;

socket.emit("user_connect", { chatId: chatId });

function el(tag, className, text) {
    const node = document.createElement(tag);
    node.className = className || "";
    node.textContent = text || "";
    return node;
}

function avatar(user, id) {
    return el("div", `avatar c${id % 5}`, user.initials);
}

function send() {
    const text = input.value.trim();
    if (!text) return;
    socket.emit("message", { message: text, chat_id: chatId });
    input.value = "";
}

if (button) {
    button.addEventListener("click", send);
    input.addEventListener("keydown", e => { if (e.key === "Enter") send(); });
    container.scrollTop = container.scrollHeight;
}

socket.on("message", (data) => {
    if (!container) return;
    const row = el("div", data.user_id === me ? "message mine" : "message");
    const body = el("div");
    body.append(el("b", "", data.name), " ", el("time", "", data.time), el("p", "", data.message));
    row.append(avatar(data, data.user_id), body);
    container.append(row);
    container.scrollTop = container.scrollHeight;
});

function showCard(user) {
    card.hidden = !user;
    card.replaceChildren();
    if (!user) return;
    const close = el("button", "plain close", "✕");
    close.onclick = () => { selectedId = null; showCard(); };
    card.append(close, avatar(user, user.id), el("div", "", user.name),
        el("div", "username", user.username ? "@" + user.username : ""),
        el("small", "", "Дата народження"), el("b", "", user.birth_date ? formatBirth(user.birth_date) : "Не вказано"),
        el("small", "", "Стать"), el("b", "", user.gender || "Не вказано"));
}

socket.on("display_status", (data) => {
    if (data.chat_id !== chatId) return;
    const online = data.members.filter(u => u.is_online).length;
    document.getElementById("users-count").textContent = `Учасників: ${data.members.length}   Онлайн: ${online}`;
    document.getElementById("users-list").replaceChildren(...data.members.map(user => {
        const row = el("button", "user-row");
        const pic = avatar(user, user.id);
        pic.append(el("i", user.is_online ? "dot on" : "dot"));
        row.append(pic, el("span", "", user.name));
        row.onclick = () => { selectedId = user.id; showCard(user); };
        return row;
    }));
    showCard(data.members.find(u => u.id === selectedId));
});
