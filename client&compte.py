# Class compte
import datetime
import random

class Compte:
    def __init__(self):
        self.date_creation = None
        self.numero_compte = None
        self.solde = None
        self.type_compte = None
        self.code_client = None

    # fonction qui permet de mettre a jour le solde dans le fichier compte.txt
    def depot(self,numero_compte, nouveau_solde):
        try:
            with open("compte.txt", "r") as file:
                comptes = file.readlines()
            with open("compte.txt", "w") as file:
                for compte in comptes:
                    num_compte, date_creation, type_compte, solde, code_client = compte.strip().split("|")
                    if num_compte == numero_compte:
                        file.write(
                            f"{num_compte}|{date_creation}|{type_compte}|{solde + nouveau_solde}|{code_client}\n")
                        print(
                            f"Depot effectuer avec succes !.\nAncien solde: {solde},\n Nouveau solde: {nouveau_solde}")
                    else:
                        file.write(compte)
                        print("Numero de compte non trouvé.")
        except FileNotFoundError:
            print("Aucun compte trouvé.")

    # foncion pour faire le traire dans un compte et mettre a jour le solde dans le fichier compte.txt
    def retrait(self,numero_compte, nouveau_solde):
        try:
            with open("compte.txt", "r") as file:
                comptes = file.readlines()
            with open("compte.txt", "w") as file:
                for compte in comptes:
                    num_compte, date_creation, type_compte, solde, code_client = compte.strip().split("|")
                    if num_compte == numero_compte:
                        if solde >= nouveau_solde:
                            file.write(
                                f"{num_compte}|{date_creation}|{type_compte}|{solde - nouveau_solde}|{code_client}\n")
                            print(
                                f"Retrait effectuer avec succes !.\nAncien solde: {solde},\n Nouveau solde: {solde - nouveau_solde}")
                        else:
                            print("Solde insuffisant pour effectuer le retrait.")
                    else:
                        file.write(compte)
                        print("Numero de compte non trouvé.")
        except FileNotFoundError:
            print("Aucun compte trouvé.")

    def afficher_les_comptes(self):
        try:
            with open("compte.txt", "r") as file:
                comptes = file.readlines()
                for compte in comptes:
                    numero_compte, solde, code_client = compte.strip().split("|")
                    print(f"Numero de Compte: {numero_compte}, Solde: {solde}, Code Client: {code_client}")
        except FileNotFoundError:
            print("Aucun compte trouvé.")

    # Enregistre les information dans un fichier text appeler compte.txt sous la forme suivante : "numero_compte|solde|code_client"
    def enregistrer_compte(compte):
        with open("compte.txt", "a") as file:
            file.write(
                f"{compte.numero_compte}|{compte.date_creation}|{compte.type_compte}|{compte.solde}|{compte.code_client}\n")
        print(
            f"Compte '{compte.type_compte}' creer avec les numero: {compte.numero_compte},\ncreer le {compte.date_creation}\n le solde est de {compte.solde}\n le compte est affecter au client {compte.code_client}")


# Class client
class Client(Compte):
    def __init__(self):
        super().__init__()
        self.nom = None
        self.adresse = None
        self.tel = None
        self.code_client = None

    def creer_client(self):

        self.nom = input("Entrer votre nom : \n>>")
        self.adresse = input("Entrer Votre adresse : \n>>")
        self.tel = input("Entrer Votre numero de telephone : \n>>")
        self.code_client = str(random.randint(222,999))+"APCOM"

        # appel de la fonction pour sauvegarder les information du client dans le fichier user.txt
        self.enregistrer_client()



    def creation_de_compte(self):

        com = Compte()
        type = input("Entrer le type de compte.\n\tEntrer 1 pour 'Epagne' ET 2 pour 'Courant'\n>>")

        if str(type) == "1" or str(type).lower() == "epagne":
            print("Vous avez choisi le compte Epagne")
        else:
            print("Vous avez choisi le compte Courant")


        type = input("Entrer le type de compte.\n\tEntrer 1 pour 'Epagne' ET 2 pour 'Courant'\n>>")
        num = random.randint(1000, 9999)
        car = ""
        if str(type) == "1" or str(type).lower() == "epagne":
            car = "EPAG-"+str(num)
            # print(car)
        else:
            car = "COUR-" + str(num)
            # print(car)
        # self.numero_compte = car
        client_co = input("Entre le code du client: \n>>")
        with open("./user.txt", "r") as f:
            l = f.readlines()
            for e in l:
                p = e.split("|")
                if client_co == p[3] or client_co in p:
                    c = p[3]

                    com.numero_compte = car
                    com.date_creation = datetime.datetime.now()
                    com.solde = 0.00
                    com.code_client = c
                    com.type_compte = type

                    # appel de la fonction pour sauvegarder les information du compte dans le fichier compte.txt
                    self.enregistrer_compte()
                    input("compte creer avec succes, appuyer sur entrer pour continuer...")
                    break

    # Enregistre les information dans un fichier text appeler user.txt sous la forme suivante : "nom_client|adresse_client|tel_client|numero_compte"
    def enregistrer_client(client):
        with open("user.txt", "a") as file:
            file.write(f"{client.nom}|{client.adresse}|{client.tel}|{client.code_client}|{client.type_compte}\n")

    def afficher_les_clients(self):
        try:
            with open("user.txt", "r") as file:
                clients = file.readlines()
                for client in clients:
                    nom, adresse, tel, numero_compte = client.strip().split("|")
                    print(f"Nom: {nom}, Adresse: {adresse}, Tel: {tel}, Numero de Compte: {numero_compte}")
        except FileNotFoundError:
            print("Aucun client trouvé.")

    def afficher_les_comptes_du_codeclient(code):
        try:
            with open("compte.txt", "r") as file:
                comptes = file.readlines()
                for compte in comptes:
                    numero_compte, solde, code_client = compte.strip().split("|")
                    if code_client == code:
                        print(f"Numero de Compte: {numero_compte}, Solde: {solde}, Code Client: {code_client}")
        except FileNotFoundError:
            print("Aucun compte trouvé.")


while True:
    option = input("Que voulez vous faire:\n\t1. Creer un client\n\t2. Creer un compte\n\t3. Afficher les comptes et client associer\n\t4. Afficher les comptes d'un client\n\t5. Transaction\n\t6. Quitter\n\n> ")
    if option == "1":
        client = Client()
        client.creer_client()
    elif option == "2":
        client = Client()
        client.creation_de_compte()
    elif option == "3":
        client = Client()
        client.afficher_les_clients()
        client.afficher_les_comptes()
    elif option == "4":
        client = Client()
        code = input("Entrer le code client pour afficher les comptes associer : \n>>")
        client.afficher_les_comptes_du_codeclient()
    elif option == "5":
        client = Client()
        print("\t\tVous ete dans l'option de transaction \n")
        while True:
            opt = input("Qu'elle operation vous voler effectuer 1.  pour depot\n2.   retrait\n\n>>>")
            if opt == "1":
                mtant = input("Entrer le montant du depot:\n>>>")
                num = input("Entrer le numero de compte:\n>>>")
                client.depot(num, float(mtant))
    elif option == "6":
        print("Merci d'avoir utiliser notre service.")
        break
    else:
        print("Option invalide, veuillez réessayer.")
