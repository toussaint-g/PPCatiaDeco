# -*- coding: utf-8 -*-
import json

class MachinesKinetics:
    """Cette classe permet de gérer les cinématiques machines (json)"""
    data = {}
    application = {}
    machines_list = {}

    @staticmethod
    def load_kinematics():
        """Charge le fichier JSON et split application / machines_list"""
        try:
            with open('machineskinetics.json', 'r', encoding="utf-8") as file:
                MachinesKinetics.data = json.load(file)

            MachinesKinetics.application = MachinesKinetics.data.get("application", {})
            MachinesKinetics.machines_list = MachinesKinetics.data.get("machines_list", {})

        except FileNotFoundError:
            raise FileNotFoundError(
                "Erreur : Le fichier des cinématiques machines (.json) est introuvable."
            )

    @staticmethod
    def get_machine_names():
        """Retourne la liste des noms de machines (clés du JSON)"""
        return sorted(MachinesKinetics.machines_list.keys())

    @staticmethod
    def get_machine(machine_name: str):
        """Retourne le dict de la machine"""
        return MachinesKinetics.machines_list.get(machine_name, {})
