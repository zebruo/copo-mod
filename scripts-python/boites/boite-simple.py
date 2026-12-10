# Boîte simple : un bloc évidé, sans couvercle, sans compartiments, sans feuillure.
# Dans COPO : Fichier › Ouvrir un script Python… ; les paramètres s'affichent dans un formulaire,
# chaque modification recalcule la pièce, les parcours et le G-code.
#
# Usinage par le dessus, en deux opérations :
#   1. poche de l'intérieur, jusqu'à l'épaisseur du fond ;
#   2. détourage extérieur sur toute la hauteur, avec des ponts d'attache.
# Fraise droite de 4 ou 6 mm, passes de 1,5 mm, broche à 12000 tr/min,
# avance de 800 mm/min en X et Y, 300 mm/min en Z (plongée). Toutes les cotes sont en mm.
# La hauteur de la boîte ne peut pas dépasser la longueur de coupe de la fraise droite (détourage).

from copo import (afficher, avertissement, brut, choix, fraise, parametre, poche, profil, projet, rectangle,
                  verifier)

TOL = 1e-6

# ---------------------------------------------------------------- paramètres de la boîte
L = parametre("Longueur de la boîte", 100.0)
l = parametre("Largeur de la boîte", 70.0)
H = parametre("Hauteur de la boîte", 20.0)
paroi = parametre("Épaisseur des rebords", 4.0)
fond = parametre("Épaisseur du fond", 5.0)
rayon = parametre("Rayon des angles extérieurs", 8.0)

# ---------------------------------------------------------------- paramètres d'usinage
diametre = choix("Fraise droite", ["6 mm", "4 mm"])
Dc = 6 if diametre.startswith("6") else 4
coupe = parametre("Fraise droite : longueur de coupe", 20.0)
passe = parametre("Profondeur par passe", 1.5)
vitesse = parametre("Vitesse de broche", 12000, unite="tr/min")
avance_xy = parametre("Avance en X et Y", 800, unite="mm/min")
avance_z = parametre("Avance en Z (plongée)", 300, unite="mm/min")
surep = parametre("Surépaisseur des parois (retirée à la dernière passe)", 0.2, mini=0)
marge = parametre("Marge autour de la boîte", 10.0)
ponts = parametre("Ponts d'attache", 4, unite="", mini=0, maxi=12)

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
int_l, int_w = L - 2 * paroi, l - 2 * paroi
verifier(Dc < min(int_l, int_w) - TOL,
         "La fraise de %g mm est trop large pour l'intérieur de la boîte (%.2f × %.2f mm)." % (Dc, int_l, int_w))

# angles intérieurs concentriques aux angles extérieurs (rayon nul si la paroi est plus épaisse que le rayon)
r_int = max(rayon - paroi, 0)
if r_int < Dc / 2 - TOL:
    avertissement("Les angles intérieurs seront arrondis au rayon de la fraise (%g mm) au lieu de %.2f mm."
                  % (Dc / 2, r_int))
if paroi < 2 - TOL:
    avertissement("Rebords de %.2f mm : très fins pour du fraisage, risque de casse ou de vibration." % paroi)
if passe > Dc / 2 + TOL:
    avertissement("Passe de %g mm avec une fraise de %g mm : charge élevée, à vérifier selon le matériau." % (passe, Dc))

afficher("Profondeur de l'intérieur", H - fond, "mm")

# ---------------------------------------------------------------- brut, outil et formes
projet("Boîte simple", materiau="Bois")
brut(L + 2 * marge, l + 2 * marge, H, origine="bas-gauche", z="dessus")
f = fraise(Dc, vitesse=vitesse, avance=avance_xy, plongee=avance_z, passe=passe)

exterieur = rectangle(marge, marge, L, l, rayon=rayon)
interieur = rectangle(marge + paroi, marge + paroi, int_l, int_w, rayon=r_int)

# ---------------------------------------------------------------- usinages (dans l'ordre d'exécution)
# surépaisseur : les passes de dégrossissage laissent `surep` mm sur les parois,
# la dernière passe les enlève (« À la dernière passe » dans COPO)
poche(interieur, f, H - fond, passe=passe, allow=surep, finish="last", nom="Intérieur de la boîte")
profil(exterieur, f, H, cote="exterieur", ponts=ponts, passe=passe, nom="Détourage de la boîte")
