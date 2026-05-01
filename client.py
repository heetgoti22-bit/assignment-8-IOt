import socket

HOST = "127.0.0.1"
PORT = 5050

Q1 = "What is the average moisture inside our kitchen fridges in the past hours, week and month?"
Q2 = "What is the average water consumption per cycle across our smart dishwashers in the past hour, week and month?"
Q3 = "Which house consumed more electricity in the past 24 hours, and by how much?"

SUPPORTED_QUERIES = [Q1, Q2, Q3]


def main():
    print("Supported queries:")
    for i, q in enumerate(SUPPORTED_QUERIES, start=1):
        print(f"{i}. {q}")

    query = input("\nEnter your query exactly as shown above:\n").strip()

    if query not in SUPPORTED_QUERIES:
        print("Sorry, this query cannot be processed. Please try one of the supported queries.")
        return

    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as client_socket:
            client_socket.connect((HOST, PORT))
            client_socket.sendall(query.encode())

            response = client_socket.recv(4096).decode()

        print("\nServer Response:")
        print(response)

    except ConnectionRefusedError:
        print("Could not connect to the server. Make sure server.py is running first.")
    except Exception as e:
        print(f"Client error: {e}")


if __name__ == "__main__":
    main()