# Boîte paramétrique avec couvercle et compartiments — adaptée à COPO d'un générateur écrit pour Fusion 360.
# Dans COPO : Fichier › Ouvrir un script Python… ; les paramètres s'affichent dans un formulaire,
# chaque modification recalcule la pièce, les parcours et le G-code.
#
# Le corps et le couvercle sont usinés côte à côte dans le même brut, par le dessus :
#   - le couvercle est posé à l'envers (dessus contre la table), son creux tourné vers le haut ;
#   - la feuillure du corps est taillée par un contournage extérieur du haut du corps (ou une poche
#     en anneau si la fraise de contour est plus étroite que la feuillure) ;
#   - les compartiments sont des poches à la fraise droite ; avec un fond arrondi, la poche s'arrête à la
#     distance R des parois, puis une fraise hémisphérique de diamètre 2R fait le tour de chaque compartiment ;
#   - les deux pièces sont détourées en dernier, avec des ponts d'attache.
# Une seule fraise droite (6 mm) : le brut ne doit pas être plus épais que sa longueur de coupe.
# Réglages d'usinage par défaut : passes de 1,5 mm, broche à 12000 tr/min, avance de 800 mm/min en X et Y, 300 mm/min en Z.
# Toutes les cotes sont en mm.

from copo import (afficher, avertissement, brut, choix, fraise, fraise_boule, parametre, poche, profil, projet,
                  rectangle, verifier)

TOL = 1e-6
EPAISSEUR_MINI = 2.5  # paroi la plus fine usinable dans le bois à la fraise

# ---------------------------------------------------------------- paramètres de la boîte
L = parametre("Longueur de la boîte", 150)
l = parametre("Largeur de la boîte", 100)
h_corps = parametre("Hauteur du corps", 20)
h_couv = parametre("Hauteur du couvercle", 20)
paroi = parametre("Épaisseur des parois latérales", 6)
fond = parametre("Épaisseur du fond", 6)
dessus = parametre("Épaisseur du dessus du couvercle", 5)
n = parametre("Nombre de compartiments", 3, unite="", mini=1, maxi=10)
sens = choix("Orientation des cloisons", ["Transversales (parallèles à la largeur)",
                                          "Longitudinales (parallèles à la longueur)"])
longitudinal = sens.startswith("Longitudinales")
cloison = parametre("Épaisseur des cloisons", 3)

# largeurs des compartiments : égales par défaut, remises à égalité quand la disposition change ;
# le dernier prend la place restante
long_int, larg_int = L - 2 * paroi, l - 2 * paroi
portee, autre = (larg_int, long_int) if longitudinal else (long_int, larg_int)
disponible = portee - (n - 1) * cloison
disposition = (L, l, paroi, cloison, n, sens)
largeurs = [parametre("Largeur du compartiment %d" % i, disponible / n, depend_de=disposition)
            for i in range(1, n)]
largeurs.append(disponible - sum(largeurs))
afficher("Largeur du compartiment %d" % n, largeurs[-1], "mm")

feuillure_l = parametre("Largeur de la feuillure", 3)
feuillure_p = parametre("Profondeur de la feuillure", 8)
rayon = parametre("Rayon des angles de la boîte", 6)
jeu = parametre("Jeu d'emboîtement", 0.2)

arrondi = choix("Fond des compartiments", ["Angle droit", "Arrondi (fraise hémisphérique)"]).startswith("Arrondi")

# ---------------------------------------------------------------- paramètres d'usinage
Dc = parametre("Fraise droite : diamètre", 6)
I = parametre("Fraise droite : longueur de coupe", 20)
passe = parametre("Profondeur par passe", 1.5)
vitesse = parametre("Vitesse de broche", 12000, unite="tr/min")
avance_xy = parametre("Avance en X et Y", 800, unite="mm/min")
avance_z = parametre("Avance en Z (plongée)", 300, unite="mm/min")
Db = parametre("Fraise hémisphérique : diamètre", 6) if arrondi else 0.0
R = Db / 2  # rayon de l'arrondi au pied des parois
if arrondi:
    afficher("Arrondi au fond des compartiments", R, "mm")
