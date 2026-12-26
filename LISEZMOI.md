# Leezerd, atelier de boîtes laser pour FreeCAD

<img src="icones/atelier.svg" width="120" alt="Leezerd">

Boîtes à créneaux paramétriques à découper au laser : vue 3D assemblée,
mise à plat des pièces, export SVG, DXF ou Bambu Suite. Inspiré du « Créateur de Boîtes
Laser » de MakerWorld, adapté à des boîtes **collées**.

J'aimais bien le logiciel original, cependant je désirais beaucoup plus d'options, par
exemple la possibilité d'un couvercle à charnières, mais sans les oreilles qui empêchent
l'empilement.

Leezerd est un projet indépendant, sans lien avec Bambu Lab ni MakerWorld, et non
approuvé par eux. Bambu Suite et MakerWorld sont des noms de leurs propriétaires
respectifs.

**Sécurité** : la sécurité lors de l'utilisation de machines et/ou de lasers est la seule
responsabilité de l'opérateur. Toujours suivre les consignes de sécurité liées à la
machine. Ce logiciel est livré tel quel, sans aucune promesse de performance, quelle
qu'elle soit.

<img src="images/coffret-ouvert.jpg" width="480" alt="Coffret en deux parties, ouvert, avec ses charnières et ses cales ; une règle donne l'échelle">

*Un coffret en deux parties fait avec Leezerd, découpé et monté par Cutty6343.*

*English: see README.md.*

Conçu avec FreeCAD 26.3. Essayé aussi sur les versions 0.19 (Windows et Linux),
0.21, 1.0 et 1.1 (Linux) ; le coffret articulé dans Assembly demande la 1.0 ou plus récente.

## Installer

**Avec le gestionnaire d'extensions de FreeCAD** :

1. Ouvrir les préférences de FreeCAD, page **Gestionnaire d'extensions**.
2. Dans les dépôts personnalisés, ajouter `https://github.com/Cutty6343/Leezerd`, branche
   `main`.
3. Ouvrir le gestionnaire d'extensions (menu Outils), chercher **Leezerd**, l'installer, puis
   redémarrer FreeCAD.

**À la main** (seule façon avec FreeCAD 0.19) : sur la page GitHub, bouton **Code** > **Download ZIP**. Taper
`App.getUserAppDataDir()` dans la console Python de FreeCAD pour connaître son dossier, et y
décompresser le zip dans le sous-dossier `Mod` (à créer s'il n'existe pas). Renommer le dossier
`Leezerd-main` en `Leezerd`, pour obtenir `Mod/Leezerd/InitGui.py`. Redémarrer FreeCAD.

