# Boîte à compartiments sans couvercle : un bloc évidé en grille de colonnes et de rangées.
# Dans COPO : Fichier › Ouvrir un script Python… ; les paramètres s'affichent dans un formulaire,
# chaque modification recalcule la pièce, les parcours et le G-code.
#
# Les colonnes se suivent dans la longueur (X), les rangées dans la largeur (Y). Chaque colonne et
# chaque rangée a sa propre taille ; la dernière prend la place restante. Changer une dimension de la
# boîte, l'épaisseur des cloisons ou leur nombre remet les tailles à égalité.
#
# Usinage par le dessus :
#   1. poche de tous les compartiments, jusqu'à l'épaisseur du fond ;
#   2. avec un fond arrondi : la poche s'arrête à la distance R des parois, puis une fraise hémisphérique
#      de diamètre 2R fait le tour de chaque compartiment à pleine profondeur (parois et arrondi R au pied) ;
#   3. détourage extérieur sur toute la hauteur, avec des ponts d'attache.
# Fraise droite de 4 ou 6 mm, passes de 1,5 mm, broche à 12000 tr/min,
# avance de 800 mm/min en X et Y, 300 mm/min en Z (plongée). Toutes les cotes sont en mm.
# La hauteur de la boîte ne peut pas dépasser la longueur de coupe de la fraise droite (détourage).
# L'origine se choisit dans le formulaire : celle de l'onglet Projet de COPO serait remise à chaque relance.

from copo import (afficher, avertissement, brut, choix, fraise, fraise_boule, parametre, poche, profil, projet,
                  rectangle, verifier)

TOL = 1e-6
CLOISON_MINI = 2.5  # cloison la plus fine raisonnable dans le bois à la fraise

# ---------------------------------------------------------------- paramètres de la boîte
L = parametre("Longueur de la boîte", 150.0)
l = parametre("Largeur de la boîte", 100.0)
H = parametre("Hauteur de la boîte", 20.0)
paroi = parametre("Épaisseur des rebords", 4.0)
fond = parametre("Épaisseur du fond", 5.0)
rayon = parametre("Rayon des angles extérieurs", 8.0)

# ---------------------------------------------------------------- compartiments
nc = parametre("Nombre de colonnes (dans la longueur)", 3, unite="", mini=1, maxi=12)
nr = parametre("Nombre de rangées (dans la largeur)", 2, unite="", mini=1, maxi=12)
cloison = parametre("Épaisseur des cloisons", 4.0)
arrondi = choix("Fond des compartiments", ["Angle droit", "Arrondi (fraise hémisphérique)"]).startswith("Arrondi")

long_int, larg_int = L - 2 * paroi, l - 2 * paroi


def tailles(nom, n, portee, disposition):
    """n tailles : n - 1 réglables (égales par défaut, au centième), la dernière prend la place restante."""
    dispo = portee - (n - 1) * cloison
    t = [parametre("%s %d" % (nom, i), round(dispo / n, 2), depend_de=disposition) for i in range(1, n)]
    t.append(dispo - sum(t))
    if n > 1:
        afficher("%s %d (le reste)" % (nom, n), t[-1], "mm")
    return t


colonnes = tailles("Largeur de la colonne", nc, long_int, (L, paroi, cloison, nc))
rangees = tailles("Profondeur de la rangée", nr, larg_int, (l, paroi, cloison, nr))

# ---------------------------------------------------------------- paramètres d'usinage
diametre = choix("Fraise droite", ["6 mm", "4 mm"])
Dc = 6 if diametre.startswith("6") else 4
coupe = parametre("Fraise droite : longueur de coupe", 20.0)
passe = parametre("Profondeur par passe", 1.5)
vitesse = parametre("Vitesse de broche", 12000, unite="tr/min")
avance_xy = parametre("Avance en X et Y", 800, unite="mm/min")
avance_z = parametre("Avance en Z (plongée)", 300, unite="mm/min")
Db = parametre("Fraise hémisphérique : diamètre", 6.0) if arrondi else 0.0
R = Db / 2  # rayon de l'arrondi au pied des parois
if arrondi:
    afficher("Arrondi au fond des compartiments", R, "mm")
surep = parametre("Surépaisseur des parois (retirée à la dernière passe)", 0.2, mini=0)
marge = parametre("Marge autour de la boîte", 10.0)
ponts = parametre("Ponts d'attache", 4, unite="", mini=0, maxi=12)
ORIGINES_XY = {"Coin bas gauche": "bas-gauche", "Coin bas droit": "bas-droite", "Coin haut gauche": "haut-gauche",
               "Coin haut droit": "haut-droite", "Centre": "centre"}
origine = ORIGINES_XY[choix("Origine X Y", list(ORIGINES_XY))]
zero_z = "dessus" if choix("Origine Z", ["Dessus du brut", "Dessous du brut (table)"]).startswith("Dessus") else "dessous"

# ---------------------------------------------------------------- vérifications
for v, nom in ((L, "La longueur"), (l, "La largeur"), (H, "La hauteur"), (paroi, "L'épaisseur des rebords"),
               (fond, "L'épaisseur du fond"), (passe, "La profondeur par passe"),
               (vitesse, "La vitesse de broche"), (avance_xy, "L'avance en X et Y"),
               (avance_z, "L'avance en Z"), (coupe, "La longueur de coupe de la fraise droite")):
    verifier(v > TOL, "%s doit être strictement positive." % nom)
# la fraise droite descend jusqu'au fond du brut au détourage
verifier(H <= coupe + TOL, "Le détourage descend à %.2f mm (la hauteur de la boîte) : la fraise ne coupe que sur "
         "%.2f mm. Réduisez la hauteur, ou prenez une fraise plus longue." % (H, coupe))
