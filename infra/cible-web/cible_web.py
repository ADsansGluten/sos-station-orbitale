# cible_web.py - CIBLE D'ENTRAINEMENT VOLONTAIREMENT VULNERABLE (CTF « SOS Station Orbitale »)
# A executer UNIQUEMENT sur le reseau isole du CTF. Ne jamais exposer sur Internet.
import sqlite3

from flask import Flask, make_response, request

app = Flask(__name__)

FLAG_PANEL = "FLAG{cookie_technicien}"
FLAG_SQLI = "FLAG{console_ouverte}"
FLAG_IDOR = "FLAG{archive_voisine}"


@app.route("/")
def home():
    # Indice cache dans le code source de la page
    return ("<!-- Maintenance : acces technicien reserve. Voir /robots.txt -->"
            "<h1>Panneau de maintenance - Station orbitale</h1><p>Systemes nominaux.</p>"
            "<p><a href='/amarrage'>Console d'amarrage</a> | <a href='/archives?doc=1'>Archives</a></p>")


@app.route("/robots.txt")
def robots():
    return "User-agent: *\nDisallow: /console-secours\n", 200, {"Content-Type": "text/plain"}


@app.route("/console-secours")
def console():
    if request.cookies.get("acces") == "technicien":
        return f"<h1>Console de secours</h1><p>{FLAG_PANEL}</p>"
    return make_response("<h1>403</h1><p>Badge requis : cookie 'acces'.</p>", 403)


@app.route("/amarrage", methods=["GET", "POST"])
def amarrage():
    if request.method == "GET":
        return ("<h1>Console d'amarrage</h1>"
                "<form method=post>"
                "<input name=user placeholder=identifiant> "
                "<input name=pwd placeholder=code type=password> "
                "<button>Connexion</button></form>")
    user = request.form.get("user", "")
    pwd = request.form.get("pwd", "")
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE techniciens(user TEXT, pwd TEXT)")
    db.execute("INSERT INTO techniciens VALUES('cmdt', 'x7#rare!code')")
    # Requete VOLONTAIREMENT vulnerable (concatenation) - demonstration pedagogique.
    # Version sure a montrer en correction :
    #   db.execute("SELECT user FROM techniciens WHERE user=? AND pwd=?", (user, pwd))
    q = "SELECT user FROM techniciens WHERE user='%s' AND pwd='%s'" % (user, pwd)
    try:
        row = db.execute(q).fetchone()
    except Exception as e:
        return f"Erreur SQL : {e}"
    if row:
        return f"<h1>Amarrage autorise</h1><p>{FLAG_SQLI}</p>"
    return "<p>Identifiants invalides.</p>"


ARCHIVES = {1: "Rapport de routine", 2: "Rapport de routine", 7: FLAG_IDOR}


@app.route("/archives")
def archives():
    try:
        doc = int(request.args.get("doc", "1"))
    except ValueError:
        return "doc invalide"
    return f"<h1>Archive {doc}</h1><p>{ARCHIVES.get(doc, '(vide)')}</p>"


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
