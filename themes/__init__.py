# Zim "Themes" plugin
#
# Adds a "Themes" tab to Edit -> Preferences to choose Zim's look
# (page, side pane, headings, links, code...).
#
# Install: copy this folder to ~/.local/share/zim/plugins/themes/
# then enable "Themes" in Preferences -> Plugins.
#
# Custom themes: put .css files in ~/.local/share/zim/themes/;
# they show up in the list (only GTK colors are applied, not text colors).
#
# The interface is available in English and French, following Zim's language.
#
# Tested with Zim 0.76.

import copy
import logging
import os

from gi.repository import Gtk, Gdk, GLib

from zim.plugins import PluginClass
from zim.config import ConfigManager
from zim.gui.pageview import PageViewExtension
from zim.gui.pageview.textbuffer import TextBuffer
from zim.gui import preferencesdialog

logger = logging.getLogger('zim.plugins.themes')


# ----------------------------------------------------------------------
# Translations

def _detect_language():
	'''Same environment variables gettext (and so Zim) uses'''
	for var in ('LANGUAGE', 'LC_ALL', 'LC_MESSAGES', 'LANG'):
		value = os.environ.get(var)
		if value:
			return 'fr' if value.split(':')[0].lower().startswith('fr') else 'en'
	return 'en'


LANG = _detect_language()

STRINGS = {
	'plugin_name': {'en': 'Themes', 'fr': 'Thèmes'},
	'plugin_description': {
		'en': 'Adds a "Themes" tab to the Preferences to choose how Zim looks: '
			'page, side pane, headings, links, code.\n'
			'Custom themes: .css files in ~/.local/share/zim/themes/',
		'fr': 'Ajoute un onglet « Thèmes » dans les Préférences pour choisir '
			"l'apparence de Zim : page, panneau latéral, titres, liens, code.\n"
			'Thèmes personnels : fichiers .css dans ~/.local/share/zim/themes/',
	},
	'pref_label': {'en': 'Theme', 'fr': 'Thème'},
	'tab_label': {'en': 'Themes', 'fr': 'Thèmes'},
	'intro': {
		'en': 'Click a theme to try it. <b>OK</b> keeps it, '
			'<b>Cancel</b> goes back to the previous one.',
		'fr': "Cliquez sur un thème pour l'essayer. <b>Valider</b> le garde, "
			'<b>Annuler</b> revient au précédent.',
	},
	'hint': {
		'en': '<small>Custom themes: .css files in '
			'<tt>~/.local/share/zim/themes/</tt> (restart Zim to see new ones).</small>',
		'fr': '<small>Thèmes personnels : fichiers .css dans '
			'<tt>~/.local/share/zim/themes/</tt> (relancer Zim pour les voir).</small>',
	},
	'custom': {'en': 'custom', 'fr': 'personnel'},
	'none': {'en': 'None (gtk.css)', 'fr': 'Aucun (gtk.css)'},
	'slate': {'en': 'Slate', 'fr': 'Ardoise'},
	'classic': {'en': 'Classic light', 'fr': 'Clair classique'},
	'dark': {'en': 'Dark', 'fr': 'Sombre'},
	'sepia': {'en': 'Sepia', 'fr': 'Sépia'},
	'arctic': {'en': 'Arctic', 'fr': 'Arctique'},
	'monokai': {'en': 'Monokai', 'fr': 'Monokai'},
	'forest': {'en': 'Forest', 'fr': 'Forêt'},
	'lavender': {'en': 'Lavender', 'fr': 'Lavande'},
	'contrast': {'en': 'High contrast', 'fr': 'Contraste élevé'},
}


def tr(key):
	return STRINGS[key][LANG]


# ----------------------------------------------------------------------
# Themes

NONE_THEME = 'none'
USER_PREFIX = 'user:'

# Theme names stored by the first (French-only) version of the plugin
LEGACY_NAMES = {
	'Aucun (gtk.css)': 'none', 'Ardoise': 'slate', 'Clair classique': 'classic',
	'Sombre': 'dark', 'Sépia': 'sepia', 'Arctique': 'arctic',
}

USER_THEMES_DIR = os.path.join(
	os.environ.get('XDG_DATA_HOME') or os.path.expanduser('~/.local/share'),
	'zim', 'themes')

# Just above ~/.config/gtk-3.0/gtk.css (USER = 800)
PRIORITY = Gtk.STYLE_PROVIDER_PRIORITY_USER + 1

