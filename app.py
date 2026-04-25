import os
import json
from datetime import date, timedelta
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, abort
from models import db, Chien, Proprietaire, Portee, DossierSante, Titre

def _get_db_url(instance_path):
    url = os.environ.get("DATABASE_URL", f"sqlite:///{os.path.join(instance_path, 'boerboel.db')}")
    # Render/Heroku fournissent postgres:// mais SQLAlchemy requiert postgresql://
    if url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql://", 1)
    return url


def create_app():
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "mbc-madagascar-boerboel-2024")
    app.config["SQLALCHEMY_DATABASE_URI"] = _get_db_url(app.instance_path)
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["UPLOAD_FOLDER"] = os.path.join(app.static_folder, "img", "chiens")

    os.makedirs(app.instance_path, exist_ok=True)
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    db.init_app(app)

    with app.app_context():
        db.create_all()

    # ── Context processor ───────────────────────────────────────────────────────
    @app.context_processor
    def inject_globals():
        return {"now": date.today(), "today": date.today()}

    # ── Filtres Jinja2 ──────────────────────────────────────────────────────────
    @app.template_filter("date_fr")
    def date_fr(d):
        if not d:
            return "—"
        mois = [
            "", "janv.", "févr.", "mars", "avr.", "mai", "juin",
            "juil.", "août", "sept.", "oct.", "nov.", "déc."
        ]
        return f"{d.day} {mois[d.month]} {d.year}"

    @app.template_filter("statut_fr")
    def statut_fr(s):
        labels = {"actif": "Actif", "decede": "Décédé", "exporte": "Exporté", "retire": "Retraité"}
        return labels.get(s, s)

    # ── Tableau de bord ─────────────────────────────────────────────────────────
    @app.route("/")
    def index():
        stats = {
            "total_chiens": Chien.query.count(),
            "males": Chien.query.filter_by(sexe="M", statut="actif").count(),
            "femelles": Chien.query.filter_by(sexe="F", statut="actif").count(),
            "eleveurs": Proprietaire.query.filter_by(est_eleveur=True, actif=True).count(),
            "membres": Proprietaire.query.filter_by(actif=True).count(),
            "portees": Portee.query.count(),
        }
        chiens_recents = Chien.query.order_by(Chien.date_enregistrement.desc()).limit(5).all()
        portees_recentes = Portee.query.order_by(Portee.date_naissance.desc()).limit(5).all()
        echeances = (
            DossierSante.query
            .filter(DossierSante.prochaine_echeance >= date.today())
            .filter(DossierSante.prochaine_echeance <= date.today() + timedelta(days=60))
            .order_by(DossierSante.prochaine_echeance)
            .limit(5).all()
        )
        return render_template(
            "index.html",
            stats=stats,
            chiens_recents=chiens_recents,
            portees_recentes=portees_recentes,
            echeances=echeances,
        )

    # ── Chiens ──────────────────────────────────────────────────────────────────
    @app.route("/chiens")
    def chiens_liste():
        q = request.args.get("q", "")
        sexe = request.args.get("sexe", "")
        statut = request.args.get("statut", "actif")
        query = Chien.query
        if q:
            query = query.filter(
                db.or_(Chien.nom.ilike(f"%{q}%"), Chien.numero_enregistrement.ilike(f"%{q}%"))
            )
        if sexe:
            query = query.filter_by(sexe=sexe)
        if statut:
            query = query.filter_by(statut=statut)
        chiens = query.order_by(Chien.nom).all()
        return render_template("dogs/liste.html", chiens=chiens, q=q, sexe=sexe, statut=statut)

    @app.route("/chiens/nouveau", methods=["GET", "POST"])
    def chien_nouveau():
        proprietaires = Proprietaire.query.filter_by(actif=True).order_by(Proprietaire.nom).all()
        males = Chien.query.filter_by(sexe="M", statut="actif").order_by(Chien.nom).all()
        femelles = Chien.query.filter_by(sexe="F", statut="actif").order_by(Chien.nom).all()
        if request.method == "POST":
            chien = Chien(
                numero_enregistrement=request.form["numero_enregistrement"].strip(),
                nom=request.form["nom"].strip(),
                date_naissance=date.fromisoformat(request.form["date_naissance"]),
                sexe=request.form["sexe"],
                couleur=request.form.get("couleur", "").strip(),
                marques=request.form.get("marques", "").strip(),
                poids_kg=float(request.form["poids_kg"]) if request.form.get("poids_kg") else None,
                numero_puce=request.form.get("numero_puce", "").strip(),
                numero_tatouage=request.form.get("numero_tatouage", "").strip(),
                statut=request.form.get("statut", "actif"),
                pere_id=int(request.form["pere_id"]) if request.form.get("pere_id") else None,
                mere_id=int(request.form["mere_id"]) if request.form.get("mere_id") else None,
                proprietaire_id=int(request.form["proprietaire_id"]) if request.form.get("proprietaire_id") else None,
                eleveur_id=int(request.form["eleveur_id"]) if request.form.get("eleveur_id") else None,
                notes=request.form.get("notes", "").strip(),
            )
            db.session.add(chien)
            db.session.commit()
            flash(f"Le chien « {chien.nom} » a été enregistré avec succès.", "success")
            return redirect(url_for("chien_detail", chien_id=chien.id))
        return render_template("dogs/form.html", chien=None, proprietaires=proprietaires, males=males, femelles=femelles)

    @app.route("/chiens/<int:chien_id>")
    def chien_detail(chien_id):
        chien = Chien.query.get_or_404(chien_id)
        return render_template("dogs/detail.html", chien=chien)

    @app.route("/chiens/<int:chien_id>/modifier", methods=["GET", "POST"])
    def chien_modifier(chien_id):
        chien = Chien.query.get_or_404(chien_id)
        proprietaires = Proprietaire.query.filter_by(actif=True).order_by(Proprietaire.nom).all()
        males = Chien.query.filter(Chien.sexe == "M", Chien.id != chien_id).order_by(Chien.nom).all()
        femelles = Chien.query.filter(Chien.sexe == "F", Chien.id != chien_id).order_by(Chien.nom).all()
        if request.method == "POST":
            chien.numero_enregistrement = request.form["numero_enregistrement"].strip()
            chien.nom = request.form["nom"].strip()
            chien.date_naissance = date.fromisoformat(request.form["date_naissance"])
            chien.sexe = request.form["sexe"]
            chien.couleur = request.form.get("couleur", "").strip()
            chien.marques = request.form.get("marques", "").strip()
            chien.poids_kg = float(request.form["poids_kg"]) if request.form.get("poids_kg") else None
            chien.numero_puce = request.form.get("numero_puce", "").strip()
            chien.numero_tatouage = request.form.get("numero_tatouage", "").strip()
            chien.statut = request.form.get("statut", "actif")
            chien.pere_id = int(request.form["pere_id"]) if request.form.get("pere_id") else None
            chien.mere_id = int(request.form["mere_id"]) if request.form.get("mere_id") else None
            chien.proprietaire_id = int(request.form["proprietaire_id"]) if request.form.get("proprietaire_id") else None
            chien.eleveur_id = int(request.form["eleveur_id"]) if request.form.get("eleveur_id") else None
            chien.notes = request.form.get("notes", "").strip()
            db.session.commit()
            flash(f"Le chien « {chien.nom} » a été mis à jour.", "success")
            return redirect(url_for("chien_detail", chien_id=chien.id))
        return render_template("dogs/form.html", chien=chien, proprietaires=proprietaires, males=males, femelles=femelles)

    @app.route("/chiens/<int:chien_id>/supprimer", methods=["POST"])
    def chien_supprimer(chien_id):
        chien = Chien.query.get_or_404(chien_id)
        nom = chien.nom
        db.session.delete(chien)
        db.session.commit()
        flash(f"Le chien « {nom} » a été supprimé.", "warning")
        return redirect(url_for("chiens_liste"))

    @app.route("/chiens/<int:chien_id>/pedigree")
    def chien_pedigree(chien_id):
        chien = Chien.query.get_or_404(chien_id)
        pedigree_data = json.dumps(chien.pedigree_dict(depth=4))
        return render_template("dogs/pedigree.html", chien=chien, pedigree_data=pedigree_data)

    # ── Santé ───────────────────────────────────────────────────────────────────
    @app.route("/chiens/<int:chien_id>/sante/nouveau", methods=["GET", "POST"])
    def sante_nouveau(chien_id):
        chien = Chien.query.get_or_404(chien_id)
        if request.method == "POST":
            acte = DossierSante(
                chien_id=chien_id,
                date=date.fromisoformat(request.form["date"]),
                type_acte=request.form["type_acte"],
                description=request.form["description"].strip(),
                resultat=request.form.get("resultat", "").strip(),
                veterinaire=request.form.get("veterinaire", "").strip(),
                prochaine_echeance=date.fromisoformat(request.form["prochaine_echeance"]) if request.form.get("prochaine_echeance") else None,
                notes=request.form.get("notes", "").strip(),
            )
            db.session.add(acte)
            db.session.commit()
            flash("Acte de santé enregistré.", "success")
            return redirect(url_for("chien_detail", chien_id=chien_id))
        return render_template("health/form.html", chien=chien, acte=None)

    @app.route("/sante/<int:acte_id>/supprimer", methods=["POST"])
    def sante_supprimer(acte_id):
        acte = DossierSante.query.get_or_404(acte_id)
        chien_id = acte.chien_id
        db.session.delete(acte)
        db.session.commit()
        flash("Acte supprimé.", "warning")
        return redirect(url_for("chien_detail", chien_id=chien_id))

    # ── Titres ──────────────────────────────────────────────────────────────────
    @app.route("/chiens/<int:chien_id>/titres/nouveau", methods=["GET", "POST"])
    def titre_nouveau(chien_id):
        chien = Chien.query.get_or_404(chien_id)
        if request.method == "POST":
            titre = Titre(
                chien_id=chien_id,
                date=date.fromisoformat(request.form["date"]),
                titre=request.form["titre"].strip(),
                evenement=request.form.get("evenement", "").strip(),
                juge=request.form.get("juge", "").strip(),
                lieu=request.form.get("lieu", "").strip(),
                organisation=request.form.get("organisation", "").strip(),
                notes=request.form.get("notes", "").strip(),
            )
            db.session.add(titre)
            db.session.commit()
            flash("Titre enregistré.", "success")
            return redirect(url_for("chien_detail", chien_id=chien_id))
        return render_template("titles/form.html", chien=chien, titre=None)

    @app.route("/titres/<int:titre_id>/supprimer", methods=["POST"])
    def titre_supprimer(titre_id):
        titre = Titre.query.get_or_404(titre_id)
        chien_id = titre.chien_id
        db.session.delete(titre)
        db.session.commit()
        flash("Titre supprimé.", "warning")
        return redirect(url_for("chien_detail", chien_id=chien_id))

    # ── Portées ─────────────────────────────────────────────────────────────────
    @app.route("/portees")
    def portees_liste():
        portees = Portee.query.order_by(Portee.date_naissance.desc()).all()
        return render_template("litters/liste.html", portees=portees)

    @app.route("/portees/nouvelle", methods=["GET", "POST"])
    def portee_nouvelle():
        males = Chien.query.filter_by(sexe="M", statut="actif").order_by(Chien.nom).all()
        femelles = Chien.query.filter_by(sexe="F", statut="actif").order_by(Chien.nom).all()
        eleveurs = Proprietaire.query.filter_by(actif=True).order_by(Proprietaire.nom).all()
        if request.method == "POST":
            portee = Portee(
                numero_portee=request.form["numero_portee"].strip(),
                date_naissance=date.fromisoformat(request.form["date_naissance"]),
                pere_id=int(request.form["pere_id"]),
                mere_id=int(request.form["mere_id"]),
                eleveur_id=int(request.form["eleveur_id"]) if request.form.get("eleveur_id") else None,
                nombre_chiots=int(request.form.get("nombre_chiots", 0)),
                nombre_males=int(request.form.get("nombre_males", 0)),
                nombre_femelles=int(request.form.get("nombre_femelles", 0)),
                nombre_survivants=int(request.form.get("nombre_survivants", 0)),
                notes=request.form.get("notes", "").strip(),
            )
            db.session.add(portee)
            db.session.commit()
            flash(f"Portée « {portee.numero_portee} » enregistrée.", "success")
            return redirect(url_for("portee_detail", portee_id=portee.id))
        return render_template("litters/form.html", portee=None, males=males, femelles=femelles, eleveurs=eleveurs)

    @app.route("/portees/<int:portee_id>")
    def portee_detail(portee_id):
        portee = Portee.query.get_or_404(portee_id)
        return render_template("litters/detail.html", portee=portee)

    @app.route("/portees/<int:portee_id>/modifier", methods=["GET", "POST"])
    def portee_modifier(portee_id):
        portee = Portee.query.get_or_404(portee_id)
        males = Chien.query.filter_by(sexe="M", statut="actif").order_by(Chien.nom).all()
        femelles = Chien.query.filter_by(sexe="F", statut="actif").order_by(Chien.nom).all()
        eleveurs = Proprietaire.query.filter_by(actif=True).order_by(Proprietaire.nom).all()
        if request.method == "POST":
            portee.numero_portee = request.form["numero_portee"].strip()
            portee.date_naissance = date.fromisoformat(request.form["date_naissance"])
            portee.pere_id = int(request.form["pere_id"])
            portee.mere_id = int(request.form["mere_id"])
            portee.eleveur_id = int(request.form["eleveur_id"]) if request.form.get("eleveur_id") else None
            portee.nombre_chiots = int(request.form.get("nombre_chiots", 0))
            portee.nombre_males = int(request.form.get("nombre_males", 0))
            portee.nombre_femelles = int(request.form.get("nombre_femelles", 0))
            portee.nombre_survivants = int(request.form.get("nombre_survivants", 0))
            portee.notes = request.form.get("notes", "").strip()
            db.session.commit()
            flash(f"Portée mise à jour.", "success")
            return redirect(url_for("portee_detail", portee_id=portee.id))
        return render_template("litters/form.html", portee=portee, males=males, femelles=femelles, eleveurs=eleveurs)

    # ── Propriétaires / Membres ─────────────────────────────────────────────────
    @app.route("/membres")
    def membres_liste():
        q = request.args.get("q", "")
        eleveur = request.args.get("eleveur", "")
        query = Proprietaire.query.filter_by(actif=True)
        if q:
            query = query.filter(
                db.or_(
                    Proprietaire.nom.ilike(f"%{q}%"),
                    Proprietaire.prenom.ilike(f"%{q}%"),
                    Proprietaire.numero_membre.ilike(f"%{q}%"),
                )
            )
        if eleveur == "1":
            query = query.filter_by(est_eleveur=True)
        membres = query.order_by(Proprietaire.nom).all()
        return render_template("owners/liste.html", membres=membres, q=q, eleveur=eleveur)

    @app.route("/membres/nouveau", methods=["GET", "POST"])
    def membre_nouveau():
        if request.method == "POST":
            membre = Proprietaire(
                numero_membre=request.form["numero_membre"].strip(),
                nom=request.form["nom"].strip().upper(),
                prenom=request.form["prenom"].strip(),
                email=request.form.get("email", "").strip(),
                telephone=request.form.get("telephone", "").strip(),
                adresse=request.form.get("adresse", "").strip(),
                ville=request.form.get("ville", "").strip(),
                region=request.form.get("region", "").strip(),
                est_eleveur=bool(request.form.get("est_eleveur")),
                date_adhesion=date.fromisoformat(request.form["date_adhesion"]) if request.form.get("date_adhesion") else date.today(),
                notes=request.form.get("notes", "").strip(),
            )
            db.session.add(membre)
            db.session.commit()
            flash(f"Membre « {membre.nom_complet} » enregistré.", "success")
            return redirect(url_for("membre_detail", membre_id=membre.id))
        return render_template("owners/form.html", membre=None)

    @app.route("/membres/<int:membre_id>")
    def membre_detail(membre_id):
        membre = Proprietaire.query.get_or_404(membre_id)
        return render_template("owners/detail.html", membre=membre)

    @app.route("/membres/<int:membre_id>/modifier", methods=["GET", "POST"])
    def membre_modifier(membre_id):
        membre = Proprietaire.query.get_or_404(membre_id)
        if request.method == "POST":
            membre.numero_membre = request.form["numero_membre"].strip()
            membre.nom = request.form["nom"].strip().upper()
            membre.prenom = request.form["prenom"].strip()
            membre.email = request.form.get("email", "").strip()
            membre.telephone = request.form.get("telephone", "").strip()
            membre.adresse = request.form.get("adresse", "").strip()
            membre.ville = request.form.get("ville", "").strip()
            membre.region = request.form.get("region", "").strip()
            membre.est_eleveur = bool(request.form.get("est_eleveur"))
            membre.notes = request.form.get("notes", "").strip()
            db.session.commit()
            flash(f"Membre mis à jour.", "success")
            return redirect(url_for("membre_detail", membre_id=membre.id))
        return render_template("owners/form.html", membre=membre)

    # ── API JSON (pedigree) ─────────────────────────────────────────────────────
    @app.route("/api/chiens/<int:chien_id>/pedigree")
    def api_pedigree(chien_id):
        chien = Chien.query.get_or_404(chien_id)
        return jsonify(chien.pedigree_dict(depth=4))

    return app


app = create_app()

if __name__ == "__main__":
    debug = os.environ.get("FLASK_ENV") != "production"
    app.run(debug=debug, port=int(os.environ.get("PORT", 5000)))
