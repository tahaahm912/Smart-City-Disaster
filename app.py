
from flask import Flask, render_template, request
from flask_socketio import SocketIO, emit
import threading

app = Flask(__name__)
app.config["SECRET_KEY"] = "smart-city-chat-secret"

socketio = SocketIO(app, async_mode="threading")

# username_key -> {"sid": socket_id, "username": username}
clients = {}

# socket_id -> username_key
user_sessions = {}

clients_lock = threading.Lock()


@app.route("/")
def home():
    return render_template("index.html")


def get_online_users():
    with clients_lock:
        return [
            data["username"]
            for data in clients.values()
        ]


def send_user_list():
    socketio.emit("users_update", get_online_users())


def remove_client(sid):

    username = None

    with clients_lock:

        username_key = user_sessions.pop(sid, None)

        if username_key and username_key in clients:

            if clients[username_key]["sid"] == sid:
                username = clients[username_key]["username"]
                del clients[username_key]

    if username:

        print(username, "disconnected")

        socketio.emit(
            "system_message",
            username + " left the chat."
        )

        send_user_list()


@socketio.on("register")
def register(data):

    username = data.get("username", "").strip()

    if not username:

        emit("register_result", {
            "success": False,
            "message": "Username cannot be empty."
        })
        return

    if len(username) > 20 or not all(
        character.isalnum() or character in "_-"
        for character in username
    ):

        emit("register_result", {
            "success": False,
            "message": "Use letters, numbers, _ or -. Maximum 20 characters."
        })
        return

    username_key = username.casefold()
    sid = request.sid

    with clients_lock:

        if username_key in clients:

            duplicate = True

        else:

            clients[username_key] = {
                "sid": sid,
                "username": username
            }

            user_sessions[sid] = username_key

            duplicate = False

    if duplicate:

        emit("register_result", {
            "success": False,
            "message": "Username already exists."
        })
        return

    print(username, "connected")

    emit("register_result", {
        "success": True,
        "username": username
    })

    socketio.emit(
        "system_message",
        username + " joined the chat."
    )

    send_user_list()


@socketio.on("broadcast_message")
def broadcast_message(data):

    sid = request.sid

    with clients_lock:

        username_key = user_sessions.get(sid)

        if not username_key:
            return

        username = clients[username_key]["username"]

    message = data.get("message", "").strip()

    if not message:
        emit("message_error", "Message cannot be empty.")
        return

    socketio.emit("chat_message", {
        "username": username,
        "message": message
    })


@socketio.on("private_message")
def private_message(data):

    sid = request.sid

    with clients_lock:

        username_key = user_sessions.get(sid)

        if not username_key:
            return

        sender = clients[username_key]["username"]

        receiver_key = data.get("receiver", "").strip().casefold()
        receiver_data = clients.get(receiver_key)

    message = data.get("message", "").strip()

    if not receiver_key or not message:

        emit("message_error", "Recipient and message cannot be empty.")
        return

    if not receiver_data:

        emit("message_error", "User not found.")
        return

    receiver_sid = receiver_data["sid"]
    receiver_name = receiver_data["username"]

    socketio.emit("private_message", {
        "username": sender,
        "message": message,
        "receiver": receiver_name
    }, to=receiver_sid)

    # Also show the private message to its sender
    if receiver_sid != sid:

        emit("private_message", {
            "username": sender,
            "message": message,
            "receiver": receiver_name
        })

    emit("system_message", "Private message sent to " + receiver_name)


@socketio.on("disconnect")
def disconnect():
    remove_client(request.sid)


if __name__ == "__main__":

    print("=" * 45)
    print("       SMART CITY WEB CHAT SERVER")
    print("=" * 45)
    print("Web server running on port 5000")
    print("Open http://127.0.0.1:5000")
    print("=" * 45)

    socketio.run(
        app,
        host="0.0.0.0",
        port=5000,
        debug=False,
        allow_unsafe_werkzeug=True
    )