BUILTIN_THEMES = {
	'slate': dict(
		dark=False,
		page_bg='#FCFCFA', page_fg='#1F2328', select_bg='#BFD9EE', caret='#2F6F73',
		side_bg='#2F4F4F', side_hover='#3B5E5E', side_fg='#CFE0E0',
		accent='#8FBABE', accent_fg='#1C3030',
		heading='#2F6F73', link='#1F6FB2', tag='#C0601A',
		code='#7A3E9D', code_bg='#EEF2F2', mark='#FFE98A', strike='#8A8F94',
	),
	'classic': dict(
		dark=False,
		page_bg='#FFFFFF', page_fg='#000000', select_bg='#B5D5FF', caret='#000000',
		side_bg='#F6F5F4', side_hover='#E8E6E3', side_fg='#2E3436',
		accent='#1C71D8', accent_fg='#FFFFFF',
		heading='#4E9A06', link='#1A5FB4', tag='#CE5C00',
		code='#2E3436', code_bg='#F0F0F0', mark='#FFFF00', strike='#808080',
	),
	'dark': dict(
		dark=True,
		page_bg='#1E2227', page_fg='#D7DAE0', select_bg='#3E4A5B', caret='#61AFEF',
		side_bg='#16191D', side_hover='#262B32', side_fg='#ABB2BF',
		accent='#61AFEF', accent_fg='#0F1215',
		heading='#98C379', link='#61AFEF', tag='#D19A66',
		code='#E5C07B', code_bg='#2A2F37', mark='#5E4B00', strike='#6B7280',
	),
	'sepia': dict(
		dark=False,
		page_bg='#F4ECD8', page_fg='#3B3228', select_bg='#E3CFA8', caret='#8B4513',
		side_bg='#5B4636', side_hover='#6B5444', side_fg='#EADBC8',
		accent='#C8A27A', accent_fg='#2E2218',
		heading='#8B4513', link='#1F5F8B', tag='#A0522D',
		code='#6B3E26', code_bg='#EADFC5', mark='#F2D16B', strike='#85776A',
	),
	'arctic': dict(
		dark=True,
		page_bg='#2E3440', page_fg='#D8DEE9', select_bg='#434C5E', caret='#88C0D0',
		side_bg='#242933', side_hover='#323A48', side_fg='#C4CCD8',
		accent='#88C0D0', accent_fg='#1E222A',
		heading='#A3BE8C', link='#81A1C1', tag='#D08770',
		code='#EBCB8B', code_bg='#3B4252', mark='#5F5122', strike='#7B8394',
	),
	'monokai': dict(
		dark=True,
		page_bg='#272822', page_fg='#F8F8F2', select_bg='#49483E', caret='#F8F8F0',
		side_bg='#1E1F1C', side_hover='#3E3D32', side_fg='#CFCFC2',
		accent='#A6E22E', accent_fg='#1E1F1C',
		heading='#F92672', link='#66D9EF', tag='#FD971F',
		code='#E6DB74', code_bg='#3E3D32', mark='#6B5F1A', strike='#75715E',
	),
	'forest': dict(
		dark=True,
		page_bg='#1F2A24', page_fg='#DCE5DD', select_bg='#355443', caret='#8FD19E',
		side_bg='#17201B', side_hover='#24332B', side_fg='#B7C9BB',
		accent='#8FD19E', accent_fg='#13201A',
		heading='#A9DC76', link='#7FC8D6', tag='#E3A857',
		code='#E8C872', code_bg='#2A3830', mark='#6B5A1E', strike='#7A8A7F',
	),
	'lavender': dict(
		dark=False,
		page_bg='#FAF8FF', page_fg='#2B2540', select_bg='#DCD3F5', caret='#6A4FB3',
		side_bg='#4B3F72', side_hover='#5A4D85', side_fg='#E6E0F7',
		accent='#B9A7EB', accent_fg='#241C3D',
		heading='#6A4FB3', link='#2F6DB5', tag='#B5527A',
		code='#7A3E9D', code_bg='#EFEAFB', mark='#FFE7A3', strike='#8C87A0',
	),
	'contrast': dict(
		dark=True,
		page_bg='#000000', page_fg='#FFFFFF', select_bg='#0050A0', caret='#FFFF00',
		side_bg='#000000', side_hover='#262626', side_fg='#FFFFFF',
		accent='#FFFF00', accent_fg='#000000',
		heading='#FFFF00', link='#00FFFF', tag='#FFA500',
		code='#7CFF7C', code_bg='#1A1A1A', mark='#7A1FA0', strike='#B0B0B0',
	),
}

