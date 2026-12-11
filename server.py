
import socket
import threading

HOST = "0.0.0.0"
PORT = 5001

# Stores connected clients
# Format: username_key -> {"socket": socket, "username": username}
clients = {}

clients_lock = threading.Lock()
send_lock = threading.Lock()


def send_message(client_socket, message):
    try:
        with send_lock:
            client_socket.sendall(
                (message + "\n").encode("utf-8")
            )
        return True

    except (OSError, ConnectionError):
        return False


def broadcast(message):
    with clients_lock:
        connected_clients = [
            data["socket"] for data in clients.values()
        ]

    for client_socket in connected_clients:
        if not send_message(client_socket, message):
            print("Warning: Could not send message to a client.")


def remove_client(client_socket, username_key):

    username = None

    with clients_lock:

        if username_key and username_key in clients:

            if clients[username_key]["socket"] is client_socket:
                username = clients[username_key]["username"]
                del clients[username_key]

    if username:
        print(username, "disconnected")
        broadcast("[SERVER] " + username + " left the chat.")


def handle_client(client_socket, address):

    username = None
    username_key = None

    try:

        reader = client_socket.makefile(
            "r",
            encoding="utf-8"
        )

        # Ask client for username
        if not send_message(client_socket, "Enter username:"):
            return

        username = reader.readline().strip()

        if not username:
            send_message(
                client_socket,
                "ERROR Username cannot be empty."
            )
            return

        # Validate username
        if len(username) > 20 or not all(
            character.isalnum() or character in "_-"
            for character in username
        ):
            send_message(
                client_socket,
                "ERROR Use letters, numbers, _ or -. Maximum 20 characters."
            )
            return

        username_key = username.casefold()

        # Check for duplicate username
        with clients_lock:

            if username_key in clients:
                duplicate = True

            else:
                clients[username_key] = {
                    "socket": client_socket,
                    "username": username
                }
                duplicate = False

        if duplicate:
            send_message(
                client_socket,
                "ERROR Username already exists."
            )
            return

        # Registration successful
        send_message(
            client_socket,
            "OK Welcome " + username
        )

        print(username, "connected from", address)

        broadcast(
            "[SERVER] " + username + " joined the chat."
        )

        # Receive client messages
        while True:

            message = reader.readline()

            # Empty result means client disconnected
            if not message:
                break

            message = message.strip()

            if not message:
                continue

            # Broadcast message
            if message.startswith("ALL "):

                text = message[4:].strip()

                if text:
                    broadcast(
                        "[ALL] " + username + ": " + text
                    )

                else:
                    send_message(
                        client_socket,
                        "[SERVER] Message cannot be empty."
                    )

            # Private message
            elif message.startswith("DM "):

                parts = message.split(" ", 2)

                if len(parts) < 3 or not parts[2].strip():

                    send_message(
                        client_socket,
                        "[SERVER] Usage: DM username message"
                    )
                    continue

                receiver = parts[1]
                private_message = parts[2].strip()

                with clients_lock:

                    receiver_data = clients.get(
                        receiver.casefold()
                    )

                if receiver_data:

                    receiver_socket = receiver_data["socket"]

                    if send_message(
                        receiver_socket,
                        "[PRIVATE] " + username + ": " + private_message
                    ):

                        send_message(
                            client_socket,
                            "[SERVER] Private message sent to "
                            + receiver_data["username"]
                        )

                    else:
                        send_message(
                            client_socket,
                            "[SERVER] Could not deliver the message."
                        )

                else:
                    send_message(
                        client_socket,
                        "[SERVER] User not found."
                    )

            # Online users
            elif message == "LIST":

                with clients_lock:

                    usernames = [
                        data["username"]
                        for data in clients.values()
                    ]

                send_message(
                    client_socket,
                    "[SERVER] Online users: "
                    + ", ".join(usernames)
                )

            # Disconnect client
            elif message == "QUIT":
                break

            # Invalid command
            else:

                send_message(
                    client_socket,
                    "[SERVER] Invalid command. "
                    "Use ALL, DM, LIST or QUIT."
                )

    except (OSError, ConnectionError) as error:

        print("Connection error with", address, ":", error)

    except Exception as error:

        print("Client error:", error)

    finally:

        remove_client(client_socket, username_key)

        try:
            client_socket.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass

        try:
            client_socket.close()
        except OSError:
            pass


def start_server():

    server = socket.socket(
        socket.AF_INET,
        socket.SOCK_STREAM
    )

    server.setsockopt(
        socket.SOL_SOCKET,
        socket.SO_REUSEADDR,
        1
    )

    server.bind((HOST, PORT))
    server.listen(10)

    print("\n" + "=" * 45)
    print("       SMART CITY CHAT SERVER")
    print("=" * 45)
    print("Server started successfully.")
    print("IP listening address:", HOST)
    print("Port:", PORT)
    print("Waiting for clients...")
    print("=" * 45)

    try:

        while True:

            client_socket, address = server.accept()

            client_thread = threading.Thread(
                target=handle_client,
                args=(client_socket, address),
                daemon=True
            )

            client_thread.start()

    except KeyboardInterrupt:

        print("\nServer shutting down.")

    finally:

        with clients_lock:
            connected_clients = [
                data["socket"] for data in clients.values()
            ]
            clients.clear()

        for client_socket in connected_clients:

            try:
                client_socket.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass

            try:
                client_socket.close()
            except OSError:
                pass

        server.close()


if __name__ == "__main__":
    start_server()
