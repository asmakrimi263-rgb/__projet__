# client/client_cli.py
import socket
import argparse
import json
import sys

def send_and_recv(host, port, obj, timeout=5):
    msg = json.dumps(obj, ensure_ascii=False) + "\n"
    with socket.create_connection((host, port), timeout=timeout) as s:
        s.sendall(msg.encode("utf-8"))
        # receive one line response
        data = b""
        while True:
            chunk = s.recv(4096)
            if not chunk:
                break
            data += chunk
            if b"\n" in chunk:
                break
    try:
        line = data.decode("utf-8").splitlines()[0]
        return json.loads(line)
    except Exception:
        return {"status":"error","message":"invalid response"}

def pretty_list(taches):
    if not taches:
        print("No tasks.")
        return
    print(f"{'ID':>3}  {'TITRE':30} {'STAT':6} {'AUTEUR':15}")
    print("-"*60)
    for t in taches:
        print(f"{t['id']:>3}  {t['titre'][:30]:30} {t['statut']:6} {t.get('auteur','')[:15]:15}")

def interactive(host, port):
    while True:
        print("\nMenu: 1:Add  2:List  3:Delete  4:Change status  0:Quit")
        choice = input("Choice: ").strip()
        if choice == "0":
            break
        if choice == "1":
            titre = input("Titre: ").strip()
            description = input("Description: ").strip()
            auteur = input("Auteur: ").strip()
            resp = send_and_recv(host, port, {"action":"add","titre":titre,"description":description,"auteur":auteur})
            print(resp.get("message") or resp)
        elif choice == "2":
            resp = send_and_recv(host, port, {"action":"list"})
            if resp.get("status")=="ok":
                pretty_list(resp.get("data",[]))
            else:
                print(resp.get("message"))
        elif choice == "3":
            id_ = input("ID to delete: ").strip()
            if not id_.isdigit():
                print("invalid id")
                continue
            resp = send_and_recv(host, port, {"action":"del","id":int(id_)})
            print(resp.get("message") or resp)
        elif choice == "4":
            id_ = input("ID: ").strip()
            statut = input("New statut (TODO/DOING/DONE): ").strip().upper()
            if not id_.isdigit() or statut not in ("TODO","DOING","DONE"):
                print("invalid input")
                continue
            resp = send_and_recv(host, port, {"action":"stat","id":int(id_),"statut":statut})
            print(resp.get("message") or resp)
        else:
            print("unknown")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=5000)
    args = parser.parse_args()
    try:
        interactive(args.host, args.port)
    except KeyboardInterrupt:
        print("\nbye")
        sys.exit(0)
