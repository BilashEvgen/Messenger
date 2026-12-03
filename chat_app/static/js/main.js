let input_id = document.querySelector("#input-field")
const button = document.querySelector("#send-button")
const container = document.getElementById("message-container")

socket.emit('user_connect', {chatId: chatId})

// disconnect - собитіе вихода кліента
// встроенное в socketio собитіе
// connect - встроенное собитіе подключенія


if (button) {
    button.addEventListener("click", function() {
        let text = input_id.value;

        socket.emit(
            "message", 
            {
                message: text,
                chat_id: chatId
            }
        );

        input_id.value = "";
    })
}


socket.on("message", (data) => {
    console.log("2", chatId);
    if (container) {
        let messageText = data.message;
        
        const paraghraph = document.createElement("p");
        
        paraghraph.textContent = messageText;

        container.append(paraghraph);
    }
});

socket.on("display_status", (data) => {
    let members = data.members
    let participants = document.getElementById('participants-container')

    participants.innerHTML = ''

    let headerh3 = document.createElement('h3')
    headerh3.textContent = 'Участники'

    participants.appendChild(headerh3)

    members.forEach(element => {

        let div = document.createElement("div")

        let p1 = document.createElement("p")
        p1.textContent = element.email
        let p2 = document.createElement("p")

        if (element.is_online) {
            p2.textContent = "🟢"
        } else {
            p2.textContent = "🔴"
        }

        div.appendChild(p1)
        div.appendChild(p2)

        participants.appendChild(div)
    });
})