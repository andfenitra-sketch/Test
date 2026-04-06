"""
Données de démonstration — Madagascar Boerboel Club
Exécuter : python seed.py
"""
from datetime import date
from app import create_app
from models import db, Proprietaire, Chien, Portee, DossierSante, Titre


def seed():
    app = create_app()
    with app.app_context():
        db.drop_all()
        db.create_all()

        # ── Membres / Éleveurs ─────────────────────────────────────────────
        membres = [
            Proprietaire(
                numero_membre="MBC-2020-001",
                nom="RAKOTO", prenom="Jean-Pierre",
                email="jprakoto@mail.mg", telephone="+261 34 00 111 22",
                adresse="Lot IVP 23", ville="Antananarivo", region="Analamanga",
                est_eleveur=True, date_adhesion=date(2020, 3, 15),
            ),
            Proprietaire(
                numero_membre="MBC-2020-002",
                nom="RABE", prenom="Voahangy",
                email="vrabe@mail.mg", telephone="+261 33 55 222 33",
                adresse="Cité Ampefiloha", ville="Antananarivo", region="Analamanga",
                est_eleveur=True, date_adhesion=date(2020, 6, 1),
            ),
            Proprietaire(
                numero_membre="MBC-2021-003",
                nom="RASOA", prenom="Hery",
                telephone="+261 32 44 333 44",
                ville="Toamasina", region="Atsinanana",
                est_eleveur=False, date_adhesion=date(2021, 1, 20),
            ),
            Proprietaire(
                numero_membre="MBC-2022-004",
                nom="RANDRIA", prenom="Lalao",
                email="lalao.r@mail.mg", telephone="+261 34 77 444 55",
                ville="Fianarantsoa", region="Haute Matsiatra",
                est_eleveur=True, date_adhesion=date(2022, 4, 5),
            ),
            Proprietaire(
                numero_membre="MBC-2023-005",
                nom="ANDRIAMANANA", prenom="Tojo",
                email="tojo.a@mail.mg", telephone="+261 33 11 555 66",
                ville="Antananarivo", region="Analamanga",
                est_eleveur=False, date_adhesion=date(2023, 9, 12),
            ),
        ]
        for m in membres:
            db.session.add(m)
        db.session.flush()

        jp, voa, hery, lalao, tojo = membres

        # ── Chiens fondateurs (sans parents connus) ───────────────────────
        zeus = Chien(
            numero_enregistrement="MBC-2018-M-001",
            nom="ZEUS DU CAP VERT",
            date_naissance=date(2017, 5, 12),
            sexe="M",
            couleur="Fauve bringé",
            marques="Masque noir",
            poids_kg=65.0,
            numero_puce="985141002345678",
            statut="actif",
            proprietaire_id=jp.id,
            eleveur_id=jp.id,
        )
        hera = Chien(
            numero_enregistrement="MBC-2018-F-002",
            nom="HÉRA DE LA SAVANE ROUGE",
            date_naissance=date(2017, 8, 3),
            sexe="F",
            couleur="Fauve",
            poids_kg=48.5,
            numero_puce="985141002345679",
            statut="actif",
            proprietaire_id=voa.id,
            eleveur_id=voa.id,
        )
        titan = Chien(
            numero_enregistrement="MBC-2019-M-003",
            nom="TITAN DU SOLEIL LEVANT",
            date_naissance=date(2018, 11, 20),
            sexe="M",
            couleur="Roux bringé",
            marques="Masque noir, taches blanches pattes",
            poids_kg=68.0,
            numero_puce="985141002345680",
            statut="actif",
            proprietaire_id=lalao.id,
            eleveur_id=lalao.id,
        )
        sheba = Chien(
            numero_enregistrement="MBC-2019-F-004",
            nom="SHEBA DES HAUTES TERRES",
            date_naissance=date(2018, 7, 14),
            sexe="F",
            couleur="Fauve bringé",
            poids_kg=50.0,
            numero_puce="985141002345681",
            statut="actif",
            proprietaire_id=jp.id,
            eleveur_id=jp.id,
        )

        for c in [zeus, hera, titan, sheba]:
            db.session.add(c)
        db.session.flush()

        # ── Portée 1 : Zeus × Héra ────────────────────────────────────────
        portee1 = Portee(
            numero_portee="MBC-P-2020-001",
            date_naissance=date(2020, 2, 10),
            pere_id=zeus.id,
            mere_id=hera.id,
            eleveur_id=voa.id,
            nombre_chiots=7,
            nombre_males=4,
            nombre_femelles=3,
            nombre_survivants=7,
            notes="Belle portée, tous les chiots en bonne santé.",
        )
        db.session.add(portee1)
        db.session.flush()

        simba = Chien(
            numero_enregistrement="MBC-2020-M-005",
            nom="SIMBA DE MADAGASCAR",
            date_naissance=date(2020, 2, 10),
            sexe="M",
            couleur="Fauve",
            marques="Masque noir",
            poids_kg=58.0,
            numero_puce="985141002345682",
            statut="actif",
            pere_id=zeus.id,
            mere_id=hera.id,
            portee_id=portee1.id,
            proprietaire_id=hery.id,
            eleveur_id=voa.id,
        )
        nala = Chien(
            numero_enregistrement="MBC-2020-F-006",
            nom="NALA DE MADAGASCAR",
            date_naissance=date(2020, 2, 10),
            sexe="F",
            couleur="Fauve bringé",
            poids_kg=44.0,
            numero_puce="985141002345683",
            statut="actif",
            pere_id=zeus.id,
            mere_id=hera.id,
            portee_id=portee1.id,
            proprietaire_id=tojo.id,
            eleveur_id=voa.id,
        )

        for c in [simba, nala]:
            db.session.add(c)
        db.session.flush()

        # ── Portée 2 : Titan × Sheba ─────────────────────────────────────
        portee2 = Portee(
            numero_portee="MBC-P-2021-002",
            date_naissance=date(2021, 6, 5),
            pere_id=titan.id,
            mere_id=sheba.id,
            eleveur_id=jp.id,
            nombre_chiots=8,
            nombre_males=5,
            nombre_femelles=3,
            nombre_survivants=8,
        )
        db.session.add(portee2)
        db.session.flush()

        king = Chien(
            numero_enregistrement="MBC-2021-M-007",
            nom="KING ANALAMANGA",
            date_naissance=date(2021, 6, 5),
            sexe="M",
            couleur="Roux bringé",
            marques="Masque sombre",
            poids_kg=62.0,
            numero_puce="985141002345684",
            statut="actif",
            pere_id=titan.id,
            mere_id=sheba.id,
            portee_id=portee2.id,
            proprietaire_id=tojo.id,
            eleveur_id=jp.id,
        )
        db.session.add(king)
        db.session.flush()

        # ── Portée 3 : Simba × Nala (2ème génération) ────────────────────
        portee3 = Portee(
            numero_portee="MBC-P-2023-003",
            date_naissance=date(2023, 9, 18),
            pere_id=simba.id,
            mere_id=nala.id,
            eleveur_id=hery.id,
            nombre_chiots=6,
            nombre_males=3,
            nombre_femelles=3,
            nombre_survivants=6,
            notes="Portée issue du croisement Simba × Nala. Excellents tempéraments.",
        )
        db.session.add(portee3)
        db.session.flush()

        pharaon = Chien(
            numero_enregistrement="MBC-2023-M-008",
            nom="PHARAON DES HIGHLANDS MG",
            date_naissance=date(2023, 9, 18),
            sexe="M",
            couleur="Fauve",
            poids_kg=32.0,
            numero_puce="985141002345685",
            statut="actif",
            pere_id=simba.id,
            mere_id=nala.id,
            portee_id=portee3.id,
            proprietaire_id=lalao.id,
            eleveur_id=hery.id,
        )
        db.session.add(pharaon)
        db.session.flush()

        # ── Dossiers santé ────────────────────────────────────────────────
        sante_records = [
            DossierSante(
                chien_id=zeus.id,
                date=date(2023, 1, 10),
                type_acte="vaccination",
                description="Vaccin rage + DHPPi rappel annuel",
                resultat="Effectué",
                veterinaire="Dr. RAKOTOZAFY",
                prochaine_echeance=date(2024, 1, 10),
            ),
            DossierSante(
                chien_id=zeus.id,
                date=date(2021, 3, 15),
                type_acte="radiographie",
                description="Radiographie hanches et coudes OFA",
                resultat="Excellent / Normal",
                veterinaire="Dr. RAKOTOZAFY",
            ),
            DossierSante(
                chien_id=hera.id,
                date=date(2022, 5, 20),
                type_acte="test_genetique",
                description="Panel génétique ADN — maladies héréditaires",
                resultat="Clair sur tous les marqueurs",
                veterinaire="Labo Vetgene",
            ),
            DossierSante(
                chien_id=simba.id,
                date=date(2023, 6, 1),
                type_acte="vaccination",
                description="Vaccin rage + DHPPi + Leptospirose",
                resultat="Effectué",
                veterinaire="Dr. RAZAFINDRAKOTO",
                prochaine_echeance=date(2024, 6, 1),
            ),
            DossierSante(
                chien_id=king.id,
                date=date(2024, 1, 15),
                type_acte="examen",
                description="Bilan de santé complet pré-exposition",
                resultat="Excellent état général",
                veterinaire="Dr. RANDRIAMAHEFA",
            ),
        ]
        for s in sante_records:
            db.session.add(s)

        # ── Titres & distinctions ─────────────────────────────────────────
        titres = [
            Titre(
                chien_id=zeus.id,
                date=date(2019, 11, 3),
                titre="Champion Madagascar (CH.MG)",
                evenement="1ère Exposition Nationale MBC",
                juge="M. ANDRIANANTOANDRO",
                lieu="Antananarivo",
                organisation="MBC",
            ),
            Titre(
                chien_id=zeus.id,
                date=date(2021, 4, 17),
                titre="BOB – Best of Breed",
                evenement="2ème Exposition Nationale MBC",
                juge="Mme. RAKOTOARISOA",
                lieu="Antananarivo",
                organisation="MBC",
            ),
            Titre(
                chien_id=hera.id,
                date=date(2019, 11, 3),
                titre="BOB Femelle – Excellent",
                evenement="1ère Exposition Nationale MBC",
                juge="M. ANDRIANANTOANDRO",
                lieu="Antananarivo",
                organisation="MBC",
            ),
            Titre(
                chien_id=simba.id,
                date=date(2022, 10, 8),
                titre="Meilleur Jeune – Très Bon",
                evenement="Concours Régional Analamanga",
                juge="Mme. RATSIMBA",
                lieu="Antananarivo",
                organisation="MBC",
            ),
            Titre(
                chien_id=king.id,
                date=date(2023, 5, 20),
                titre="Champion Jeune Madagascar",
                evenement="3ème Exposition Nationale MBC",
                juge="M. RAJOELISON",
                lieu="Antananarivo",
                organisation="MBC",
            ),
        ]
        for t in titres:
            db.session.add(t)

        db.session.commit()
        print("✅ Base de données initialisée avec les données de démonstration.")
        print(f"   {Proprietaire.query.count()} membres")
        print(f"   {Chien.query.count()} chiens")
        print(f"   {Portee.query.count()} portées")
        print(f"   {DossierSante.query.count()} actes de santé")
        print(f"   {Titre.query.count()} titres")


if __name__ == "__main__":
    seed()