CSS_TEMPLATE = '''
#zim-pageview, #zim-pageview text {
	background-color: %(page_bg)s;
	color: %(page_fg)s;
	caret-color: %(caret)s;
}
#zim-pageview text selection, #zim-pageview selection {
	background-color: %(select_bg)s;
	color: %(page_fg)s;
}
#zim-sidepane, #zim-sidepane treeview, #zim-pageindex {
	background-color: %(side_bg)s;
	color: %(side_fg)s;
}
#zim-sidepane treeview:hover, #zim-pageindex:hover {
	background-color: %(side_hover)s;
}
#zim-sidepane treeview:selected, #zim-pageindex:selected {
	background-color: %(accent)s;
	color: %(accent_fg)s;
}
#zim-sidepane label {
	color: %(side_fg)s;
}
#zim-sidepane scrollbar slider {
	background-color: %(accent)s;
	min-width: 6px;
	border-radius: 3px;
}
.zim-pathbar-path-button {
	padding: 2px 8px;
	border-radius: 4px;
}
.zim-pathbar-path-button:checked {
	background-image: none;
	background-color: %(accent)s;
	color: %(accent_fg)s;
}
'''

# Zim's original text styles, before this plugin changes anything
PRISTINE_TAG_STYLES = copy.deepcopy(dict(TextBuffer.tag_styles))

# Page text colors: (Zim style, GtkTextTag property, theme key)
TAG_COLORS = [(h, 'foreground', 'heading') for h in ('h1', 'h2', 'h3', 'h4', 'h5', 'h6')] + [
	('link', 'foreground', 'link'),
	('page-link', 'foreground', 'link'),
	('tag', 'foreground', 'tag'),
	('code', 'foreground', 'code'),
	('code', 'background', 'code_bg'),
	('pre', 'foreground', 'code'),
	('pre', 'paragraph-background', 'code_bg'),
	('mark', 'background', 'mark'),
	('strike', 'foreground', 'strike'),
]


def list_user_themes():
	try:
		names = sorted(f for f in os.listdir(USER_THEMES_DIR) if f.endswith('.css'))
	except OSError:
		return []
	return [n[:-4] for n in names]


def list_themes():
	'''List of (id, label) for every available theme'''
	themes = [(NONE_THEME, tr('none'))]
	themes += [(key, tr(key)) for key in BUILTIN_THEMES]
	themes += [(USER_PREFIX + name, '%s (%s)' % (name, tr('custom')))
		for name in list_user_themes()]
	return themes


def theme_colors(theme_id):
	'''Colors of a built-in theme, or None'''
	return BUILTIN_THEMES.get(theme_id)


def theme_css(theme_id):
	if theme_id in BUILTIN_THEMES:
		return CSS_TEMPLATE % BUILTIN_THEMES[theme_id]
	if theme_id and theme_id.startswith(USER_PREFIX):
		path = os.path.join(USER_THEMES_DIR, theme_id[len(USER_PREFIX):] + '.css')
		if os.path.isfile(path):
			with open(path, encoding='utf-8') as f:
				return f.read()
	return None


