# Zim — Themes plugin

🇬🇧 **English** · 🇫🇷 [Français](README.fr.md)

A plugin for [Zim Desktop Wiki](https://zim-wiki.org) that adds a **Themes** tab
to *Edit → Preferences*, so you can change Zim's look in one click.

![Themes tab in the Preferences dialog](screenshots/tab-en.png)

## Features

- **9 built-in themes**: Slate, Classic light, Dark, Sepia, Arctic, Monokai,
  Forest, Lavender and High contrast, plus *None* to keep your usual GTK look.
- **Live preview**: a theme is applied as soon as you click it.
  *OK* keeps it, *Cancel* restores the previous one.
- **Complete theming**: page background and text, side pane, path bar, and also
  headings, links, tags, code, highlights and strikethrough text.
  Dark themes also switch GTK to its dark variant.
- **Custom themes**: any `.css` file placed in `~/.local/share/zim/themes/`
  shows up in the list.
- **Clean uninstall**: disabling the plugin puts Zim back exactly as it was.
- **English and French**: the interface follows Zim's language.

![The built-in themes](screenshots/themes.png)

## Installation

1. Copy the `themes` folder into Zim's plugin folder:

   ```bash
   git clone https://github.com/GalouFR/zim-plugin-themes.git
   mkdir -p ~/.local/share/zim/plugins
   cp -r zim-plugin-themes/themes ~/.local/share/zim/plugins/themes
   ```

2. Restart Zim.
3. In *Edit → Preferences → Plugins*, enable **Themes**.
4. Reopen *Edit → Preferences*: the **Themes** tab is the last one.

The theme can also be picked from *Preferences → Plugins → Themes → Configure*.

## Creating your own theme

Copy [`examples/Océan.css`](examples/Océan.css) to `~/.local/share/zim/themes/`,
rename it and edit it. The file name, without `.css`, is the name shown in the list,
followed by *(custom)*.
Restart Zim for a new file to appear.

Zim elements you can style with CSS:

| Selector | Element |
|---|---|
| `#zim-pageview`, `#zim-pageview text` | page text area |
| `#zim-pageview selection` | selected text |
| `#zim-sidepane` | side pane |
| `#zim-pageindex` | page tree |
| `.zim-pathbar-path-button` | path bar buttons |

Custom themes only change the interface. Text colors (headings, links, code)
stay those of `~/.config/zim/style.conf`.

To add a built-in theme with text colors, add an entry to the `BUILTIN_THEMES`
dictionary in `themes/__init__.py`.

## How it works

- Styles are applied with a priority just above `~/.config/gtk-3.0/gtk.css`,
  so the selected theme wins over any Zim rules in that file. Choosing *None*
  hands control back to `gtk.css`.
- Zim has no API to add a tab to the Preferences dialog, so the plugin extends
  the dialog when it opens. If a future Zim version changes that dialog, the tab
  may stop appearing, but Zim keeps working and the theme can still be set from
  *Plugins → Themes → Configure*.

## Translations

Interface strings live in the `STRINGS` dictionary in `themes/__init__.py`.
The language is picked from `LANGUAGE`, `LC_ALL`, `LC_MESSAGES` or `LANG`,
like Zim itself; anything other than French falls back to English.

## Compatibility

Tested with Zim 0.76 (GTK 3, Python 3) on Linux.

## License

[MIT](LICENSE)