Un problème, une idée : [le signaler sur GitHub](https://github.com/Cutty6343/Leezerd/issues),
avec la version de FreeCAD et le message d'erreur.

## Démarrer

1. Redémarrer FreeCAD, puis choisir l'atelier **Leezerd** dans la liste.
2. **Nouvelle boîte** (ouverte, à couvercle, à glissière ou en deux parties) :
   la boîte apparaît en 3D. Le style se change ensuite dans la propriété Style. Tous les réglages sont dans
   l'éditeur de propriétés (onglet Données).
3. **Mettre à plat** : les pièces sont posées à côté de la boîte, kerf compris.
   Elles se mettent à jour quand on modifie la boîte.
4. **Exporter DXF / SVG / LAC** : choisir `.svg`, `.dxf` ou **Bambu Suite (`.lac`)**
   dans la boîte de dialogue. Les traits sont rouges, en mm.

   Le `.lac` s'ouvre directement dans Bambu Suite, toutes les pièces en
   découpe. Une pièce gravée y est groupée avec ses rainures, poches ou
   traits : tout se déplace ensemble. Ce format n'est pas documenté par Bambu : l'atelier recopie la
   machine, le matériau et les réglages de découpe de ton projet Bambu Suite
   le plus récent qui contient une découpe laser (le chemin et le matériau
   s'affichent dans la vue rapport). Change le matériau dans Bambu Suite si
   besoin. Si une mise à jour de Bambu Suite casse ce format, le SVG reste
   la solution de secours.
5. **Pièce test de serrage / poches / rainures** : à découper une fois par matériau (voir plus bas).

## Mes réglages et matériaux

Aucune valeur n'est à changer dans le code :

- **Enregistrer comme défaut** (barre d'outils) : les réglages de la boîte
  sélectionnée deviennent ceux de chaque nouvelle boîte et de la pièce test.
  « Rétablir les défauts d'origine » (menu) les oublie.
- **Enregistrer le matériau…** : garde sous un nom (par ex. « Peuplier 4 mm »)
  l'épaisseur réelle, le kerf, les jeux et les chanfreins de la boîte
  sélectionnée. Ensuite, choisir ce nom dans la propriété **Materiau** d'une
  boîte recopie ces valeurs. « Supprimer un matériau… » (menu) en retire un.

Ces réglages sont rangés dans les préférences de FreeCAD (fichier user.cfg,
groupe Mod/BoiteLaser) : une mise à jour de l'atelier ne les efface pas.

## Langue

Leezerd suit la langue de FreeCAD : français, sinon anglais. Pour en imposer
une : menu Leezerd > **Langue / Language…**, puis redémarrer FreeCAD. Une boîte
enregistrée dans une langue s'ouvre dans l'autre sans rien changer.

## Réglages

| Groupe | Propriété | Rôle |
|---|---|---|
| Dimensions | Cotes | **Extérieures** (encombrement, couvercle compris) ou **Intérieures** (place dedans ; les épaisseurs sont ajoutées) |
| Dimensions | Longueur, Largeur, Hauteur | Selon le choix fait dans Cotes |
| Dimensions | TailleInterieure, TailleExterieure | Les deux tailles, calculées ; rappelées aussi dans le titre de la fenêtre d'export |
| Dimensions | Epaisseur | 0,1 à 10 mm |
| Dimensions | EpaisseurFond, EpaisseurCouvercle | 0 = comme les parois ; sinon épaisseur du fond, et du couvercle ou du dessus, pris dans une autre planche |
| Style | Style | **Ouverte**, **Couvercle** (charnière), **Glissière** (couvercle coulissant) ou **Deux parties** (un bas et un haut) |
| Style | PositionFond | Affleurant (défaut, créneaux ouverts), Surélevé ½ épaisseur ou Surélevé 1 épaisseur (mortaises fermées, plus solide) |
| Créneaux | LargeurCreneau | Largeur visée d'un créneau (10,5 mm par défaut) |
| Créneaux | TenonsLongueur / Largeur / Hauteur | Nombre de tenons imposé ; 0 = automatique |
| Créneaux | Chanfrein | Chanfrein d'entrée aux coins du bout des tenons (0,4 mm par défaut ; 0 = sans) |
| Ajustement | Materiau | Matériau enregistré ; le choisir recopie ses réglages |
| Ajustement | Ajustement | Serré −0,05 · Standard 0 · **Collé +0,05** · Libre +0,10 mm |
| Ajustement | Jeu | Créneau femelle moins tenon, en mm (le modifier passe en « Personnalisé ») |
| Ajustement | Kerf | Largeur du trait laser (0,35 mm par défaut, mesuré sur un laser 40 W en contreplaqué 3,6 mm). Valeur propre à chaque objet : une boîte déjà créée garde la sienne ; appliqué à la mise à plat |
| Ajustement | KerfFond, KerfCouvercle | 0 = comme Kerf ; sinon trait laser dans la planche du fond ou du couvercle |
| Glissière | TypeGlissiere | **Baguettes collées** contre les côtés, ou **Rainures gravées** dans les côtés |
| Glissière | ProfondeurRainure, JeuFondRainure | Rainures : profondeur (0 = 40 % de l'épaisseur) ; espace entre le couvercle et le fond de chaque rainure (0,5 mm) |
| Glissière | HauteurBaguette | Hauteur de bois au-dessus du couvercle : baguettes, ou bande au-dessus des rainures (5 mm) |
| Glissière | JeuGlissiere | Jeu au-dessus et de chaque côté du couvercle (0,3 mm) |
| Glissière | ChanfreinCouvercle | Chanfrein d'entrée aux deux coins arrière du couvercle (0,5 mm ; 0 = sans) |
| Glissière | PriseCouvercle, DiametrePrise | Pouce gravé, Trou ou Aucune ; diamètre 14 mm |
| Deux parties | HauteurHaut | Hauteur extérieure du haut ; 0 = un tiers, ou plus si les tenons ou les ferrures le demandent. Le bas prend le reste (affiché dans HauteursHautBas) |
| Deux parties | Assemblage | **Bordure intérieure**, **Charnières extérieures** ou **Charnières et bordure** |
| Deux parties | DepassementBordure, DescenteBordure | De combien la bordure dépasse du bas (0 = automatique : 5 mm, moins avec des ferrures) et y descend (0 = jusqu'au fond) |
| Deux parties | PositionCharniere, EntraxeCharniere, DistanceCharniere | Du côté de la boîte au milieu de la charnière (0 = un quart de la longueur) ; entre les deux trous d'une aile ; du joint aux trous |
| Deux parties | Fermoir, EntraxeFermoir…, DistanceFermoir… | Trous du fermoir, réglés à part pour le haut et le bas (entraxe 0 = un seul trou) |
| Deux parties | DiametreTrouFerrure, CalesFerrures | Avant-trous des vis (1,5 mm) ; cales à coller derrière les ferrures |
| Couvercle | JeuCouvercle | Jeu autour du couvercle et de l'axe de charnière |
| Couvercle | LargeurLanguette | 0 = auto (longueur / 3) ; valeur utilisée dans Infos > LanguetteUtilisee |
| Couvercle | FermetureLanguette | **Serrée** (−0,20 mm, le couvercle tient seul) ou **Libre** (+0,30 mm, pour un aimant) |
| Couvercle | JeuLanguette | Encoche moins languette en mm (le modifier passe en « Personnalisé ») |
| Couvercle | ChanfreinEncoche | Chanfrein d'entrée aux coins hauts de l'encoche (0,5 mm par défaut ; 0 = sans) |
| Couvercle | TypeCharniere | **Oreilles** (axe carré dans des oreilles des côtés), **Vis** (une vis traverse chaque côté et entre dans la tranche du couvercle) ou **Barrette** (axe carré collé sous le couvercle, boîtes empilables) |
| Couvercle | DiametreTrouVis | Charnière à vis : trou de passage dans les côtés (2,8 mm pour une vis autotaraudeuse de 2,6) |
| Couvercle | JeuBarrette | Charnière à barrette : espace entre la barrette et le haut de la paroi arrière (0,5 mm) ; plus grand = ouverture plus large |
| Couvercle | Aimants | Aucun, 5 × 1, 6 × 2 ou Personnalisé : deux logements gravés sous le couvercle, aux coins avant |
| Couvercle | DiametreAimant, EpaisseurAimant | Cotes de l'aimant (les modifier passe en « Personnalisé ») |
| Couvercle | JeuAimant | Diamètre du logement moins celui de l'aimant (0,1 mm) |
| Couvercle | DistanceBordAimant, DistanceCoteAimant | Du bord avant (1 mm) et du bord latéral (5 mm) du couvercle au logement |
| Laser poches | PuissanceRainure, VitesseRainure, PassesRainure | Mêmes réglages pour les rainures de glissière ; 0 = comme les poches |
| Laser poches | PuissancePoche, VitessePoche, PassesPoche | Réglages laser des logements d'aimants (%, mm/s, passes), écrits dans le .lac ; 0 = réglage du matériau dans Bambu Suite |
| Couvercle | SaillieLanguette | Dépassement de la languette devant la boîte, pour l'ouvrir |

Le champ **Etat** (groupe Infos) affiche un message si les dimensions sont
incohérentes. Les groupes Couvercle, Glissière, Deux parties et Laser poches
ne s'affichent que pour les styles qui s'en servent.

## Fond ou dessus d'une autre épaisseur

Dès qu'une épaisseur (ou un kerf) diffère, la mise à plat sépare les planches
et l'export écrit un fichier par planche, par exemple
`Boite_parois_3.6mm.lac` et `Boite_fond_5mm.lac`. Dans Bambu Suite, choisir le
bon matériau pour chacun : l'atelier y recopie toujours celui du dernier projet.

## Couvercle à glissière

Le couvercle coulisse vers l'avant, entre deux baguettes collées en haut de
chaque côté : une au ras du dessus, l'autre juste sous le couvercle. La face
avant s'arrête sous le couvercle pour le laisser sortir. Les cotes intérieures
sont mesurées **entre les baguettes** ; dessous, la place est plus large de
deux épaisseurs.

Montage : coller la boîte, puis les baguettes basses au ras du haut de la face
avant, de l'intérieur de l'avant à l'arrière. Poser le couvercle avec une cale
de papier dessus, puis coller les baguettes hautes au ras du haut des côtés.
Sortir le couvercle avant que la colle prenne.

**Rainures gravées** : pas de baguettes, le couvercle coulisse dans deux
rainures gravées sur la face intérieure des côtés, comme sur les vieux
plumiers. Ces deux pièces sont posées face intérieure vers le haut : ne pas les
retourner avant de graver.

> **Attention aux planches fines.** Une rainure enlève 40 % de l'épaisseur.
> Sous 5 mm, il reste trop peu de bois : le côté peut casser ou se percer.
> Préférer alors les baguettes collées. Le champ Etat le rappelle.

La profondeur dépend du bois et du nombre de passes : l'essayer sur la pièce
test, puis reporter la profondeur mesurée dans ProfondeurRainure et les passes
dans PassesRainure.

Le creux pour le pouce est une gravure pleine : régler sa profondeur (1 mm
environ) avec PuissancePoche, VitessePoche et PassesPoche.

## Boîte en deux parties

**Bordure intérieure** : quatre bandes collées contre les parois du bas
dépassent et guident le haut. Elles descendent jusqu'au fond, donc se placent
seules. Le haut et le bas étant alignés, la partie qui dépasse touche
exactement les parois du haut : la **poncer légèrement** à l'extérieur pour
que le haut glisse. Les cotes intérieures sont mesurées dans la bordure.

**Charnières extérieures** : les avant-trous de deux charnières (derrière) et
d'un fermoir (devant) sont percés au laser. Mesurer d'abord la quincaillerie :
les valeurs par défaut conviennent à de petites charnières de 16 × 13,5 mm et
à un petit fermoir à crochet, tous deux courants en laiton vieilli. Les cales se
collent à l'intérieur, contre le joint, derrière chaque ferrure. Les vis
fournies avec ces ferrures (8,2 mm tête comprise) vont avec du bois de 3,6 mm :
une fois vissées, elles s'arrêtent au ras de la cale.

<img src="images/coffret-charnieres.jpg" width="380" alt="Coffret en deux parties, vu de derrière, avec ses deux charnières en laiton vieilli">
<img src="images/coffret-fermoir.jpg" width="380" alt="Le même coffret vu de devant, avec son fermoir">

*Le même coffret fermé : charnières derrière, fermoir devant.*

**Voir les ferrures** : sélectionner la boîte, puis cliquer sur **Coffret monté
avec ferrures**. Le bas et le haut apparaissent avec leurs charnières, leur
fermoir et leurs vis, à la place de la boîte. L'angle **Ouverture** du haut
(0 à 180°) l'ouvre. Les trous suivent les cotes de la boîte ; la forme des
ferrures est simplifiée, et rien de tout cela ne part à la découpe.

**Coffret articulé dans Assembly** crée un assemblage FreeCAD : le bas est fixe,
le haut pivote sur ses charnières. Activer l'assemblage par un double clic dans
l'arbre, puis tirer le haut avec la souris. Il s'arrête fermé (0°) et rabattu contre
la paroi arrière (-180°) ; ces limites se changent dans la liaison « Charnières ».
Dans un assemblage existant, insérer les deux objets du coffret monté et les
relier par une liaison pivot (Revolute) entre deux charnons qui se touchent.

## Couvercle à charnière

Les quatre parois montent jusqu'à la hauteur totale. Le couvercle se loge
entre elles, au ras du dessus. Sa bande arrière (section épaisseur ×
épaisseur) dépasse de chaque côté et tourne dans un trou rond percé dans une
petite oreille des côtés. À l'avant, une languette repose dans une encoche de
la face avant et dépasse un peu pour servir de prise. Le couvercle s'ouvre
jusqu'à environ 120°.

Montage : glisser les deux bouts de l'axe dans les trous des côtés **avant**
de coller l'avant et l'arrière.

**Charnière à vis** : pas d'oreilles. Chaque côté est percé au laser pour le
passage d'une vis (par exemple autotaraudeuse 2,6 mm). Le laser ne peut pas
percer la tranche du couvercle : un trait gravé (en bleu dans les exports,
« gravure » dans le .lac) marque sur le dessus du couvercle, au bord de
chaque tranche, l'endroit de l'avant-trou à percer à la main, au milieu de
l'épaisseur (environ 2 mm pour une vis de 2,6). Le trou étant centré sur la
mi-épaisseur, il reste peu de bois au-dessus avec une planche fine : le
champ Etat le signale.

**Charnière à barrette** : rien ne dépasse du dessus, les boîtes s'empilent.
Une barrette carrée (épaisseur × épaisseur, de la longueur de la boîte)
tourne dans un trou rond de chaque côté, juste sous le couvercle, qui est
collé dessus. La paroi arrière est abaissée de deux épaisseurs plus
JeuBarrette pour laisser passer le couvercle : fermée, l'ouverture est
masquée par la barrette et le bord du couvercle. Le couvercle s'ouvre un peu
au-delà de 90° et s'appuie sur la paroi arrière. Pour l'ouvrir davantage,
limer un chanfrein sur l'arête haute extérieure de cette paroi, ou augmenter
JeuBarrette.
Montage : coller la boîte, enfiler la barrette par un trou des côtés, puis
coller le couvercle dessus, bord arrière au ras de la barrette, sans mettre
de colle dans les trous.

**Aimants** : les logements sont des gravures pleines (cercles noirs dans le
SVG, calque POCHE dans le DXF, « gravure pleine » dans le .lac). Leur
profondeur dépend de la puissance, de la vitesse et du nombre de passes : avec
le .lac, ces réglages viennent de la boîte (PuissancePoche, VitessePoche,
PassesPoche) ; avec SVG ou DXF, ils se font dans le logiciel du laser. À
mettre au point sur la pièce test, puis à garder avec « Enregistrer le
matériau… ». La face gravée du couvercle se
monte vers l'intérieur : il suffit de le retourner, il est symétrique.

## Conseils de montage

- Saisir l'épaisseur **mesurée** de la planche (un contreplaqué « 4 mm » fait
  souvent 3,6 mm), sinon les tenons dépassent ou restent en retrait.
- Avant d'emboîter, **limer légèrement les arêtes du bout des tenons** dans
  l'épaisseur : le laser coupe d'équerre et le premier pli du contreplaqué
  a tendance à s'effriter si on force.

## Pièce test de serrage / poches / rainures

Un tenon de largeur exacte, et une barre de 5 créneaux, du plus
serré au plus libre, repérés par 1 à 5 petits trous. Par défaut :

| Trous | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Jeu (mm) | −0,10 | −0,05 | 0,00 | +0,05 | +0,10 |

Une troisième pièce porte des poches d'aimants : une rangée par diamètre
(`DiametresAimants`, 5 et 6 mm), une poche par jeu (`JeuxAimants`, 0, +0,1 et
+0,2 mm en partant du petit trou). Elle sert à choisir **JeuAimant** et à
régler la profondeur de gravure : `PuissancesPoches` donne une puissance par
colonne (par ex. 80, 90, 100), `VitessePoche` et `PassesPoche` valent pour
toutes les poches.

Une quatrième pièce porte trois rainures de glissière, à partir du petit trou :
jeux de 0,2, 0,3 et 0,4 mm (`JeuxRainures`), en 2, 3 et 4 passes
(`PassesRainures`, .lac seulement). Y glisser le bord d'une chute de la planche
du couvercle pour choisir **JeuGlissiere**, et mesurer les profondeurs au pied à
coulisse. Vider `JeuxRainures` pour s'en passer.

La liste exacte s'affiche dans la propriété **Reperes** de la pièce test.
Réglages : `JeuMin` (créneau n° 1), `PasJeu`, `NombreCreneaux`, `Kerf`.

Découper avec le même kerf que la boîte, essayer le tenon dans chaque
créneau, puis reporter dans la boîte le jeu du créneau qui convient (pour du
collé : celui où le tenon entre à la main sans forcer ni flotter). Si tous
sont trop lâches, le trait réel du laser est plus large que le kerf saisi :
augmenter le **Kerf** resserre tout d'autant.

## Auteurs

- Concept, choix de conception, mesures et essais de découpe : **Cutty6343**.
- En toute transparence : le code, les traductions, le logo et l'essentiel de ce
  mode d'emploi ont été écrits par **Claude** (Opus 5.6, Anthropic), sous la direction de
  Cutty6343.
- La géométrie a été vérifiée par des tests automatiques, et certaines boîtes ont
  été découpées et assemblées pour de vrai. Toujours essayer un nouveau réglage
  sur une chute.

## Licence

Leezerd est un logiciel libre, sous licence **GNU LGPL 2.1 ou ultérieure**, comme
FreeCAD (texte complet, en anglais, dans `LICENSE`). Chacun peut l'utiliser, le modifier
et le partager ; une version modifiée que l'on diffuse doit rester sous cette licence,
avec son code. Les boîtes fabriquées avec Leezerd ne sont soumises à aucune condition.

## Fichiers

- `boitelaser_core.py` : géométrie (sans interface)
- `boitelaser_objets.py` : objets paramétriques
- `boitelaser_export.py` : écriture SVG, DXF (R12) et Bambu Suite
- `boitelaser_commandes.py`, `InitGui.py` : barre d'outils et menu
- `boitelaser_prefs.py` : défauts et matériaux
- `boitelaser_langue.py`, `traductions/` : langues. Pour traduire, remplir une
  colonne de `traductions/textes.csv`, puis lancer `outils/textes.py`