class ThemesPlugin(PluginClass):

	plugin_info = {
		'name': tr('plugin_name'),
		'description': tr('plugin_description'),
		'author': 'Gaël Lemé',
		'help': '',
	}

	plugin_preferences = (
		('theme', 'choice', tr('pref_label'), 'slate', tuple(list_themes())),
	)

	def __init__(self):
		self._migrate_legacy_preference()
		PluginClass.__init__(self)
		self._provider = None
		self._active = None       # built-in theme currently applied
		self._orig_dark = None
		self.extensions_list = []

		# Add our tab to the Preferences dialog
		self._orig_prefs_init = preferencesdialog.PreferencesDialog.__init__
		plugin = self

		def patched_init(dialog, *args, **kwargs):
			plugin._orig_prefs_init(dialog, *args, **kwargs)
			try:
				plugin._add_preferences_tab(dialog)
			except Exception:
				logger.exception('Themes: could not add the Preferences tab')

		preferencesdialog.PreferencesDialog.__init__ = patched_init

		self.connectto(self.preferences, 'changed', self.on_preferences_changed)
		# Zim re-applies its own "dark theme" setting when its preferences change
		self.connectto(ConfigManager.preferences['GtkInterface'], 'changed',
			lambda *a: GLib.idle_add(self.reapply_dark))
		self.apply_theme()

	@classmethod
	def _migrate_legacy_preference(cls):
		'''Convert theme names saved by the French-only version to ids'''
		try:
			section = ConfigManager.preferences[cls.config_key]
			raw = section._input.get('theme')
			if raw in LEGACY_NAMES:
				section._input['theme'] = LEGACY_NAMES[raw]
			elif raw in list_user_themes():
				section._input['theme'] = USER_PREFIX + raw
		except Exception:
			logger.exception('Themes: could not migrate the saved theme')

	# ------------------------------------------------------------------
	def destroy(self):
		preferencesdialog.PreferencesDialog.__init__ = self._orig_prefs_init
		self.remove_theme()
		PluginClass.destroy(self)

	def on_preferences_changed(self, *a):
		self.apply_theme()

	# ------------------------------------------------------------------
	def apply_theme(self, theme_id=None):
		theme_id = theme_id or self.preferences['theme']
		self.remove_theme()
		if theme_id == NONE_THEME:
			return

		css = theme_css(theme_id)
		if css:
			provider = Gtk.CssProvider()
			try:
				provider.load_from_data(css.encode('utf-8'))
			except Exception:
				logger.exception('Themes: invalid CSS for %s', theme_id)
			else:
				Gtk.StyleContext.add_provider_for_screen(
					Gdk.Screen.get_default(), provider, PRIORITY)
				self._provider = provider

		if theme_colors(theme_id):
			self._active = theme_id
			settings = Gtk.Settings.get_default()
			self._orig_dark = settings.get_property('gtk-application-prefer-dark-theme')
			self.reapply_dark()
			self.apply_tag_overrides()

		self._refresh_pageviews()

	def reapply_dark(self):
		colors = theme_colors(self._active) if self._active else None
		if colors:
			Gtk.Settings.get_default().set_property(
				'gtk-application-prefer-dark-theme', colors['dark'])
		return False  # for GLib.idle_add

	def apply_tag_overrides(self):
		'''(Re)write the theme colors into Zim's text styles'''
		colors = theme_colors(self._active) if self._active else None
		if colors:
			for style, prop, key in TAG_COLORS:
				if style in TextBuffer.tag_styles:
					TextBuffer.tag_styles[style][prop] = colors[key]

	def remove_theme(self):
		if self._provider is not None:
			Gtk.StyleContext.remove_provider_for_screen(
				Gdk.Screen.get_default(), self._provider)
			self._provider = None
		if self._orig_dark is not None:
			Gtk.Settings.get_default().set_property(
				'gtk-application-prefer-dark-theme', self._orig_dark)
			self._orig_dark = None
		if self._active is not None:
			self._active = None
			# Back to the original styles, then re-apply style.conf
			for style in {s for s, p, k in TAG_COLORS}:
				if style in TextBuffer.tag_styles and style in PRISTINE_TAG_STYLES:
					TextBuffer.tag_styles[style].clear()
					TextBuffer.tag_styles[style].update(
						copy.deepcopy(PRISTINE_TAG_STYLES[style]))
			for ext in list(self.extensions_list):
				try:
					ext.pageview.on_text_style_changed()
				except Exception:
					logger.exception('Themes: could not reload style.conf')
		self._refresh_pageviews()

	def _refresh_pageviews(self):
		for ext in list(self.extensions_list):
			try:
				ext.refresh_tags()
			except Exception:
				logger.exception('Themes: could not refresh the page')

	# ------------------------------------------------------------------
	def _add_preferences_tab(self, dialog):
		notebook = None
		for child in dialog.vbox.get_children():
			if isinstance(child, Gtk.Notebook):
				notebook = child
				break
		if notebook is None:
			return

		start_theme = self.preferences['theme']
		tab = ThemesTab(self)
		notebook.append_page(tab, Gtk.Label(label=tr('tab_label')))
		tab.show_all()

		def on_response(d, response):
			if response != Gtk.ResponseType.OK and self.preferences['theme'] != start_theme:
				self.preferences['theme'] = start_theme  # Cancel: go back

		dialog.connect('response', on_response)


class ThemesTab(Gtk.VBox):

	def __init__(self, plugin):
		Gtk.VBox.__init__(self, spacing=8)
		self.plugin = plugin
		self.set_border_width(12)

		intro = Gtk.Label(xalign=0)
		intro.set_line_wrap(True)
		intro.set_markup(tr('intro'))
		self.pack_start(intro, False, False, 0)

		scroll = Gtk.ScrolledWindow()
		scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
		scroll.set_shadow_type(Gtk.ShadowType.IN)
		self.listbox = Gtk.ListBox()
		self.listbox.set_selection_mode(Gtk.SelectionMode.SINGLE)
		scroll.add(self.listbox)
		self.pack_start(scroll, True, True, 0)

		current = plugin.preferences['theme']
		for theme_id, label in list_themes():
			row = Gtk.ListBoxRow()
			row.theme_id = theme_id
			box = Gtk.HBox(spacing=12)
			box.set_border_width(6)
			box.pack_start(ThemeSwatch(theme_colors(theme_id)), False, False, 0)
			lbl = Gtk.Label(label=label, xalign=0)
			box.pack_start(lbl, True, True, 0)
			row.add(box)
			self.listbox.add(row)
			if theme_id == current:
				self.listbox.select_row(row)

		self.listbox.connect('row-selected', self.on_row_selected)

		hint = Gtk.Label(xalign=0)
		hint.set_line_wrap(True)
		hint.set_markup(tr('hint'))
		self.pack_start(hint, False, False, 0)
		self.set_size_request(-1, 320)

	def on_row_selected(self, listbox, row):
		if row is not None and self.plugin.preferences['theme'] != row.theme_id:
			self.plugin.preferences['theme'] = row.theme_id


