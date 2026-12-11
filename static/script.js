
const socket = io();

const loginScreen = document.getElementById("login-screen");
const chatScreen = document.getElementById("chat-screen");

const loginForm = document.getElementById("login-form");
const usernameInput = document.getElementById("username");
const loginError = document.getElementById("login-error");

const currentUsername = document.getElementById("current-username");
const sidebarUsername = document.getElementById("sidebar-username");

const sidebarAvatar = document.getElementById("sidebar-avatar");
const topAvatar = document.getElementById("top-avatar");

const usersList = document.getElementById("users-list");
const userCount = document.getElementById("user-count");

const receiverSelect = document.getElementById("receiver");
const messageType = document.getElementById("message-type");

const messages = document.getElementById("messages");
const messageForm = document.getElementById("message-form");
const messageInput = document.getElementById("message-input");
const messageError = document.getElementById("message-error");

const exitButton = document.getElementById("exit-button");
const connectionLabel = document.getElementById("connection-label");

let username = "";
let registered = false;


// Remove the initial welcome message when the first message arrives
function clearEmptyState() {
    const emptyState = messages.querySelector(".empty-state");

    if (emptyState) {
        emptyState.remove();
    }
}


// Add a message to the chat
function addMessage(title, text, type = "", own = false) {

    clearEmptyState();

    const messageBox = document.createElement("div");

    messageBox.className = "message";

    if (type) {
        messageBox.classList.add(type);
    }

    if (own) {
        messageBox.classList.add("own-message");
    }

    const heading = document.createElement("strong");
    heading.textContent = title;

    const content = document.createElement("span");
    content.textContent = text;

    messageBox.appendChild(heading);
    messageBox.appendChild(content);

    messages.appendChild(messageBox);

    messages.scrollTop = messages.scrollHeight;
}


// Add system notification
function addSystemMessage(text) {

    clearEmptyState();

    const messageBox = document.createElement("div");

    messageBox.className = "message system";
    messageBox.textContent = text;

    messages.appendChild(messageBox);

    messages.scrollTop = messages.scrollHeight;
}


// Username registration
loginForm.addEventListener("submit", function (event) {

    event.preventDefault();

    loginError.textContent = "";

    username = usernameInput.value.trim();

    if (!username) {
        loginError.textContent = "Please enter a username.";
        return;
    }

    if (!socket.connected) {
        loginError.textContent = "Server connection unavailable. Please refresh.";
        return;
    }

    socket.emit("register", {
        username: username
    });

});


// Registration result
socket.on("register_result", function (data) {

    if (!data.success) {

        loginError.textContent = data.message;
        return;
    }

    registered = true;

    username = data.username;

    currentUsername.textContent = username;
    sidebarUsername.textContent = username;

    const initial = username.charAt(0).toUpperCase();

    sidebarAvatar.textContent = initial;
    topAvatar.textContent = initial;

    loginScreen.classList.add("hidden");
    chatScreen.classList.remove("hidden");

    connectionLabel.textContent = "Connected";

    addSystemMessage("You joined the communication network.");

    messageInput.focus();

});


// Update online department list
socket.on("users_update", function (users) {

    usersList.replaceChildren();
    receiverSelect.replaceChildren();

    userCount.textContent = users.length;

    const defaultOption = document.createElement("option");

    defaultOption.value = "";
    defaultOption.textContent = "Select department";

    receiverSelect.appendChild(defaultOption);

    users.forEach(function (user) {

        const listItem = document.createElement("li");

        const dot = document.createElement("span");
        dot.className = "user-dot";

        const name = document.createElement("span");
        name.textContent = user;

        listItem.appendChild(dot);
        listItem.appendChild(name);

        usersList.appendChild(listItem);

        // Do not show yourself as a private recipient
        if (user.toLowerCase() !== username.toLowerCase()) {

            const option = document.createElement("option");

            option.value = user;
            option.textContent = user;

            receiverSelect.appendChild(option);
        }

    });

});


// Toggle private recipient field
messageType.addEventListener("change", function () {

    messageError.textContent = "";

    if (messageType.value === "private") {

        receiverSelect.classList.remove("hidden");

    } else {

        receiverSelect.classList.add("hidden");

    }

});


// Send messages
messageForm.addEventListener("submit", function (event) {

    event.preventDefault();

    if (!registered) {
        return;
    }

    const message = messageInput.value.trim();

    messageError.textContent = "";

    if (!message) {

        messageError.textContent = "Please enter a message.";
        return;
    }

    if (messageType.value === "all") {

        socket.emit("broadcast_message", {
            message: message
        });

    } else {

        const receiver = receiverSelect.value;

        if (!receiver) {

            messageError.textContent = "Please select a department.";
            return;
        }

        socket.emit("private_message", {
            receiver: receiver,
            message: message
        });

    }

    messageInput.value = "";
    messageInput.focus();

});


// Receive broadcast messages
socket.on("chat_message", function (data) {

    const own = data.username.toLowerCase() === username.toLowerCase();

    const title = own
        ? "You · Everyone"
        : data.username + " · Everyone";

    addMessage(title, data.message, "", own);

});


// Receive private messages
socket.on("private_message", function (data) {

    const own = data.username.toLowerCase() === username.toLowerCase();

    let title;

    if (own) {
        title = "You · Private to " + data.receiver;
    } else {
        title = data.username + " · Private message";
    }

    addMessage(title, data.message, "private", own);

});


// Server notifications
socket.on("system_message", function (message) {

    addSystemMessage(message);

});


// Message errors
socket.on("message_error", function (message) {

    messageError.textContent = message;

});


// Connection events
socket.on("connect", function () {

    connectionLabel.textContent = "Connected";

});

socket.on("disconnect", function () {

    connectionLabel.textContent = "Disconnected";

    if (registered) {

        addSystemMessage("Connection lost. You are no longer connected.");

        registered = false;
    }

});


// Exit chat
exitButton.addEventListener("click", function () {

    registered = false;

    socket.disconnect();

    // Reload to establish a fresh connection if the user returns
    window.location.reload();

});
