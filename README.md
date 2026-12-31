# Soundscaper Flatpak — dépôt personnel, mis à jour depuis les releases officielles

Ce dépôt empaquette l'application Linux officielle **Soundscaper**
(`LeoWattenberg/Soundscaper`, licence AGPL-3.0) en Flatpak et la publie comme
dépôt Flatpak personnel sur GitHub Pages.

## Pourquoi ce dépôt existe

Soundscaper est une réimplémentation libre d'Audacity 4 (design d'origine,
par l'ancien designer d'Audacity 4) disponible sur le web et en desktop, avec
en plus des fonctions d'Audacity 3 manquantes dans Audacity 4 (macros, effets,
analyseurs, VAMP/LADSPA), un project bin, des pistes vidéo, bus/sends,
automatisation, effets temps réel, mètre EBU R128 et des plugins IA locaux.
Elle importe et exporte les projets Audacity AUP/AUP3/AUP4.

- Soundscaper n'est **pas sur Flathub** ; son bundle Flatpak officiel est un
  fichier unique (branche `nightly`) qui donne **accès à tout le système de
  fichiers** (`--filesystem=host`) et ne dispose pas de remote Flatpak pour
  les mises à jour automatiques.
- Ce dépôt fournit un **remote Flatpak personnel signé**, avec permissions
  ciblées, construit par GitHub Actions à partir du `.deb` officiel, et mis à
  jour quotidiennement au fil des releases (des release candidates, toutes
  marquées pré-release en amont).
- Les mises à jour sont ensuite assurées par `uupd` sur Bluefin
  (`flatpak update --user`).

Ce dépôt n'est **pas affilié à Mindscaper**, n'est pas officiel et n'est pas
publié sur Flathub. Il utilise l'identifiant Flatpak officiel
`org.soundscaper.desktop`.

## Chaîne de confiance

| Élément | Qui le contrôle / ce qui est vérifié |
|---|---|
| Code de l'application | `.deb` `Soundscaper-<tag>-linux-x64.deb` téléchargé **uniquement** depuis `github.com/LeoWattenberg/Soundscaper/releases/...` (URL, SHA-256 et taille épinglés dans le manifeste, digest fourni par l'API GitHub). |
| Version amont | Dernière release publiée non-draft (les RC sont des pré-releases assumées et sont suivies automatiquement). |
| Empaquetage Flatpak | Fichiers de ce dépôt (`apply_extra.sh`, wrapper, `.desktop`, métadonnées, icônes), construits par GitHub Actions. |
| Mise à jour du manifeste | `scripts/resolve-release.py`, exécuté par le workflow planifié. |
| Signature du dépôt Flatpak | Clé GPG dédiée, **clé privée stockée uniquement dans les secrets GitHub Actions** ; clé publique dans `soundscaper.flatpakrepo`. |
| Hébergement | GitHub Pages pour ce dépôt. |

Ce que cela ne garantit pas :

- le compte GitHub propriétaire de ce dépôt (et ses secrets Actions) contrôle
  les mises à jour publiées ici ;
- Soundscaper est un projet **jeune** et ses releases sont des **RC** :
  gardez vos originaux et testez sur des copies avant de gros travaux.

## Permissions du Flatpak

- **affichage** : X11/XWayland (comme le bundle upstream, Electron + Vulkan y
  est plus fiable), IPC, PulseAudio, GPU (`--device=dri`) ;
- **fichiers** : `Musique`, `Documents`, `Téléchargements`, `Vidéos` (les
  autres emplacements passent par le portail de choix de fichiers) — **pas
  d'accès à tout le home** contrairement au bundle upstream ;
- **réseau** : fonctions optionnelles (téléchargement de modèles IA,
  Freesound) et vérification de mise à jour ;
- notifications et trousseau (`org.freedesktop.Notifications`,
  `org.freedesktop.secrets`) ;
- **pas d'accès** au reste du système ni `flatpak-spawn`.

Vérifier après installation :

```bash
flatpak info --user --show-permissions org.soundscaper.desktop
```

## Comment ça marche

- Le Flatpak utilise **extra-data** : le manifeste et les petits fichiers de
  métadonnées sont hébergés ici, et le `.deb` officiel (≈ 371 Mo, Electron +
  codecs + hôtes natifs) est téléchargé par Flatpak depuis GitHub à
  l'installation/mise à jour (SHA-256 épinglé).
- `apply_extra` décompresse `/opt/Soundscaper` dans `/app/extra/Soundscaper` ;
  le wrapper `/app/bin/soundscaper` lance Electron avec `--no-sandbox`
  (remplace `zypak-wrapper` du bundle upstream) et `--ozone-platform=x11`.

## Installer

```bash
flatpak remote-add --user --if-not-exists soundscaper \
  https://y-solo.github.io/soundscaper-flatpak/soundscaper.flatpakrepo
flatpak install --user soundscaper org.soundscaper.desktop
```

Les mises à jour sont ensuite assurées par `uupd` sur Bluefin
(`flatpak update --user`). Mise à jour manuelle :

```bash
flatpak update --user org.soundscaper.desktop
```

Lancer l'application : `flatpak run --user org.soundscaper.desktop` (ou
l'entrée « Soundscaper » du menu). Elle peut aussi ouvrir les fichiers
`.sscape`, `.scape` et `.aup3`/`.aup4` (si l'association MIME est choisie).

## Limites connues (sandbox)

- **Hôte natif / plugins VST3-CLAP-JUCE** : le « professional native host » de
  Soundscaper vérifie que tous les parents de l'interpréteur ELF (jusqu'à `/`)
  appartiennent à root. Dans un Flatpak, `/`, `/usr` et `/app` appartiennent à
  l'utilisateur : ce composant refuse donc de démarrer. Le wrapper désactive
  la découverte de plugins au premier lancement pour éviter la boîte d'erreur
  « Plugin scan completed with errors » ; **l'édition, le montage, les effets
  intégrés, l'import/export audio et AUP3/AUP4 fonctionnent** (moteur
  WebAssembly/WebAudio intégré). Pour les plugins natifs VST3 ou l'hôte IA
  « professionnel », utilisez l'AppImage ou le `.deb` officiels sur l'hôte.
- **Mises à jour** : la vérification intégrée est désactivée dans les réglages
  par défaut ; les mises à jour passent par ce remote Flatpak (`uupd`). Vous
  pouvez la réactiver dans les préférences de l'application.
- Les releases amont sont des **release candidates** (pré-releases) : le
  dépôt les suit automatiquement, avec le risque de régressions inhérent.

## Vérifier ce qui est installé

1. Lire le manifeste : `org.soundscaper.desktop.yml` (URL, SHA-256, taille
   dans le bloc `BEGIN MANAGED EXTRA-DATA`).
2. Lire le workflow : `.github/workflows/publish.yml`.
3. Après installation :
   `flatpak info --user --show-permissions org.soundscaper.desktop`.
