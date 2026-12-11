
import socket
import threading

HOST = "192.168.0.105"
PORT = 5001

disconnected = threading.Event()
closing = threading.Event()
output_lock = threading.Lock()


def safe_print(message):
    with output_lock:
        print(message, flush=True)


def receive_messages(client, reader):

    while not closing.is_set():

        try:
            message = reader.readline()

            if not message:

                if not closing.is_set():
                    safe_print("\n[INFO] Server disconnected.")

                disconnected.set()
                break

            safe_print("\n" + message.strip())

        except (OSError, ConnectionError, ValueError):

            if not closing.is_set():
                safe_print("\n[INFO] Connection lost.")

            disconnected.set()
            break


def show_menu():

    print("\n" + "=" * 45)
    print("       SMART CITY CHAT APPLICATION")
    print("=" * 45)
    print("1. Send Message to Everyone")
    print("2. Send Private Message")
    print("3. View Online Users")
    print("4. Exit Chat")
    print("=" * 45)


def start_client():

    client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

    reader = None
    receiver_thread = None

    try:

        client.connect((HOST, PORT))

        reader = client.makefile("r", encoding="utf-8")

        print("\nConnected to Smart City Chat Server!")

        # Receive username prompt
        prompt = reader.readline()

        if not prompt:
            print("Server disconnected.")
            return

        print(prompt.strip(), end=" ", flush=True)

        username = input().strip()

        client.sendall((username + "\n").encode("utf-8"))

        # Check username registration
        response = reader.readline()

        if not response:
            print("Server disconnected.")
            return

        print(response.strip())

        if response.startswith("ERROR"):
            return

        if not response.startswith("OK"):
            print("Unexpected server response.")
            return

        # Start non-daemon receiver thread
        receiver_thread = threading.Thread(
            target=receive_messages,
            args=(client, reader)
        )

        receiver_thread.start()

        # Main menu
        while not disconnected.is_set():

            show_menu()

            choice = input("Select an option (1-4): ").strip()

            if disconnected.is_set():
                break

            if choice == "1":

                message = input("Enter your message: ").strip()

                if message:
                    client.sendall(
                        ("ALL " + message + "\n").encode("utf-8")
                    )
                else:
                    print("Message cannot be empty.")

            elif choice == "2":

                recipient = input(
                    "Enter recipient username: "
                ).strip()

                message = input(
                    "Enter your private message: "
                ).strip()

                if recipient and message:

                    command = "DM " + recipient + " " + message + "\n"

                    client.sendall(command.encode("utf-8"))

                else:
                    print("Username and message cannot be empty.")

            elif choice == "3":

                client.sendall("LIST\n".encode("utf-8"))

            elif choice == "4":

                closing.set()

                client.sendall("QUIT\n".encode("utf-8"))

                print("You have left the chat.")
                break

            else:

                print("Invalid option! Select 1, 2, 3 or 4.")

    except ConnectionRefusedError:

        print("Error: Server is not running or IP address is incorrect.")

    except (OSError, ConnectionError) as error:

        print("Connection error:", error)

    except KeyboardInterrupt:

        print("\nClient stopped.")

    finally:

        closing.set()

        # Shutdown socket to wake the receiver thread
        try:
            client.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass

        # Wait for receiver thread to finish
        if receiver_thread and receiver_thread.is_alive():
            receiver_thread.join(timeout=3)

        if reader:
            try:
                reader.close()
            except OSError:
                pass

        client.close()


if __name__ == "__main__":
    start_client()
