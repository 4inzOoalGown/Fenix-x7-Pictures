[English](README.md) · [Deutsch](README.de.md) · [Español](README.es.md) · **Français**

# Fenix 7 / 7X Pictures – galerie photo pour montres Garmin

> **Statut (4 décembre 2026, version 1.5.0) :** Ce projet est terminé et n'est plus développé activement. La version actuelle fonctionne et reste disponible. Les questions dans les Discussions sont les bienvenues, mais aucune réponse ni correction ne peut être promise.

Regarde tes propres photos **hors ligne** sur une Garmin Fenix 7 / 7X, avec un zoom jusqu'à 4× et un déplacement
avec les boutons ou l'écran tactile. Pas besoin de smartphone, de Wi-Fi ni de compte sur la montre.

Les photos arrivent sur la montre avec le **Foto-Uploader** :
1. Branche la montre en USB.
2. Glisse les photos dans la fenêtre et recadre-les si tu veux.
3. Clique sur « Envoyer sur la montre ».

![Foto-Uploader : les photos telles que la montre les affiche](docs/screenshot.png)

![Recadrage avec aperçu de la montre en direct](docs/crop.png)

## Téléchargement et installation (Windows)

1. Dans **[Releases](https://github.com/4inzOoalGown/fenix-x7-pictures/releases/latest)**, télécharge **`Foto-Uploader-Setup.exe`** et ouvre-le.
2. Si Windows affiche « Windows a protégé votre ordinateur » : clique sur **Informations complémentaires** puis sur **Exécuter quand même**. Ce message apparaît car le programme n'est pas signé avec un certificat payant.
3. Installe-le. Aucun droit administrateur n'est nécessaire, Python et Java sont déjà inclus.
4. Lance **Foto-Uploader** depuis le raccourci du bureau. La première fois, un assistant te guide dans la configuration initiale du Connect IQ SDK gratuit de Garmin. Cela prend environ 10 minutes et nécessite un compte Garmin. Garmin n'autorise pas la distribution du SDK.

Ensuite : branche la montre en USB, glisse les photos, clique sur **Envoyer sur la montre**.

Le programme et les textes de la montre existent en **français, anglais, allemand et espagnol**. La langue suit celle de Windows et peut être changée en haut à droite.

## Version portable (clé USB)

1. Télécharge **`Foto-Uploader-portable.zip`** dans les [Releases](https://github.com/4inzOoalGown/fenix-x7-pictures/releases/latest) et décompresse-le sur une clé USB.
2. Lance **`Foto-Uploader.exe`** depuis la clé. Les photos, les archives, les réglages et la clé développeur sont enregistrés sur la clé.
3. Pour l'utiliser sur des PC sans configuration Garmin : sur un PC où le Garmin SDK est configuré, ouvre **Réglages → Version portable** et clique sur **Copier le Garmin SDK dans le dossier du programme** (une fois, environ 300–700 Mo). Ensuite la clé fonctionne sur n'importe quel PC Windows.

Ne copie le Garmin SDK que pour ton propre usage – ne partage pas une clé ou un dossier qui le contient.

## Fonctions

- **Foto-Uploader** (Windows, fenêtre dédiée) :
  - Ajouter, trier et retirer des photos par glisser-déposer. JPG, PNG, WEBP et HEIC sont pris en charge.
  - **Vue montre :** chaque photo est affichée comme sur l'écran rond avec ses 64 couleurs.
  - **Recadrage** avec aperçu de la montre en direct. Le cercle jaune montre ce qui est visible sur la montre. L'original reste inchangé.
  - Sept photos d'exemple pour essayer, chargées en un clic.
  - **Archives :** les photos retirées vont dans les archives (avec leur recadrage) – tu peux les récupérer ou les supprimer définitivement.
  - Détecte automatiquement si la montre est branchée en USB et prévient si le modèle ne correspond pas.
  - Un clic traite les photos, crée l'app et la copie sur la montre.
  - Si la montre n'est pas encore branchée, le programme attend qu'elle soit détectée.
  - Si les photos et les réglages n'ont pas changé, l'app n'est pas recréée et elle est copiée directement.
  - La version précédente est sauvegardée automatiquement dans `backup\`.
- **Cadran « Photo Face » :** ta photo comme cadran avec heure, date, batterie, pas, fréquence cardiaque ou texte perso – tout s'active, se désactive et se trie sur le PC. En couleur, niveaux de gris ou noir et blanc contrasté, image fixe ou diaporama avec intervalle au choix.
- **App sur la montre :**
  - Parcourir les photos avec UP/DOWN ou en balayant.
  - Zoom de 1× à 4× : les niveaux sont calculés à partir des photos originales et restent donc nets.
  - **Double appui** zoome sur l'endroit touché. Il y a aussi des boutons +/− à l'écran et START/UP/DOWN.
  - Déplacer la partie visible avec les boutons, en balayant ou en faisant glisser le doigt.
  - Diaporama et infos sur la photo.
  - Traitement d'image pour l'écran MIP 64 couleurs : saturation, contraste, netteté, tramage.

## Montres prises en charge

| Modèle | Réglage |
|---|---|
| Fenix 7X, 7X Solar, 7X Sapphire Solar | `fenix7x` (par défaut) |
| Fenix 7, 7 Solar, 7 Sapphire Solar | `fenix7` |

Non pris en charge : Fenix 7S et les modèles Pro, qui ont leurs propres profils d'appareil.

## Commandes sur la montre

| | Boutons | Écran tactile |
|---|---|---|
| Photo suivante / précédente | DOWN / UP | balayer vers la gauche / droite |
| Agrandir | START, puis UP | double appui (zoome sur l'endroit) ou (+) |
| Réduire | DOWN (sous 1,5× retour à la vue normale) | (−), ou double appui au niveau maximal |
| Déplacer la partie visible | START passe à Haut/Bas ou Gauche/Droite | faire glisser ou balayer avec le doigt |
| Retour à la vue normale | BACK | |
| Infos, diaporama | maintenir UP | |

Le zoom à deux doigts n'est pas possible car les montres Garmin ne transmettent pas les gestes multitouch aux apps.

## Sans installateur (pour les développeurs, environ 20 minutes une fois)

1. Installe **Python 3** depuis [python.org](https://www.python.org/downloads/) et coche **« Add python.exe to PATH »**.
2. Installe **Java**, par ex. [Eclipse Temurin](https://adoptium.net/), et coche « Add to PATH » et « Set JAVA_HOME ».
3. Configure le **Garmin Connect IQ SDK** : installe le [SDK Manager](https://developer.garmin.com/connect-iq/sdk/), puis télécharge le SDK le plus récent et, dans « Devices », ton modèle de montre (par ex. *fenix 7X*).
4. Télécharge ce projet : bouton vert **Code → Download ZIP**, puis décompresse-le.
5. Double-clique sur **`FOTO_UPLOADER.bat`**. L'interface s'ouvre dans le navigateur ; laisse la fenêtre noire ouverte.

Au premier démarrage, le programme installe les paquets Pillow et cryptography et crée lui-même la clé de signature (developer key).
`BUILD_APP.bat`, `INSTALL_APP.bat` et `TEST_SIMULATOR.bat` fonctionnent toujours sans interface.
La première création avec zoom prend quelques minutes ; avec « jusqu'à 2× » ou « pas de zoom », c'est bien plus rapide.
Tous les réglages, le dépannage et les détails techniques : [manuel (anglais)](docs/manual.md).

## Fonctionnement

Les apps Connect IQ ne peuvent pas lire n'importe quel fichier image dans la mémoire de la montre. C'est pourquoi
les photos sont **intégrées dans l'app** comme ressources lors de sa création :

- `tools/build.py` adapte les photos à l'écran rond.
- Pour chaque niveau de zoom, il découpe la photo en tuiles.
- Ensuite il compile l'app avec le compilateur Garmin `monkeyc`.

La montre ne charge que les tuiles visibles, elle a donc besoin de peu de mémoire.

| Fichier | Rôle |
|---|---|
| `tools/uploader.py`, `tools/uploader.html`, `FOTO_UPLOADER.bat` | Foto-Uploader (serveur web local uniquement sur `127.0.0.1`) |
| `tools/i18n.py` | textes en anglais, allemand, espagnol et français |
| `tools/build.py` | traitement d'image, tuiles de zoom, compilation |
| `tools/install_app.ps1` | détecter la montre et copier l'app en USB (MTP) dans `GARMIN\Apps` |
| `source/*.mc` | l'app de la montre (Monkey C) |
| `einstellungen.ini` | réglages (les noms des réglages sont en allemand pour la compatibilité) |
| `samples/` | photos d'exemple |
| `tests/` | tests automatiques (exécutés sur GitHub avant chaque build) |
| `packaging/`, `.github/workflows/windows.yml` | créent le programme Windows et l'installateur (GitHub Actions) |

## Aide

- **Questions et aide :** [Discussions](https://github.com/4inzOoalGown/fenix-x7-pictures/discussions) – tu peux écrire en français.
- **Quelque chose ne marche pas :** [signale un problème](https://github.com/4inzOoalGown/fenix-x7-pictures/issues/new/choose). Ajoute le texte de « Afficher les détails » du Foto-Uploader.
- Ne publie jamais ta clé développeur.

## Confidentialité

Tes photos restent sur ton PC et ta montre. Le Foto-Uploader n'est accessible que depuis ton propre PC et
n'envoie rien sur internet. Seule l'installation unique des paquets Python avec `pip` (version développeur) utilise internet.

Les dossiers `photos/`, `resources/photos/`, `vorschau/`, `bin/` et `developer_key/` sont exclus du dépôt via
`.gitignore`. **Ne publie et ne partage jamais la clé développeur.**

## Photos d'exemple

Les paysages de `samples/` sont générés par un programme, ce ne sont pas des photos. Comme le code, ils sont sous licence MIT.

## Clause de non-responsabilité

L'utilisation se fait à tes propres risques. Le Foto-Uploader et l'app de la montre sont un projet amateur gratuit sans aucune garantie. Aucune responsabilité n'est assumée pour les dommages à la montre, au PC ou aux données, dans la mesure permise par la loi. Ce n'est pas un produit officiel Garmin et Garmin n'en assure pas le support.

## Licence

[MIT](LICENSE). Tu peux utiliser, modifier et partager le programme librement, mais sans aucune garantie.

Le programme Windows contient Python et l'environnement Java Eclipse Temurin (GPLv2 avec Classpath Exception, textes de licence dans le dossier `jre\legal`).

Garmin, Fenix et Connect IQ sont des marques de Garmin Ltd. ou de ses filiales. Ce projet est un projet amateur privé
sans lien avec Garmin. Le Connect IQ SDK n'est pas inclus et est soumis à la licence de Garmin.
