# Zim — plugin « Thèmes »

🇬🇧 [English](README.md) · 🇫🇷 **Français**

Plugin pour [Zim Desktop Wiki](https://zim-wiki.org) qui ajoute un onglet
**Thèmes** dans *Édition → Préférences* pour changer l'apparence de Zim en un clic.

![Onglet Thèmes dans les Préférences](screenshots/tab-fr.png)

## Fonctionnalités

- **9 thèmes intégrés** : Ardoise, Clair classique, Sombre, Sépia, Arctique, Monokai,
  Forêt, Lavande et Contraste élevé, ainsi que « Aucun » pour garder l'apparence
  GTK habituelle.
- **Aperçu en direct** : le thème s'applique dès qu'on clique dessus.
  *Valider* le garde, *Annuler* revient au précédent.
- **Thème complet** : fond et texte de la page, panneau latéral, barre de chemin,
  mais aussi titres, liens, étiquettes, code, surlignage et texte barré.
  Les thèmes sombres activent aussi la variante sombre du thème GTK.
- **Thèmes personnels** : n'importe quel fichier `.css` déposé dans
  `~/.local/share/zim/themes/` apparaît dans la liste.
- **Désactivation propre** : désactiver le plugin remet Zim exactement comme avant.
- **Français et anglais** : l'interface suit la langue de Zim.

![Les thèmes intégrés](screenshots/themes.png)

## Installation

1. Copier le dossier `themes` dans le dossier des plugins de Zim :

   ```bash
   git clone https://github.com/GalouFR/zim-plugin-themes.git
   mkdir -p ~/.local/share/zim/plugins
   cp -r zim-plugin-themes/themes ~/.local/share/zim/plugins/themes
   ```

2. Relancer Zim.
3. Dans *Édition → Préférences → Greffons*, cocher **Thèmes**.
4. Rouvrir *Édition → Préférences* : l'onglet **Thèmes** apparaît en dernier.

Le thème peut aussi être choisi depuis *Préférences → Greffons → Thèmes → Configurer*.

## Créer son propre thème

Copier [`examples/Océan.css`](examples/Océan.css) dans `~/.local/share/zim/themes/`,
le renommer et l'adapter. Le nom du fichier, sans `.css`, est le nom affiché,
suivi de *(personnel)*.
Il faut relancer Zim pour qu'un nouveau fichier apparaisse dans la liste.

Éléments de Zim utilisables en CSS :

| Sélecteur | Élément |
|---|---|
| `#zim-pageview`, `#zim-pageview text` | zone de texte de la page |
| `#zim-pageview selection` | texte sélectionné |
| `#zim-sidepane` | panneau latéral |
| `#zim-pageindex` | arborescence des pages |
| `.zim-pathbar-path-button` | boutons de la barre de chemin |

Les thèmes personnels ne changent que l'interface. Les couleurs du texte (titres,
liens, code) restent celles de `~/.config/zim/style.conf`.

Pour ajouter un thème intégré avec les couleurs du texte, il suffit d'ajouter une
entrée au dictionnaire `BUILTIN_THEMES` dans `themes/__init__.py`.

## Fonctionnement

- Les styles sont appliqués avec une priorité juste au-dessus de
  `~/.config/gtk-3.0/gtk.css` : le thème choisi l'emporte sur d'éventuelles
  règles Zim dans ce fichier. Le choix « Aucun » rend la main à `gtk.css`.
- Zim n'offre pas d'API pour ajouter un onglet aux Préférences. Le plugin
  complète donc la fenêtre des Préférences à son ouverture. Si une future version
  de Zim change cette fenêtre, l'onglet peut ne plus apparaître, mais Zim continue
  de fonctionner et le thème reste réglable depuis *Greffons → Thèmes → Configurer*.

## Traductions

Les textes de l'interface sont dans le dictionnaire `STRINGS` de `themes/__init__.py`.
La langue est choisie d'après `LANGUAGE`, `LC_ALL`, `LC_MESSAGES` ou `LANG`,
comme Zim ; toute autre langue que le français affiche l'anglais.

## Compatibilité

Testé avec Zim 0.76 (GTK 3, Python 3) sous Linux.

## Licence

[MIT](LICENSE)