verifier(rayon >= 0 and marge >= 0, "Le rayon des angles et la marge ne peuvent pas être négatifs.")
verifier(2 * rayon < min(L, l) - TOL, "Le rayon des angles est trop grand pour les dimensions de la boîte.")
verifier(fond < H - TOL, "Le fond doit être moins épais que la hauteur de la boîte.")
verifier(2 * paroi < min(L, l) - TOL, "Les rebords sont trop épais pour les dimensions de la boîte.")
if nc > 1 or nr > 1:
    verifier(cloison > TOL, "L'épaisseur des cloisons doit être strictement positive.")
if arrondi:
    verifier(Db > TOL, "Le diamètre de la fraise hémisphérique doit être strictement positif.")
    verifier(R < H - fond - TOL, "L'arrondi (%.2f mm) doit être moins haut que la profondeur des compartiments." % R)
mini = Dc + 2 * R  # avec l'arrondi, la poche s'arrête à R des parois : il lui faut encore la place de la fraise droite
tailles_ok = True
for liste, nom in ((colonnes, "colonne"), (rangees, "rangée")):
    for i, t in enumerate(liste, 1):
        ok = t > mini + TOL
        tailles_ok = tailles_ok and ok
        if i == len(liste) and len(liste) > 1 and t <= TOL:
            verifier(ok, "Les %ss saisies ne laissent pas de place à la dernière (%.2f mm) : réduisez-les."
                     % (nom, t))
        else:
            verifier(ok, "La %s %d fait %.2f mm : il faut plus de %g mm (%s). Réduisez les autres, ou le nombre "
                     "de compartiments." % (nom, i, t, mini, "fraise droite + deux fois l'arrondi" if arrondi
                                             else "diamètre de la fraise"))

if (nc > 1 or nr > 1) and cloison < CLOISON_MINI - TOL:
    avertissement("Cloisons de %.2f mm : très fines pour du fraisage, risque de casse ou de vibration." % cloison)
if paroi < 2 - TOL:
    avertissement("Rebords de %.2f mm : très fins pour du fraisage, risque de casse ou de vibration." % paroi)
# angles des compartiments concentriques aux angles extérieurs : le rebord garde son épaisseur dans les
# quatre angles de la boîte ; jamais moins que le rayon de la fraise (la poche ne peut pas faire plus vif)
r_comp = max(rayon - paroi, Dc / 2)
if tailles_ok and nc * nr > 1:
    coin = min(colonnes[0], colonnes[-1], rangees[0], rangees[-1])
    verifier(coin >= 2 * r_comp - TOL, "Les compartiments des angles doivent faire au moins %.2f mm (deux fois "
             "%.2f mm, l'arrondi qui garde le rebord dans les angles) ; le plus petit fait %.2f mm. Réduisez le "
             "rayon des angles extérieurs ou agrandissez les premières et dernières colonnes et rangées."
             % (2 * r_comp, r_comp, coin))
if passe > Dc / 2 + TOL:
    avertissement("Passe de %g mm avec une fraise de %g mm : charge élevée, à vérifier selon le matériau." % (passe, Dc))

afficher("Profondeur des compartiments", H - fond, "mm")
afficher("Nombre de compartiments", nc * nr, "")

# ---------------------------------------------------------------- brut, outil et formes
projet("Boîte à compartiments", materiau="Bois")
brut(L + 2 * marge, l + 2 * marge, H, origine=origine, z=zero_z)
f = fraise(Dc, vitesse=vitesse, avance=avance_xy, plongee=avance_z, passe=passe)
fb = fraise_boule(Db, vitesse=vitesse, avance=avance_xy, plongee=avance_z, passe=passe) if arrondi else None

exterieur = rectangle(marge, marge, L, l, rayon=rayon)
compartiments, fonds = [], []  # fonds : zone de la poche à la fraise droite quand le fond est arrondi
y = marge + paroi
for p in (rangees if tailles_ok else []):  # tailles impossibles : le message d'erreur suffit
    x = marge + paroi
    for c in colonnes:
        compartiments.append(rectangle(x, y, c, p, rayon=min(r_comp, c / 2, p / 2)))
        if arrondi:
            fonds.append(rectangle(x + R, y + R, c - 2 * R, p - 2 * R, rayon=min(max(r_comp - R, 0), c / 2 - R, p / 2 - R)))
        x += c + cloison
    y += p + cloison

# ---------------------------------------------------------------- usinages (dans l'ordre d'exécution)
# surépaisseur : les passes de dégrossissage laissent `surep` mm sur les parois,
# la dernière passe les enlève (« À la dernière passe » dans COPO)
if compartiments and not arrondi:  # pas de compartiments : un message d'erreur explique pourquoi
    poche(compartiments, f, H - fond, passe=passe, allow=surep, finish="last", nom="Compartiments")
if compartiments and arrondi:
    # la fraise hémisphérique enlève la bande de 2R le long des parois : la poche (qui ne touche pas les parois)
    # n'a pas de surépaisseur ; le tour à la fraise hémisphérique, lui, garde la surépaisseur et la passe de finition
    poche(fonds, f, H - fond, passe=passe, nom="Compartiments (fond)")
    profil(compartiments, fb, H - fond, cote="interieur", passe=passe, allow=surep, finish="last",
           nom="Compartiments (parois et arrondi)")
profil(exterieur, f, H, cote="exterieur", ponts=ponts, passe=passe, nom="Détourage de la boîte")
