# Plugin Zim « Thèmes »
#
# Ajoute un onglet « Thèmes » dans Édition → Préférences pour choisir
# l'apparence de Zim (page, panneau latéral, titres, liens, code…).
#
# Installation : copier ce dossier dans ~/.local/share/zim/plugins/themes/
# puis activer « Thèmes » dans Préférences → Plugins.
#
# Thèmes personnels : déposer des fichiers .css dans
# ~/.local/share/zim/themes/ ; ils apparaissent dans la liste
# (seules les couleurs GTK sont appliquées, pas celles du texte).
#
# Testé avec Zim 0.76.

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

NONE_THEME = 'Aucun (gtk.css)'

USER_THEMES_DIR = os.path.join(
	os.environ.get('XDG_DATA_HOME') or os.path.expanduser('~/.local/share'),
	'zim', 'themes')

# Priorité juste au-dessus de ~/.config/gtk-3.0/gtk.css (USER = 800)
PRIORITY = Gtk.STYLE_PROVIDER_PRIORITY_USER + 1

BUILTIN_THEMES = {
	'Ardoise': dict(
		dark=False,
		page_bg='#FCFCFA', page_fg='#1F2328', select_bg='#BFD9EE', caret='#2F6F73',
		side_bg='#2F4F4F', side_hover='#3B5E5E', side_fg='#CFE0E0',
		accent='#8FBABE', accent_fg='#1C3030',
		heading='#2F6F73', link='#1F6FB2', tag='#C0601A',
		code='#7A3E9D', code_bg='#EEF2F2', mark='#FFE98A', strike='#8A8F94',
	),
	'Clair classique': dict(
		dark=False,
		page_bg='#FFFFFF', page_fg='#000000', select_bg='#B5D5FF', caret='#000000',
		side_bg='#F6F5F4', side_hover='#E8E6E3', side_fg='#2E3436',
		accent='#3584E4', accent_fg='#FFFFFF',
		heading='#4E9A06', link='#1A5FB4', tag='#CE5C00',
		code='#2E3436', code_bg='#F0F0F0', mark='#FFFF00', strike='#808080',
	),
	'Sombre': dict(
		dark=True,
		page_bg='#1E2227', page_fg='#D7DAE0', select_bg='#3E4A5B', caret='#61AFEF',
		side_bg='#16191D', side_hover='#262B32', side_fg='#ABB2BF',
		accent='#61AFEF', accent_fg='#0F1215',
		heading='#98C379', link='#61AFEF', tag='#D19A66',
		code='#E5C07B', code_bg='#2A2F37', mark='#7A6200', strike='#6B7280',
	),
	'Sépia': dict(
		dark=False,
		page_bg='#F4ECD8', page_fg='#3B3228', select_bg='#E3CFA8', caret='#8B4513',
		side_bg='#5B4636', side_hover='#6B5444', side_fg='#EADBC8',
		accent='#C8A27A', accent_fg='#2E2218',
		heading='#8B4513', link='#1F5F8B', tag='#A0522D',
		code='#6B3E26', code_bg='#EADFC5', mark='#F2D16B', strike='#9A8C7A',
	),
	'Arctique': dict(
		dark=True,
		page_bg='#2E3440', page_fg='#D8DEE9', select_bg='#434C5E', caret='#88C0D0',
		side_bg='#242933', side_hover='#323A48', side_fg='#C4CCD8',
		accent='#88C0D0', accent_fg='#1E222A',
		heading='#A3BE8C', link='#81A1C1', tag='#D08770',
		code='#EBCB8B', code_bg='#3B4252', mark='#7D6A2E', strike='#7B8394',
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

# Styles d'origine de Zim, avant toute modification par ce plugin
PRISTINE_TAG_STYLES = copy.deepcopy(dict(TextBuffer.tag_styles))

# Couleurs du texte de la page : (style Zim, propriété GtkTextTag, clé du thème)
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
	return [NONE_THEME] + list(BUILTIN_THEMES) + list_user_themes()


def theme_colors(name):
	'''Retourne les couleurs d'un thème intégré, ou None'''
	return BUILTIN_THEMES.get(name)


def theme_css(name):
	if name in BUILTIN_THEMES:
		return CSS_TEMPLATE % BUILTIN_THEMES[name]
	path = os.path.join(USER_THEMES_DIR, name + '.css')
	if os.path.isfile(path):
		with open(path, encoding='utf-8') as f:
			return f.read()
	return None


class ThemesPlugin(PluginClass):

	plugin_info = {
		'name': 'Thèmes',
		'description': (
			'Ajoute un onglet « Thèmes » dans les Préférences pour choisir '
			"l'apparence de Zim : page, panneau latéral, titres, liens, code.\n"
			'Thèmes personnels : fichiers .css dans ~/.local/share/zim/themes/'),
		'author': 'Gaël Lemé',
		'help': '',
	}

	plugin_preferences = (
		('theme', 'choice', 'Thème', 'Ardoise', tuple(list_themes())),
	)

	def __init__(self):
		PluginClass.__init__(self)
		self._provider = None
		self._active = None       # thème intégré actuellement appliqué
		self._orig_dark = None
		self.extensions_list = []

		# Injecte l'onglet dans la fenêtre des Préférences
		self._orig_prefs_init = preferencesdialog.PreferencesDialog.__init__
		plugin = self

		def patched_init(dialog, *args, **kwargs):
			plugin._orig_prefs_init(dialog, *args, **kwargs)
			try:
				plugin._add_preferences_tab(dialog)
			except Exception:
				logger.exception('Thèmes : impossible d\'ajouter l\'onglet')

		preferencesdialog.PreferencesDialog.__init__ = patched_init

		self.connectto(self.preferences, 'changed', self.on_preferences_changed)
		# Zim réapplique son réglage « thème sombre » quand ses préférences changent
		self.connectto(ConfigManager.preferences['GtkInterface'], 'changed',
			lambda *a: GLib.idle_add(self.reapply_dark))
		self.apply_theme()

	# ------------------------------------------------------------------
	def destroy(self):
		preferencesdialog.PreferencesDialog.__init__ = self._orig_prefs_init
		self.remove_theme()
		PluginClass.destroy(self)

	def on_preferences_changed(self, *a):
		self.apply_theme()

	# ------------------------------------------------------------------
	def apply_theme(self, name=None):
		name = name or self.preferences['theme']
		self.remove_theme()
		if name == NONE_THEME:
			return

		css = theme_css(name)
		if css:
			provider = Gtk.CssProvider()
			try:
				provider.load_from_data(css.encode('utf-8'))
			except Exception:
				logger.exception('Thèmes : CSS invalide pour %s', name)
			else:
				Gtk.StyleContext.add_provider_for_screen(
					Gdk.Screen.get_default(), provider, PRIORITY)
				self._provider = provider

		if theme_colors(name):
			self._active = name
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
		return False  # pour GLib.idle_add

	def apply_tag_overrides(self):
		'''(Ré)écrit les couleurs du thème dans les styles de texte de Zim'''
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
			# Retour aux styles d'origine, puis réapplication de style.conf
			for style in {s for s, p, k in TAG_COLORS}:
				if style in TextBuffer.tag_styles and style in PRISTINE_TAG_STYLES:
					TextBuffer.tag_styles[style].clear()
					TextBuffer.tag_styles[style].update(
						copy.deepcopy(PRISTINE_TAG_STYLES[style]))
			for ext in list(self.extensions_list):
				try:
					ext.pageview.on_text_style_changed()
				except Exception:
					logger.exception('Thèmes : rechargement de style.conf impossible')
		self._refresh_pageviews()

	def _refresh_pageviews(self):
		for ext in list(self.extensions_list):
			try:
				ext.refresh_tags()
			except Exception:
				logger.exception('Thèmes : rafraîchissement impossible')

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
		notebook.append_page(tab, Gtk.Label(label='Thèmes'))
		tab.show_all()

		def on_response(d, response):
			if response != Gtk.ResponseType.OK and self.preferences['theme'] != start_theme:
				self.preferences['theme'] = start_theme  # Annuler : on revient

		dialog.connect('response', on_response)


class ThemesTab(Gtk.VBox):

	def __init__(self, plugin):
		Gtk.VBox.__init__(self, spacing=8)
		self.plugin = plugin
		self.set_border_width(12)

		intro = Gtk.Label(xalign=0)
		intro.set_line_wrap(True)
		intro.set_markup(
			'Cliquez sur un thème pour l\'essayer. <b>Valider</b> le garde, '
			'<b>Annuler</b> revient au précédent.')
		self.pack_start(intro, False, False, 0)

		scroll = Gtk.ScrolledWindow()
		scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
		scroll.set_shadow_type(Gtk.ShadowType.IN)
		self.listbox = Gtk.ListBox()
		self.listbox.set_selection_mode(Gtk.SelectionMode.SINGLE)
		scroll.add(self.listbox)
		self.pack_start(scroll, True, True, 0)

		current = plugin.preferences['theme']
		user_themes = set(list_user_themes())
		for name in list_themes():
			row = Gtk.ListBoxRow()
			row.theme_name = name
			box = Gtk.HBox(spacing=12)
			box.set_border_width(6)
			box.pack_start(ThemeSwatch(theme_colors(name)), False, False, 0)
			label = name
			if name in user_themes:
				label += '  <small>(personnel)</small>'
			lbl = Gtk.Label(xalign=0)
			lbl.set_markup(label)
			box.pack_start(lbl, True, True, 0)
			row.add(box)
			self.listbox.add(row)
			if name == current:
				self.listbox.select_row(row)

		self.listbox.connect('row-selected', self.on_row_selected)

		hint = Gtk.Label(xalign=0)
		hint.set_line_wrap(True)
		hint.set_markup(
			'<small>Thèmes personnels : fichiers .css dans '
			'<tt>~/.local/share/zim/themes/</tt> (relancer Zim pour les voir).</small>')
		self.pack_start(hint, False, False, 0)
		self.set_size_request(-1, 320)

	def on_row_selected(self, listbox, row):
		if row is not None and self.plugin.preferences['theme'] != row.theme_name:
			self.plugin.preferences['theme'] = row.theme_name


class ThemeSwatch(Gtk.DrawingArea):
	'''Petit aperçu : panneau | page avec titre, texte, lien'''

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
	'''Met à jour les couleurs du texte de la page affichée'''

	def __init__(self, plugin, pageview):
		PageViewExtension.__init__(self, plugin, pageview)
		plugin.extensions_list.append(self)
		self.connectto(pageview, 'page-changed', lambda *a: self.refresh_tags())
		# Zim recharge style.conf au démarrage et quand il change :
		# on repasse nos couleurs par-dessus juste après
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

		# Les liens et étiquettes sont des tags anonymes créés à la volée
		def visit(tag):
			zim_tag = getattr(tag, 'zim_tag', None)
			if zim_tag == 'link':
				href = (getattr(tag, 'zim_attrib', None) or {}).get('href') or ''
				update(tag, 'link' if '://' in href or href.startswith('mailto:') else 'page-link')
			elif zim_tag == 'tag':
				update(tag, 'tag')
		table.foreach(visit)
		self.pageview.textview.queue_draw()