class ThemeSwatch(Gtk.DrawingArea):
	'''Small preview: side pane | page with heading, text and link'''

	def __init__(self, colors):
		Gtk.DrawingArea.__init__(self)
		self.colors = colors
		self.set_size_request(72, 36)
		self.connect('draw', self.on_draw)

	@staticmethod
	def _rgb(hexcolor):
		c = Gdk.RGBA()
		c.parse(hexcolor)
		return c.red, c.green, c.blue

	def on_draw(self, widget, cr):
		w, h = self.get_allocated_width(), self.get_allocated_height()
		if not self.colors:
			cr.set_source_rgb(0.85, 0.85, 0.85)
			cr.rectangle(0, 0, w, h)
			cr.fill()
			cr.set_source_rgb(0.5, 0.5, 0.5)
			cr.rectangle(0.5, 0.5, w - 1, h - 1)
			cr.set_line_width(1)
			cr.stroke()
			return
		c = self.colors
		side = w * 0.3
		cr.set_source_rgb(*self._rgb(c['side_bg']))
		cr.rectangle(0, 0, side, h)
		cr.fill()
		cr.set_source_rgb(*self._rgb(c['accent']))
		cr.rectangle(3, h * 0.35, side - 6, h * 0.2)
		cr.fill()
		cr.set_source_rgb(*self._rgb(c['page_bg']))
		cr.rectangle(side, 0, w - side, h)
		cr.fill()
		x = side + 5
		for key, y, length in (('heading', 0.2, 0.55), ('page_fg', 0.45, 0.8),
				('page_fg', 0.62, 0.7), ('link', 0.79, 0.4)):
			cr.set_source_rgb(*self._rgb(c[key]))
			cr.rectangle(x, h * y, (w - x - 5) * length, 3)
			cr.fill()
		cr.set_source_rgb(0.5, 0.5, 0.5)
		cr.rectangle(0.5, 0.5, w - 1, h - 1)
		cr.set_line_width(1)
		cr.stroke()


class ThemesPageViewExtension(PageViewExtension):
	'''Keeps the text colors of the displayed page up to date'''

	def __init__(self, plugin, pageview):
		PageViewExtension.__init__(self, plugin, pageview)
		plugin.extensions_list.append(self)
		self.connectto(pageview, 'page-changed', lambda *a: self.refresh_tags())
		# Zim reloads style.conf at startup and whenever it changes:
		# put our colors back on top right after
		self.connectto(pageview.text_style, 'changed', self.on_text_style_changed)
		plugin.apply_tag_overrides()
		GLib.idle_add(plugin.reapply_dark)
		self.refresh_tags()

	def on_text_style_changed(self, *a):
		self.plugin.apply_tag_overrides()
		self.refresh_tags()

	def teardown(self):
		if self in self.plugin.extensions_list:
			self.plugin.extensions_list.remove(self)

	def refresh_tags(self):
		buffer = self.pageview.textview.get_buffer()
		if buffer is None:
			return
		table = buffer.get_tag_table()
		styles = TextBuffer.tag_styles

		def update(tag, style):
			wanted = styles.get(style, {})
			for prop in {p for s, p, k in TAG_COLORS if s == style}:
				if prop in wanted:
					tag.set_property(prop, wanted[prop])
				else:
					tag.set_property(prop + '-set', False)

		for style in {s for s, p, k in TAG_COLORS}:
			tag = table.lookup('style-' + style)
			if tag is not None:
				update(tag, style)

		# Links and tags are anonymous text tags created on the fly
		def visit(tag):
			zim_tag = getattr(tag, 'zim_tag', None)
			if zim_tag == 'link':
				href = (getattr(tag, 'zim_attrib', None) or {}).get('href') or ''
				update(tag, 'link' if '://' in href or href.startswith('mailto:') else 'page-link')
			elif zim_tag == 'tag':
				update(tag, 'tag')
		table.foreach(visit)
		self.pageview.textview.queue_draw()
