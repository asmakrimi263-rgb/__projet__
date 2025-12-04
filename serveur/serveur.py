# server/serveur.py
import socket
import threading
import json
import argparse
import sys
from gestionnaire import GestionnaireTaches

HOST = "0.0.0.0"

def make_response_ok(data=None, message="ok"):
    return json.dumps({"status":"ok", "data": data, "message": message}, ensure_ascii=False)

def make_response_err(msg):
    return json.dumps({"status":"error", "message": msg}, ensure_ascii=False)

def process_request(obj, gestionnaire: GestionnaireTaches):
    if not isinstance(obj, dict) or "action" not in obj:
        return make_response_err("invalid request")
    a = obj["action"].lower()
    try:
        if a == "add":
            titre = obj.get("titre","")
            description = obj.get("description","")
            auteur = obj.get("auteur","")
            t = gestionnaire.ajouter_tache(titre, description, auteur)
            return make_response_ok(t.to_dict(), "task added")
        elif a == "list":
            return make_response_ok(gestionnaire.lister_taches())
        elif a == "del":
            id_ = int(obj.get("id", -1))
            ok = gestionnaire.supprimer_tache(id_)
            if ok: return make_response_ok(None, "deleted")
            return make_response_err("id not found")
        elif a in ("stat","status","change_status"):
            id_ = int(obj.get("id", -1))
            statut = obj.get("statut", "").upper()
            if statut not in ("TODO","DOING","DONE"):
                return make_response_err("invalid statut")
            ok = gestionnaire.changer_statut(id_, statut)
            if ok: return make_response_ok(None, "status changed")
            return make_response_err("id not found")
        elif a == "get":
            id_ = int(obj.get("id", -1))
            t = gestionnaire.trouver_tache(id_)
            if t: return make_response_ok(t)
            return make_response_err("id not found")
        else:
            return make_response_err("unknown action")
    except Exception as e:
        return make_response_err(str(e))

def handle_client(conn, addr, gestionnaire: GestionnaireTaches):
    with conn:
        conn_file = conn.makefile(mode="rw", encoding="utf-8", newline="\n")
        while True:
            line = conn_file.readline()
            if not line:
                break
            line = line.strip()
            if not line:
                continue
            # accept JSON per line
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                # support legacy text protocol quick parse: ACTION;... 
                parts = line.split(";", 3)
                action = parts[0].lower()
                if action == "add":
                    _, titre, description, auteur = (parts + [""]*4)[:4]
                    obj = {"action":"add","titre":titre,"description":description,"auteur":auteur}
                elif action == "list":
                    obj = {"action":"list"}
                elif action == "del":
                    obj = {"action":"del","id": int(parts[1]) if len(parts)>1 and parts[1].isdigit() else -1}
                elif action == "stat":
                    obj = {"action":"stat","id": int(parts[1]) if len(parts)>1 and parts[1].isdigit() else -1, "statut": parts[2] if len(parts)>2 else ""}
                else:
                    resp = make_response_err("invalid request format")
                    conn_file.write(resp + "\n")
                    conn_file.flush()
                    continue
            resp = process_request(obj, gestionnaire)
            conn_file.write(resp + "\n")
            conn_file.flush()

def run_server(port, persistence):
    g = GestionnaireTaches()
    if persistence:
        g.charger(persistence)
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind((HOST, port))
    srv.listen(8)
    print(f"Server listening on {HOST}:{port}", file=sys.stderr)
    try:
        while True:
            conn, addr = srv.accept()
            t = threading.Thread(target=handle_client, args=(conn, addr, g), daemon=True)
            t.start()
    except KeyboardInterrupt:
        print("Shutting down...", file=sys.stderr)
        if persistence:
            g.sauvegarder(persistence)
        srv.close()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Tâches TCP server (JSON per-line)")
    parser.add_argument("--port", type=int, default=5000)
    parser.add_argument("--persistence", type=str, default="tasks.json")
    args = parser.parse_args()
    run_server(args.port, args.persistence)
