from datetime import date
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class Proprietaire(db.Model):
    __tablename__ = "proprietaires"

    id = db.Column(db.Integer, primary_key=True)
    numero_membre = db.Column(db.String(20), unique=True, nullable=False)
    nom = db.Column(db.String(100), nullable=False)
    prenom = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150))
    telephone = db.Column(db.String(30))
    adresse = db.Column(db.String(255))
    ville = db.Column(db.String(100))
    region = db.Column(db.String(100))
    est_eleveur = db.Column(db.Boolean, default=False)
    date_adhesion = db.Column(db.Date, default=date.today)
    actif = db.Column(db.Boolean, default=True)
    notes = db.Column(db.Text)

    chiens_proprietaire = db.relationship(
        "Chien", foreign_keys="Chien.proprietaire_id", back_populates="proprietaire"
    )
    chiens_eleveur = db.relationship(
        "Chien", foreign_keys="Chien.eleveur_id", back_populates="eleveur"
    )
    portees = db.relationship("Portee", back_populates="eleveur")

    @property
    def nom_complet(self):
        return f"{self.prenom} {self.nom}"

    def __repr__(self):
        return f"<Proprietaire {self.nom_complet}>"


class Chien(db.Model):
    __tablename__ = "chiens"

    id = db.Column(db.Integer, primary_key=True)
    numero_enregistrement = db.Column(db.String(30), unique=True, nullable=False)
    nom = db.Column(db.String(150), nullable=False)
    date_naissance = db.Column(db.Date, nullable=False)
    sexe = db.Column(db.String(1), nullable=False)  # M / F
    couleur = db.Column(db.String(100))
    marques = db.Column(db.String(200))
    poids_kg = db.Column(db.Float)
    numero_puce = db.Column(db.String(50))
    numero_tatouage = db.Column(db.String(50))
    statut = db.Column(db.String(30), default="actif")
    # actif, decede, exporte, retire

    pere_id = db.Column(db.Integer, db.ForeignKey("chiens.id"), nullable=True)
    mere_id = db.Column(db.Integer, db.ForeignKey("chiens.id"), nullable=True)
    portee_id = db.Column(db.Integer, db.ForeignKey("portees.id"), nullable=True)
    proprietaire_id = db.Column(db.Integer, db.ForeignKey("proprietaires.id"), nullable=True)
    eleveur_id = db.Column(db.Integer, db.ForeignKey("proprietaires.id"), nullable=True)

    photo = db.Column(db.String(255))
    notes = db.Column(db.Text)
    date_enregistrement = db.Column(db.Date, default=date.today)

    # Relations self-referential pour le pedigree
    pere = db.relationship("Chien", foreign_keys=[pere_id], remote_side="Chien.id", backref="fils_pere")
    mere = db.relationship("Chien", foreign_keys=[mere_id], remote_side="Chien.id", backref="fils_mere")

    portee = db.relationship("Portee", foreign_keys=[portee_id], back_populates="chiots")
    proprietaire = db.relationship("Proprietaire", foreign_keys=[proprietaire_id], back_populates="chiens_proprietaire")
    eleveur = db.relationship("Proprietaire", foreign_keys=[eleveur_id], back_populates="chiens_eleveur")

    dossiers_sante = db.relationship("DossierSante", back_populates="chien", cascade="all, delete-orphan")
    titres = db.relationship("Titre", back_populates="chien", cascade="all, delete-orphan")

    @property
    def age(self):
        today = date.today()
        delta = today - self.date_naissance
        annees = delta.days // 365
        mois = (delta.days % 365) // 30
        if annees > 0:
            return f"{annees} an{'s' if annees > 1 else ''} {mois} mois"
        return f"{mois} mois"

    @property
    def sexe_libelle(self):
        return "Mâle" if self.sexe == "M" else "Femelle"

    @property
    def statut_badge(self):
        badges = {
            "actif": "success",
            "decede": "secondary",
            "exporte": "info",
            "retire": "warning",
        }
        return badges.get(self.statut, "secondary")

    def pedigree_dict(self, depth=3):
        """Retourne le pedigree sous forme de dictionnaire pour visualisation."""
        if depth == 0:
            return None
        data = {
            "id": self.id,
            "nom": self.nom,
            "numero": self.numero_enregistrement,
            "sexe": self.sexe,
            "date_naissance": self.date_naissance.isoformat() if self.date_naissance else None,
            "couleur": self.couleur,
            "pere": self.pere.pedigree_dict(depth - 1) if self.pere else None,
            "mere": self.mere.pedigree_dict(depth - 1) if self.mere else None,
        }
        return data

    def __repr__(self):
        return f"<Chien {self.nom} ({self.numero_enregistrement})>"