marge = parametre("Marge autour des pièces", 10)
ecart = parametre("Écart entre corps et couvercle", 10)
ponts = parametre("Ponts d'attache par pièce", 4, unite="", mini=0, maxi=12)

afficher("Hauteur totale boîte fermée", h_corps + h_couv - feuillure_p, "mm")

# ---------------------------------------------------------------- vérifications (checkParams)
for v, nom in ((L, "La longueur"), (l, "La largeur"), (h_corps, "La hauteur du corps"),
               (h_couv, "La hauteur du couvercle"), (paroi, "L'épaisseur des parois"),
               (fond, "L'épaisseur du fond"), (dessus, "L'épaisseur du dessus"),
               (feuillure_l, "La largeur de la feuillure"), (feuillure_p, "La profondeur de la feuillure"),
               (Dc, "Le diamètre de la fraise droite"), (I, "La longueur de coupe de la fraise droite"),
               (passe, "La profondeur par passe"), (vitesse, "La vitesse de broche"), (avance_xy, "L'avance en X et Y"),
               (avance_z, "L'avance en Z")):
    verifier(v > TOL, "%s doit être strictement positive." % nom)
verifier(jeu >= 0 and rayon >= 0, "Le jeu et le rayon des angles ne peuvent pas être négatifs.")
verifier(2 * paroi < min(L, l) - TOL, "Les parois sont trop épaisses pour les dimensions de la boîte.")
verifier(2 * rayon < min(L, l) - TOL, "Le rayon des angles est trop grand pour les dimensions de la boîte.")
verifier(fond < h_corps - TOL, "Le fond doit être moins épais que la hauteur du corps.")
verifier(dessus < h_couv - TOL, "Le dessus doit être moins épais que la hauteur du couvercle.")
verifier(feuillure_l < paroi - TOL, "La feuillure doit être moins large que la paroi.")
verifier(feuillure_l > jeu + TOL, "La feuillure doit être plus large que le jeu (la paroi du couvercle serait nulle).")
verifier(feuillure_p < h_corps - TOL, "La feuillure doit être moins profonde que la hauteur du corps.")
verifier(feuillure_p <= h_couv - dessus + TOL, "La feuillure doit être moins profonde que le creux du couvercle.")
if n > 1:
    verifier(cloison > TOL, "L'épaisseur des cloisons doit être strictement positive.")
epaisseurs = [(paroi - feuillure_l, "La paroi du corps au-dessus de la feuillure (paroi - feuillure)"),
              (feuillure_l - jeu, "La paroi du couvercle (feuillure - jeu)")]
if n > 1:
    epaisseurs.append((cloison, "La cloison"))
for e, nom in epaisseurs:
    verifier(e >= EPAISSEUR_MINI - TOL, "%s fait %.2f mm : le minimum pour le fraisage est de %.2f mm."
             % (nom, e, EPAISSEUR_MINI))
verifier(min(largeurs) > TOL, "Les cloisons ou les largeurs saisies ne laissent pas de place pour tous les compartiments.")
prof_poche = h_corps - fond
if arrondi:
    verifier(Db > TOL, "Le diamètre de la fraise hémisphérique doit être strictement positif.")
    verifier(R < prof_poche - TOL, "L'arrondi (%.2f mm) doit être moins haut que la profondeur des compartiments." % R)
mini = Dc + 2 * R  # avec l'arrondi, la poche s'arrête à R des parois : il lui faut encore la place de la fraise droite
plus_petit = min(min(largeurs), autre)
tailles_ok = plus_petit > mini + TOL
verifier(tailles_ok, "Le plus petit compartiment fait %.2f mm : il faut plus de %g mm (%s)."
         % (plus_petit, mini, "fraise droite + deux fois l'arrondi" if arrondi else "diamètre de la fraise"))
r_haut = max(rayon - feuillure_l, 0)  # angles du haut du corps, concentriques aux angles extérieurs
# angles des compartiments concentriques eux aussi : la paroi garde son épaisseur dans les quatre angles
r_comp = max(rayon - paroi, Dc / 2)
if tailles_ok:
    coin = min(largeurs[0], largeurs[-1], autre)  # compartiments des angles : les deux bouts de la rangée
    verifier(coin >= 2 * r_comp - TOL, "Les compartiments des bouts doivent faire au moins %.2f mm (deux fois "
             "l'arrondi des angles) ; le plus petit fait %.2f mm. Réduisez le rayon des angles de la boîte."
             % (2 * r_comp, coin))

