import os
import socket

import pytest

os.environ["PLAN_B"] = "1"
os.environ["ETUDIANT"] = "E97"

import simulation


@pytest.fixture(autouse=True)
def environnement_tests(monkeypatch, tmp_path):
    monkeypatch.setattr(
        simulation,
        "FICHIER_ETAT",
        tmp_path / "etat_test.json"
    )

    def bloquer_reseau(*args, **kwargs):
        pytest.fail("Connexion réseau interdite pendant les tests")

    monkeypatch.setattr(socket.socket, "connect", bloquer_reseau)
    monkeypatch.setattr(socket.socket, "connect_ex", bloquer_reseau)