class Portee(db.Model):
    __tablename__ = "portees"

    id = db.Column(db.Integer, primary_key=True)
    numero_portee = db.Column(db.String(30), unique=True, nullable=False)
    date_naissance = db.Column(db.Date, nullable=False)
    pere_id = db.Column(db.Integer, db.ForeignKey("chiens.id"), nullable=False)
    mere_id = db.Column(db.Integer, db.ForeignKey("chiens.id"), nullable=False)
    eleveur_id = db.Column(db.Integer, db.ForeignKey("proprietaires.id"), nullable=True)
    nombre_chiots = db.Column(db.Integer, default=0)
    nombre_males = db.Column(db.Integer, default=0)
    nombre_femelles = db.Column(db.Integer, default=0)
    nombre_survivants = db.Column(db.Integer, default=0)
    notes = db.Column(db.Text)

    pere = db.relationship("Chien", foreign_keys=[pere_id], lazy="select")
    mere = db.relationship("Chien", foreign_keys=[mere_id], lazy="select")
    eleveur = db.relationship("Proprietaire", foreign_keys=[eleveur_id], back_populates="portees")
    chiots = db.relationship("Chien", foreign_keys="[Chien.portee_id]", back_populates="portee")

    def __repr__(self):
        return f"<Portee {self.numero_portee}>"


class DossierSante(db.Model):
    __tablename__ = "dossiers_sante"

    id = db.Column(db.Integer, primary_key=True)
    chien_id = db.Column(db.Integer, db.ForeignKey("chiens.id"), nullable=False)
    date = db.Column(db.Date, nullable=False)
    type_acte = db.Column(db.String(50), nullable=False)
    # vaccination, test_genetique, examen, traitement, radiographie
    description = db.Column(db.String(255), nullable=False)
    resultat = db.Column(db.String(255))
    veterinaire = db.Column(db.String(150))
    prochaine_echeance = db.Column(db.Date)
    notes = db.Column(db.Text)

    chien = db.relationship("Chien", back_populates="dossiers_sante")

    @property
    def type_badge(self):
        badges = {
            "vaccination": "success",
            "test_genetique": "primary",
            "examen": "info",
            "traitement": "warning",
            "radiographie": "secondary",
        }
        return badges.get(self.type_acte, "secondary")

    @property
    def type_libelle(self):
        libelles = {
            "vaccination": "Vaccination",
            "test_genetique": "Test génétique",
            "examen": "Examen vétérinaire",
            "traitement": "Traitement",
            "radiographie": "Radiographie",
        }
        return libelles.get(self.type_acte, self.type_acte)

    def __repr__(self):
        return f"<DossierSante {self.chien_id} - {self.date}>"


class Titre(db.Model):
    __tablename__ = "titres"

    id = db.Column(db.Integer, primary_key=True)
    chien_id = db.Column(db.Integer, db.ForeignKey("chiens.id"), nullable=False)
    date = db.Column(db.Date, nullable=False)
    titre = db.Column(db.String(150), nullable=False)
    evenement = db.Column(db.String(200))
    juge = db.Column(db.String(150))
    lieu = db.Column(db.String(150))
    organisation = db.Column(db.String(150))
    notes = db.Column(db.Text)

    chien = db.relationship("Chien", back_populates="titres")

    def __repr__(self):
        return f"<Titre {self.titre} - {self.chien_id}>"
