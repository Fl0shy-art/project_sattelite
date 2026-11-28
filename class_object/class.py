class Satelite :
    def __init__(self, numero: int , position : float[2], vitesse : int, miroir : Miroir):
        self.numero = numero
        self.position = position
        self.vitesse = vitesse
        self.miroir = miroir
        self.altitude_Km = 1000.0
        self.masse_Km = 2000.0
    
class Miroir :
    def __init__(self, inclinaison : int):
            self.inclinaison = inclinaison 
            self.materiau = "Polymère aluminisé"
            self.surface = 1600
        
    def orienter_Miroir(new_angle : int):
        return 0

class Segment_Sol:
    def __init__(self):
        self.surface_Totale_m2 = 602.0
        self.masse_total_kg = 722.4
        self.nb_Panneau = 234

    def creer_Panneau():
        return 0

    def produire_Electricite():
        return 0

class Panneau_Solaire:
    def __init__(self, rendement : int):
        self.rendement = rendement
        self.puissance_Surfacique = 332.0

    def convertir_Lumiere(puissance_recu: int) -> "puissance_elec":
        """On suppose qu'on recoit 100% de l'énergie du soleil"""
        return 0