# La fraise droite descend jusqu'au fond du brut au détourage
T = max(h_corps, h_couv)  # épaisseur du brut : la plus haute des deux pièces
verifier(T <= I + TOL, "Le détourage descend à %.2f mm (la plus haute des deux pièces) : la fraise ne coupe que sur "
         "%.2f mm. Réduisez la hauteur du corps ou du couvercle, ou prenez une fraise plus longue." % (T, I))

# ---------------------------------------------------------------- messages
r_creux = r_haut + jeu
if Dc / 2 > r_creux + TOL:
    avertissement("La fraise droite (Ø %g) arrondit les angles du creux du couvercle à %.2f mm au lieu de "
                  "%.2f mm : le couvercle ne s'emboîtera pas sans retouche." % (Dc, Dc / 2, r_creux))

# ---------------------------------------------------------------- brut et géométrie
projet("Boîte paramétrique", materiau="Bois")
brut(L + 2 * marge, 2 * l + ecart + 2 * marge, T, origine="bas-gauche", z="dessus")
reglages = dict(vitesse=vitesse, avance=avance_xy, plongee=avance_z, passe=passe)
contour = fraise(Dc, **reglages)

x0, y_corps, y_couv = marge, marge, marge + l + ecart
corps = rectangle(x0, y_corps, L, l, rayon=rayon)
haut_corps = rectangle(x0 + feuillure_l, y_corps + feuillure_l, L - 2 * feuillure_l, l - 2 * feuillure_l, rayon=r_haut)
couvercle = rectangle(x0, y_couv, L, l, rayon=rayon)
creux = rectangle(x0 + feuillure_l - jeu, y_couv + feuillure_l - jeu,
                  L - 2 * feuillure_l + 2 * jeu, l - 2 * feuillure_l + 2 * jeu, rayon=r_creux)

compartiments, fonds = [], []  # fonds : zone de la poche à la fraise droite quand le fond est arrondi
debut = 0.0
for taille in (largeurs if tailles_ok else []):  # tailles impossibles : le message d'erreur suffit
    if longitudinal:
        x, y, w, h = x0 + paroi, y_corps + paroi + debut, autre, taille
    else:
        x, y, w, h = x0 + paroi + debut, y_corps + paroi, taille, autre
    compartiments.append(rectangle(x, y, w, h, rayon=min(r_comp, w / 2, h / 2)))
    if arrondi:
        fonds.append(rectangle(x + R, y + R, w - 2 * R, h - 2 * R,
                               rayon=min(max(r_comp - R, 0), w / 2 - R, h / 2 - R)))
    debut += taille + cloison

# ---------------------------------------------------------------- usinages (dans l'ordre d'exécution)
dz_corps, dz_couv = T - h_corps, T - h_couv  # surfaçage de la pièce la moins haute
if dz_corps > TOL:
    poche(corps, contour, dz_corps, nom="Surfaçage du corps")
if dz_couv > TOL:
    poche(couvercle, contour, dz_couv, nom="Surfaçage du couvercle")
if Dc >= feuillure_l - TOL:
    profil(haut_corps, contour, dz_corps + feuillure_p, cote="exterieur", nom="Feuillure")
else:
    poche([corps, haut_corps], contour, dz_corps + feuillure_p, nom="Feuillure")
poche(creux, contour, dz_couv + h_couv - dessus, nom="Creux du couvercle")
if compartiments and not arrondi:
    poche(compartiments, contour, dz_corps + prof_poche, nom="Compartiments")
if compartiments and arrondi:
    # la fraise hémisphérique enlève la bande de 2R le long des parois et laisse l'arrondi au pied
    poche(fonds, contour, dz_corps + prof_poche, nom="Compartiments (fond)")
    profil(compartiments, fraise_boule(Db, **reglages), dz_corps + prof_poche, cote="interieur",
           nom="Compartiments (parois et arrondi)")
profil(corps, contour, T, cote="exterieur", ponts=ponts, nom="Détourage du corps")
profil(couvercle, contour, T, cote="exterieur", ponts=ponts, nom="Détourage du couvercle")
