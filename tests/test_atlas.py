import commun
import simulation
import inventaire
import sante
import routeur
import datacenter


def test_mode_plan_b():
    assert commun.PLAN_B is True


def test_simulation():
    assert simulation.lire_etat() == {}

    simulation.enregistrer_objet("test", {"ok": True})

    assert simulation.lire_objet("test") == {"ok": True}

    simulation.supprimer_objet("test")

    assert simulation.lire_objet("test") is None
    assert not simulation.FICHIER_ETAT.exists()


def test_inventaire():
    appareils = inventaire.equipements(inventaire.jeton())

    assert len(appareils) == 5

    noms = [appareil["hostname"] for appareil in appareils]

    assert "atlas-core-01" in noms
    assert "atlas-acc-02" in noms


def test_alertes():
    donnees = sante.collecter(inventaire.jeton())
    alertes = sante.generer_alertes(donnees)

    assert len(alertes) == 3
    assert any("75" in alerte for alerte in alertes)
    assert any("atlas-acc-02" in alerte for alerte in alertes)


def test_identite_loopback():
    assert routeur.nom_loopback() == "Loopback197"
    assert routeur.adresse_loopback() == "10.100.97.1"


def test_cycle_routeur():
    assert routeur.lire_loopback() is None

    routeur.creer()
    assert routeur.verifier() is True

    etat_initial = simulation.lire_etat()

    routeur.creer()
    assert simulation.lire_etat() == etat_initial

    routeur.supprimer()
    assert routeur.lire_loopback() is None

    routeur.supprimer()
    assert routeur.lire_loopback() is None


def test_netconf(capsys):
    routeur.creer()
    routeur.netconf()

    sortie = capsys.readouterr().out

    assert "<rpc-reply" in sortie
    assert "Loopback197" in sortie
    assert "10.100.97.1" in sortie


def test_cycle_datacenter():
    session = datacenter.connexion()

    assert datacenter.chercher_tenant(session) is None

    datacenter.deployer(session)
    assert datacenter.verifier(session) is True

    etat_initial = simulation.lire_etat()

    datacenter.deployer(session)
    assert simulation.lire_etat() == etat_initial

    datacenter.supprimer(session)
    assert datacenter.chercher_tenant(session) is None

    datacenter.supprimer(session)
    assert datacenter.chercher_tenant(session) is None