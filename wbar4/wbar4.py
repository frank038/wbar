#!/usr/bin/env python3

# V. 1.6.9

VOLBAR_WIDTH = 100
VOLBAR_HEIGHT = -1
SPACER_PAD = 14

from ctypes import CDLL
try:
    CDLL('libgtk4-layer-shell.so.0')
except:
    try:
        CDLL('libgtk4-layer-shell.so.1.0.4')
    except:
        CDLL('./libgtk4-layer-shell.so')

# from wbar4lang import *
import os,sys,shutil,stat
import gi
gi.require_version('Gtk', '4.0')
gi.require_version('Gdk', '4.0')
gi.require_version('Gtk4LayerShell', '1.0')
from gi.repository import Gtk4LayerShell as GtkLayerShell
from gi.repository import Gtk, Gdk, Gio, GLib, GObject, Pango, Graphene, Gsk
from gi.repository import GdkPixbuf
from gi.repository import Gtk4LayerShell as GtkLayerShell
gi.require_version("Adw","1")
from gi.repository import Adw
from pathlib import Path
import json
from threading import Thread
from threading import Event
import queue
from subprocess import Popen, PIPE, CalledProcessError
# import shlex
import signal
import psutil
import subprocess
import time, datetime
import dbus
import dbus.service as Service
import importlib

from xdg import DesktopEntry
from xdg import IconTheme


# 1 yes - 0 no
NOTIFICATION_FADE = 1
# 1 use the gdk clibboard - 0 use wl-copy
USE_INTERNAL_CLIPBOARD = 1

# enable the application server
APP_SERVER = 1

# 0 for using the internal method
_USE_PIL = 0
if _USE_PIL == 1:
    try:
        from PIL import Image
        import io
    except:
        _USE_PIL = 0
# 
QUIT = False

_curr_dir = os.getcwd()
main_app = None

def _error_log(_error):
    pass
    # _now = datetime.datetime.now().strftime("%Y-%m-%d %H:%m")
    # _ff = open(os.path.join(_curr_dir, "error.log"), "a")
    # _ff.write(_now+": "+_error+"\n\n")
    # _ff.close()

_HOME = Path.home()

# # the directory settings and options
# if not os.access(_curr_dir, os.W_OK):
    # HOME_CONFIG = os.path.join(_HOME,".config","wbar4")
    # try:
        # if not os.path.exists(HOME_CONFIG):
            # os.mkdir(HOME_CONFIG, mode=0o770)
    # except:
        # HOME_CONFIG = _curr_dir
    # if HOME_CONFIG != _curr_dir:
        # try:
            # shutil.copytree("/usr/share/wbar4/configs", os.path.join(HOME_CONFIG, "configs"))
            # shutil.copytree("/usr/share/wbar4/icons", os.path.join(HOME_CONFIG, "icons"))
            # shutil.copytree("/usr/share/wbar4/langs", os.path.join(HOME_CONFIG, "langs"))
            # shutil.copytree("/usr/share/wbar4/mynots", os.path.join(HOME_CONFIG, "langs"))
            # shutil.copytree("/usr/share/wbar4/scripts", os.path.join(HOME_CONFIG, "langs"))
            # shutil.copytree("/usr/share/wbar4/addons", os.path.join(HOME_CONFIG, "langs"))
            # shutil.copytree("/usr/share/wbar4/clips", os.path.join(HOME_CONFIG, "langs"))
        # except Exception as E:
            # HOME_CONFIG = _curr_dir
# else:
HOME_CONFIG = _curr_dir

## language
sys.path.append(os.path.join(HOME_CONFIG, "langs"))
# _lang_names = GLib.get_language_names()
# _langs_application = os.listdir(os.path.join(HOME_CONFIG, "langs"))
# for l_lang in _lang_names:
    # if l_lang+".py" in _langs_application:
        # _lang = __import__(l_lang)
        # break
# else:
    # _lang = __import__("en")
from en import *

_display = Gdk.Display.get_default()
display_type = GObject.type_name(_display.__gtype__)

is_wayland = display_type=="GdkWaylandDisplay"
if not is_wayland:
    _error_log(WBWAYLREQ)
    sys.exit()

is_x11 = display_type=="GdkX11Display"
if is_x11:
    _error_log(WBWAYLREQ)
    sys.exit()

if is_wayland:
    ret = GtkLayerShell.is_supported()
    if ret == False:
        _error_log(WBLAYERREQ)
        # sys.exit()

# sticky notes folder
if not os.path.exists(os.path.join(_curr_dir,"notes")):
    try:
        os.makedirs(os.path.join(_curr_dir,"notes"))
    except:
        _error_log(WBNOCREATEFOLDNOT)
        sys.exit()
        

# other options
_other_settings_conf = None
_other_settings_config_file = os.path.join(_curr_dir,"configs","other_settings.json")
_starting_other_settings_conf = {"pad-value":4,"audio-start-value":0,"use-volume":0,"use-tray":0,"double-click":0,"use-taskbar":0,"launch-mode":0,"menu-type":0,"menu-item-type":0,"menu-item-label-pos":0,"menu-show-labels":0,"use-polkit":1}
if not os.path.exists(_other_settings_config_file):
    try:
        _ff = open(_other_settings_config_file,"w")
        _data_json = _starting_other_settings_conf
        json.dump(_data_json, _ff, indent = 4)
        _ff.close()
        _other_settings_conf = _starting_other_settings_conf
    except:
        _error_log(WBNOSERVFILE)
        sys.exit()
else:
    _ff = open(_other_settings_config_file, "r")
    _other_settings_conf = json.load(_ff)
    _ff.close()


_pad = _other_settings_conf["pad-value"]
_AUDIO_START_LEVEL = _other_settings_conf["audio-start-value"]
USE_VOLUME = _other_settings_conf["use-volume"]
USE_TRAY = _other_settings_conf["use-tray"]
# DOUBLE_CLICK = _other_settings_conf["double-click"]
USE_TASKBAR = _other_settings_conf["use-taskbar"]
# 0 internal - 1 dbus (use gtk-lauch) - 2 gtk-launch
LAUNCH_MODE = _other_settings_conf["launch-mode"]
# category position: 0 top - 1 left - 2 right
MENU_TYPE = _other_settings_conf["menu-type"]
# items in the menu: 0 icons - 1 list
MENU_ITEM_TYPE = _other_settings_conf["menu-item-type"]
# if MENU_ITEM_TYPE > 0: 1 right - 2 left
MENU_SHOW_ITEM_LABEL = _other_settings_conf["menu-item-label-pos"]
# whether to show the labels in the categories: 0 no - 1 left - 2 right
MENU_SHOW_LABELS = _other_settings_conf["menu-show-labels"]
USE_POLKIT = _other_settings_conf["use-polkit"]

USE_ADWAITA_POLKIT = 0
if USE_POLKIT:
    gi.require_version("Polkit", "1.0")
    gi.require_version("PolkitAgent", "1.0")
    from gi.repository import Polkit, PolkitAgent
    try:
        # gi.require_version("Adw", "1")
        # from gi.repository import Adw
        USE_ADWAITA_POLKIT = 1
    except:
        USE_ADWAITA_POLKIT = 0
    import pwd
    OBJECT_PATH = "/io/github/calculon/polkitwindow4/PolkitAgent"
    AGENT_XML = """<node><interface name="org.freedesktop.PolicyKit1.AuthenticationAgent">
      <method name="BeginAuthentication">
        <arg type="s" name="action_id" direction="in"/><arg type="s" name="message" direction="in"/>
        <arg type="s" name="icon_name" direction="in"/><arg type="a{ss}" name="details" direction="in"/>
        <arg type="s" name="cookie" direction="in"/><arg type="a(sa{sv})" name="identities" direction="in"/>
      </method>
      <method name="CancelAuthentication"><arg type="s" name="cookie" direction="in"/></method>
    </interface></node>"""
    AUTHORITY = ("org.freedesktop.PolicyKit1", "/org/freedesktop/PolicyKit1/Authority",
                 "org.freedesktop.PolicyKit1.Authority")
    

_context = None
if USE_TASKBAR:
    from wl_framework.loop_integrations import GLibIntegration
    from wl_framework.network.connection import WaylandConnection
    from wl_framework.protocols.foreign_toplevel import ForeignTopLevel

if USE_VOLUME == 1:
    import asyncio
    import pulsectl_asyncio
    from gi.events import GLibEventLoopPolicy
    import pulsectl as _pulse

# default configuration
_starting_conf = {"panel":{"height":30,"width":0,"corner-top":30,\
    "corner-bottom":0,"position":1,"clipboard":1,\
    "label1":0,"label2":0,"tasklist":1,"clock":2,"time_format":0,\
    "volume_command":"","use_xhost":0} }

if is_wayland:
    if not shutil.which("wl-paste"):
        _starting_conf["panel"]["clipboard"] = 0

_panelconf = os.path.join(_curr_dir, "configs/panelconfg.json")
USE_XHOST = 0

# screen = Gdk.Screen.get_default()
# provider = Gtk.CssProvider()
# provider.load_from_path(os.path.join(_curr_dir,"configs/panelstyle.css"))
# Gtk.StyleContext.add_provider_for_screen(screen, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)


_menu_conf = None
_menu_config_file = os.path.join(_curr_dir,"configs","menu.json")
# live_search: num. of chars to perform a seeking; win_position: 0 left - 1 right; num_items: number of items per row in the menu window; the menu editor command
_starting_menu_conf = {"wwidth":880,"wheight":600,"terminal":"",\
"cat_icon_size":64,"item_icon_size":64,"live_search":3,"win_position":0,"num_items":3,"menu_editor":""}

if not os.path.exists(_menu_config_file):
    try:
        _ff = open(_menu_config_file,"w")
        _data_json = _starting_menu_conf
        json.dump(_data_json, _ff, indent = 4)
        _ff.close()
        _menu_conf = _starting_menu_conf
    except:
        _error_log(WBMENUFILEERR)
        sys.exit()
else:
    _ff = open(_menu_config_file, "r")
    _menu_conf = json.load(_ff)
    _ff.close()
TTERMINAL = _menu_conf["terminal"]

_service_conf = None
_service_config_file = os.path.join(_curr_dir,"configs","service.json")
_starting_service_conf = {"wwidth":800,"wheight":600,"sound-player":0,"player":"","tray-menu-width":200,"tray-menu-height":200,"note-show-start":0,"note-size":200,"polkit-win-width":340}
if not os.path.exists(_service_config_file):
    try:
        _ff = open(_service_config_file,"w")
        _data_json = _starting_service_conf
        json.dump(_data_json, _ff, indent = 4)
        _ff.close()
        _service_conf = _starting_service_conf
    except:
        _error_log(WBNOSERVFILE)
        sys.exit()
else:
    _ff = open(_service_config_file, "r")
    _service_conf = json.load(_ff)
    _ff.close()
    if int(_service_conf["note-size"]) < 50:
        _service_conf["note-size"] = 50

BWIDTH = _service_conf["polkit-win-width"]

_menu_favorites = os.path.join(_curr_dir,"favorites")
if not os.path.exists(_menu_favorites):
    _f = open(_menu_favorites,"w")
    _f.write("\n")
    _f.close()

# check files are executable
_file_to_check_exec = ["wclipboard.py","volume_set.sh","volume_volume.sh","volume_up.sh","volume_toggle.sh","volume_mute.sh","volume_down.sh","restart.sh","poweroff.sh","menu_editor","logout.sh","file_manager.sh","file_manager_media.sh","file_manager_trash.sh"]
for _ff in _file_to_check_exec:
    if os.path.exists(os.path.join(_curr_dir, _ff)):
        if not os.access(_ff,os.X_OK):
            st = os.stat(_ff)
            os.chmod(_ff, st.st_mode | stat.S_IEXEC | stat.S_IXGRP | stat.S_IXOTH)

##########
POPOVER_WIDGET_SIZE = 30
list_addons = []

def import_from_path(module_name, file_path):
    spec = importlib.util.spec_from_file_location(module_name, file_path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module

def load_addons():
    global list_addons
    list_addons = []
    mmod_custom = []
    if os.path.exists(os.path.join(_curr_dir, "addons")):
        mmod_custom = os.listdir(os.path.join(_curr_dir, "addons"))
        for el in mmod_custom:
            try:
                file_path = os.path.join(_curr_dir, "addons", el, "addon_custom.py")
                _module = import_from_path("customWidget", file_path)
                list_addons.append(_module)
            except:
                pass
load_addons()

#################

# def MyDialog(data1, data2, parent):
    # dialog = Gtk.AlertDialog()
    # dialog.set_message(data1)
    # dialog.set_detail(data2)
    # dialog.set_modal(True)
    # dialog.set_buttons(["Close"])
    # dialog.show(parent)

qq = queue.Queue(maxsize=1)
# USER_THEME=0

# add a monitor after adding a new path
app_dirs_user = [os.path.join(os.path.expanduser("~"), ".local/share/applications")]
app_dirs_system = ["/usr/share/applications", "/usr/local/share/applications"]
#### main application categories
# Bookmarks = []
Development = []
Education = []
Game = []
Graphics = []
Multimedia = []
Network = []
Office = []
Settings = []
System = []
Utility = []
Other = []

USE_NOTIFICATIONS = 0
_notification_conf = None
_notification_config_file = os.path.join(_curr_dir,"configs", "notifications.json")
# use_this: 1 yes - 0 no - 2 external server (the notification keep storing)
# do not disturb (dnd): 0 not active - 1 except urgent - 2 always active
# "icon_size": window is the notification window; list is the list in the service menu
# sound_play: 0 no sounds - 1 use gsound - 2 string: audio player
# max_chars: the lenght of the notification window based on text - 0 to disable this option
# pad_pixels: the pad between the notifications - bottom_limit: maximum height of all notifications
# rounded-images in the notification or list: 0 no - 1 only images - 2 also icons 
# "icon_roundness": 0 square - 1.0 full rounded (increment/decrement: 0.01)
_starting_notification_conf = {"use_this":1,"nwidth":500,"nheight":200,"icon_size":64,"icon_size_list":64,"dnd":0,"sound_play":1,"max_chars":0,"pad_pixels":2,"bottom_limit":200,"volume_change":0,"rounded-images":0,"icon_roundness":1}
if not os.path.exists(_notification_config_file):
    try:
        _ff = open(_notification_config_file,"w")
        _data_json = _starting_notification_conf
        json.dump(_data_json, _ff, indent = 4)
        _ff.close()
        _notification_conf = _starting_notification_conf
    except:
        _error_log(WBNNOTFILEERR)
        sys.exit()
else:
    _ff = open(_notification_config_file, "r")
    _notification_conf = json.load(_ff)
    _ff.close()

if _notification_conf:
    try:
        USE_NOTIFICATIONS = _notification_conf["use_this"]
    except:
        _error_log(WBNNOTFILEERR2)
        USE_NOTIFICATIONS = 0

mainloop = None
if USE_NOTIFICATIONS:
    from dbus.mainloop.glib import DBusGMainLoop
    mainloop = DBusGMainLoop(set_as_default=True)
    STORE_NOTIFICATIONS = 1
    SOUND_PLAYER = 1
    if SOUND_PLAYER == 1:
        gi.require_version('GSound', '1.0')
        from gi.repository import GSound

# clipboard
USE_CLIPBOARD = 1
CLIP_STORAGE = {}
clipboardpid = None
CLIP_CHAR_PREVIEW = 499
CLIP_MAX_SIZE = 100
if USE_CLIPBOARD:
    SKIP_FILES = 1
    if is_x11:
        clipboard = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD)
        clipboard.set_text("", -1)
        clipboard.clear()
    CLIPS_PATH = os.path.join(_curr_dir, "clips")
    _starting_clipboard_conf = {"wwidth":600,"wheight":600, "max_chars":500, "max_clips":100, "chars_preview": 50}
    _clipboard_config_file = os.path.join(_curr_dir,"configs", "clipboard.json")
    _clipboard_conf = None
    if not os.path.exists(_clipboard_config_file):
        try:
            _ff = open(_clipboard_config_file,"w")
            _data_json = _starting_clipboard_conf
            json.dump(_data_json, _ff, indent = 4)
            _ff.close()
            _clipboard_conf = _starting_clipboard_conf
        except:
            _error_log(WBCLIPFILEERR)
            sys.exit()
    else:
        _ff = open(_clipboard_config_file, "r")
        _clipboard_conf = json.load(_ff)
        _ff.close()
    
    CLIP_MAX_SIZE = _clipboard_conf["max_chars"]
    _tmp_text = None

    # the latest data
    _list_clips_tmp = sorted(os.listdir(CLIPS_PATH), reverse=False)
    _clip = None
    if _list_clips_tmp:
        _list_clips = _list_clips_tmp
        del _list_clips_tmp
        _clip = _list_clips[-1]

    if _clip:
        with open(os.path.join(CLIPS_PATH, _clip) , "r") as _f:
            _tmp_text = "".join(_f.readlines())
    
# populate the clipboard list
def on_load_clips():
    MAX_CLIPS = _clipboard_conf["max_clips"]
    _clips = sorted(os.listdir(CLIPS_PATH), reverse=True)
    # remove redundand clipboards
    num_clips = len(_clips)
    #
    if num_clips > MAX_CLIPS:
        clips_to_remove = num_clips - MAX_CLIPS
        for i in range(clips_to_remove):
            try:
                iitem = _clips[-1]
                os.remove(os.path.join(CLIPS_PATH, iitem))
            except:
                pass
    #
    _clips = sorted(os.listdir(CLIPS_PATH), reverse=False)
    global CLIP_STORAGE
    CLIP_STORAGE = {}
    for _clip in _clips:
        with open(os.path.join(CLIPS_PATH, _clip)) as _f:
            _ctext_tmp = _f.readlines()
            _ctext = "".join(_ctext_tmp)
            if _ctext.strip("\n"):
                # if not _clip in CLIP_STORAGE:
                CLIP_STORAGE[_clip] = _ctext[0:CLIP_MAX_SIZE].encode()
    
if is_x11:
    on_load_clips()

if USE_CLIPBOARD and is_wayland:
    if shutil.which("wl-copy"):
        os.system("wl-copy --clear")

############

# notification list: [folder name, NotificationItem]
LIST_NOTIFICATIONS = []

_clip_dir = os.path.join(_curr_dir,"mynots")
_not_list = sorted(os.listdir(_clip_dir), reverse=True)

for el in _not_list:
    _not_text = ""
    with open(os.path.join(_clip_dir,el,"notification"),"r") as _f:
        _not_text = _f.read()
    (n_app,n_summ,n_body) = _not_text.split("\n\n\n@\n\n\n")
    #
    _item = {"_app":n_app, "_summ":n_summ, "_body":n_body}
    LIST_NOTIFICATIONS.append([el, _item])


class Bus:
    def __init__(self, conn, name, path):
        self.conn = conn
        self.name = name
        self.path = path

    def call_sync(self, interface, method, params, params_type, return_type):
        try:
            return self.conn.call_sync(
                self.name,
                self.path,
                interface,
                method,
                GLib.Variant(params_type, params),
                GLib.VariantType(return_type),
                Gio.DBusCallFlags.NONE,
                -1,
                None,
            )
        except:
            pass

    def get_menu_layout(self, *args):
        return self.call_sync(
            'com.canonical.dbusmenu',
            'GetLayout',
            args,
            '(iias)',
            '(u(ia{sv}av))',
        )
    
    
    def menu_event(self, *args):
        self.call_sync('com.canonical.dbusmenu', 'Event', args, '(isvu)', '()')
        
    def _user_activate(self):
        self.call_sync('org.kde.StatusNotifierItem', 'Activate', GLib.Variant("(ii)", (0, 0)), '(ii)', '()')
    
    def _user_secondary_activate(self):
        self.call_sync('org.kde.StatusNotifierItem', 'SecondaryActivate', GLib.Variant("(ii)", (0, 0)), '(ii)', '()')

if USE_TRAY:
    conn = Gio.bus_get_sync(Gio.BusType.SESSION)

# class MyButton(Gtk.Image):
class MyButton(Gtk.Button):
# class MyButton(Gtk.MenuButton):
    @GObject.Property
    def property_one(self):
        return self._property_one

    @property_one.setter
    def property_one(self, value):
        self._property_one = value

_MENU = []
menu = None
_bus = None

icon_theme = Gtk.IconTheme.get_for_display(Gdk.Display.get_default())

NODE_INFO = Gio.DBusNodeInfo.new_for_xml("""
<?xml version="1.0" encoding="UTF-8"?>
<node>
    <interface name="org.kde.StatusNotifierWatcher">
        <method name="RegisterStatusNotifierItem">
            <arg type="s" direction="in"/>
        </method>
        <property name="RegisteredStatusNotifierItems" type="as" access="read">
        </property>
        <property name="IsStatusNotifierHostRegistered" type="b" access="read">
        </property>
    </interface>
</node>""")

items = {}
old_items = {}


main_categories = ["Multimedia","Development","Education","Game","Graphics","Network","Office","Settings","System","Utility"]
    
# removed "Audio" e "Video" main categories
freedesktop_main_categories = ["AudioVideo","Development", 
                            "Education","Game","Graphics","Network",
                            "Office","Settings","System","Utility"]
# additional categories
development_extended_categories = ["Building","Debugger","IDE","GUIDesigner",
                            "Profiling","RevisionControl","Translation",
                            "Database","WebDevelopment"]

office_extended_categories = ["Calendar","ContanctManagement","Office",
                            "Dictionary","Chart","Email","Finance","FlowChart",
                            "PDA","ProjectManagement","Presentation","Spreadsheet",
                            "WordProcessor","Engineering"]

graphics_extended_categories = ["2DGraphics","VectorGraphics","RasterGraphics",
                            "3DGraphics","Scanning","OCR","Photography",
                            "Publishing","Viewer"]

utility_extended_categories = ["TextTools","TelephonyTools","Compression",
                            "FileTools","Calculator","Clock","TextEditor",
                            "Documentation"]

settings_extended_categories = ["DesktopSettings","HardwareSettings",
                            "Printing","PackageManager","Security",
                            "Accessibility"]

network_extended_categories = ["Dialup","InstantMessaging","Chat","IIRCClient",
                            "FileTransfer","HamRadio","News","P2P","RemoteAccess",
                            "Telephony","VideoConference","WebBrowser","Internet"]

# added "Audio" and "Video" main categories
audiovideo_extended_categories = ["Audio","Video","Midi","Mixer","Sequencer","Tuner","TV",
                            "AudioVideoEditing","Player","Recorder",
                            "DiscBurning"]

game_extended_categories = ["ActionGame","AdventureGame","ArcadeGame",
                            "BoardGame","BlockGame","CardGame","KidsGame",
                            "LogicGame","RolePlaying","Simulation","SportGame",
                            "StrategyGame","Amusement","Emulator"]

education_extended_categories = ["Art","Construction","Music","Languages",
                            "Science","ArtificialIntelligence","Astronomy",
                            "Biology","Chemistry","ComputerScience","DataVisualization",
                            "Economy","Electricity","Geography","Geology","Geoscience",
                            "History","ImageProcessing","Literature","Math","NumericAnalysis",
                            "MedicalSoftware","Physics","Robots","Sports","ParallelComputing",
                            "Electronics"]

system_extended_categories = ["FileManager","TerminalEmulator","FileSystem",
                            "Monitor","Core"]

# _categories = [freedesktop_main_categories,development_extended_categories,office_extended_categories,graphics_extended_categories,utility_extended_categories,settings_extended_categories,network_extended_categories,audiovideo_extended_categories,game_extended_categories,education_extended_categories,system_extended_categories]

def _on_find_cat(_cat):
    if not _cat:
        return "Other"
    
    ccat = _cat.split(";")
    for cccat in ccat:
        # search in the main categories first
        if cccat in freedesktop_main_categories:
            # from AudioVideo to Multimedia
            if cccat == "AudioVideo":
                return "Multimedia"
            return cccat
        elif cccat in development_extended_categories:
            return "Development"
        elif cccat in office_extended_categories:
            return "Office"
        elif cccat in graphics_extended_categories:
            return "Graphics"
        elif cccat in utility_extended_categories:
            return "Utility"
        elif cccat in settings_extended_categories:
            return "Settings"
        elif cccat in network_extended_categories:
            return "Network"
        elif cccat in audiovideo_extended_categories:
            #return "AudioVideo"
            return "Multimedia"
        elif cccat in game_extended_categories:
            return "Game"
        elif cccat in education_extended_categories:
            return "Education"
        elif cccat in system_extended_categories:
            return "System"
    
    return "Other"

the_menu = []

def _f_populate_menu():
    global the_menu
    the_menu = []
    _ap = Gio.AppInfo
    _list_apps = _ap.get_all()
    for _el in _list_apps:
        # no display
        if _el.get_nodisplay():
            continue
        # display name
        _el_name = _el.get_display_name()
        # category
        _cat_tmp = _el.get_categories()
        _el_cat = _on_find_cat(_cat_tmp)
        # executable
        _el_exec = _el.get_executable()
        # icon
        # <Gio.ThemedIcon object at 0x7f5e9421e980 (GThemedIcon at 0x1ebff190)>
        _el_icon = _el.get_icon()
        if _el_icon:
            if isinstance(_el_icon,Gio.ThemedIcon):
                _el_icon = _el_icon.to_string()
            elif isinstance(_el_icon,Gio.FileIcon):
                _el_icon = _el_icon.get_file().get_path()
        else:
            _el_icon = None
        # comment
        _el_comment = _el.get_description() or None
        _el_path = _el.get_filename()
        
        if not _el_name or not _el_exec or not _el_path:
            continue
        else:
            the_menu.append([_el_name,_el_cat,_el_exec,_el_icon,_el_comment,_el_path,_el])
    # the_menu.sort()
    the_menu.sort(key = lambda val: val[0].lower())

# populate categories
menu_bookmarks = []
menu_bookmarks_rebuild = 1

class SignalObject(GObject.Object):
    
    def __init__(self):
        GObject.Object.__init__(self)
        self._name = ""
        self.value = -99
        self._list = []
    
    @GObject.Property(type=str)
    def propName(self):
        'Read-write integer property.'
        return self._name

    @propName.setter
    def propName(self, name):
        self._name = name
    
    @GObject.Property(type=int)
    def propInt(self):
        'Read-write integer property.'
        return self.value

    @propInt.setter
    def propInt(self, value):
        self.value = value
    
    @GObject.Property(type=object)
    def propList(self):
        'Read-write integer property.'
        return self._list

    @propList.setter
    def propList(self, data):
        self._list = [data]

class SignalObject2(GObject.Object):
    
    def __init__(self):
        GObject.Object.__init__(self)
        self._name = ""
        self.value = -99
        self._list = []
    
    @GObject.Property(type=str)
    def propName(self):
        'Read-write integer property.'
        return self._name

    @propName.setter
    def propName(self, name):
        self._name = name
    
    @GObject.Property(type=int)
    def propInt(self):
        'Read-write integer property.'
        return self.value

    @propInt.setter
    def propInt(self, value):
        self.value = value
    
    @GObject.Property(type=object)
    def propList(self):
        'Read-write integer property.'
        return self._list

    @propList.setter
    def propList(self, data):
        self._list = [data]

def dbus_to_python(data):
    if isinstance(data, dbus.String):
        data = str(data)
    elif isinstance(data, dbus.Boolean):
        data = bool(data)
    elif isinstance(data, dbus.Int64):
        data = int(data)
    elif isinstance(data, dbus.Double):
        data = float(data)
    elif isinstance(data, dbus.Byte):
        data = int(data)
    elif isinstance(data, dbus.UInt32):
        data = int(data)
    elif isinstance(data, dbus.Array):
        data = [dbus_to_python(value) for value in data]
    elif isinstance(data, dbus.Dictionary):
        new_data = dict()
        for key in data.keys():
            new_data[dbus_to_python(key)] = dbus_to_python(data[key])
        data = new_data
    return data
    
WINDOWS_LIST = []

QUIT = 1
class MyWindow(Gtk.ApplicationWindow):

    # def __init__(self):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        global main_app
        main_app = self
        
        # self._app = self.get_application()
        
        # self.load_css('main.css')
        
        self.set_decorated(False)
        self.connect("show", self.on_main_show)
        self.connect("destroy", self._to_close)
        self.connect("close-request", self._to_close)
        
        # for menu rebuild
        self.q = queue.Queue(maxsize=1)
        
        # how to launch the applications from the menu
        # 0 internal - 1 dbus - 2 gtk-launch
        self.launch_mode = LAUNCH_MODE
        
        if USE_CLIPBOARD:
            self.clipboard_conf = _clipboard_conf
            self.clips_path = os.path.join(_curr_dir, "clips")
            if not os.path.exists(self.clips_path):
                _error_log(WBCLIPFOLDNOEXIST)
                sys.exit()
            #
            self.clip_width_tmp = 0
            self.clip_width = self.clipboard_conf["wwidth"]
            self.clip_height_tmp = 0
            self.clip_height = self.clipboard_conf["wheight"]
            self.clip_max_chars = self.clipboard_conf["max_chars"]
            self.clip_max_chars_tmp = 0
            self.clip_max_clips = self.clipboard_conf["max_clips"]
            self.clip_max_clips_tmp = 0
            self.chars_preview = self.clipboard_conf["chars_preview"]
            self.chars_preview_tmp = 0
            self.ClipDaemon = None
            self.clip_do_not_track = 0
            if os.path.exists(os.path.join(_curr_dir,"donotdisturb.mode")):
                self.clip_do_not_track = True
                # try:
                    # os.remove(os.path.join(_curr_dir,"donotdisturb.mode"))
                # except:
                    # pass
            
            # if is_wayland:
                # _ret = self.clipboard_ready()
                # if _ret:
                    # self.ClipDaemon = daemonClipW(self.clips_path, self)
                    # self.ClipDaemon._start()
                # else:
                    # _error_log(WBWLCLIPERR)
            # elif is_x11:
                # daemonClip(self.clips_path, self)
        
        self._display = _display
        # self._display.connect('', self.on_monitor_connected)
        
        self.menu_conf = _menu_conf
        self.menu_width = self.menu_conf["wwidth"]
        self.menu_width_tmp = 0
        self.menu_height = self.menu_conf["wheight"]
        self.menu_height_tmp = 0
        self.menu_terminal = self.menu_conf["terminal"]
        self.menu_terminal_tmp = None
        self.menu_cat_icon_size = self.menu_conf["cat_icon_size"]
        self.menu_cat_icon_size_tmp = 0
        self.menu_item_icon_size = self.menu_conf["item_icon_size"]
        self.menu_item_icon_size_tmp = 0
        self.menu_live_search = self.menu_conf["live_search"]
        self.menu_live_search_tmp = None
        self.menu_win_position = self.menu_conf["win_position"]
        self.menu_win_position_tmp = None
        self.menu_n_items = self.menu_conf["num_items"]
        self.menu_n_items_tmp = None
        self.menu_editor = self.menu_conf["menu_editor"]
        self.menu_editor_tmp = None
        
        self.service_conf = _service_conf
        self.service_width = self.service_conf["wwidth"]
        self.service_width_tmp = 0
        self.service_height = self.service_conf["wheight"]
        self.service_height_tmp = 0
        self.service_sound_player = self.service_conf["sound-player"]
        self.service_sound_player_tmp = None
        self.service_player = self.service_conf["player"]
        self.service_player_tmp = ""
        self._is_timer_set = 0
        self.timer_id = None
        self.service_tray_menu_width = self.service_conf["tray-menu-width"]
        self.service_tray_menu_width_tmp = None
        self.service_tray_menu_height = self.service_conf["tray-menu-height"]
        self.service_tray_menu_height_tmp = None
        self.note_show_at_start = int(self.service_conf["note-show-start"])
        self.note_show_at_start_tmp = None
        self.note_size = self.service_conf["note-size"]
        self.note_size_tmp = None
        self.service_polkit_win_w_tmp = None
        
        # json configuration
        self._configuration = None
        self.load_conf()
        
        _panel_conf = self._configuration["panel"]
        global USE_XHOST
        USE_XHOST = _panel_conf["use_xhost"]
        
        if is_wayland:
            if not shutil.which("wl-paste"):
                _panel_conf["panel"]["clipboard"] = 0
        
        self.win_width = _panel_conf["width"]
        self.win_height = _panel_conf["height"]
        self._corner_top = _panel_conf["corner-top"]
        self._corner_bottom = _panel_conf["corner-bottom"]
        self.win_position = _panel_conf["position"]
        self.clipboard_use = _panel_conf["clipboard"]
        # self.label1_use = _panel_conf["label1"]
        # self.label2_use = _panel_conf["label2"]
        self.task_use = _panel_conf["tasklist"]
        self.clock_use = _panel_conf["clock"]
        global USE_TASKBAR
        if USE_TASKBAR:
            self.clock_use = 2
        self.clock_use_tmp = None
        self.time_format = _panel_conf["time_format"]
        self.time_format_tmp = None
        self.volume_command = _panel_conf["volume_command"]
        self.volume_command_tmp = None
        
        if is_wayland and self.clipboard_use:
            _ret = self.clipboard_ready()
            if _ret:
                self.ClipDaemon = daemonClipW(self.clips_path, self)
                self.ClipDaemon._start()
            else:
                _error_log(WBWLCLIPERR)
        elif is_x11:
            daemonClip(self.clips_path, self)
        
        self.script1_id = None
        self.script2_id = None
        
        self.style_provider = Gtk.CssProvider()
        # self.SC = Gtk.StyleContext.new()
        
        # num_monitor = self._display.get_n_monitors()
        _monitors = self._display.get_monitors()
        num_monitor = len(_monitors)
        if num_monitor:
            # self._monitor = Gdk.Display.get_default().get_monitor(0)
            self._monitor = _monitors[0]
            screen_width = self._monitor.get_geometry().width
            self.screen_height = self._monitor.get_geometry().height
            self.set_size_request(screen_width-self.win_width,self.win_height)
            #
            # self.self_style_context = self.get_style_context()
            # self.self_style_context.add_class("mywindow")
            self.set_name("mywindow")
            
            css_provider = Gtk.CssProvider()
            css_provider.load_from_path("configs/panelstyle.css")
            Gtk.StyleContext.add_provider_for_display(
                Gdk.Display.get_default(),
                css_provider,
                Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
            )
            
            # css = ".mywindow { border-radius: "+str(self._corner_top)+"px "+str(self._corner_top)+"px "+str(self._corner_bottom)+"px "+str(self._corner_bottom)+"px; }"
            # self.style_provider.load_from_data(css.encode('utf-8'))
            # # self.SC.add_provider_for_screen(
            # # Gdk.Screen.get_default(),
            # # self.style_provider,
            # # Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
            # # )
            # Gtk.StyleContext.add_provider_for_display(
                # Gdk.Display.get_default(),
                # self.style_provider,
                # Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
            # )
        else:
            if self.ClipDaemon:
                self.ClipDaemon._stop()
            Gtk.main_quit()
        
        # notification config
        self.notification_conf = _notification_conf
        try:
            self.not_use = self.notification_conf["use_this"]
            self.not_width = self.notification_conf["nwidth"]
            self.not_width_tmp = 0
            self.not_height = self.notification_conf["nheight"]
            self.not_height_tmp = 0
            self.not_icon_size = self.notification_conf["icon_size"]
            self.not_icon_size_tmp = 0
            self.not_icon_size2 = self.notification_conf["icon_size_list"]
            self.not_icon_size2_tmp = 0
            self.not_dnd = self.notification_conf["dnd"]
            self.not_dnd_tmp = -1
            self.not_sounds = self.notification_conf["sound_play"]
            self.not_sounds_tmp = -1
            self.entry_sound_text = ""
            self.not_max_chars = self.notification_conf["max_chars"]
            self.not_max_chars_tmp = None
            self.not_pad_pixels = self.notification_conf["pad_pixels"]
            self.not_pad_pixels_tmp = None
            self.not_bottom_limit = self.notification_conf["bottom_limit"]
            self.not_bottom_limit_tmp = None
            self.not_vol_change = self.notification_conf["volume_change"]
            self.not_vol_change_tmp = None
            self.not_rounded_img = self.notification_conf["rounded-images"]
            self.not_rounded_img_tmp = -1
            self.not_icon_roundeness = self.notification_conf["icon_roundness"]
            self.not_icon_roundeness_tmp = -1
            # notifications skipped
            self.not_skip_apps = []
            self.not_skip_apps_tmp = None
            # notifications to not register
            self.not_skip_apps2 = []
            self.not_skip_apps2_tmp = []
        except:
            global USE_NOTIFICATIONS
            _error_log(WBNOTIFILEERR3)
            USE_NOTIFICATIONS = 0
        #
        # internal server
        if USE_NOTIFICATIONS == 1:
            # for writing the content on disc
            self.not_data = queue.Queue()
            # self._signal2 = SignalObject2()
            # self._signal2.connect("notify::propList", self.nthreadslot)
            conn = dbus.SessionBus(mainloop = mainloop)
            # Notifier(conn, "org.freedesktop.Notifications", self, self._signal2)
            Notifier(conn, "org.freedesktop.Notifications", self)
            # do not disturb mode: 0 inactive - 1 active
            self.not_do_not_disturb = 0
            _dnd_file = os.path.join(_curr_dir,"do_not_disturb_mode")
            if os.path.exists(_dnd_file):
                self.not_do_not_disturb = 1
            # notification to be skipped completely
            _not_to_skip_path = os.path.join(_curr_dir,"configs","notifications_skipped")
            _not_to_skip_ret = None
            if os.path.exists(_not_to_skip_path):
                try:
                    with open(_not_to_skip_path,"r") as _f:
                        _not_to_skip_ret = _f.read()
                except:
                    pass
            if _not_to_skip_ret != None:
                self.not_skip_apps = _not_to_skip_ret.split("\n")
                if "" in self.not_skip_apps:
                    self.not_skip_apps.remove("")
            # notifications to not to register
            _not_to_skip_path2 = os.path.join(_curr_dir,"configs","notifications_skipped2")
            _not_to_skip_ret2 = None
            if os.path.exists(_not_to_skip_path2):
                try:
                    with open(_not_to_skip_path2,"r") as _f:
                        _not_to_skip_ret2 = _f.read()
                except:
                    pass
            if _not_to_skip_ret2 != None:
                self.not_skip_apps2 = _not_to_skip_ret2.split("\n")
                if "" in self.not_skip_apps2:
                    self.not_skip_apps2.remove("")
        # listen to the notification server
        elif USE_NOTIFICATIONS == 2:
            from dbus.mainloop.glib import DBusGMainLoop
            mainloop2 = DBusGMainLoop(set_as_default=True)
            bus2 = dbus.SessionBus()
            dbus.set_default_main_loop(mainloop2)
            bus2.add_match_string_non_blocking("eavesdrop=true, interface='org.freedesktop.Notifications', member='Notify'")
            bus2.add_message_filter(self.from_server_notifications)
        
        # the menu window
        self.MW = None
        # the other menu
        self.OW = None
        # the clipboard window
        self.CW = None
        
        GtkLayerShell.init_for_window(self)
        GtkLayerShell.auto_exclusive_zone_enable(self)
        GtkLayerShell.set_layer(self, GtkLayerShell.Layer.TOP)
        GtkLayerShell.set_keyboard_mode(self, GtkLayerShell.KeyboardMode.NONE)
        self.on_set_win_position(self.win_position)
        
        # if USE_TASKBAR == 3 or self.clock_use == 1 or self.label2_use == 1:
        if USE_TASKBAR == 3 or self.clock_use == 1:
            self.main_box = Gtk.CenterBox.new()
        else:
            # 0 horizontal 1 vertical - spacing
            self.main_box = Gtk.Box.new(0, 0)
        
        _pad1 = max(self._corner_top,self._corner_bottom)
        self.main_box.set_margin_start(_pad1)
        self.main_box.set_margin_end(_pad1)
        self.set_child(self.main_box)
        
        self.left_box = Gtk.Box.new(0,0)
        self.left_box.set_vexpand(False)
        # self.left_box.style_context = self.get_style_context()
        # self.left_box.style_context.add_class("mybox")
        self.left_box.set_name("mybox")
        # if USE_TASKBAR == 3 or self.clock_use == 1 or self.label2_use == 1:
        if USE_TASKBAR == 3 or self.clock_use == 1:
            self.main_box.set_start_widget(self.left_box)
        else:
            self.main_box.append(self.left_box)
        if USE_TASKBAR == 1:
            self.left_box.set_halign(0)
            self.left_box.set_hexpand(True)
        
        self.menubutton = Gtk.Button()
        self.menubutton.add_css_class("flat")
        self.menubutton.set_name("menubutton")
        _icon_path = os.path.join(_curr_dir,"icons","menu.svg")
        _pixbf = GdkPixbuf.Pixbuf.new_from_file_at_size(_icon_path, self.win_height,self.win_height)
        _pb = Gdk.Texture.new_for_pixbuf(_pixbf)
        self._img_menu = Gtk.Image.new_from_paintable(_pb)
        self._img_menu.set_pixel_size(self.win_height-6)
        # self.menubutton.connect('button-press-event', self.on_button1_clicked)
        self.menubutton.connect('clicked', self.on_button1_clicked)
        self.left_box.append(self.menubutton)
        # # output1
        # self.temp_out1 = None
        # self.label1button = Gtk.Button()
        # self.label1button.add_css_class("flat")
        # self.label1button.set_name("label1button")
        # self.label1button.connect('clicked', self.on_label1)
        # self.label1 = Gtk.Label(label="")
        # self.label1.set_use_markup(True)
        # self.label1button.set_child(self.label1)
        # # self.lbl1_style_context = self.label1.get_style_context()
        # # self.lbl1_style_context.add_class("label1")
        # self.label1.set_halign(1)
        # self.left_box.append(self.label1button)
        # self.label1button.set_visible(False)
        
        # self.q1 = None
        # self.set_timer_label1()
        
        self.center_box = Gtk.Box.new(0,0)
        self.center_box.set_vexpand(False)
        # self.center_box.style_context = self.get_style_context()
        # self.center_box.style_context.add_class("mybox")
        self.center_box.set_name("mybox")
        # if USE_TASKBAR == 3 or self.clock_use == 1 or self.label2_use == 1:
        if USE_TASKBAR == 3 or self.clock_use == 1:
            self.main_box.set_center_widget(self.center_box)
        else:
            self.main_box.append(self.center_box)
        if USE_TASKBAR == 0:
            self.center_box.set_halign(3)
            self.center_box.set_hexpand(True)
            
        self.right_box = Gtk.Box.new(0,0)
        self.right_box.set_vexpand(False)
        # self.right_box.style_context = self.get_style_context()
        # self.right_box.style_context.add_class("mybox")
        self.right_box.set_name("mybox")
        # if USE_TASKBAR == 3 or self.clock_use == 1 or self.label2_use == 1:
        if USE_TASKBAR == 3 or self.clock_use == 1:
            self.main_box.set_end_widget(self.right_box)
        else:
            self.main_box.append(self.right_box)
            self.right_box.set_hexpand(False)
        
        # tasklist
        global _context
        if USE_TASKBAR:
            try:
                _context = taskbarContext()
            except RuntimeError as e:
                USE_TASKBAR = 0
        if USE_TASKBAR:
            self.context = _context
            self.manager = self.context.manager
            self.on_set_tasklist()
        
        # clipboard
        self.temp_clip = None
        if self.clipboard_use and USE_CLIPBOARD:
            self.on_set_clipboard(None)
        
        # # output2
        # self.temp_out2 = None
        # self.label2button = Gtk.Button()
        # self.label2button.add_css_class("flat")
        # self.label2button.set_name("label2button")
        # self.label2button.connect('clicked', self.on_label2)
        # self.label2 = Gtk.Label(label="")
        # self.label2.set_use_markup(True)
        # self.label2button.set_child(self.label2)
        # self.lbl2_style_context = self.label2.get_style_context()
        # self.lbl2_style_context.add_class("label2")
        # if self.label2_use == 1:
            # self.center_box.append(self.label2button)
        # elif self.label2_use == 2 or self.label2_use == 0:
            # self.right_box.prepend(self.label2button)
        # self.label2button.set_visible(False)
        
        self.otherbutton = Gtk.Button()
        self.otherbutton.add_css_class("flat")
        self.otherbutton.set_name("otherbutton")
        _icon_path = os.path.join(_curr_dir,"icons","other_menu.svg")
        _pixbf = GdkPixbuf.Pixbuf.new_from_file_at_size(_icon_path, self.win_height,self.win_height)
        _pb = Gdk.Texture.new_for_pixbuf(_pixbf)
        self._img_other_menu = Gtk.Image.new_from_paintable(_pb)
        self._img_other_menu.set_pixel_size(self.win_height-6)
        self.otherbutton.connect('clicked', self.on_other_button)
        
        if self.menu_win_position == 0:
            self.menubutton.set_child(self._img_menu)
            self.otherbutton.set_child(self._img_other_menu)
        elif self.menu_win_position == 1:
            self.menubutton.set_child(self._img_other_menu)
            self.otherbutton.set_child(self._img_menu)
        
        # sticky notes list
        self.list_notes = []
        #
        try:
            list_notes = os.listdir(os.path.join(_curr_dir,"notes"))
            if list_notes:
                for el in list_notes:
                    with open(os.path.join(_curr_dir,"notes",el)) as ffile:
                        _note = ffile.read()
                        _notedialog = noteDialog(self, _note, el)
                        self.list_notes.append(_notedialog)
                        if self.note_show_at_start:
                            _notedialog.set_visible(True)
        except:
            pass
        
        # notification alert
        if USE_NOTIFICATIONS == 1:
            # after enabling the notifications again, show the alert image for newer notifications
            self.to_show_alert_img = 0
            # notifications to read
            self.not_to_read = 0
            # notification disbled icon
            # _ret0 = Gtk.IconTheme().has_icon("notifications-disabled")
            _ret0 = icon_theme.has_icon("notifications-disabled")
            if _ret0:
                self.not_disabled_img = Gtk.Image.new_from_icon_name("notification-disabled")
            else:
                self.not_disabled_img = Gtk.Image.new_from_file(os.path.join(_curr_dir,"icons","notifications_disabled.svg"))
            self.not_disabled_img.set_pixel_size(self.win_height-4)
            if self.not_do_not_disturb == 1:
                self.not_disabled_img.set_visible(True)
            else:
                self.not_disabled_img.set_visible(False)
            self.right_box.prepend(self.not_disabled_img)
            # new notification has appeared
            # _ret = Gtk.IconTheme().has_icon("notification-active")
            _ret = icon_theme.has_icon("notification-active")
            if _ret:
                self.not_alert_img = Gtk.Image.new_from_icon_name("notification-active")
            else:
                self.not_alert_img = Gtk.Image.new_from_file(os.path.join(_curr_dir,"icons","notification-active.svg"))
            self.not_alert_img.set_pixel_size(self.win_height-4)
            self.not_alert_img.set_visible(False)
            self.right_box.prepend(self.not_alert_img)
        
        # tray
        if USE_TRAY:
            self.tray_box = Gtk.Box.new(0,0)
            self.right_box.append(self.tray_box)
            self._app_icon_size = self.win_height-4
            self.tray_buttons = []
        
        # volume
        if USE_VOLUME:
            self.vol_box = Gtk.Box.new(0,4)
            self.right_box.append(self.vol_box)
            ########
            # self.volume_bar = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL,0.0,1.0,0.005)
            # self.volume_bar.set_draw_value(False)
            # self.volume_bar.set_slider_size_fixed(True)
            # self.volume_bar.connect("change-value", self.on_volume_bar)
            # self.volume_bar.set_valign(3)
            # self.volume_bar.set_size_request(100,-1)
            # # self.vol_style_context = self.volume_bar.get_style_context()
            # # self.vol_style_context.add_class("vollevelbar")
            # self.volume_bar.set_name("vollevelbar")
            # self.volume_bar.set_tooltip_text(WBNODEVICES)
            # self.vol_box.append(self.volume_bar)
            # 
            # # self.vol_gesture = Gtk.GestureClick.new()
            # # self.vol_gesture.set_button(3)
            # # self.volume_bar.add_controller(self.vol_gesture)
            # # self.vol_gesture.connect('pressed', self.on_vol_gesture)
            # self.right_click_setted = 0
            
            #########
            
            self.volume_bar = Gtk.LevelBar.new_for_interval(0,1.0)
            self.volume_bar.set_orientation(Gtk.Orientation.HORIZONTAL)
            self.volume_bar.set_size_request(VOLBAR_WIDTH,VOLBAR_HEIGHT)
            self.volume_bar.set_valign(3)
            self.vol_box.append(self.volume_bar)
            
            self.volume_bar.set_name("volumelevelbar")
            self.volume_bar.set_tooltip_text(WBNODEVICES)
            
            self.vol_gesture = Gtk.GestureClick.new()
            self.vol_gesture.set_button(1)
            self.vol_box.add_controller(self.vol_gesture)
            self.vol_gesture.connect('pressed', self.on_vol_gesture)
            # self.volume_bar._state = 0
            self.vol_scroll_controller = Gtk.EventControllerScroll.new(Gtk.EventControllerScrollFlags.VERTICAL|Gtk.EventControllerScrollFlags.KINETIC)
            self.vol_box.add_controller(self.vol_scroll_controller)
            self.vol_scroll_controller.connect('scroll', self.on_vol_gesture1)
            
            self.right_click_setted = 0
            
            _spacer = Gtk.Box()
            _spacer.set_margin_start(SPACER_PAD)
            # _spacer.set_size_request(SPACER_PAD, -1)
            self.right_box.append(_spacer)
            
            #########
        
        # notifications
        if USE_NOTIFICATIONS:
            self.notification_box = Gtk.Box.new(0,0)
            self.right_box.append(self.notification_box)
        
        # clock
        if self.clock_use:
            self._t_id = None
            self.on_set_clock2(self.clock_use)
        
        # menu/other window
        self.right_box.append(self.otherbutton)
        
        gdir1 = Gio.File.new_for_path(os.path.join(_HOME, ".local/share/applications"))
        self.monitor1 = gdir1.monitor_directory(Gio.FileMonitorFlags.WATCH_MOVES, None)
        self.monitor1.connect("changed", self.directory_changed)
        gdir2 = Gio.File.new_for_path("/usr/share/applications")
        self.monitor2 = gdir2.monitor_directory(Gio.FileMonitorFlags.WATCH_MOVES, None)
        self.monitor2.connect("changed", self.directory_changed)
        gdir3 = Gio.File.new_for_path("/usr/local/share/applications")
        self.monitor3 = gdir3.monitor_directory(Gio.FileMonitorFlags.WATCH_MOVES, None)
        self.monitor3.connect("changed", self.directory_changed)
        
        if USE_VOLUME:
            self.volume_bar.set_sensitive(True)
            #
            self.pulse = _pulse.Pulse()
            # default sink name
            self.default_sink_name = None
            # default sink
            self.default_sink = None
            # volume levels at start
            self._on_start_vol()
            self.set_async = 0
            _threadv = Thread(target=self.volume_async_func)
            _threadv.start()
        
        # self.q2 = None
        # self.set_timer_label2()
        
        #### application launcher
        global APP_SERVER
        if APP_SERVER:
            try:
                bus = dbus.SessionBus()
                self._appExec = bus.get_object('com.appExec.Execapp', '/Application')
            except:
                APP_SERVER = 0
        #
        # list of the addon enabled
        self.custom_addons_list = []
        # right button
        self.self_gesture_r = Gtk.GestureClick.new()
        self.self_gesture_r.set_button(3)
        self.add_controller(self.self_gesture_r)
        self.self_gesture_r.connect('pressed', self.on_self_gesture_r)
        #
        if USE_NOTIFICATIONS:
            self.NOTTHREAD = NotThread(self.not_data)
            self.NOTTHREAD.start()
    
    def on_self_gesture_r(self, o,n,x,y):
        self.background_context_menu_center(x, y)
        
    def background_context_menu_center(self, _x, _y):
        popover = Gtk.Popover()
        popover.set_autohide(True)
        popover.set_has_arrow(False)
        popover.set_halign(Gtk.Align.START)
        popover.set_parent(self)
        
        popover_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        btn_widgets = Gtk.Button(label=MWADDONS)
        btn_widgets.connect("clicked", self.on_addons, popover, _x, _y)
        popover_box.append(btn_widgets)
        
        popover.set_child(popover_box)
        #
        # _rect = Gdk.Rectangle()
        # _rect.x = int(_x)
        # _rect.y = int(self._configuration["panel"]["height"]) + 1
        # _rect.width = 0
        # _rect.height = 0
        # popover.set_pointing_to(_rect)
        popover.set_offset(_x, _y)
        popover.popup()
    
    def on_addons(self, btn, popover, _x, _y):
        popover.popdown()
        # rebuild the addon list
        load_addons()
        #
        _popover = Gtk.Popover()
        # _popover.set_autohide(True)
        _popover.set_has_arrow(False)
        _popover.set_halign(Gtk.Align.START)
        _popover.set_parent(self)
        #
        _stack = Gtk.Stack.new()
        _scrolled = Gtk.ScrolledWindow.new()
        _stack.add_child(_scrolled)
        _popover_box = Gtk.Box.new(1,0)
        _scrolled.set_child(_popover_box)
        _scrolled.set_min_content_width(POPOVER_WIDGET_SIZE)
        _scrolled.set_min_content_height(POPOVER_WIDGET_SIZE)
        _scrolled.set_max_content_width(POPOVER_WIDGET_SIZE)
        _scrolled.set_max_content_height(POPOVER_WIDGET_SIZE)
        #
        for el in reversed(list_addons):
            wbtn = Gtk.Button(label=el._NAME)
            _box = Gtk.Box.new(1,0)
            _stack.add_child(_box)
            wbtn.connect("clicked", self.on_change_stack, _stack, _box)
            _popover_box.append(wbtn)
            #
            lbl_name = Gtk.Label(label="<b>"+el._NAME+"</b>")
            lbl_name.set_use_markup(True)
            _box.append(lbl_name)
            #
            lbl_desc = Gtk.Label(label=el._COMMENT)
            _box.append(lbl_desc)
            #
            lbl_vers = Gtk.Label(label=el._VERSION)
            _box.append(lbl_vers)
            #
            lbl_data = Gtk.Label(label=el._DATA)
            _box.append(lbl_data)
            #
            btn_exec = Gtk.Button.new()
            if not os.path.exists(os.path.join(_curr_dir,"addons",el._MODULE,"enabled")):
                btn_exec.set_label(MWLAUNCH)
            else:
                btn_exec.set_label(MWLAUNCH2)
            _box.append(btn_exec)
            btn_exec.connect("clicked", self.on_addon_launched, el, _popover)
            #
            _btn_back = Gtk.Button(label=MWBACK)
            _box.append(_btn_back)
            _btn_back.connect("clicked", lambda w: _stack.set_visible_child(_scrolled))
        #
        _popover.set_child(_stack)
        #
        # _rect = Gdk.Rectangle()
        # _rect.x = _x
        # _rect.y = self._configuration["panel"]["height"] + 1
        # _rect.width = 1
        # _rect.height = 1
        # _popover.set_pointing_to(_rect)
        _popover.set_offset(_x, _y)
        #
        _popover.popup()
        
    def on_addon_launched(self, btn, item, popover):
        popover.popdown()
        module_path = os.path.join(_curr_dir,"addons",item._MODULE)
        enabled_file_path = os.path.join(module_path,"enabled")
        if os.path.exists(enabled_file_path):
            _w = None
            for el in self.custom_addons_list[:]:
                if el._module == item._MODULE:
                    _w = el
                    break
            if _w != None:
                try:
                    _position = _w._position
                    if _position == 0:
                        self.left_box.remove(_w)
                        self.custom_addons_list.remove(_w)
                    elif _position == 1:
                        self.center_box.remove(_w)
                        self.custom_addons_list.remove(_w)
                    elif _position == 2:
                        self.right_box.remove(_w)
                        self.custom_addons_list.remove(_w)
                    elif _position == 99:
                        _w.on_remove()
                        self.custom_addons_list.remove(_w)
                        del _w
                    os.unlink(enabled_file_path)
                except:
                    pass
        else:
            try:
                _w = item.customWidget(self)
                _position = _w._position
                if _position == 99:
                    _w.set_visible(True)
                    self.custom_addons_list.append(_w)
                    _f = open(enabled_file_path, "w")
                    _f.write("")
                    _f.close()
                    return
                if _position == 0:
                    self.left_box.append(_w)
                elif _position == 1:
                    self.center_box.append(_w)
                elif _position == 2:
                    self.right_box.prepend(_w)
                #
                _f = open(enabled_file_path, "w")
                _f.write("")
                _f.close()
                self.custom_addons_list.append(_w)
            except:
                pass
                
    def on_change_stack(self, btn, _stack, _w):
        _stack.set_visible_child(_w)
        
    def on_load_addons(self):
        for el in list_addons:
            module_path = os.path.join(_curr_dir,"addons",el._MODULE)
            if os.path.exists(os.path.join(module_path, "enabled")):
                _position = el._POSITION
                _w = el.customWidget(self)
                if _position == 99:
                    _w.set_visible(True)
                    self.custom_addons_list.append(_w)
                    continue
                if _position == 0:
                    self.left_box.append(_w)
                elif _position == 1:
                    self.center_box.append(_w)
                elif _position == 2:
                    self.right_box.prepend(_w)
                self.custom_addons_list.append(_w)
    
    def on_main_show(self, w):
        ###### addons
        self.on_load_addons()
        
    # # disabled
    # def nthreadslot(self,_signal,_param):
        # _list = _signal.propList[0]
        # _code = _list[0]
        # if _code == "not-write":
            # _appname = _list[1]
            # _summ = _list[2]
            # _body = _list[3]
            # _urgency = _list[4]
            # _pix = _list[5]
            # try:
                # _not_name = str(int(time.time()))
                # # self._not_path = os.path.join(_curr_dir,"mynots")
                # PATH_TO_STORE = os.path.join(_curr_dir, "mynots")
                # _not_path = os.path.join(PATH_TO_STORE, _not_name)
                # os.makedirs(_not_path)
                # ff = open(os.path.join(_not_path, "notification"), "w")
                # ff.write(_appname+"\n\n\n@\n\n\n"+_summ+"\n\n\n@\n\n\n"+_body)
                # ff.close()
                # # image
                # if _pix:
                    # _pb = _pix.get_paintable()
                    # _pb.save_to_png(os.path.join(_not_path,"image.png"))
                # # sound
                # _no_sound = _list[6]
                # ####
                # # deactivated
                # # _hints = _list[6]
                # # _no_sound = _on_hints(_hints, "suppress-sound")
                    # # _soundfile = _on_hints(_hints, "sound-file")
                    # # if not _soundfile:
                        # # _soundfile = _on_hints(_hints, "sound-name")
                    # ###
                # if not _no_sound:
                    # # deactivated
                    # # if _soundfile:
                        # # self.play_sound(_soundfile)
                    # # else:
                    # if _urgency == 1 or _urgency == None:
                        # self.play_sound(os.path.join(_curr_dir, "sounds/urgency-normal.wav"))
                    # elif _urgency == 2:
                        # self.play_sound(os.path.join(_curr_dir, "sounds/urgency-critical.wav"))
            # except:
                # pass
        # elif _code == "not-sound":
            # _urgency = _list[4]
            # _no_sound = _list[6]
            # _dnd_file = os.path.join(_curr_dir,"do_not_disturb_mode")
            # try:
                # if not _no_sound and not os.path.exists(_dnd_file):
                    # # deactivated
                    # # if _soundfile:
                        # # self.play_sound(_soundfile)
                    # # else:
                    # if _urgency == 1 or _urgency == None:
                        # self.play_sound(os.path.join(_curr_dir, "sounds/urgency-normal.wav"))
                    # elif _urgency == 2:
                        # self.play_sound(os.path.join(_curr_dir, "sounds/urgency-critical.wav"))
            # except:
                # pass
            
    # find and return the hint
    def _on_hints(self, _hints, _value):
        if _value in _hints:
            return _hints[_value]
        return None
    
    def from_server_notifications(self, bus, message):
        not_list = message.get_args_list()
        if len(not_list) == 1:
            return
        _app_name = dbus_to_python(not_list[0]) or ""
        if _app_name in self.not_skip_apps:
            return
        if _app_name in self.not_skip_apps2:
            return
        _replace_id = dbus_to_python(not_list[1])
        _app_icon = dbus_to_python(not_list[2])
        _summary = dbus_to_python(not_list[3]) or ""
        _body = dbus_to_python(not_list[4]) or ""
        _actions = dbus_to_python(not_list[5])
        _hints = dbus_to_python(not_list[6])
        _timeout = dbus_to_python(not_list[7])
        _transient = self._on_hints(_hints, "transient")
        #
        if _transient:
            return
        # 
        # _no_sound = self._on_hints(_hints, "suppress-sound")
        # _soundfile = self._on_hints(_hints, "sound-file")
        _urgency = self._on_hints(_hints, "urgency")
        #
        try:
            _not_name = str(int(time.time()))
            PATH_TO_STORE = os.path.join(_curr_dir, "mynots")
            _not_path = os.path.join(PATH_TO_STORE, _not_name)
            os.makedirs(_not_path)
            ff = open(os.path.join(_not_path, "notification"), "w")
            ff.write(_app_name+"\n\n\n@\n\n\n"+_summary+"\n\n\n@\n\n\n"+_body)
            ff.close()
            _desktop_entry = self._on_hints(_hints, "desktop-entry")
            ret_icon = None
            if _desktop_entry:
                ICON_SIZE = self.not_icon_size
                ret_icon = self._on_desktop_entry(os.path.basename(_desktop_entry))
            _pix = self._find_icon(ret_icon, _app_icon, _hints, QSize(ICON_SIZE, ICON_SIZE))
            if _pix:
                _pix.save(os.path.join(_not_path, "icon"), "PNG")
            # sounds
            _dnd_file = os.path.join(_curr_dir,"do_not_disturb_mode")
            if self.not_sound != 0 and not os.path.exists(_dnd_file):
                if self.not_dnd == 0 or (self.not_dnd == 1 and _urgency == 2):
                    _no_sound = _on_hints(_hints, "suppress-sound")
                    _soundfile = _on_hints(_hints, "sound-file")
                    if not _soundfile:
                        _soundfile = _on_hints(_hints, "sound-name")
                    #
                    if not _no_sound:
                        if _soundfile:
                            self.play_sound(_soundfile)
                        else:
                            if _urgency == 1 or _urgency == None:
                                self.play_sound(os.path.join(_curr_dir, "sounds/urgency-normal.wav"))
                            elif _urgency == 2:
                                self.play_sound(os.path.join(_curr_dir, "sounds/urgency-critical.wav"))
        #
        except Exception as E:
            pass
    
    # desktop_icon _icon _hints user_icon_size
    # priority: image-data image-path/application_icon
    def _find_icon(self, ret_icon, _icon, _hints, ICON_SIZE):
        _image_data = _on_hints(_hints, "image-data")
        _icon_data = _on_hints(_hints, "icon_data")
        pixbuf = None
        _img = None
        if _image_data or _icon_data:
            if _image_data:
                _image_data = _image_data
            else:
                _image_data = _icon_data
            try:
                pixbuf = GdkPixbuf.Pixbuf.new_from_bytes(
                        width=_image_data[0],
                        height=_image_data[1],
                        has_alpha=_image_data[3],
                        data=GLib.Bytes.new(_image_data[6]),
                        colorspace=GdkPixbuf.Colorspace.RGB,
                        rowstride=_image_data[2],
                        bits_per_sample=_image_data[4],
                        )
            except:
                pass
            if pixbuf:
                pixbuf = pixbuf.scale_simple(ICON_SIZE,ICON_SIZE,GdkPixbuf.InterpType.BILINEAR)
                _pb = Gdk.Texture.new_for_pixbuf(pixbuf)
                _img = Gtk.Image.new_from_paintable(_pb)
                _img.set_pixel_size(ICON_SIZE)
                return _img
        
        _image_path = _on_hints(_hints, "image-path")
        if _image_path:
            if _image_path[0:7] == "file://":
                _image_path = _image_path[7:]
            _base_dir = os.path.dirname(_image_path)
            _base_name = os.path.basename(_image_path)
            if os.path.exists(_base_dir) and os.path.exists(_image_path):
                try:
                    pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(_image_path, ICON_SIZE, ICON_SIZE, 1)
                except:
                    pass
                if pixbuf:
                    _pb = Gdk.Texture.new_for_pixbuf(pixbuf)
                    _img = Gtk.Image.new_from_paintable(_pb)
                    _img.set_pixel_size(ICON_SIZE)
                    return _img
            else:
                try:
                    _pb = icon_theme.lookup_icon(_image_path, None, ICON_SIZE, 1, Gtk.TextDirection.NONE, Gtk.IconLookupFlags.FORCE_REGULAR)
                    _img = Gtk.Image.new_from_paintable(_pb)
                    _img.set_pixel_size(ICON_SIZE)
                except:
                    pass
                if _img:
                    return _img
        
        if _icon:
            try:
                _ret = icon_theme.has_icon(_icon)
                if _ret:
                    _iicon = icon_theme.lookup_icon(_icon, None, ICON_SIZE, 1, Gtk.TextDirection.NONE, Gtk.IconLookupFlags.FORCE_REGULAR)
                    # _iicon = icon_theme.lookup_icon(_icon, None, ICON_SIZE, 1, Gtk.TextDirection.NONE, Gtk.IconLookupFlags.FORCE_SYMBOLIC)
                    file_path = _iicon.get_file().get_path()
                    if os.path.exists(file_path):
                        pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(file_path, ICON_SIZE, ICON_SIZE, 1)
                else:
                    _ret = icon_theme.has_icon(_icon+"-symbolic")
                    if _ret:
                        _iicon = icon_theme.lookup_icon(_icon+"-symbolic", None, ICON_SIZE, 1, Gtk.TextDirection.NONE, Gtk.IconLookupFlags.FORCE_REGULAR)
                        # _iicon = icon_theme.lookup_icon(_icon+"-symbolic", None, ICON_SIZE, 1, Gtk.TextDirection.NONE, Gtk.IconLookupFlags.FORCE_SYMBOLIC)
                        file_path = _iicon.get_file().get_path()
                        if os.path.exists(file_path):
                            pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(file_path, ICON_SIZE, ICON_SIZE, 1)
                    else:
                        if os.path.exists(_icon):
                            try:
                                pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(_icon, ICON_SIZE, ICON_SIZE, 1)
                            except:
                                pass
            except:
                try:
                    pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(_icon, ICON_SIZE, ICON_SIZE, 1)
                except:
                    pass
                    # try:
                        # pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(os.path.join(_curr_dir,"icons","wicon.png"), ICON_SIZE, ICON_SIZE, 1)
                    # except:
                        # pass
            if pixbuf:
                _pb = Gdk.Texture.new_for_pixbuf(pixbuf)
                _img = Gtk.Image.new_from_paintable(_pb)
                _img.set_pixel_size(ICON_SIZE)
                return _img
        
        if ret_icon:
            try:
                _pb = icon_theme.lookup_icon(ret_icon, None, ICON_SIZE, 1, Gtk.TextDirection.NONE, Gtk.IconLookupFlags.FORCE_REGULAR)
                _img = Gtk.Image.new_from_paintable(_pb)
            except:
                pass
                # try:
                    # pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(os.path.join(_curr_dir,"icons","wicon.png"), ICON_SIZE, ICON_SIZE, 1)
                    # _pb = Gdk.Texture.new_for_pixbuf(pixbuf)
                    # _img = Gtk.Image.new_from_paintable(_pb)
                    # _img.set_pixel_size(ICON_SIZE)
                # except:
                    # pass
            if _img:
                return _img
        
        # try:
            # pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(os.path.join(_curr_dir,"icons","wicon.png"), ICON_SIZE, ICON_SIZE, 1)
            # _pb = Gdk.Texture.new_for_pixbuf(pixbuf)
            # _img = Gtk.Image.new_from_paintable(_pb)
            # _img.set_pixel_size(ICON_SIZE)
            # return _img
        # except:
            # pass
        #
        return None
    
    def play_sound(self, _sound):
        if self.not_sounds == 1 and SOUND_PLAYER == 1:
            try:
                ctx = GSound.Context()
                ctx.init()
                ret = ctx.play_full({GSound.ATTR_EVENT_ID: _sound})
                if ret == None:
                    ret = ctx.play_full({GSound.ATTR_MEDIA_FILENAME: _sound})
            except:
                pass
        elif self.not_sounds not in [1,2] and SOUND_PLAYER == 1:
            _player = self.no_sound
            try:
                os.system("{0} {1} &".format(_player, _sound))
            except:
                pass
    
    def on_set_tasklist(self):
        self.box_taskbar = Gtk.Box.new(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
        if USE_TASKBAR == 3:
            self.center_box.append(self.box_taskbar)
        elif USE_TASKBAR == 1:
            self.left_box.append(self.box_taskbar)
            # self.box_taskbar.set_hexpand(True)
        elif USE_TASKBAR == 2:
            self.right_box.prepend(self.box_taskbar)
            self.right_box.set_hexpand(True)
        #
        self.tbox = Gtk.Box.new(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
        self.tbox.set_name("tasklist")
        #
        self._scroll = self._create_scroll()
        self.box_taskbar.append(self._scroll)
        #
        self._viewport = Gtk.Viewport()
        self._viewport.set_child(self.tbox)
        self._scroll.set_child(self._viewport)
        self._scroll.set_hexpand(True)
        self._scroll.set_vexpand(True)
        self._viewport.set_halign(USE_TASKBAR)
        #
        self.active_button = None
        self.context.connect('toplevel_new', self.on_toplevel_new)
        self.context.connect('toplevel_synced', self.on_toplevel_synced)
        self.context.connect('toplevel_closed', self.on_toplevel_closed)
        #
        self._val = 0
        self.scroll_controller = Gtk.EventControllerScroll.new(Gtk.EventControllerScrollFlags.VERTICAL|Gtk.EventControllerScrollFlags.KINETIC)
        self._scroll.add_controller(self.scroll_controller)
        self.scroll_controller.connect('scroll', self.on_scroll_gesture)
    
    def _create_scroll(self):
        self.scroll = Gtk.ScrolledWindow()
        self.scroll.set_policy(
            Gtk.PolicyType.EXTERNAL,
            Gtk.PolicyType.NEVER
        )
        return self.scroll  
    
    # def find_label(self,widget):
        # #
        # children = widget.get_children()
        # for el in children:
            # if isinstance(el, Gtk.Label):
                # return el
        # return None
    
    # def set_text_and_ellipsize(self, button, text):
        # b = self.find_label(button)
        # # In case we fail...
        # if b is None:
            # return
        # # setting ellipsize
        # b.set_ellipsize(Pango.EllipsizeMode.END)
    
    def on_toplevel_new(self, context, toplevel):
        self.tbutton = Gtk.ToggleButton()
        self.tbutton.set_name("btn-taskbar")
        self.tbutton.add_css_class("flat")
        self.tbutton.set_hexpand(False)
        self.tbutton.set_vexpand(False)
        self.tbutton.connect('clicked', self.manager.app_toggle, toplevel)
        # 
        toplevel.button = self.tbutton
        if not hasattr(self.tbutton, "_icon"):
            self.tbutton._icon = None
        self.tbutton.set_visible(False)
        # # ellipsize the button text
        # self.set_text_and_ellipsize(button, toplevel.title)
        # mouse click - right
        gesture = Gtk.GestureClick.new()
        gesture.set_button(3) # right
        gesture.connect("pressed", self.on_btn_taskbar_pressed_right, toplevel, self.tbutton)
        self.tbutton.add_controller(gesture)
        #
        self.tbox.append(self.tbutton)
        WINDOWS_LIST.append(toplevel)
        
    def on_btn_taskbar_pressed_right(self,obj,n,x,y,toplevel,btn):
        _pop = Gtk.Popover.new()
        _pop = Gtk.Popover()
        # _pop.set_halign(Gtk.Align.START)
        popover_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        #
        lbl_max =  WBTXT95 if 'maximized' in toplevel.states else WBTXT96
        button_max = Gtk.Button(label=lbl_max)
        button_max.connect("clicked", self.on_btn_max, _pop, toplevel)
        popover_box.append(button_max)
        #
        lbl_min = WBTXT97 if 'minimized' in toplevel.states else WBTXT98
        button_min = Gtk.Button(label=lbl_min)
        button_min.connect("clicked", self.on_btn_min, _pop, toplevel)
        popover_box.append(button_min)
        #
        button_close = Gtk.Button(label=WBTXT99)
        button_close.connect("clicked", self.on_btn_close, _pop, toplevel)
        popover_box.append(button_close)
        #
        _pop.set_child(popover_box)
        _pop.set_has_arrow(False)
        _pop.set_autohide(True)
        _pop.set_parent(btn)
        _pop.set_offset(0, _pad)
        _pop.popup()
        
    def on_btn_max(self, btn, popover, toplevel):
        popover.popdown()
        self.manager.app_toggle_maximize(toplevel)
        
    def on_btn_min(self, btn, popover, toplevel):
        popover.popdown()
        self.manager.app_toggle_minimize(toplevel)
    
    def on_btn_close(self, btn, popover, toplevel):
        popover.popdown()
        self.manager.app_close(toplevel)
    
    def on_toplevel_synced(self, context, toplevel):
        # # Obviously this should do a proper diff and only update if required
        #
        # toplevel.button.set_label(toplevel.title)
        if toplevel.button._icon == None:
            ICON_SIZE = self.win_height-4
            ret_icon = self._on_desktop_entry(os.path.basename(toplevel.app_id))
            _img = None
            #
            if ret_icon:
                try:
                    if os.path.exists(ret_icon):
                        texture = Gdk.Texture.new_from_filename(ret_icon)
                        _img = Gtk.Image.new_from_paintable(texture)
                except:
                    _img = None
                #
                if _img == None:
                    try:
                        _pb = icon_theme.lookup_icon(ret_icon, None, ICON_SIZE, 1, Gtk.TextDirection.NONE, Gtk.IconLookupFlags.FORCE_REGULAR)
                        _img = Gtk.Image.new_from_paintable(_pb)
                    except:
                        pass
            #
            if _img:
                # _img.set_pixel_size(self.win_height)
                _img.set_pixel_size(ICON_SIZE)
                toplevel.button.set_child(_img)
                toplevel.button._icon = 1
                _img.set_halign(3)
                _img.set_valign(3)
            if not ret_icon or not _img:
                try:
                    texture = Gdk.Texture.new_from_filename(os.path.join(_curr_dir,"icons","unknown2.svg"))
                    _img = Gtk.Image.new_from_paintable(texture)
                    _img.set_pixel_size(ICON_SIZE)
                    toplevel.button.set_child(_img)
                    toplevel.button._icon = 1
                except Exception as E:
                    toplevel.button.set_label(" A ")
                    toplevel.button._icon = 1
            # in this case the tooltip will not change
            toplevel.button.set_tooltip_text(toplevel.title)
            # toplevel.button.set_size_request(toplevel.button.get_allocated_height(),self.win_height)
            toplevel.button.set_size_request(toplevel.button.get_height(),self.win_height)
            toplevel.button.set_visible(True)
        else:
            # the tooltip will refresh
            toplevel.button.set_tooltip_text(toplevel.title)
        # # old way
        # if 'activated' in toplevel.states:
            # if toplevel.button != self.active_button:
                # if isinstance(self.active_button, Gtk.ToggleButton):
                    # self.active_button.set_active(False)
                # toplevel.button.set_active(True)
                # self.active_button = toplevel.button
        # elif toplevel.button == self.active_button:
            # toplevel.button.set_active(False)
        # # 
        #
        if toplevel.button != self.active_button:
            if 'activated' in toplevel.states:
                if isinstance(self.active_button, Gtk.ToggleButton):
                    # self.active_button.set_active(False)
                    self.active_button.set_state_flags(Gtk.StateFlags.NORMAL,True)
                self.active_button = toplevel.button
                toplevel.button.set_state_flags(Gtk.StateFlags.CHECKED,True)
        elif 'minimized' in toplevel.states:
            if self.active_button == toplevel.button:
                toplevel.button.set_state_flags(Gtk.StateFlags.NORMAL,True)
                self.active_button = None
        #else:
            # toplevel.button.set_state_flags(Gtk.StateFlags.NORMAL,True)
            # self.active_button = None
            #if len(WINDOWS_LIST) == 1:
            #    if 'minimized' in WINDOWS_LIST[0].states:
            #        WINDOWS_LIST[0].button.set_state_flags(Gtk.StateFlags.NORMAL,True)
            #        self.active_button = None
        # self.set_default_size(-1, self.win_height)

    def on_toplevel_closed(self, context, toplevel):
        if self.active_button == toplevel.button:
            self.active_button = None
        self.tbox.remove(toplevel.button)
        if toplevel in WINDOWS_LIST:
            WINDOWS_LIST.remove(toplevel)
        # 
        self.set_default_size(-1,self.win_height)
    
    def on_scroll_gesture(self, w,x,y):
        _adj = self._scroll.get_hadjustment()
        if y == -1.0 and self._val > 0.0:
            self._val = round(self._val - 10/100, 1)
            _adj.set_value(self._val*100)
            self._scroll.set_hadjustment(_adj)
        elif y == 1.0 and self._val < 1.0:
            self._val = round(self._val + 10/100, 1)
            _adj.set_value(self._val*100)
            self._scroll.set_hadjustment(_adj)
    
    # find the icon from the desktop file
    def _on_desktop_entry(self, _desktop):
        app_dirs_user = [os.path.join(os.path.expanduser("~"), ".local/share/applications")]
        app_dirs_system = ["/usr/share/applications", "/usr/local/share/applications"]
        _ddir = app_dirs_user+app_dirs_system
        _icon = None
        for dd in _ddir:
            if os.path.exists(dd):
                for ff in os.listdir(dd):
                    if os.path.basename(ff) == _desktop+".desktop":
                        try:
                            _ap = Gio.DesktopAppInfo.new_from_filename(os.path.join(dd,ff))
                            _icon = _ap.get_icon()
                            if _icon:
                                if isinstance(_icon,Gio.ThemedIcon):
                                    _icon = _icon.to_string()
                                elif isinstance(_icon,Gio.FileIcon):
                                    _icon = _icon.get_file().get_path()
                                return _icon
                            else:
                                return None
                        except:
                            return None
        #
        return None
    
    def on_label1(self, btn):
        _script1 = os.path.join(_curr_dir,"scripts","label1.script")
        if os.path.exists(_script1):
            if not os.access(_script1, os.X_OK):
                os.chmod(_script1, 0o740)
            try:
                # os.system("{} &".format(_script1))
                cmd = "{}".format(_script1)
                Popen(["sh", cmd, "&"])
            except:
                pass
    
    def on_label2(self, btn):
        _script2 = os.path.join(_curr_dir,"scripts","label2.script")
        if os.path.exists(_script2):
            if not os.access(_script2, os.X_OK):
                os.chmod(_script2, 0o740)
            try:
                # os.system("{} &".format(_script2))
                cmd = "{}".format(_script2)
                Popen(["sh", cmd, "&"])
            except:
                pass
    
    def clipboard_ready(self):
        _ret = 1
        if is_wayland:
            if not shutil.which("wl-paste"):
                _ret = 0
            _wclip_file = os.path.join(_curr_dir, "wclipboard.py")
            if not os.path.exists(_wclip_file):
                _ret = 0
            else:
                try:
                    if not os.access(_wclip_file,os.X_OK):
                        os.chmod(_volume_toggle, 0o740)
                except:
                    _ret = 0
        return _ret
        
############# audio applet #########
    
    # lest mouse button pressed - mute/unmute
    def on_vol_gesture(self, gesture, _n , x, y, args=None):
        try:
            volume_command = [os.path.join(_curr_dir,"volume_toggle.sh")]
            subprocess.Popen(volume_command, shell=False)
        except:
            pass
    
    # scrolling
    def on_vol_gesture1(self, event_controller_scroll, dx, dy):
        # nothing in mute state
        # if self.volume_bar._state == 1:
        #     return
        if self.volume_bar.is_sensitive() == False:
            return
        try:
            _value = self.volume_bar.get_value()
            # dy positive = scroll down
            if dy < 0:
                _value += 0.02
            elif dy > 0:
                _value -= 0.02
            volume_command = [os.path.join(_curr_dir,"volume_set.sh"), str(int(_value*100))]
            subprocess.Popen(volume_command, shell=False)
        except:
            pass
    
    # def on_volume_bar(self, obj, scroll, value):
        # if self.right_click_setted:
            # self.right_click_setted = 0
            # return
        # 
        # _value = round(value,2)
        # if _value < 0:
            # _value = 0.0
        # elif _value > 1.0:
            # _value = 1.0
        # 
        # if round(obj.get_value(),2) == _value:
            # return
        # try:
            # volume_command = [os.path.join(_curr_dir,"volume_set.sh"), str(int(_value*100))]
            # subprocess.Popen(volume_command, shell=False)
        # except:
            # pass
    
    # at this program start
    def _on_start_vol(self):
        _sink_list = []
        try:
            _sink_list = self.pulse.sink_list()
        except:
            self._reload_pulse()
        # the default sink stored
        try:
            _server_info = self.pulse.server_info()
            self.default_sink_name = _server_info.default_sink_name
            del _server_info
        except:
            self._reload_pulse()
        ####
        _sink = None
        try:
            for el in self.pulse.sink_list():
                if el.name == self.default_sink_name:
                    _sink = el
                    break
        except:
            self._reload_pulse()
            return
        #
        if _sink:
            self.default_sink = _sink
            self.set_volume(_sink, _sink.description)
    
    def set_volume(self, _sink, _descr):
        _volume = _sink.volume.values
        # _level = int(round(max(_volume), 2)*100)
        _level = int(round(max(_volume), 2)*100)
        _mute = _sink.mute
        GLib.idle_add(lambda: self.volume_bar.set_value(_level/100))
        GLib.idle_add(lambda: self.volume_bar.set_tooltip_text(WBVOLUME+str(_level)+"%"+"\n"+_descr))
        if _mute == 0:
            self.volume_bar.set_sensitive(True)
            # if self.volume_bar._state == 1:
            #     self.volume_bar._state = 0
            # GLib.idle_add(lambda: self.volume_bar.set_value(_level/100))
        elif _mute == 1:
            # if self.volume_bar._state == 0:
            #     self.volume_bar._state = 1
            self.volume_bar.set_sensitive(False)
            # GLib.idle_add(lambda: self.volume_bar.set_value(0))
    
    def _reload_pulse(self):
        try:
            del self.pulse
            self.pulse = _pulse.Pulse()
        except:
            pass
    
    async def some_callback(self):
        async with pulsectl_asyncio.PulseAsync('event-audio') as pulse:
            async for event in pulse.subscribe_events('sink', 'server'):
                if self.set_async == 1:
                    return
                # server
                if event.facility == pulse.event_facilities[5]:
                    # server change
                    if event.t == _pulse.PulseEventTypeEnum.change:
                        _sink = None
                        try:
                            _server_info = self.pulse.server_info()
                            self.default_sink_name = _server_info.default_sink_name
                            _sink_list = self.pulse.sink_list()
                            for el in _sink_list:
                                if self.default_sink_name == el.name:
                                    _sink = el
                                    break
                            del _server_info
                        except:
                            self._reload_pulse()
                        if _sink:
                            self.set_volume(_sink, _sink.description)
                # sink
                elif event.facility == pulse.event_facilities[6]:
                    # volume change
                    if event.t == _pulse.PulseEventTypeEnum.change:
                        _sink = None
                        try:
                            _sink_list = self.pulse.sink_list()
                        except:
                            self._reload_pulse()
                            return
                        for el in _sink_list:
                            if el.name == self.default_sink_name:
                                _sink = el
                                break
                        if _sink:
                            self.set_volume(_sink, _sink.description)
    
    def volume_async_func(self):
        print("")
        asyncio.run(self.some_callback())
        
    # def vol_widget(self):
        # self.vol_img = Gtk.Image.new_from_icon_name("audio-volume-muted")
        # self.right_box.pack_end(self.vol_img, False,False,10)
        
    def on_vol_button_clicked(self, btn):
        self.popover.popup()

############ end audio applet ##############
        
    def rebuild_menu(self):
        if self.MW:
            self.MW.close()
            self.MW = None
        _f_populate_menu()
    
    def directory_changed(self, monitor, file1, file2, event):
        if (event == Gio.FileMonitorEvent.CREATED) or (event == Gio.FileMonitorEvent.MOVED_IN):
            self.on_directory_changed(file1.get_path(), "created")
        elif (event == Gio.FileMonitorEvent.DELETED) or (event == Gio.FileMonitorEvent.MOVED_OUT):
            self.on_directory_changed(file1.get_path(), "deleted")
        elif (event == Gio.FileMonitorEvent.RENAMED):
            self.on_directory_changed(file1.get_path(), "renamed", file2.get_path())
        # elif (event == Gio.FileMonitorEvent.CHANGED):
            # self.on_directory_changed(file1.get_path(), "changed")
        
    def on_directory_changed(self, _path, _type, file_new=None):
        try:
            if self.q.empty():
                self.q.put("new", timeout=0.001)
        except:
            pass
        
        if not self.q.empty():
            if self.MW:
                self.MW.close()
                self.MW = None
            
            _bookmarks = None
            try:
                with open(os.path.join(_curr_dir, "favorites"), "r") as _f:
                    _bookmarks = _f.readlines()
            except:
                pass
            
            # if _type == "deleted" or _type == "renamed":
            if _type == "deleted":
                for el in _bookmarks[:]:
                    if el.strip("\n") == _path:
                        _bookmarks.remove(el)
                        break
            
            if _type == "renamed":
                if file_new and file_new.endswith(".desktop"):
                    try:
                        if self.q.empty():
                            self.q.put("new", timeout=0.001)
                    except:
                        pass
                # _bookmarks.append(file_new+"\n")
                # global menu_bookmarks
                # global menu_bookmarks_rebuild
                # menu_bookmarks = []
                # menu_bookmarks_rebuild = 1
            
            # if _type == "changed":
                # global menu_bookmarks
                # global menu_bookmarks_rebuild
                # menu_bookmarks = []
                # menu_bookmarks_rebuild = 1
            
            try:
                with open(os.path.join(_curr_dir, "favorites"), "w") as _f:
                    for el in _bookmarks:
                        _f.write(el)
            except:
                pass
            
            self.rebuild_menu()
    
#################### tray section #################

    def _item_event(self, widget, args, _n):
        # left button
        if _n == 1:
            name = args[0]
            path = args[1]
            menu = args[2]
            #
            try:
                bus = Bus(conn, name, path)
                bus._user_activate()
            except:
                pass
        # center button
        elif _n == 2:
            name = args[0]
            path = args[1]
            menu = args[2]
            name = args[0]
            path = args[1]
            menu = args[2]
            #
            try:
                bus = Bus(conn, name, path)
                bus._user_secondary_activate()
            except:
                pass
        # right button
        elif _n == 3:
            name = args[0]
            path = args[1]
            menu = args[2]
            self._create_menu(name,menu,widget)
        
    def build_menu(self, conn, name, path):
        global _MENU
        del _MENU
        _MENU = []
        global _bus
        _bus = None
        _bus = Bus(conn, name, path)
        try:
            item = _bus.get_menu_layout(0, -1, [])[1]
            if item:
                _MENU = item[2]
        except Exception as E:
            print(WBERR1, str(E))
    
    def _activate_item(self, widget, id, popover):
        popover.popdown()
        try:
            _bus.menu_event(id, 'clicked', GLib.Variant('s', ''), time.time())
        except:
            pass
    
    def on_create_menu(self, menu, _data, popover=None):
        id = _data[0]
        _dict = _data[1]
        #
        if 'toggle-type' in _dict:
            # 'checkmark'
            _toggle_type = _dict['toggle-type']
            _toggle_state = _dict['toggle-state']
            _label_name = _dict['label']
            if _toggle_type == 'checkmark':
                ckb = Gtk.CheckButton.new_with_label(_label_name.replace("_",""))
                ckb.set_hexpand(True)
                ckb.set_active(_toggle_state)
                ckb.connect('toggled', self._activate_item, id, popover)
                menu.append(ckb)
        
        elif 'label' in _dict or 'accessible-desc' in _dict:
            _label_name = ""
            if 'accessible-desc' in _dict:
                if 'label' in _dict:
                    _label_name = _dict['label'].replace("_","")
                else:
                    return
            elif 'label' in _dict:
                _label_name = _dict['label'].replace("_","")
            #
            menu_item = Gtk.Button.new()
            menu_item.set_hexpand(True)
            menu_item.add_css_class("flat")
            # #
            _enabled = True
            if 'enabled' in _dict:
                _enabled = bool(_dict['enabled'])
            if _enabled:
                menu_item.connect('clicked', self._activate_item, id, popover)
            else:
                menu_item.set_sensitive(_enabled)
            #
            if 'icon-data' in _dict:
                img = None
                _icon_data = _dict['icon-data']
                pb = None
                #
                if _USE_PIL:
                    with Image.open(io.BytesIO(bytes(_icon_data))) as im:
                        data = im.tobytes()
                        w, h = im.size
                        data = GLib.Bytes.new(data)
                        pb = GdkPixbuf.Pixbuf.new_from_bytes(data, GdkPixbuf.Colorspace.RGB,
                                True, 8, w, h, w * 4)
                        _pb = Gdk.Texture.new_for_pixbuf(pb)
                        img = Gtk.Image.new_from_paintable(_pb)
                #
                else:
                    input_stream = Gio.MemoryInputStream.new_from_data(_icon_data, None)
                    pb = GdkPixbuf.Pixbuf.new_from_stream(input_stream, None)
                    #
                    _pb = Gdk.Texture.new_for_pixbuf(pb)
                    img = Gtk.Image.new_from_paintable(_pb)
                    #
                    # ret should be None
                    # ret = input_stream.close_async(2)
                    # ret should be True if closed properly
                    ret = input_stream.close(None)
                #
                # if img:
                    # _pb = Gdk.Texture.new_for_pixbuf(pb)
                    # img = Gtk.Image.new_from_paintable(_pb)
                #
                _b = Gtk.Box.new(0,0)
                if img:
                    _b.append(img)
                    _label_name = " "+_label_name
                #
                _l = Gtk.Label(label=_label_name)
                _b.append(_l)
                menu_item.set_child(_b)
            elif 'icon-name' in _dict:
                _icon_name = _dict['icon-name']
                img = Gtk.Image.new_from_icon_name(_icon_name)
                _b = Gtk.Box.new(0,0)
                _b.append(img)
                _l = Gtk.Label(label=" "+_label_name)
                _b.append(_l)
                menu_item.set_child(_b)
            else:
                _b = Gtk.Box.new(0,0)
                _l = Gtk.Label(label=" "+_label_name)
                _b.append(_l)
                menu_item.set_child(_b)
                # menu_item.set_label(_label_name)
                # menu_item.set_halign(1)
            #
            # _enabled = True
            # if 'enabled' in _dict:
                # _enabled = bool(_dict['enabled'])
            # if _enabled:
                # menu_item.connect('activate', self._activate_item, id)
            # else:
                # menu_item.set_sensitive(_enabled)
            # #
            if 'children-display' in _dict:
                _type = _dict['children-display']
                if _type == 'submenu':
                    # _submenu_data = _data[2]
                    # sub_menu = Gtk.Menu()
                    # for el in _submenu_data:
                        # self.on_create_menu(sub_menu, el)
                    # menu_item.set_submenu(sub_menu)
                    #
                    _submenu_data = _data[2]
                    expander = Gtk.Expander.new(label=_label_name)
                    sub_menu = Gtk.Box.new(1,0)
                    expander.set_child(sub_menu)
                    menu.append(expander)
                    for el in _submenu_data:
                        self.on_create_menu(sub_menu, el, popover)
            else:
                menu.append(menu_item)
        #
        elif 'type' in _dict:
            _type = _dict['type']
            _enabled = True
            if 'enabled' in _dict:
                _enabled = bool(_dict['enabled'])
            if _type == 'separator':
                menu.append(Gtk.Separator.new(0))
    
    def _create_menu(self, name,_menu, widget):
        self.build_menu(conn, name, _menu)
        #
        main_box_popover = Gtk.Box.new(1,0)
        # popover
        popover = Gtk.PopoverMenu()
        popover.set_name("popovertraymenu")
        popover.set_has_arrow(False)
        popover.set_halign(Gtk.Align.START)
        popover.set_offset(0,_pad)
        popover.connect('hide', self.on_popover_closed)
        popover.set_autohide(True)
        _scroll = Gtk.ScrolledWindow.new()
        _scroll.set_propagate_natural_width(True)
        _scroll.set_propagate_natural_height(True)
        _scroll.set_overlay_scrolling(False)
        _scroll.set_placement(0)
        # self._scroll.set_policy(Gtk.PolicyType.NEVER,Gtk.PolicyType.NEVER)
        _scroll.set_policy(Gtk.PolicyType.NEVER,Gtk.PolicyType.AUTOMATIC)
        # _scroll.set_min_content_width(self.service_tray_menu_width)
        # _scroll.set_min_content_height(self.service_tray_menu_height)
        #
        _scroll.set_child(main_box_popover)
        #
        popover.set_child(_scroll)
        popover.set_parent(widget)
        #
        if _MENU == []:
            return
        for _data in _MENU:
            # self.on_create_menu(menu, _data)
            self.on_create_menu(main_box_popover, _data, popover)
        #
        popover.popup()
    
    def add_btn(self, _label, name=None, path=None, menu=None):
        btn_i = MyButton()
        btn_i.add_css_class("flat")
        btn_i.set_name("traybutton")
        btn_i.set_tooltip_text(_label)
        btn_i.set_property('property_one',name)
        if menu != None:
            btn_i.connect('clicked', self.f_item_event,[name,path,menu])
        
        self.tray_box.append(btn_i)
        self.tray_buttons.append(btn_i)
        
        #
        self.gesture_tray = Gtk.GestureClick.new()
        self.gesture_tray.set_button(3)
        btn_i.add_controller(self.gesture_tray)
        self.gesture_tray.connect('pressed', self.on_tray_gesture, [name,path,menu])
        
        self.gesture_tray2 = Gtk.GestureClick.new()
        self.gesture_tray2.set_button(2)
        btn_i.add_controller(self.gesture_tray2)
        self.gesture_tray2.connect('pressed', self.on_tray_gesture2, [name,path,menu])
        
        # btn_i.set_visible(True)
        
    def on_tray_gesture(self, gesture, _n , x, y, args):
        self._item_event(gesture.get_widget(), args, 3)
        
    def on_tray_gesture2(self, gesture, _n , x, y, args):
        self._item_event(gesture.get_widget(), args, 2)
        
    # action on tray item e.g. open/close window applications
    def f_item_event(self, btn_i, args):
        self._item_event(btn_i, args, 1)
        
    def on_popover_closed(self, _p):
        global menu
        del _p
        del menu
        menu = None
    
    # remove button
    def remove_btn(self, sender):
        for item1 in self.tray_buttons[:]:
            if sender == item1.get_property('property_one'):
                self.tray_box.remove(item1)
                self.tray_buttons.remove(item1)
                del item1
                break
        
    def _set_icon(self, _pb, path):
        btn = None
        for item in self.tray_buttons:
            if isinstance(item, MyButton):
                if item.get_property('property_one') == path:
                    btn = item
                    break
        #
        if btn != None:
            _i = Gtk.Image.new_from_paintable(_pb)
            _i.set_pixel_size(self._app_icon_size)
            btn.set_child(_i)
    
    def _set_icon_pix(self, _icon_pix, path, _icon_w,_icon_h):
        btn = None
        #
        for item1 in self.tray_buttons:
            if isinstance(item1, Gtk.Button):
                if item1.get_property('property_one') == path:
                    btn = item1
                    break
        #
        if btn != None:
            try:
                b = []
                a = _icon_pix
                l = len(a)
                for i in range(0,l-1,4):
                    b.append(a[i+1])
                    b.append(a[i+2])
                    b.append(a[i+3])
                    b.append(a[i])
                
                _pb = GdkPixbuf.Pixbuf.new_from_data(b, GdkPixbuf.Colorspace.RGB, True, 8, _icon_w,_icon_h,_icon_w*4)
                if _icon_w != self._app_icon_size or _icon_h != self._app_icon_size:
                    _pb = _pb.scale_simple(self._app_icon_size, self._app_icon_size, GdkPixbuf.InterpType.BILINEAR)
                # _img = Gtk.Image.new_from_pixbuf(_pb)
                # btn.set_child(_img)
                #
                _pb2 = Gdk.Texture.new_for_pixbuf(_pb)
                _img = Gtk.Image.new_from_paintable(_pb2)
                btn.set_child(_img)
            except Exception as E:
                print(WBERR2, str(E))
    
    def _set_tooltip(self, _tooltip, path):
        btn = None
        #
        for item1 in self.tray_buttons:
            if isinstance(item1, Gtk.Button):
                if item1.get_property('property_one') == path:
                    btn = item1
                    break
        #
        if btn != None:
            btn.set_tooltip_text(_tooltip)
    
    def _item_changed(self, sender, path):
        global items
        global old_items
        # 
        if len(items) > len(old_items):
            _path = sender+path
            _found = [_path, items[_path]]
            #
            old_items = items.copy()
            #
            if _found:
                if 'Status' in _found[1]:
                    _status = _found[1]['Status']
                    if _status == 'Passive':
                        return
                #
                _icon = None
                _pb = None
                _icon_pix = None
                #
                if 'IconName' in _found[1]:
                    _icon = _found[1]['IconName']
                    try:
                        _pb = icon_theme.lookup_icon(_icon+"-symbolic", [_icon], self._app_icon_size, 1, Gtk.TextDirection.NONE, Gtk.IconLookupFlags.FORCE_REGULAR)
                    except:
                        _pb = None
                #
                if _icon == None or _icon == "" or _pb == None:
                    if 'IconPixmap' in _found[1]:
                        if _found[1]['IconPixmap'] != '' or _found[1]['IconPixmap'] != []:
                            _icon_pix = _found[1]['IconPixmap'][0][2]
                            _icon_w = _found[1]['IconPixmap'][0][0]
                            _icon_h = _found[1]['IconPixmap'][0][1]
                #
                if 'IconAccessibleDesc' in _found[1]:
                    _label = _found[1]['IconAccessibleDesc']
                elif 'ToolTip' in _found[1]:
                    _label = _found[1]['ToolTip'][2]
                elif 'Title' in _found[1]:
                    _label = _found[1]['Title']
                else:
                    _label = ""
                #
                _name = _found[0].split("/")[0]
                _path =  "/"+"/".join(_found[0].split("/")[1:])
                if 'Menu' in _found[1]:
                    _menu = _found[1]['Menu']
                else:
                    _menu = None
                #
                self.add_btn(_label, _name, _path, _menu)
                # 
                if _icon_pix == None:
                    self._set_icon(_pb, _name)
                else:
                    self._set_icon_pix(_icon_pix, _name, _icon_w,_icon_h)
            #
            return
        # 
        elif len(items) < len(old_items):
            _found = []
            for k,v in old_items.items():
                if items == {}:
                    _found = [k,v]
                    break
                else:
                    if k not in items:
                        _found = [k,v]
                        break
            #
            if _found:
                # remove button
                sender = k.split("/")[0]
                self.remove_btn(sender)
                #
                # btn = None
                # for item1 in self.tray_buttons:
                    # if isinstance(item1, Gtk.Button):
                        # if item1.get_property('property_one') == sender:
                            # btn = item1
                            # break
                # if btn:
                    # self.tray_box.remove(btn)
                    # self.tray_buttons.remove(btn)
                #
                old_items = items.copy()
                return
        #
        else:
            _path = sender+path
            if _path in items:
                item = items[_path]
                #
                old_item = None
                if _path in old_items:
                    old_item = old_items[_path]
                if old_item:
                    if item != old_item:
                        for key,v in item.items():
                            for kk,vv in old_item.items():
                                if key == kk:
                                    if v != vv:
                                        if key == 'IconName':
                                            _icon = None
                                            _pb = None
                                            _icon_pix = None
                                            if 'IconName' in item:
                                                _icon = item['IconName']
                                                try:
                                                    # _pb = icon_theme.load_icon_for_scale(_icon, self._app_icon_size, 1, Gtk.IconLookupFlags.FORCE_SIZE)
                                                    _pb = icon_theme.lookup_icon(_icon, None, self._app_icon_size, 1, Gtk.TextDirection.NONE, Gtk.IconLookupFlags.FORCE_REGULAR)
                                                except:
                                                    _pb = None
                                            #
                                            if _icon == None or _icon == "" or _pb == None:
                                                if 'IconPixmap' in item:
                                                    if item['IconPixmap'] != '' or item['IconPixmap'] != []:
                                                        _icon_pix = item['IconPixmap'][0][2]
                                                        _icon_w = item['IconPixmap'][0][0]
                                                        _icon_h = item['IconPixmap'][0][1]
                                                        self._set_icon_pix(_icon_pix, sender, _icon_w,_icon_h)
                                            else:
                                                self._set_icon(_pb, sender)
                                            #
                                            # self._set_icon(_icon, sender)
                                        #
                                        if key == 'IconAccessibleDesc':
                                            _tooltip = item['IconAccessibleDesc']
                                            self._set_tooltip(_tooltip, sender)
                                        elif key == 'ToolTip':
                                            _tooltip = item['ToolTip'][2]
                                            self._set_tooltip(_tooltip, sender)
                                        elif key == 'Title':
                                            _tooltip = item['Title']
                                            self._set_tooltip(_tooltip, sender)
                                        elif key == 'Status':
                                            _status = item['Status']
                                            if _status in ['Active', 'Attention']:
                                                # create a button
                                                if 'ToolTip' in item:
                                                    _label = item['ToolTip'][2]
                                                elif 'Title' in item:
                                                    _label = item['Title']
                                                else:
                                                    _label = ""
                                                if 'Menu' in item:
                                                    _menu = item['Menu']
                                                else:
                                                    _menu = None
                                                #
                                                self.add_btn(_label, sender, path, _menu)
                                                # # set the icon and tooltip
                                                # self._set_icon(_icon, sender)
                                                
                                                ################
                                                _icon = None
                                                _pb = None
                                                _icon_pix = None
                                                if 'IconName' in item:
                                                    _icon = item['IconName']
                                                    try:
                                                        # _pb = icon_theme.load_icon_for_scale(_icon, self._app_icon_size, 1, Gtk.IconLookupFlags.FORCE_SIZE)
                                                        _pb = icon_theme.lookup_icon(_icon, None, self._app_icon_size, 1, Gtk.TextDirection.NONE, Gtk.IconLookupFlags.FORCE_REGULAR)
                                                    except:
                                                        _pb = None
                                                #
                                                if _icon == None or _icon == " "or _pb == None:
                                                    if 'IconPixmap' in item:
                                                        if _item['IconPixmap'] != '' or _item['IconPixmap'] != []:
                                                            _icon_pix = item['IconPixmap'][0][2]
                                                            _icon_w = item['IconPixmap'][0][0]
                                                            _icon_h = item['IconPixmap'][0][1]
                                                            self._set_icon_pix(_icon_pix, sender, _icon_w,_icon_h)
                                                else:
                                                    self._set_icon(_pb, sender)
                                                ##############
                                            #
                                            else:
                                                self.remove_btn(sender)
                                        elif key == 'AttentionIconName':
                                            pass
                                        elif key == 'OverlayIconName':
                                            pass
                                        # elif key == 'IconThemePath':
                                            # pass
                                    #
                old_items = items.copy()
                return
    
    # def _item_changed22(self, sender, path):
        # global items
        # global old_items
        # # 
        # if len(items) > len(old_items):
            # _path = sender+path
            # _found = [_path, items[_path]]
            # #
            # old_items = items.copy()
            # #
            # if _found:
                # if 'Status' in _found[1]:
                    # _status = _found[1]['Status']
                    # if _status == 'Passive':
                        # return
                # #
                # _icon = _found[1]['IconName']
                # #
                # if 'ToolTip' in _found[1]:
                    # _label = _found[1]['ToolTip'][2]
                # elif 'Title' in _found[1]:
                    # _label = _found[1]['Title']
                # else:
                    # _label = ""
                # #
                # _name = _found[0].split("/")[0]
                # _path =  "/"+"/".join(_found[0].split("/")[1:])
                # if 'Menu' in _found[1]:
                    # _menu = _found[1]['Menu']
                # else:
                    # _menu = None
                # #
                # self.add_btn(_label, _name, _path, _menu)
                # # 
                # self._set_icon(_icon, _name)
            # #
            # return
        # # 
        # elif len(items) < len(old_items):
            # _found = []
            # for k,v in old_items.items():
                # if items == {}:
                    # _found = [k,v]
                    # break
                # else:
                    # if k not in items:
                        # _found = [k,v]
                        # break
            # #
            # if _found:
                # # remove button
                # sender = k.split("/")[0]
                # self.remove_btn(sender)
                # #
                # old_items = items.copy()
                # return
        # #
        # else:
            # _path = sender+path
            # if _path in items:
                # item = items[_path]
                # #
                # old_item = None
                # if _path in old_items:
                    # old_item = old_items[_path]
                # if old_item:
                    # if item != old_item:
                        # for key,v in item.items():
                            # for kk,vv in old_item.items():
                                # if key == kk:
                                    # if v != vv:
                                        # if key == 'IconName':
                                            # _icon = item['IconName']
                                            # self._set_icon(_icon, sender)
                                        # # elif key == 'IconPixmap':
                                            # # pass
                                        # elif key == 'ToolTip':
                                            # _tooltip = item['ToolTip'][2]
                                            # self._set_tooltip(_tooltip, sender)
                                        # elif key == 'Title':
                                            # pass
                                        # elif key == 'Status':
                                            # _status = item['Status']
                                            # if _status in ['Active', 'Attention']:
                                                # # create a button
                                                # if 'ToolTip' in item:
                                                    # _label = item['ToolTip'][2]
                                                # elif 'Title' in item:
                                                    # _label = item['Title']
                                                # else:
                                                    # _label = ""
                                                # if 'Menu' in item:
                                                    # _menu = item['Menu']
                                                # else:
                                                    # _menu = None
                                                # #
                                                # self.add_btn(_label, sender, path, _menu)
                                                # # set the icon and tooltip
                                                # self._set_icon(_icon, sender)
                                            # #
                                            # else:
                                                # self.remove_btn(sender)
                                        # elif key == 'AttentionIconName':
                                            # pass
                                        # elif key == 'OverlayIconName':
                                            # pass
                                        # # elif key == 'IconThemePath':
                                            # # pass
                                    # #
                # old_items = items.copy()
                # return
    
    def render(self, sender, path):
        self._item_changed(sender, path)

    def get_item_data(self, conn, sender, path):
        def callback(conn, red, user_data=None):
            args = conn.call_finish(red)
            items[sender + path] = args[0]
            self.render(sender, path)

        conn.call(
            sender,
            path,
            'org.freedesktop.DBus.Properties',
            'GetAll',
            GLib.Variant('(s)', ['org.kde.StatusNotifierItem']),
            GLib.VariantType('(a{sv})'),
            Gio.DBusCallFlags.NONE,
            -1,
            None,
            callback,
            None,
        )
    
    def on_call( self, 
        conn, sender, path, interface, method, params, invocation, user_data=None
        ):
        props = {
            'RegisteredStatusNotifierItems': GLib.Variant('as', items.keys()),
            'IsStatusNotifierHostRegistered': GLib.Variant('b', True),
        }

        if method == 'Get' and params[1] in props:
            invocation.return_value(GLib.Variant('(v)', [props[params[1]]]))
            conn.flush()
        if method == 'GetAll':
            invocation.return_value(GLib.Variant('(a{sv})', [props]))
            conn.flush()
        elif method == 'RegisterStatusNotifierItem':
            if params[0].startswith('/'):
                path = params[0]
            else:
                path = '/StatusNotifierItem'
            self.get_item_data(conn, sender, path)
            invocation.return_value(None)
            conn.flush()


    def on_signal(self, 
        conn, sender, path, interface, signal, params, invocation, user_data=None
        ):
        if signal == 'NameOwnerChanged':
            if params[2] != '':
                return
            keys = [key for key in items if key.startswith(params[0] + '/')]
            if not keys:
                return
            for key in keys:
                del items[key]
            self.render(sender, path)
        elif sender + path in items:
            self.get_item_data(conn, sender, path)
    
    def on_bus_acquired(self, conn, name, user_data=None):
        for interface in NODE_INFO.interfaces:
            if interface.name == name:
                conn.register_object('/StatusNotifierWatcher', interface, self.on_call)

        def signal_subscribe(interface, signal):
            conn.signal_subscribe(
                None,  # sender
                interface,
                signal,
                None,  # path
                None,
                Gio.DBusSignalFlags.NONE,
                self.on_signal,
                None,  # user_data
            )

        signal_subscribe('org.freedesktop.DBus', 'NameOwnerChanged')
        for signal in [
            'NewAttentionIcon',
            'NewIcon',
            'NewStatus',
            'NewTitle',
            'NewOverlayIcon',
            'NewToolTip',
        ]:
            signal_subscribe('org.kde.StatusNotifierItem', signal)


    def on_name_lost(conn, name, user_data=None):
        _error_log(f'Could not aquire name {name}. Is some other service blocking it?')
        # sys.exit(
            # f'Could not aquire name {name}. '
            # f'Is some other service blocking it?'
        # )
    
################### end tray section #################

    def _message_dialog_yesno(self, _msg):
        messagedialog = Gtk.MessageDialog(parent=self,
                                          modal=True,
                                          message_type=Gtk.MessageType.INFO,
                                          buttons=Gtk.ButtonsType.OK_CANCEL,
                                          text=_msg)
        messagedialog.connect("response", self.dialog_yn_response)
        messagedialog.set_visible(True)

    def dialog_yn_response(self, messagedialog, response_id):
        if response_id == Gtk.ResponseType.OK:
            messagedialog.destroy()
        elif response_id == Gtk.ResponseType.CANCEL:
            messagedialog.destroy()
        elif response_id == Gtk.ResponseType.DELETE_EVENT:
            messagedialog.destroy()
    
    def _message_dialog_yes(self, _msg):
        messagedialog = Gtk.MessageDialog(parent=self,
                                          modal=True,
                                          message_type=Gtk.MessageType.INFO,
                                          buttons=Gtk.ButtonsType.OK,
                                          text=_msg)
        messagedialog.connect("response", self.dialog_y_response)
        messagedialog.set_visible(True)

    def dialog_y_response(self, messagedialog, response_id):
        if response_id == Gtk.ResponseType.OK:
            messagedialog.destroy()
        elif response_id == Gtk.ResponseType.DELETE_EVENT:
            messagedialog.destroy()
    
    # def set_timer_label1(self):
        # self.event1 = None
        # self.thread_label1 = None
        # if self.label1_use == 1:
            # self.label1button.set_visible(True)
            # _script1 = None
            # self._script1_return = True
            # _files = os.listdir(_curr_dir+"/scripts")
            # tmp_file = None
            # _time = None
            # for _f in _files:
                # _ff,_ext = os.path.splitext(_f)
                # if _ff == "output1":
                    # if _ext == '':
                        # continue
                    # elif _ext == ".sh":
                        # tmp_file = _f
                        # break
                    # else:
                        # if _ext[-1] == 's':
                            # tmp_file = _f
                            # _time = int(_ext[1:-1])*1000
                            # break
                        # elif _ext[-1] == 'm':
                            # tmp_file = _f
                            # _time = int(_ext[1:-1])*60000
                            # break
            # 
            # if _time != None:
                # _script1 = os.path.join(_curr_dir,"scripts",tmp_file)
                # _type = 0
                # if _script1 and os.access(_script1,os.X_OK):
                    # ret = subprocess.check_output(_script1, shell=False, universal_newlines=True)
                    # self.label1.set_text(ret.strip("\n"))
                    # self.script1_id = GLib.timeout_add(_time, self.on_script1, _script1)
            # elif _time == None:
                # _script1 = os.path.join(_curr_dir,"scripts","output1.sh")
                # _type = 2
                # if _script1 and os.access(_script1,os.X_OK):
                    # self.event1 = Event()
                    # self.q1 = queue.Queue(maxsize=1)
                    # # self.thread_label1 = Thread(target=labelThread, args=(self.label1,_script1,self.q1,self.event1,_type))
                    # self._signal_label1 = SignalObject()
                    # self._signal_label1.connect("notify::propList", self.label1_threadslot)
                    # self.thread_label1 = Thread(target=label1Thread, args=(self._signal_label1,_script1, self.q1,self.event1,_type))
                    # self.thread_label1.start()
        # else:
            # self.label1button.set_visible(False)
    
    # def label1_threadslot(self,_signal,_param):
        # _list = _signal.propList[0]
        # _label = _list[0]
        # GLib.idle_add(lambda: self.label1.set_label(_label))
    # 
    # def on_script1(self, _script1):
        # ret = subprocess.check_output(_script1, shell=False, universal_newlines=True)
        # self.label1.set_text(ret.strip("\n"))
        # if self._script1_return == False:
            # self.label1.set_text('')
        # return self._script1_return
    
    # def set_timer_label2(self):
        # self.event2 = None
        # self.thread_label2 = None
        # if self.label2_use == 1 or self.label2_use == 2:
            # self.label2button.set_visible(True)
            # _script2 = None
            # self._script2_return = True
            # _files = os.listdir(_curr_dir+"/scripts")
            # tmp_file = None
            # _time = None
            # for _f in _files:
                # _ff,_ext = os.path.splitext(_f)
                # if _ff == "output2":
                    # if _ext == '':
                        # continue
                    # elif _ext == ".sh":
                        # tmp_file = _f
                        # break
                    # else:
                        # if _ext[-1] == 's':
                            # tmp_file = _f
                            # _time = int(_ext[1:-1])*1000
                            # break
                        # elif _ext[-1] == 'm':
                            # tmp_file = _f
                            # _time = int(_ext[1:-1])*60000
                            # break
            # if _time != None:
                # _script2 = os.path.join(_curr_dir,"scripts",tmp_file)
                # _type = 0
                # if _script2 and os.access(_script2,os.X_OK):
                    # ret = subprocess.check_output(_script2, shell=False, universal_newlines=True)
                    # self.label2.set_text(ret.strip("\n"))
                    # self.script2_id = GLib.timeout_add(_time, self.on_script2, _script2)
            # elif _time == None:
                # _script2 = os.path.join(_curr_dir,"scripts","output2.sh")
                # _type = 2
                # if _script2 and os.access(_script2,os.X_OK):
                    # self.event2 = Event()
                    # self.q2 = queue.Queue(maxsize=1)
                    # # self.thread_label2 = Thread(target=labelThread, args=(self.label2,_script2,self.q2,self.event2,_type))
                    # self._signal_label2 = SignalObject()
                    # self._signal_label2.connect("notify::propList", self.label2_threadslot)
                    # self.thread_label2 = Thread(target=label2Thread, args=(self._signal_label2,_script2, self.q2,self.event2,_type))
                    # self.thread_label2.start()
        # else:
            # self.label2button.set_visible(False)
    # 
    # def label2_threadslot(self,_signal,_param):
        # _list = _signal.propList[0]
        # _label = _list[0]
        # GLib.idle_add(lambda: self.label2.set_label(_label))
    # 
    # def on_script2(self, _script2):
        # ret = subprocess.check_output(_script2, shell=False, universal_newlines=True)
        # self.label2.set_text(ret.strip("\n"))
        # if self._script2_return == False:
            # self.label2.set_text('')
        # return self._script2_return
    
    def _close_prog_by_pid(self, _pid):
        try:
            process = psutil.Process(_pid)
            for ps_proc in process.children(recursive=True):
                # ps_proc.kill()
                ps_proc.terminate()
            process.kill()
        except:
            pass
            
    # def _close_prog_by_pid1(self, _pid):
        # try:
            # list_pid = subprocess.check_output(f"pstree -p {_pid} | grep -oP '\(\K[^\)]+'", shell=True, universal_newlines=True).split("\n")
            # list_pid.remove('')
        # except:
            # return
        # for _p in list_pid:
            # try:
                # os.system(f"kill -9 {_p}")
            # except:
                # continue
    
    # def terminate_thread(self,_t):
        # if _t == 1 or _t == None:
            # if self.script1_id:
                # self.label1.set_text('')
                # GLib.source_remove(self.script1_id)
            # self._script1_return = False
            # if self.q1 != None:
                # if not self.q1.empty():
                    # _p1 = self.q1.get()
                    # self._close_prog_by_pid(_p1.pid)
                    # # fork()
                    # if self.thread_label1 != None:
                        # del self.thread_label1
                        # self.thread_label1 = None
                    # if self.event1 != None and not self.event1.is_set():
                        # self.event1.set()
        # if _t == 2 or _t == None:
            # if self.script2_id:
                # self.label2.set_text('')
                # GLib.source_remove(self.script2_id)
            # self._script2_return = False
            # if self.q2 != None:
                # if not self.q2.empty():
                    # _p2 = self.q2.get()
                    # self._close_prog_by_pid(_p2.pid)
                    # if self.thread_label2 != None:
                        # del self.thread_label2
                        # self.thread_label2 = None
                    # if self.event2 != None and not self.event2.is_set():
                        # self.event2.set()
    
    def _to_close(self, w=None, e=None):
        # terminate the application server
        if APP_SERVER:
            ret = self._appExec.setStatus()
        #
        # # try:
        # self.terminate_thread(None)
        # # except:
            # # pass
        # try:
        if self.ClipDaemon:
            self.ClipDaemon._stop()
        # except:
            # pass
        #
        # try:
        if USE_VOLUME == 1:
            self.set_async = 1
            _vol = self.pulse.volume_get_all_chans(self.default_sink)
            if _vol < 0.9:
                self.pulse.volume_set_all_chans(self.default_sink, _vol+0.0001)
            else:
                self.pulse.volume_set_all_chans(self.default_sink, _vol-0.0001)
        # except:
            # pass
        #
        # self._app.quit()
        global QUIT
        QUIT = 0
        #
        self.not_data.put("not_stop")
        # del self.NOTTHREAD
        #
        self.close()
        sys.exit()
    
    def on_set_clipboard(self, _pos):
        self.clipbutton = Gtk.Button()
        self.clipbutton.add_css_class("flat")
        self.clipbutton.set_name("clipboardbutton")
        _icon_path = os.path.join(_curr_dir,"icons","clipboard.svg")
        _pixbf = GdkPixbuf.Pixbuf.new_from_file_at_size(_icon_path, self.win_height,self.win_height)
        _pb = Gdk.Texture.new_for_pixbuf(_pixbf)
        _img = Gtk.Image.new_from_paintable(_pb)
        _img.set_pixel_size(self.win_height-4)
        self.clipbutton.set_child(_img)
        self.clipbutton.connect('clicked', self.on_clipboard_button)
        if USE_TASKBAR == 2:
            self.right_box.append(self.clipbutton)
        else:
            self.right_box.prepend(self.clipbutton)
        # # reorder
        # if _pos != None:
            # self.right_box.reorder_child(self.clipbutton, _pos)
            # self.right_box.show_all()
    
    # def on_clock(self):
        # if self._timer:
            # self.set_on_clock()
        # return self._timer
    
    def set_on_clock(self):
        if self.time_format == 0:
            self.clock_lbl.set_label(time.strftime('%H:%M'))
        else:
        # elif self.time_format == 1:
            # self.clock_lbl.set_label(time.strftime('%I:%M%p'))
            _am_pm = ""
            try:
                ____what = int(time.strftime('%H'))
                if self.time_format == 1:
                    if 11 < ____what < 24:
                        _am_pm = " pm"
                    else:
                        _am_pm = " am"
                elif self.time_format == 2:
                    if ____what > 12:
                        _am_pm = " pm"
                    else:
                        _am_pm = " am"
            except:
                _am_pm = ""
            self.clock_lbl.set_label(time.strftime('%I:%M')+_am_pm)
        
    # _pos: 0 off - 1 center - 2 right
    def on_set_clock2(self, _pos):
        self.temp_clock = None
        self._timer = True
        self.clock_lbl = Gtk.Label(label="")
        #
        gesture = Gtk.GestureClick.new()
        gesture.set_button(3) # right
        gesture.connect("pressed", self.on_pressed_right_clock)
        self.clock_lbl.add_controller(gesture)
        #
        self.set_on_clock()
        # self.clock_lbl_style_context = self.clock_lbl.get_style_context()
        # self.clock_lbl_style_context.add_class("clocklabel")
        self.clock_lbl.set_name("clocklabel")
        if _pos == 1:
            self.center_box.insert_child_after(self.clock_lbl, None)
        elif _pos == 2:
            if USE_NOTIFICATIONS:
                self.right_box.insert_child_after(self.clock_lbl, self.notification_box)
            elif USE_VOLUME:
                self.right_box.insert_child_after(self.clock_lbl, self.vol_box)
            elif USE_TRAY:
                self.right_box.insert_child_after(self.clock_lbl, self.tray_box)
            elif self.clipboard_use and USE_CLIPBOARD:
                self.right_box.insert_child_after(self.clock_lbl, self.clipbutton)
            else:
                self.right_box.append(self.clock_lbl)
        ###
        # self._t_id = GLib.timeout_add(60000, self.on_clock)
        ###
        self.clock_is_started = 0
        self.start_clock()
        ###
        # # reorder
        # if _pos != None:
            # # if self.win_position == 0 and self.label2.get_text() != "":
            # if self.win_position == 0:
                # self.center_box.append(self.clock_lbl)
            # elif self.win_position == 1:
                # if USE_NOTIFICATIONS:
                    # self.right_box.insert_child_after(self.clock_lbl, self.notification_box)
                # elif USE_VOLUME:
                    # self.right_box.insert_child_after(self.clock_lbl, self.vol_box)
                # elif USE_TRAY:
                    # self.right_box.insert_child_after(self.clock_lbl, self.tray_box)
                # else:
                    # self.right_box.append(self.clock_lbl)
            # # self.center_box.reorder_child(self.clock_lbl, _pos)
            # # self.center_box.show_all()
    
    def start_clock(self):
        if self.clock_is_started == 0:
            self.clock_is_started = 1
            self._signal_clock = SignalObject()
            self._signal_clock.connect("notify::propList", self.clock_threadslot)
            self.thread_clock = clockThread(self._signal_clock, self.clock_is_started)
            self.thread_clock.daemon = True
            self.thread_clock.start()
    
    def clock_threadslot(self,_signal,_param):
        _list = _signal.propList[0]
        if _list[0] == "new":
            GLib.idle_add(self.set_on_clock)
        elif _list[0] == "stopped":
            self.clock_is_started = 0
        
    def on_pressed_right_clock(self, o,n,x,y):
        _pop = Gtk.Popover.new()
        _pop = Gtk.Popover()
        _pop.set_has_arrow(False)
        _pop.set_halign(Gtk.Align.START)
        _pop.set_parent(self.clock_lbl)
        popover_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        _pop.set_child(popover_box)
        #
        button_reset = Gtk.Button(label=MWRESTARTCLOCK)
        button_reset.connect("clicked", self.on_reset_clock, _pop)
        popover_box.append(button_reset)
        _pop.popup()
        
    def on_reset_clock(self, _btn, _popover):
        _popover.popdown()
        if self._t_id:
            GLib.source_remove(self._t_id)
            self._t_id = None
        self.clock_lbl.set_label("")
        self.set_on_clock()
        # self._t_id = GLib.timeout_add(60000, self.on_clock)
    
    def load_conf(self):
        if not os.path.exists(_panelconf):
            _data_json = _starting_conf
            _ff = open(_panelconf, "w")  
            json.dump(_data_json, _ff, indent = 4)  
            _ff.close()
        _ff = open(_panelconf, "r")
        self._configuration = json.load(_ff)
        _ff.close()
    
    def on_save_optional_widget_state(self):
        # if self.temp_clock != None:
            # self._configuration["panel"]["clock"] = int(self.temp_clock)
            # self.clock_use = self.temp_clock
            # self.temp_clock = None
            # if self.clock_use == 0:
                # self._timer = False
                # if self.win_position == 0:
                    # self.center_box.remove(self.clock_lbl)
                # elif self.win_position == 1:
                    # self.right_box.remove(self.clock_lbl)
                # if self._t_id:
                    # GLib.source_remove(self._t_id)
                    # self._t_id = None
            # elif self.clock_use == 1:
                # self.on_set_clock2(0)
        
        if self.temp_clip != None:
            self._configuration["panel"]["clipboard"] = int(self.temp_clip)
            self.clipboard_use = self.temp_clip
            self.temp_clip = None
            if self.clipboard_use == 0:
                self.right_box.remove(self.clipbutton)
                del self.clipbutton
                if is_wayland:
                    try:
                        os.system("killall wl-paste")
                    except:
                        pass
            elif self.clipboard_use == 1:
                self.on_set_clipboard(None)
        
        # if self.temp_out1 != None:
            # self._configuration["panel"]["label1"] = int(self.temp_out1)
            # self.label1_use = self.temp_out1
            # self.temp_out1 = None
            # if self.label1_use == 0:
                # self.label1.set_label("")
            # elif self.label1_use == 1:
                # self.label1.set_label("label1")
        
        # if self.temp_out2 != None:
            # self._configuration["panel"]["label2"] = int(self.temp_out2)
            # self.label2_use = self.temp_out2
            # self.temp_out2 = None
            # if self.label2_use == 0:
                # self.label2.set_label("")
            # elif self.label2_use == 1:
                # self.label2.set_label("label2")
        
    def save_conf(self):
        # panel
        _ff = open(_panelconf, "w")  
        json.dump(self._configuration, _ff, indent = 4)  
        _ff.close()
        # menu
        _ff = open(_menu_config_file, "w")  
        json.dump(self.menu_conf, _ff, indent = 4)  
        _ff.close()
        # service
        _ff = open(_service_config_file, "w")  
        json.dump(self.service_conf, _ff, indent = 4)  
        _ff.close()
        # clipboard
        _ff = open(_clipboard_config_file, "w")  
        json.dump(self.clipboard_conf, _ff, indent = 4)  
        _ff.close()
        # notificaitions
        _ff = open(_notification_config_file, "w")  
        json.dump(self.notification_conf, _ff, indent = 4)  
        _ff.close()
    
    ### menu w h ci ii ls
    def set_menu_cp(self, _type, _value):
        if _type == "w":
            self.menu_width_tmp = _value
        elif _type == "h":
            self.menu_height_tmp = _value
        elif _type == "ci":
           self.menu_cat_icon_size_tmp  = _value
        elif _type == "ii":
            self.menu_item_icon_size_tmp = _value
        elif _type == "ls":
            self.menu_live_search_tmp = _value
        elif _type == "n_item":
            self.menu_n_items_tmp = _value
        
    def entry_menu(self, _type, _value):
        if _type == "t":
            self.menu_terminal_tmp = _value
    
    def on_menu_editor(self, _text):
        self.menu_editor_tmp = _text
    
    def on_menu_win_position(self, _type, _value):
        if _type == "pos":
            self.menu_win_position_tmp = _value
    
    def set_width_size(self, panel_width):
        self.win_width = int(panel_width)
        self._configuration["panel"]["width"] = self.win_width
        screen_width = self._monitor.get_geometry().width
        self.set_size_request(screen_width-self.win_width,self.win_height)
    
    def set_self_size(self, panel_height):
        self.win_height = int(panel_height)
        self._configuration["panel"]["height"] = self.win_height
        screen_width = self._monitor.get_geometry().width
        self.set_size_request(screen_width-self.win_width,self.win_height)
    
    def set_self_corners(self, _pos, _r):
        # corner-top
        if _pos == 0:
            self._corner_top = int(_r)
            self._configuration["panel"]["corner-top"] = self._corner_top
        # corner-bottom
        elif _pos == 1:
            self._corner_bottom = int(_r)
            self._configuration["panel"]["corner-bottom"] = self._corner_bottom
        css = ".mywindow { border-radius: "+str(self._corner_top)+"px "+str(self._corner_top)+"px "+str(self._corner_bottom)+"px "+str(self._corner_bottom)+"px; }"
        self.style_provider.load_from_data(css.encode('utf-8'))
        
    def on_set_win_position(self, _pos):
        if _pos == 1:
            GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.TOP, 0)
            GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.BOTTOM, 1)
        elif _pos == 0:
            GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.BOTTOM, 0)
            GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.TOP, 1)
    
    def set_win_position(self, _pos):
        if _pos != self.win_position:
            self.win_position = int(_pos)
            self.on_set_win_position(self.win_position)
    
    def on_time_combo_use(self, _value):
        self.clock_use_tmp = _value
    
    def on_time_combo(self, _type):
        if self.clock_use:
            self.time_format_tmp = _type
    
    def set_volume_entry(self, _text):
        self.volume_command_tmp = _text
    
    def on_switch_btn(self, _n, _state):
        if _n == "clipboard":
            self.temp_clip = _state
        elif _n == "clock":
            self.temp_clock = _state
        elif _n == "out1":
            self.temp_out1 = _state
        # elif _n == "out2":
            # self.temp_out2 = _state
        elif _n == "note":
            self.note_show_at_start_tmp = int(_state)
        elif _n == "task":
            self.temp_task = _state
        elif _n == "notification":
            self.notification_conf["use_this"] = int(_state)
            self.not_use = int(_state)
            global USE_NOTIFICATIONS
            USE_NOTIFICATIONS = int(_state)
    
    def on_label2_combo(self, _state):
        self.temp_out2 = _state
    
    def set_not_window_size(self, _type, _value):
        if _type == "w":
            self.not_width_tmp = int(_value)
        elif _type == "h":
            self.not_height_tmp = int(_value)
        elif _type == "i":
            self.not_icon_size_tmp = int(_value)
        elif _type == "i2":
            self.not_icon_size2_tmp = int(_value)
    
    def set_service_window_size(self, _type, _value):
        if _type == "w":
            self.service_width_tmp = int(_value)
        elif _type == "h":
            self.service_height_tmp = int(_value)
            
    def set_timer_combo(self, _type):
        self.service_sound_player_tmp = _type
    
    def entry_timer_text(self, _text):
        self.service_player_tmp = _text
    
    def on_note_size(self, _value):
        self.note_size_tmp = _value
    
    def tray_menu_size(self, _type, _value):
        if _type == "w":
            self.service_tray_menu_width_tmp = _value
        elif _type == "h":
            self.service_tray_menu_height_tmp = _value
        elif _type == "p":
            self.service_polkit_win_w_tmp = _value
            global BWIDTH
            BWIDTH = _value
    
    def set_clip_window_size(self, _type, _value):
        if _type == "w":
            self.clip_width_tmp = int(_value)
        elif _type == "h":
            self.clip_height_tmp = int(_value)
    
    def set_clip_type(self, _type, _value):
        if _type == "chars":
            self.clip_max_chars_tmp = _value
        elif _type == "clips":
            self.clip_max_clips_tmp = _value
        elif _type == "cp":
            self.chars_preview_tmp = _value
    
    def onclip_do_not_disturb(self, _state):
        self.clip_do_not_track = _state
        if self.clip_do_not_track:
            try:
                _file = os.path.join(_curr_dir,"donotdisturb.mode")
                f = open(_file, "w")
                f.close()
            except:
                pass
        else:
            try:
                _file = os.path.join(_curr_dir,"donotdisturb.mode")
                os.remove(_file)
            except:
                pass
    
    # # 0 not active - 1 not active for urgent - 2 always active
    # def set_dnd_combo(self, _type):
        # self.not_dnd_tmp = _type
    
    # 0 no - 1 only images - 2 also icons
    def set_round_combo(self, _type):
        self.not_rounded_img_tmp = _type
    
    # 0 square - 1.0 full rounded
    def set_roundness_spin(self, _n):
        self.not_icon_roundeness_tmp = _n
    
    def set_not_max_chars(self, _n):
        self.not_max_chars_tmp = _n
    
    def on_vol_change(self, _type):
        self.not_vol_change_tmp = _type
    
    def not_padbottom(self, _type, _value):
        if _type == "pad":
            self.not_pad_pixels_tmp = _value
        elif _type == "bottom":
            self.not_bottom_limit_tmp = _value
    
    def set_sound_combo(self, _id):
        if _id == 2:
            self.not_sounds_tmp = _id
        else:
            self.not_sounds_tmp = _id
    
    # the menu window
    # def on_button1_clicked(self, widget, event):
    def on_button1_clicked(self, widget):
        if self.menu_win_position == 0:
            self.open_menu_win()
        elif self.menu_win_position == 1:
            self.open_service_win()
    
    def open_menu_win(self):
        # close the service window
        if self.OW:
            self.OW.close()
            self.OW = None
        
        # clipboard
        if self.CW:
            self.CW.close()
            self.CW = None
        
        if self.MW:
            isVisible = self.MW.get_property("visible")
            if self.MW.get_realized() and not self.MW.get_property("visible"):
                self.MW.set_visible(True)
            elif self.MW.get_realized() and self.MW.get_property("visible"):
                self.MW.set_visible(False)
        else:
            self.MW = menuWin(self)
    
    # def f_on_set_timer(self,_play_sound,_dialog):
        # if _play_sound:
            # _sound = os.path.join(_curr_dir,"sounds","timer.wav")
            # if not self.entry_sound_text:
                # try:
                    # ctx = GSound.Context()
                    # ctx.init()
                    # ret = ctx.play_full({GSound.ATTR_EVENT_ID: _sound})
                    # if ret == None:
                        # ret = ctx.play_full({GSound.ATTR_MEDIA_FILENAME: _sound})
                # except:
                    # pass
            # else:
                # _player = self.entry_sound_text
                # try:
                    # os.system("{0} {1} &".format(_player, _sound))
                # except:
                    # pass
                    # 
        # if _dialog:
            # self._message_dialog_yes("Timer!")
        # 
        # self._is_timer_set = 0
        # self.timer_id = None
        # return False
    
    # def on_set_timer(self, _value):
        # if self.OW:
            # self.OW.close()
            # self.OW = None
        # dialog = timerDialog(self)
        # response = dialog.run()
        # if response == Gtk.ResponseType.OK:
            # (_min,_sound,_dialog) = dialog._values
            # self.timer_id = GLib.timeout_add_seconds(_min*60, self.f_on_set_timer, _sound, _dialog)
            # self._is_timer_set = 1
        # elif response == Gtk.ResponseType.CANCEL:
            # pass
        # dialog.destroy()
    
    def on_button_conf_clicked(self, widget):
        dialog = DialogConfiguration(self)
        dialog.connect("response", self.on_dialog_response)
        
    def on_dialog_response(self, dialog, response_id):
        if response_id == Gtk.ResponseType.OK:
            old_pos = self._configuration["panel"]["position"]
            if old_pos != self.win_position:
                self._configuration["panel"]["position"] = self.win_position
            # menu
            if self.MW:
                self.MW.close()
                self.MW = None
            # service
            if self.OW:
                self.OW.close()
                self.OW = None
            # clipboard
            if self.CW:
                self.CW.close()
                self.CW = None
            
            ## MENU
            if self.menu_width_tmp != 0:
                self.menu_width = self.menu_width_tmp
                self.menu_conf["wwidth"] = self.menu_width
                self.menu_width_tmp = 0
            if self.menu_height_tmp != 0:
                self.menu_height = self.menu_height_tmp
                self.menu_conf["wheight"] = self.menu_height
                self.menu_height_tmp = 0
            if self.menu_terminal_tmp != None:
                self.menu_terminal = self.menu_terminal_tmp
                self.menu_conf["terminal"] = self.menu_terminal
                self.menu_terminal_tmp = None
            if self.menu_cat_icon_size_tmp != 0:
                self.menu_cat_icon_size = self.menu_cat_icon_size_tmp
                self.menu_conf["cat_icon_size"] = self.menu_cat_icon_size
                self.menu_cat_icon_size_tmp = 0
            if self.menu_item_icon_size_tmp != 0:
                self.menu_item_icon_size = self.menu_item_icon_size_tmp
                self.menu_conf["item_icon_size"] = self.menu_item_icon_size
                self.menu_item_icon_size_tmp = 0
            if self.menu_live_search_tmp != None:
                self.menu_live_search = self.menu_live_search_tmp
                self.menu_conf["live_search"] = self.menu_live_search
                self.menu_live_search_tmp = None
            if self.menu_win_position_tmp != None:
                self.menu_win_position = self.menu_win_position_tmp
                self.menu_conf["win_position"] = self.menu_win_position
                self.menu_win_position_tmp = None
                # # do not change
                # if self.menu_win_position == 0:
                    # self.menubutton.set_child(self._img_menu)
                    # self.otherbutton.set_child(self._img_other_menu)
                # elif self.menu_win_position == 1:
                    # self.menubutton.set_child(self._img_other_menu)
                    # self.otherbutton.set_child(self._img_menu)
            if self.menu_n_items_tmp != None:
                self.menu_n_items = self.menu_n_items_tmp
                self.menu_conf["num_items"] = self.menu_n_items
                self.menu_n_items_tmp = None
            if self.menu_editor_tmp != None:
                self.menu_editor = self.menu_editor_tmp
                self.menu_conf["menu_editor"] = self.menu_editor_tmp
                self.menu_editor_tmp = None
            
            ## SERVICE
            if self.service_width_tmp != self.service_width:
                self.service_width = self.service_width_tmp
                self.service_conf["wwidth"] = self.service_width
                self.service_width_tmp = 0
            if self.service_height_tmp != self.service_height:
                self.service_height = self.service_height_tmp
                self.service_conf["wheight"] = self.service_height
                self.service_height_tmp = 0
            if self.service_sound_player_tmp != self.service_sound_player:
                self.service_sound_player = self.service_sound_player_tmp
                self.service_conf["sound-player"] = self.service_sound_player
                self.service_sound_player_tmp = None
            if self.service_player_tmp != self.service_player:
                self.service_player = self.service_player_tmp
                self.service_conf["player"] = self.service_player
                self.service_player_tmp = ""
            
            ## PANEL
            if self.temp_clip == False:
                if self.ClipDaemon:
                    self.ClipDaemon._stop()
                    self.ClipDaemon = None
                    self.on_save_optional_widget_state()
                try:
                    os.system("killall wl-paste")
                except:
                    pass
            elif self.temp_clip == True:
                if self.ClipDaemon == None:
                    _ret = self.clipboard_ready()
                    if _ret:
                        self.ClipDaemon = daemonClipW(self.clips_path, self)
                        self.ClipDaemon._start()
                        self.on_save_optional_widget_state()
                    else:
                        _error_log(WBWLCLIPERR)
            # if self.temp_out1 != None and self.temp_out1 != self.label1_use:
                # self.label1_use = int(self.temp_out1)
                # self.temp_out1 = None
                # self._configuration["panel"]["label1"] = self.label1_use
                # self.terminate_thread(1)
                # # self.set_timer_label1()
            # if self.temp_out2 != None and self.temp_out2 != self.label2_use:
                # label2_use_old = self.label2_use
                # self.label2_use = int(self.temp_out2)
                # if label2_use_old == 0 and self.temp_out2 == 1:
                    # self.center_box.append(self.label2)
                    # self.set_timer_label2()
                # elif label2_use_old == 0 and self.temp_out2 == 2:
                    # self.right_box.insert_child_after(self.label2, None)
                    # self.set_timer_label2()
                # elif label2_use_old == 1 and self.temp_out2 == 2:
                    # self.center_box.remove(self.label2)
                    # self.right_box.insert_child_after(self.label2, None)
                # elif label2_use_old == 2 and self.temp_out2 == 1:
                    # self.right_box.remove(self.label2)
                    # self.center_box.append(self.label2)
                # self.temp_out2 = None
                # self._configuration["panel"]["label2"] = self.label2_use
                # if self.label2_use == 0:
                    # self.terminate_thread(2)
                    # self.set_timer_label2()
            if self.service_tray_menu_width_tmp != None:
                self.service_tray_menu_width = self.service_tray_menu_width_tmp
                self.service_conf["tray-menu-width"] = self.service_tray_menu_width_tmp
                self.service_tray_menu_width_tmp = None
            if self.service_tray_menu_height_tmp != None:
                self.service_tray_menu_height = self.service_tray_menu_height_tmp
                self.service_conf["tray-menu-height"] = self.service_tray_menu_height
                self.service_tray_menu_height_tmp = None
            if self.note_show_at_start_tmp != None:
                self.note_show_at_start = self.note_show_at_start_tmp
                self.service_conf["note-show-start"] = self.note_show_at_start_tmp
                self.note_show_at_start_tmp = None
            if self.note_size_tmp != None:
                self.note_size = self.note_size_tmp
                self.service_conf["note-size"] = self.note_size_tmp
                self.note_size_tmp = None
            if self.service_polkit_win_w_tmp != None:
                self.service_conf["polkit-win-width"] = self.service_polkit_win_w_tmp
                self.service_polkit_win_w_tmp = None
            # time format
            if self.clock_use_tmp != None:
                if self.clock_use_tmp != self.clock_use:
                    if self.clock_use_tmp == 0:
                        if self._t_id:
                            GLib.source_remove(self._t_id)
                            self._t_id = None
                        if self.clock_lbl in self.center_box:
                            self.center_box.remove(self.clock_lbl)
                        elif self.clock_lbl in self.right_box:
                            self.right_box.remove(self.clock_lbl)
                    else:
                        if self.clock_use_tmp == 1:
                            if self.clock_lbl in self.right_box:
                                self.right_box.remove(self.clock_lbl)
                        elif self.clock_use_tmp == 2:
                            if self.clock_lbl in self.center_box:
                                self.center_box.remove(self.clock_lbl)
                        self.on_set_clock2(self.clock_use_tmp)
                        # self._t_id = GLib.timeout_add(60000, self.on_clock)
                        self.start_clock()
                    self.clock_use = self.clock_use_tmp
                    self._configuration["panel"]["clock"] = self.clock_use_tmp
                self.clock_use_tmp = None
            if self.clock_use in [1,2]:
                if self.time_format_tmp:
                    self.timer_format = self.timer_format_tmp
                    self._configuration["panel"]["time_format"] = self.time_format_tmp
                    self.timer_format_tmp = None
                self._timer = False
                if self._t_id:
                    GLib.source_remove(self._t_id)
                    self._t_id = None
                self.set_on_clock()
                # self._t_id = GLib.timeout_add(60000, self.on_clock)
                self.start_clock()
                
            # volume application
            if self.volume_command_tmp != self.volume_command:
                if self.volume_command_tmp == None:
                    pass
                else:
                    self.volume_command = self.volume_command_tmp
                self._configuration["panel"]["volume_command"] = self.volume_command
                self.volume_command_tmp = None
            
            ## CLIPBOARD
            if self.clip_width_tmp != 0:
                if self.CW:
                    self.CW.close()
                    self.CW = None
                self.clipboard_conf["wwidth"] = self.clip_width_tmp
                self.clip_width = self.clip_width_tmp
                self.clip_width_tmp = 0
            if self.clip_height_tmp != 0:
                if self.CW:
                    self.CW.close()
                    self.CW = None
                self.clipboard_conf["wheight"] = self.clip_height_tmp
                self.clip_height = self.clip_height_tmp
                self.clip_height_tmp = 0
            if self.clip_max_chars_tmp != 0:
                if self.CW:
                    self.CW.close()
                    self.CW = None
                self.clipboard_conf["max_chars"] = self.clip_max_chars_tmp
                self.clip_max_chars = self.clip_max_chars_tmp
                self.clip_max_chars_tmp = 0
            if self.clip_max_clips_tmp != 0:
                if self.CW:
                    self.CW.close()
                    self.CW = None
                self.clipboard_conf["max_clips"] = self.clip_max_clips_tmp
                self.clip_max_clips = self.clip_max_clips_tmp
                self.clip_max_clips_tmp = 0
            if self.chars_preview_tmp != 0:
                if self.CW:
                    self.CW.close()
                    self.CW = None
                self.clipboard_conf["chars_preview"] = self.chars_preview_tmp
                self.chars_preview = self.chars_preview_tmp
                self.chars_preview_tmp = 0
            
            ## NOTIFICATIONS
            if self.not_width_tmp != 0:
                self.notification_conf["nwidth"] = self.not_width_tmp
                self.not_width = self.not_width_tmp
                self.not_width_tmp = 0
            if self.not_height_tmp != 0:
                self.notification_conf["nheight"] = self.not_height_tmp
                self.not_height = self.not_height_tmp
                self.not_height_tmp = 0
            if self.not_icon_size_tmp != 0:
                self.notification_conf["icon_size"] = self.not_icon_size_tmp
                self.not_icon_size = self.not_icon_size_tmp
                self.not_icon_size_tmp = 0
            if self.not_icon_size2_tmp != 0:
                self.notification_conf["icon_size_list"] = self.not_icon_size2_tmp
                self.not_icon_size2 = self.not_icon_size2_tmp
                self.not_icon_size2_tmp = 0
            if self.not_rounded_img_tmp != -1:
                self.notification_conf["rounded-images"] = self.not_rounded_img_tmp
                self.not_rounded_img = self.not_rounded_img_tmp
                self.not_rounded_img_tmp = -1
            if self.not_icon_roundeness_tmp != -1:
                self.notification_conf["icon_roundness"] = self.not_icon_roundeness_tmp
                self.not_icon_roundeness = self.not_icon_roundeness_tmp
                self.not_icon_roundeness_tmp = -1
            if self.not_dnd_tmp != -1:
                self.notification_conf["dnd"] = self.not_dnd_tmp
                self.not_dnd = self.not_dnd_tmp
                self.not_dnd_tmp = -1
            if self.not_max_chars_tmp != None:
                self.notification_conf["max_chars"] = self.not_max_chars_tmp
                self.not_max_chars = self.not_max_chars_tmp
                self.not_max_chars_tmp = None
            if self.not_sounds_tmp != -1:
                if self.not_sounds_tmp in [0,1]:
                    _type = self.not_sounds_tmp
                elif self.not_sounds_tmp == 2:
                    _type = self.entry_sound_text
                self.notification_conf["sound_play"] = _type
                self.not_sounds = _type
                self.not_sounds_tmp = -1
            if self.not_pad_pixels_tmp != None:
                self.not_pad_pixels = self.not_pad_pixels_tmp
                self.notification_conf["pad_pixels"] = self.not_pad_pixels_tmp
                self.not_pad_pixels_tmp = None
            if self.not_bottom_limit_tmp != None:
                self.not_bottom_limit = self.not_bottom_limit_tmp
                self.notification_conf["bottom_limit"] = self.not_bottom_limit_tmp
                self.not_bottom_limit_tmp = None
            if self.not_vol_change_tmp != None:
                self.not_vol_change = self.not_vol_change_tmp
                self.notification_conf["volume_change"] = self.not_vol_change_tmp
                self.not_vol_change_tmp = None
            if self.not_skip_apps_tmp != None:
                _not_to_skip_ret = None
                try:
                    _not_to_skip_ret = self.not_skip_apps_tmp.split(",")
                    if "" in _not_to_skip_ret:
                        _not_to_skip_ret.remove("")
                    _not_to_skip_path = os.path.join(_curr_dir,"configs","notifications_skipped")
                    ff = open(_not_to_skip_path, "w")
                    for el in _not_to_skip_ret:
                        ff.write(el+"\n")
                    ff.close()
                    self.not_skip_apps = _not_to_skip_ret
                except:
                    pass
                self.not_skip_apps_tmp = None
            if self.not_skip_apps2_tmp != None:
                _not_to_skip_ret2 = None
                try:
                    _not_to_skip_ret2 = self.not_skip_apps2_tmp.split(",")
                    if "" in _not_to_skip_ret2:
                        _not_to_skip_ret2.remove("")
                    _not_to_skip_path2 = os.path.join(_curr_dir,"configs","notifications_skipped2")
                    ff = open(_not_to_skip_path2, "w")
                    for el in _not_to_skip_ret2:
                        ff.write(el+"\n")
                    ff.close()
                    self.not_skip_apps2 = _not_to_skip_ret2
                except:
                    pass
                self.not_skip_apps2_tmp = None
            #
            self.save_conf()
        else:
            self.on_close_dialog_conf()
        dialog.destroy()
    
    def on_close_dialog_conf(self):
        old_pos = self._configuration["panel"]["position"]
        if old_pos != self.win_position:
            self.win_position = old_pos
            self.on_set_win_position(self.win_position)
        self.temp_clip = None
        self.temp_clock = None
        self.temp_out1 = None
        self.temp_out2 = None
        self.temp_task = None
        self.service_tray_menu_width_tmp = None
        self.service_tray_menu_height_tmp = None
        self.note_show_at_start_tmp = None
        self.note_size_tmp = None
        self.service_polkit_win_w_tmp = None
        
        if self.clock_use:
            self.timer_format_tmp = None
        self.clock_use_tmp = None
        
        self.menu_width_tmp = 0
        self.menu_height_tmp = 0
        self.menu_terminal_tmp = None
        self.menu_cat_icon_size_tmp = 0
        self.menu_item_icon_size_tmp = 0
        self.menu_live_search_tmp = None
        self.menu_win_position_tmp = None
        self.menu_n_items_tmp = None
        self.menu_editor_tmp = None
        
        self.service_width_tmp = 0
        self.service_height_tmp = 0
        self.service_sound_player_tmp = None
        self.service_player_tmp = ""
        
        self.volume_command_tmp = None
        
        self.clip_width_tmp = 0
        self.clip_height_tmp = 0
        self.clip_max_chars_tmp = 0
        self.clip_max_clips_tmp = 0
        self.chars_preview_tmp = 0
        
        self.not_width_tmp = 0
        self.not_height_tmp = 0
        self.not_icon_size_tmp = 0
        self.not_icon_size2_tmp = 0
        self.not_rounded_img_tmp = -1
        self.not_icon_roundeness_tmp = -1
        self.not_dnd_tmp = -1
        self.not_max_chars_tmp = None
        self.not_sounds_tmp = -1
        self.not_pad_pixels_tmp = None
        self.not_bottom_limit_tmp = None
        self.not_vol_change_tmp = None
        self.not_skip_apps_tmp = None
        self.not_skip_apps2_tmp = None
    
    # def on_other_button(self, btn, event):
    def on_other_button(self, btn):
        if self.menu_win_position == 0:
            self.open_service_win()
        elif self.menu_win_position == 1:
            self.open_menu_win()
    
    def open_service_win(self):
        if self.OW:
            isVisible = self.OW.get_property("visible")
            if self.OW.get_realized() and not self.OW.get_property("visible"):
                self.OW.set_visible(True)
            elif self.OW.get_realized() and self.OW.get_property("visible"):
                # self.OW.set_visible(False)
                self.OW.close()
                self.OW = None
        else:
            if self.MW:
                isVisible = self.MW.get_property("visible")
                if self.MW.get_realized() and self.MW.get_property("visible"):
                    self.MW.set_visible(False)
            
            if self.CW:
                self.CW.close()
                self.CW = None
            
            self.OW = otherWin(self)
            
    def on_clipboard_button(self, btn):
        # close the service window
        if self.OW:
            self.OW.close()
            self.OW = None
        
        # hide the menu
        if self.MW:
            isVisible = self.MW.get_property("visible")
            if self.MW.get_realized() and self.MW.get_property("visible"):
                self.MW.set_visible(False)
        
        if self.CW:
            isVisible = self.CW.get_property("visible")
            if self.CW.get_realized() and not self.CW.get_property("visible"):
                self.CW.set_visible(True)
            elif self.CW.get_realized() and self.CW.get_property("visible"):
                if is_wayland:
                    self.CW.close()
                    self.CW = None
                elif is_x11:
                    self.CW.set_visible(False)
        else:
            self.CW = clipboardWin(self)

# logout/reboot/shutdonw window
class commandWin(Gtk.Window):
    def __init__(self, _parent, _command):
        super().__init__()
        
        self._parent = _parent
        self._command = _command
        
        self.set_transient_for(self._parent._parent)
        self.set_modal(True)
        self.set_decorated(False)
        
        GtkLayerShell.init_for_window(self)
        GtkLayerShell.set_namespace(self, "commandwin")
        
        # self.connect('focus-out-event', self.on_focus_out)
        
        # self.self_style_context = self.get_style_context()
        # self.self_style_context.add_class("commandwin")
        self.set_name("commandwin")
        
        _pad1 = 10
        self.main_box = Gtk.Box.new(orientation=Gtk.Orientation.VERTICAL,spacing=_pad1)
        self.main_box.set_margin_start(_pad1)
        self.main_box.set_margin_end(_pad1)
        self.set_child(self.main_box)
        
        # button box
        self.bbox = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
        self.bbox.set_homogeneous(homogeneous=True)
        self.main_box.append(self.bbox)
        #
        _cancel_btn = Gtk.Button(label=WBCANCEL)
        _cancel_btn.connect('clicked', self.on_cancel)
        self.bbox.append(_cancel_btn)
        
        c_btn = Gtk.Button.new()
        self.bbox.append(c_btn)
        
        if self._command == "lock":
            c_btn.set_label(WBLOCKSCREENQ)
            c_btn.connect('clicked',self.on_c_btn, "lock")
        elif self._command == "logout":
            c_btn.set_label(WBLOGOUTQ)
            c_btn.connect('clicked',self.on_c_btn, "logout")
        elif self._command == "restart":
            c_btn.set_label(WBRESTARTQ)
            c_btn.connect('clicked',self.on_c_btn, "restart")
        elif self._command == "shutdown":
            c_btn.set_label(WBSHUTDOWNQ)
            c_btn.connect('clicked',self.on_c_btn, "shutdown")
        elif self._command == "exit":
            c_btn.set_label(WBEXITQ)
            c_btn.connect('clicked',self.on_c_btn, "exit")
        
        self.set_visible(True)
        self._parent.set_visible(False)
        
    def on_c_btn(self, btn, _type):
        try:
            _f = None
            if _type == "lock":
                _ff = os.path.join(_curr_dir, "lockscreen.sh")
            elif _type == "logout":
                _ff = os.path.join(_curr_dir, "logout.sh")
            elif _type == "restart":
                _ff = os.path.join(_curr_dir, "restart.sh")
            elif _type == "shutdown":
                _ff = os.path.join(_curr_dir, "poweroff.sh")
            elif _type == "exit":
                self._parent._parent._to_close()
            #
            if os.path.exists(_ff):
                if not os.access(_ff,os.X_OK):
                    os.chmod(_ff, 0o740)
                _f = _ff
            #
            if _f:
                os.system(f"{_f} &")
        except:
            self.close()
        self.close()
    
    def on_cancel(self, btn):
        self.close()
    
    # def on_focus_out(self, win, event):
        # # self.close()

class menuWin(Gtk.Window):
    def __init__(self, parent):
        super().__init__()
        
        self._parent = parent
        # global main_app
        # main_app = self
        
        self.set_transient_for(self._parent)
        # self.set_modal(True)
        self.set_decorated(False)
        
        _win_pos = self._parent.win_position
        
        GtkLayerShell.init_for_window(self)
        GtkLayerShell.set_namespace(self, "menuwin")
        
        if _win_pos == 1:
            if self._parent.menu_win_position == 0:
                GtkLayerShell.set_margin(self, GtkLayerShell.Edge.LEFT, 10)
                GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.LEFT, 1)
            elif self._parent.menu_win_position == 1:
                GtkLayerShell.set_margin(self, GtkLayerShell.Edge.RIGHT, 10)
                GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.RIGHT, 1)
            GtkLayerShell.set_margin(self, GtkLayerShell.Edge.BOTTOM, 10)
            GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.BOTTOM, 1)
        else:
            if self._parent.menu_win_position == 0:
                GtkLayerShell.set_margin(self, GtkLayerShell.Edge.LEFT, 10)
                GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.LEFT, 1)
            elif self._parent.menu_win_position == 1:
                GtkLayerShell.set_margin(self, GtkLayerShell.Edge.RIGHT, 10)
                GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.RIGHT, 1)
            GtkLayerShell.set_margin(self, GtkLayerShell.Edge.TOP, 10)
            GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.TOP, 1)
        
        GtkLayerShell.set_layer(self, GtkLayerShell.Layer.OVERLAY)
        GtkLayerShell.set_keyboard_mode(self, GtkLayerShell.KeyboardMode.ON_DEMAND)
        
        # self.connect('show', self.on_show)
        
        self.event_controller = Gtk.EventControllerFocus.new()
        self.event_controller.connect('leave', self.on_focus_out)
        self.add_controller(self.event_controller)
        
        self.set_size_request(self._parent.menu_width, self._parent.menu_height)
        
        self.list_elements = []
        
        self.main_box = Gtk.Box.new(1,0)
        self.main_box.set_margin_start(_pad)
        self.main_box.set_margin_end(_pad)
        self.set_child(self.main_box)
        
        # self.self_style_context = self.get_style_context()
        # self.self_style_context.add_class("menuwin")
        self.set_name("menuwin")
        
        ###############
        self.q = qq
        self.q.queue.clear()
        
        self.BTN_ICON_SIZE = self._parent.menu_cat_icon_size
        self.ICON_SIZE = self._parent.menu_item_icon_size
        
        # 0 top - 1 left - 2 right
        self.menu_type = MENU_TYPE
        # if self.menu_type > 0: 1 right - 2 left
        self.menu_show_item_label = MENU_SHOW_ITEM_LABEL
        # items in the menu: 0 icons - 1 list
        self.menu_item_type = MENU_ITEM_TYPE
        # whether to show the labels in the category buttons: 0 no - 1 right - 2 left
        self.menu_show_labels = MENU_SHOW_LABELS
        
        if self.menu_type == 0:
            # category box
            self.cbox = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
            self.cbox.set_homogeneous(True)
            self.main_box.append(self.cbox)
        
        # # separator
        # separator = Gtk.Separator()
        # separator.set_orientation(Gtk.Orientation.HORIZONTAL)
        # self.main_box.pack_start(separator, False, False, 4)
        
        # iconview box
        self.ivbox = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
        self.ivbox.set_homogeneous(True)
        self.ivbox.set_hexpand(True)
        self.ivbox.set_vexpand(True)
        self.main_box.append(self.ivbox)
        
        if self.menu_type == 1:
            # category box
            self.cbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
            self.cbox.set_homogeneous(True)
            self.ivbox.append(self.cbox)
            self.ivbox.set_homogeneous(False)
        
        # scrolled window
        self.scrolledwindow = Gtk.ScrolledWindow()
        self.scrolledwindow.set_hexpand(True)
        self.scrolledwindow.set_vexpand(True)
        self.scrolledwindow.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self.scrolledwindow.set_placement(Gtk.CornerType.TOP_LEFT)
        self.ivbox.append(self.scrolledwindow)
        
        ##############
        if self.menu_item_type == 0:
            self.iconview = Gtk.FlowBox()
            self.iconview.set_name("mymenuflowbox")
            self.iconview.set_activate_on_single_click(True)
            self.iconview.set_selection_mode(0)
            self.iconview.set_homogeneous(True)
            self.iconview.set_max_children_per_line(self._parent.menu_n_items)
            self.iconview.set_min_children_per_line(self._parent.menu_n_items)
            # self.scrolledwindow.set_child(self.iconview)
            menu_box = Gtk.Box.new(Gtk.Orientation.VERTICAL,0)
            menu_box.append(self.iconview)
            menu_box.set_vexpand(False)
            self.scrolledwindow.set_child(menu_box)
            self.iconview.connect('child-activated', self.on_iv_item_activated)
        elif self.menu_item_type == 1:
            self.iconview = Gtk.ListBox.new()
            self.iconview.set_name("mymenulistview")
            self.scrolledwindow.set_child(self.iconview)
            self.iconview.connect('row-activated', self.on_iv_item_activated)
            
        self.gesture_iv = Gtk.GestureClick.new()
        self.gesture_iv.set_button(3)
        self.iconview.add_controller(self.gesture_iv)
        self.gesture_iv.connect('pressed', self.on_iv_gesture)
        
        if self.menu_type == 2:
            # category box
            self.cbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
            self.cbox.set_homogeneous(True)
            self.ivbox.append(self.cbox)
            self.ivbox.set_homogeneous(False)
        
        # when bookmark items reordering start
        self.is_dragging = 0
        # menut item dragging
        self.isMenuDragging = 0
        
        drop_controller = Gtk.DropTarget.new(
            type=GObject.TYPE_NONE, actions=Gdk.DragAction.COPY
        )
        drop_controller.set_gtypes([str])
        drop_controller.connect('drop', self.on_drop)
        self.iconview.add_controller(drop_controller)
        
        ##############
        # separator
        separator = Gtk.Separator()
        separator.set_orientation(Gtk.Orientation.HORIZONTAL)
        self.main_box.append(separator)
        
        ### SEARCH BAR
        # self.search_bar = Gtk.SearchBar()
        # self.search_bar.set_name("mysearchbar")
        # self.search_bar.set_search_mode(True)
        self.searchentry = Gtk.SearchEntry()
        self.searchentry.set_name("mysearchentry")
        self.searchentry.connect('search-changed', self.on_search)
        self.searchentry.connect('activate', self.on_search_return)
        self.searchentry.props.hexpand = True
        # self.search_bar.set_child(self.searchentry)
        # self.search_bar.set_show_close_button(False)
        # self.search_bar.set_visible(True)
        # self.search_bar.set_search_mode(True)
        # self.main_box.append(self.search_bar)
        self.main_box.append(self.searchentry)
        
        # # separator
        # separator = Gtk.Separator()
        # separator.set_orientation(Gtk.Orientation.HORIZONTAL)
        # self.main_box.append(separator)
        
        # service buttons
        self.btn_box = Gtk.Box.new(0,0)
        # self.btn_box.set_hexpand(True)
        self.btn_box.props.halign = 2
        self.main_box.append(self.btn_box)
        
        ## menu editor button
        if self._parent.menu_editor:
            self.modify_menu_btn = Gtk.Button()
            self.modify_menu_btn.set_name("menuservicebutton")
            self.modify_menu_btn.add_css_class("flat")
            self.modify_menu_btn.set_tooltip_text(WBTXT101)
            self.modify_menu_btn.connect('clicked', self.on_modify_menu)
            pix = GdkPixbuf.Pixbuf.new_from_file_at_size(os.path.join(_curr_dir,"icons","modify_menu.svg"), int(self.BTN_ICON_SIZE/2), int(self.BTN_ICON_SIZE/2))
            _pb = Gdk.Texture.new_for_pixbuf(pix)
            _image = Gtk.Image.new_from_paintable(_pb)
            _image.set_pixel_size(int(self.BTN_ICON_SIZE/2))
            self.modify_menu_btn.set_child(_image)
            self.btn_box.append(self.modify_menu_btn)
            # self.modify_menu_btn.set_halign(1)
        
        # # separator
        # separator = Gtk.Separator()
        # separator.set_orientation(Gtk.Orientation.VERTICAL)
        # separator.set_hexpand(True)
        # self.main_box.append(separator)
        
        self.lockscreen = Gtk.Button()
        self.lockscreen.set_name("menuservicebutton")
        self.lockscreen.add_css_class("flat")
        pix = GdkPixbuf.Pixbuf.new_from_file_at_size(os.path.join(_curr_dir,"icons","lock.svg"), int(self.BTN_ICON_SIZE/2), int(self.BTN_ICON_SIZE/2))
        _pb = Gdk.Texture.new_for_pixbuf(pix)
        _image = Gtk.Image.new_from_paintable(_pb)
        _image.set_pixel_size(int(self.BTN_ICON_SIZE/2))
        self.lockscreen.set_child(_image)
        self.lockscreen.set_tooltip_text(WBLOCKSCREEN)
        self.lockscreen.connect('clicked', self.on_service_btn, "lock")
        self.btn_box.append(self.lockscreen)
        
        self.logout_btn = Gtk.Button()
        self.logout_btn.set_name("menuservicebutton")
        self.logout_btn.add_css_class("flat")
        pix = GdkPixbuf.Pixbuf.new_from_file_at_size(os.path.join(_curr_dir,"icons","system-logout.svg"), int(self.BTN_ICON_SIZE/2), int(self.BTN_ICON_SIZE/2))
        _pb = Gdk.Texture.new_for_pixbuf(pix)
        _image = Gtk.Image.new_from_paintable(_pb)
        _image.set_pixel_size(int(self.BTN_ICON_SIZE/2))
        self.logout_btn.set_child(_image)
        self.logout_btn.set_tooltip_text(WBLOGOUT)
        self.logout_btn.connect('clicked', self.on_service_btn, "logout")
        self.btn_box.append(self.logout_btn)
        
        self.reboot_btn = Gtk.Button()
        self.reboot_btn.set_name("menuservicebutton")
        self.reboot_btn.add_css_class("flat")
        pix = GdkPixbuf.Pixbuf.new_from_file_at_size(os.path.join(_curr_dir,"icons","system-restart.svg"), int(self.BTN_ICON_SIZE/2), int(self.BTN_ICON_SIZE/2))
        _pb = Gdk.Texture.new_for_pixbuf(pix)
        _image = Gtk.Image.new_from_paintable(_pb)
        _image.set_pixel_size(int(self.BTN_ICON_SIZE/2))
        self.reboot_btn.set_child(_image)
        self.reboot_btn.set_tooltip_text(WBRESTART)
        self.reboot_btn.connect('clicked', self.on_service_btn, "restart")
        self.btn_box.append(self.reboot_btn)
        
        self.shutdown_btn = Gtk.Button()
        self.shutdown_btn.set_name("menuservicebutton")
        self.shutdown_btn.add_css_class("flat")
        pix = GdkPixbuf.Pixbuf.new_from_file_at_size(os.path.join(_curr_dir,"icons","system-shutdown.svg"), int(self.BTN_ICON_SIZE/2), int(self.BTN_ICON_SIZE/2))
        _pb = Gdk.Texture.new_for_pixbuf(pix)
        _image = Gtk.Image.new_from_paintable(_pb)
        _image.set_pixel_size(int(self.BTN_ICON_SIZE/2))
        self.shutdown_btn.set_child(_image)
        self.shutdown_btn.set_tooltip_text(WBSHUTDOWN)
        self.shutdown_btn.connect('clicked', self.on_service_btn, "shutdown")
        self.btn_box.append(self.shutdown_btn)
        
        # the bookmark button
        self.btn_bookmark = None
        # the last category button pressed
        self._btn_toggled = None
        # populate the menu
        self.q.put_nowait("new")
        self.on_populate_menu()
        # populate the categories
        # self.bookmarks = []
        self.set_categories()
        #
        ###########
        self.connect("close-request", self.on_menu_close)
        ###########
        self.connect("hide", self.on_hide)
        # self.connect("show", self.on_show)
        self.set_visible(True)
        # self.set_focus(self)
        # self.set_focus_visible(True)
        
    def on_hide(self, widget):
        self.empty_iconview()
        if self._btn_toggled:
            self._btn_toggled.set_active(False)
        self._btn_toggled = self.btn_bookmark
        # self.populate_bookmarks()
        self._btn_toggled.set_active(True)
        self.searchentry.set_text("")
        # needed to let this window to close after losing focus
        self.close()
        
    def empty_iconview(self):
        try:
            self.iconview.remove_all()
            self.list_elements = []
        except:
            try:
                for el in self.list_elements:
                    self.iconview.remove(el)
                self.list_elements = []
            except:
                pass
    
    # value is the path of the dragged item
    def on_drop(self, _ctrl, value, _x, _y):
        global menu_bookmarks
        # menu item dragging - no bookmark items
        if self.isMenuDragging == 1:
            self.isMenuDragging = 0
            self.is_dragging = 0
            return
        self.is_dragging = 0
        if value == None:
            return
        if isinstance(value, str):
            # _w is flowbox or image or label
            _w = self.iconview.pick(_x,_y,0)
            # the path in menu_bookmarks to substitute with value
            _found = None
            if isinstance(_w, Gtk.Image):
                for el in self.list_elements:
                    if _w in el:
                        _found = el._path
                        break
            elif isinstance(_w, Gtk.FlowBox):
                _found = "__flowbox"
            
            if _found == value:
                return
            
            if _found != None:
                if _found != "__flowbox":
                    item = _found
                    menu_bookmarks.remove(value)
                    idx = menu_bookmarks.index(item)
                    menu_bookmarks.insert(idx+1, value)
                elif _found == "__flowbox":
                    menu_bookmarks.remove(value)
                    menu_bookmarks.append(value)
                try:
                    with open(_menu_favorites, "w") as _f:
                        for el in menu_bookmarks:
                            _f.write(el+"\n")
                    # emptry the iconview
                    self.empty_iconview()
                    # rebuild bookmarks
                    self.populate_bookmarks_at_start()
                    self.populate_category("Bookmarks")
                except Exception as E:
                    self.msg_simple("Error\n"+str(E))
    
    def on_menu_close(self, w):
        if self._parent.MW:
            self._parent.MW.close()
            self._parent.MW = None
    
    def on_iv_gesture(self, _p,_n,x,y):
        global menu_bookmarks
        iv = _p.get_widget()
        _child = iv.get_child_at_pos(x,y).get_child()
        _item = _child._path
        self.set_visible(False)
        # return
        if _item != None:
            # remove from bookmarks
            if _item in menu_bookmarks:
                if self._btn_toggled.icat != "Bookmarks":
                    return
                # dialog = ynDialog(self, "Delete from Bookmarks?", "Question")
                # dialog.connect('response', self.on_yndialog_response, 0, _item)
                dialogMenu(self, 2, _item)
            # add to bookmarks
            else:
                # dialog = ynDialog(self, "Add to Bookmarks?", "Question")
                # dialog.connect('response', self.on_yndialog_response, 1, _item)
                #
                dialogMenu(self, 1, _item)
                
    # def on_yndialog_response(self, dialog, response_id, _type, _item):
        # global menu_bookmarks
        # # delete the bookmark
        # if _type == 0:
            # if response_id == Gtk.ResponseType.OK:
                # _content = None
                # try:
                    # menu_bookmarks.remove(_item)
                    # with open(_menu_favorites, "w") as _f:
                        # for el in menu_bookmarks:
                            # _f.write(el+"\n")
                    # # rebuild bookmarks
                    # self.populate_bookmarks_at_start()
                    # self.populate_category("Bookmarks")
                # except Exception as E:
                    # self.msg_simple("Error\n"+str(E))
            # #
            # dialog.destroy()
            # self._parent.MW = None
            # self.close()
        # # add the bookmark
        # elif _type == 1:
            # if response_id == Gtk.ResponseType.OK:
                # _content = None
                # try:
                    # with open(_menu_favorites, "a") as _f:
                        # _f.write(_item)
                        # _f.write("\n")
                    # menu_bookmarks.append(_item)
                    # # rebuild bookmarks
                    # self.populate_bookmarks_at_start()
                    # self.populate_category("Bookmarks")
                # except Exception as E:
                    # self.msg_simple("Error\n"+str(E))
            # dialog.destroy()
            # self._parent.MW = None
            # self.close()
        # # # TO DO
        # # # rebuild the menu
        # # elif _type == 2:
            # # if response_id == Gtk.ResponseType.OK:
                # # self.rebuild_menu()
            # # dialog.destroy()
            # # self._parent.MW = None
            # # self.close()
    
    def on_modify_menu(self, btn):
        if self._parent.menu_editor == "__internal__":
            menu_editor = os.path.join(_curr_dir, "appmenu", "appmenu6.py")
            try:
                subprocess.Popen(menu_editor, shell=True)
            except Exception as E:
                self.msg_simple(WBERROR+"\n"+str(E))
        else:
            if not shutil.which(self._parent.menu_editor):
                self.msg_simple(WBERROR+"\n"+WBERR3+"\n{}".format(self._parent.menu_editor))
                self.on_focus_out(None)
                return
            try:
                ret = self._parent._appExec.execProg2(self._parent.menu_editor)
                if ret != "success":
                    self.msg_simple("{}: {}".format(WBERROR, ret))
                # subprocess.Popen(self._parent.menu_editor, shell=True)
            except Exception as E:
                self.msg_simple(WBERROR+"\n"+str(E))
        self.on_focus_out(None)
    
    
    def on_service_btn(self, btn, _type):
        try:
            commandWin(self,_type)
        except:
            pass
    
    # at the first menu window opening
    def on_populate_menu(self):
        if the_menu == []:
            _f_populate_menu()
    
    def rebuild_menu(self):
        if self._parent.MW:
            self._parent.MW.close()
            self._parent.MW = None
        _f_populate_menu()
    
    # application searching by pressing enter in the search entry
    def on_search_return(self, widget, _text=None):
        _text = self.searchentry.get_text().lower()
        self.on_on_searching(_text)
        
    # application live searching in the search entry
    def on_search(self, widget, _text=None):
        # wheather not live searching
        if self._parent.menu_live_search < 3:
            if self.searchentry.get_text() == "":
                self.empty_iconview()
                self._btn_toggled = self.btn_bookmark
                self.populate_bookmarks()
                self._btn_toggled.set_active(True)
                return
            return
        _text = self.searchentry.get_text().lower()
        self.on_on_searching(_text)
    
    def on_on_searching(self, _text):
        _n_chars_search = max(3, self._parent.menu_live_search)
        if len(_text) == 0:
            self.empty_iconview()
            self._btn_toggled = self.btn_bookmark
            self.populate_bookmarks()
            self._btn_toggled.set_active(True)
            return
        if len(_text) < _n_chars_search:
            return
        elif len(_text) == _n_chars_search:
            # GLib.idle_add(self.empty_iconview)
            self.empty_iconview
        # else:
            if self._btn_toggled:
                self._btn_toggled.set_active(False)
                self._btn_toggled = None
            self.perform_searching(_text)
    
    def perform_searching(self, _text):
        # _cat = ["Development", "Game", "Education", "Graphics", "Multimedia", "Network", "Office", "Utility", "Settings", "System", "Other"]
        _list = []
        # [_el_name,_el_cat,_el_exec,_el_icon,_el_comment,_el_path,_el])
        for _el in the_menu:
            if _el[4]:
                if _text in _el[4].lower():
                    _list.append(_el[5])
                    continue
            if _el[0]:
                if _text in _el[0].lower():
                    if not _text in _list:
                        _list.append(_el[5])
                        continue
            if _el[2]:
                if _text in _el[2].lower():
                    if not _text in _list:
                        _list.append(_el[5])
                        continue
        if _list:
            self.f_on_pop_iv(_list)
    
    def f_on_pop_iv(self, _list):
        self.empty_iconview()
        for _item in _list:
            self.f_menu_item(_item)
        
    # populate the main categories at start
    def set_categories(self):
        self._btn_toggled = None
        #
        _cat = ["Bookmarks", "Development", "Game", "Education", "Graphics", "Multimedia", "Network", "Office", "Utility", "Settings", "System", "Other"]
        _cat_tooltip = [WBCAT1,WBCAT2,WBCAT3,WBCAT4,WBCAT5,WBCAT6,WBCAT7,WBCAT8,WBCAT9,WBCAT10,WBCAT11,WBCAT12]
        _icon = ["Bookmark.svg", "Development.svg", "Game.svg", "Education.svg", "Graphics.svg", "Multimedia.svg", "Network.svg", "Office.svg", "Utility.svg", "Settings.svg", "System.svg", "Other.svg",]
        for i,el in enumerate(_cat):
            _btn = Gtk.ToggleButton()
            _btn.set_can_focus(False)
            _btn.connect('clicked', self.on_toggle_toggled)
            _btn.set_name("mybutton")
            _btn.icat = el
            # _btn.set_tooltip_text(el)
            pix = GdkPixbuf.Pixbuf.new_from_file_at_size("icons"+"/"+_icon[i], self.BTN_ICON_SIZE, self.BTN_ICON_SIZE)
            _pb = Gdk.Texture.new_for_pixbuf(pix)
            _image = Gtk.Image.new_from_paintable(_pb)
            _image.set_pixel_size(self.BTN_ICON_SIZE)
            # _btn.set_child(_image)
            # not at top
            if self.menu_type != 0:
                btn_box = Gtk.Box.new(0,0)
                # label at right
                if self.menu_show_labels == 1:
                    btn_box.set_halign(Gtk.Align.START)
                    btn_box.append(_image)
                    btn_box.append(Gtk.Label(label=_cat_tooltip[i]))
                    _btn.set_child(btn_box)
                # label at left
                elif self.menu_show_labels == 2:
                    btn_box.set_halign(Gtk.Align.END)
                    btn_box.append(Gtk.Label(label=_cat_tooltip[i]))
                    btn_box.append(_image)
                    _btn.set_child(btn_box)
                # no label
                else:
                    _btn.set_child(_image)
                    _btn.set_tooltip_text(_cat_tooltip[i])
            elif self.menu_type == 0:
                _btn.set_child(_image)
                _btn.set_tooltip_text(_cat_tooltip[i])
            self.cbox.append(_btn)
            #
            if i == 0:
                _btn.set_active(True)
                self._btn_toggled = _btn
                self.btn_bookmark = _btn
                self.populate_bookmarks_at_start()
                self.populate_category(el)
    
    
    def on_toggle_toggled(self, btn, e=None):
        self.searchentry.set_text("")
        
        if btn == self._btn_toggled:
            btn.set_active(True)
            return
        
        # emptry the iconview
        self.empty_iconview()
        
        self.scrolledwindow.get_vadjustment().set_value(0)
        if self._btn_toggled:
            if btn == self._btn_toggled:
                if e:
                    if e.button == 1:
                        btn.clicked()
                    else:
                        btn.set_active(True)
                return
            else:
                self._btn_toggled.set_active(False)
                if e and e.button != 1:
                    btn.set_active(True)
        #
        self.populate_category(btn.icat)
        self._btn_toggled = btn
    
    def populate_bookmarks_at_start(self):
        global menu_bookmarks
        global menu_bookmarks_rebuild
        if menu_bookmarks_rebuild == 0:
            return
        menu_bookmarks_rebuild = 0
        _content = None
        try:
            with open(_menu_favorites, "r") as _f:
                _content = _f.readlines()
        except:
            _content = None
        if _content == None:
            return
        not_found = 0
        # menu_bookmarks = []
        for el in _content:
            if el == "\n" or el == "" or el == None:
                continue
            if not os.path.exists(el.strip("\n")):
                not_found +=1
                continue
            menu_bookmarks.append(el.strip("\n"))
        if not_found:
            try:
                _f = open(_menu_favorites, "w")
                for el in menu_bookmarks:
                    _f.write(el+"\n")
                _f.close()
            except Exception as E:
                self.msg_simple(WBERROR+"\n"+str(E))
    
    def populate_bookmarks(self):
        global menu_bookmarks
        for eel in menu_bookmarks:
            self.f_menu_item(eel)
    
    def on_drag_prepare(self, _ctrl, _x, _y):
        self.is_dragging = 1
        value = None
        _w = _ctrl.get_widget()
        if isinstance(_w, Gtk.Image):
            for el in self.list_elements:
                if _w in el:
                    value = el._path
                    break
        return Gdk.ContentProvider.new_for_value(value)
    
    def on_drag_begin(self, ctrl, _drag):
        icon = Gtk.WidgetPaintable.new(ctrl.get_widget())
        _xpad = max(0,int(ctrl.get_widget().get_width()-self.ICON_SIZE)/2)
        ctrl.set_icon(icon, 0+_xpad-4, -4)
    
    def f_menu_item(self, _item):
        try:
            _ap = Gio.DesktopAppInfo.new_from_filename(_item)
            _name = _ap.get_display_name()
            # executable
            _exec = _ap.get_executable()
            # comment
            _description = _ap.get_description() or None
            _path = _ap.get_filename()
            
            if not _name or not _exec or not _path:
                return
            
            _icon = _ap.get_icon()
            
            if _icon:
                if isinstance(_icon,Gio.ThemedIcon):
                    _icon = _icon.to_string()
                elif isinstance(_icon,Gio.FileIcon):
                    _icon = _icon.get_file().get_path()
            else:
                _icon = None
            
            pixbuf = None
            if _icon != None:
                _i = self._find_the_icon(_icon)
            if self.menu_item_type == 0:
                _b = Gtk.Box.new(1,0)
            else:
                _b = Gtk.Box.new(0,0)
            # list view - label at right
            if self.menu_item_type == 1 and self.menu_show_item_label == 0:
                _b.set_hexpand(True)
                _b.set_halign(Gtk.Align.START)
            # list view - label at left
            elif self.menu_item_type == 1 and self.menu_show_item_label == 1:
                _b.set_hexpand(True)
                _b.set_halign(Gtk.Align.END)
            # iconview none
            _b.set_tooltip_text(_description)
            _l = Gtk.Label(label=_name)
            _l.set_wrap(True)
            _l.set_wrap_mode(Pango.WrapMode.WORD_CHAR)
            _l.set_xalign(0.5)
            _l.set_justify(Gtk.Justification.CENTER)
            #
            if _i != None:
                drag_controller = Gtk.DragSource()
                drag_controller.connect('prepare', self.on_drag_prepare)
                drag_controller.connect('drag-begin', self.on_drag_begin)
                _i.add_controller(drag_controller)
            # list view - label at left - icon at right
            if self.menu_item_type == 1 and self.menu_show_item_label == 1:
                _b.append(_l)
                if _i != None:
                    _i.set_pixel_size(self.ICON_SIZE)
                    _b.append(_i)
            # list view - label at right - icon at left
            elif self.menu_item_type == 1 and self.menu_show_item_label == 0:
                if _i != None:
                    _i.set_pixel_size(self.ICON_SIZE)
                    _b.append(_i)
                _b.append(_l)
            # icon view
            else:
                if _i != None:
                    _i.set_pixel_size(self.ICON_SIZE)
                    _b.append(_i)
                _b.append(_l)
            _b._description = _description
            _b._exec = _exec
            _b._path = _path
            _b._ap = _ap
            self.iconview.append(_b)
            self.list_elements.append(_b)
        except:
            return
        
    def populate_category(self, cat_name):
        self.on_populate_category_main(cat_name)
    
    def on_populate_category_main(self, cat_name):
        global menu_bookmarks
        if cat_name == "Bookmarks":
            for _item in menu_bookmarks:
                self.f_menu_item(_item)
            return
        # [_el_name,_el_cat,_el_exec,_el_icon,_el_comment,_el_path,_el])
        for el in the_menu:
            if el[1] == cat_name:
                _i = self._find_the_icon(el[3])
                if self.menu_item_type == 0:
                    _b = Gtk.Box.new(1,0)
                else:
                    _b = Gtk.Box.new(0,0)
                # list view - label at right
                if self.menu_item_type == 1 and self.menu_show_item_label == 0:
                    _b.set_hexpand(True)
                    _b.set_halign(Gtk.Align.START)
                # list view - label at left
                elif self.menu_item_type == 1 and self.menu_show_item_label == 1:
                    _b.set_hexpand(True)
                    _b.set_halign(Gtk.Align.END)
                # iconview none
                _l = Gtk.Label(label=el[0])
                _l.set_wrap(True)
                _l.set_wrap_mode(Pango.WrapMode.WORD_CHAR)
                _l.set_xalign(0.5)
                _l.set_justify(Gtk.Justification.CENTER)
                if _i != None:
                    self.isMenuDragging = 1
                    drag_controller = Gtk.DragSource()
                    drag_controller.connect('prepare', self.on_drag_prepare)
                    drag_controller.connect('drag-begin', self.on_drag_begin)
                    _i.add_controller(drag_controller)
                # list view - label at left - icon at right
                if self.menu_item_type == 1 and self.menu_show_item_label == 1:
                    _b.append(_l)
                    if _i != None:
                        _i.set_pixel_size(self.ICON_SIZE)
                        _b.append(_i)
                # list view - label at right - icon at left
                elif self.menu_item_type == 1 and self.menu_show_item_label == 0:
                    if _i != None:
                        _i.set_pixel_size(self.ICON_SIZE)
                        _b.append(_i)
                    _b.append(_l)
                # icon view
                else:
                    if _i != None:
                        _i.set_pixel_size(self.ICON_SIZE)
                        _b.append(_i)
                    _b.append(_l)
                #
                _b._description = el[4]
                _b._exec = el[3]
                _b._path = el[5]
                _b._ap = el[6]
                _b.set_tooltip_text(el[4])
                self.iconview.append(_b)
                self.list_elements.append(_b)
    
    def _find_the_icon(self,_icon):
        _i = None
        if _icon == None:
            try:
                pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(os.path.join(_curr_dir,"icons","Missed.svg"), self.ICON_SIZE, self.ICON_SIZE, True)
                _pb = Gdk.Texture.new_for_pixbuf(pixbuf)
                _i = Gtk.Image.new_from_paintable(_pb)
                return _i
            except:
                return None
        #
        try:
            if os.path.exists(_icon):
                pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(_icon, self.ICON_SIZE, self.ICON_SIZE, True)
                _pb = Gdk.Texture.new_for_pixbuf(pixbuf)
                _i = Gtk.Image.new_from_paintable(_pb)
        except:
            _i = None
        #
        if _i == None:
            try:
                texture = icon_theme.lookup_icon(_icon, None, self._parent._app_icon_size, 1, Gtk.TextDirection.NONE, Gtk.IconLookupFlags.FORCE_REGULAR)
                _i = Gtk.Image.new_from_paintable(texture)
            except:
                _i = None
        return _i
    
    # launch a program
    def on_iv_item_activated(self, iconview, widget):
        #
        # _b._description = _description
        # _b._exec = _exec
        # _b._path = _path
        # _b._ap = _ap
        #
        _b = widget.get_child()
        app_to_exec = _b._ap
        # internal method
        if self._parent.launch_mode == 0:
            os.chdir(_HOME)
            ret=app_to_exec.launch()
            os.chdir(_curr_dir)
        # xdg method
        if self._parent.launch_mode == 1:
            _app_desktop_file = app_to_exec.get_filename()
            entry = DesktopEntry.DesktopEntry(_app_desktop_file)
            fpath = ""
            tterm = ""
            execArgs = [" %f", " %F", " %u", " %U", " %d", " %D", " %n", " %N", " %k", " %v"]
            pexec_temp = entry.getExec()
            if pexec_temp:
                for aargs in execArgs:
                    if aargs in pexec_temp:
                        pexec_temp = pexec_temp.rstrip(aargs)
                # pexec = pexec_temp.split()[0]
                pexec = pexec_temp
                fpath = entry.getPath()
                tterm = entry.getTerminal()
                if pexec:
                    try:
                        # if fpath and tterm:
                        #     cmd = "chdir {} && {} {}".format(fpath, self._parent.menu_terminal, pexec)
                        # elif fpath and not tterm:
                        #     cmd = "chdir {} && }".format(fpath, pexec)
                        # elif tterm and not fpath:
                        #     cmd = "{} {}".format(self._parent.menu_terminal, pexec)
                        if tterm:
                            cmd = "chdir {} && {} {}".format(_HOME, self._parent.menu_terminal, pexec)
                        else:
                            cmd = "chdir {} && {}".format(_HOME, pexec)
                        #
                        Popen(cmd, shell=True)
                    except Exception as E:
                        self.msg_simple("{}: {}".format(WBERROR, str(E)))
        ############### olds
        # # dbus mode
        # elif self._parent.launch_mode == 1:
            # ret = self._parent._appExec.execProg(app_to_exec.get_filename())
            # if ret != "success":
                # self.msg_simple("{}: {}".format(WBERROR, ret))
        # # gtk-launch mode
        # elif self._parent.launch_mode == 2:
            # #
            # _app_desktop_file = app_to_exec.get_filename()
            # _cmd = _app_desktop_file.split("/")[-1].removesuffix(".desktop")
            # if not shutil.which("gtk-launch"):
                # self.msg_simple(WBTXT100)
                # ret = True
            # else:
                # _cmd2 = "gtk-launch {}".format(_cmd)
                # ret = GLib.spawn_command_line_async(_cmd2)
            # os.chdir(_curr_dir)
            # #
            # if ret == False:
                # _exec_name = _b._exec
                # self.msg_simple("{} {}".format(_exec_name, WBERR4))
        ############
        #
        self.on_focus_out(None)
    
    
    def sigtype_handler(self, sig, frame):
        if sig == signal.SIGINT or sig == signal.SIGTERM:
            self._parent._to_close()
    
    # only yes message dialog
    def msg_simple(self, mmessage):
        messagedialog2 = Gtk.MessageDialog(parent=self,
                              modal=True,
                              message_type=Gtk.MessageType.WARNING,
                              buttons=Gtk.ButtonsType.OK,
                              text=mmessage)
        messagedialog2.connect("response", self.dialog_response2)
        messagedialog2.set_visible(True)
    
    def dialog_response2(self, messagedialog2, response_id):
        if response_id == Gtk.ResponseType.OK:
            messagedialog2.destroy()
        elif response_id == Gtk.ResponseType.DELETE_EVENT:
            messagedialog2.destroy()
    
    def on_conf_btn(self, btn):
        pass
    
    def on_focus_out(self, event):
        # 
        if not self.is_visible():
            # self.event_controller.reset()
            return
        # disabled when bookmarks items are been reordered
        if self.is_dragging:
            return
        self.iconview.unselect_all()
        #
        if self._btn_toggled == self.btn_bookmark:
            self.set_visible(False)
            # self.event_controller.reset()
            return
        self.btn_bookmark.set_active(True)
        self.on_toggle_toggled(self.btn_bookmark, None)
        #
        self.set_visible(False)
        # self.event_controller.reset()
        
    # def on_show(self, widget):
        # pass

# bookmark - modify the menu - etc.
# class dialogMenu(Gtk.Window):
class dialogMenu(Adw.Dialog):
    def __init__(self, _parent, _type, _item):
        super().__init__()
        self._parent = _parent
        self._item = _item
        #
        # self.set_margin_start(4)
        # self.set_margin_end(4)
        # self.set_margin_top(4)
        # self.set_margin_bottom(4)
        
        # self.set_name("commandwin")
        # self.set_transient_for(self._parent._parent)
        # self.set_modal(True)
        # self.set_decorated(False)
        
        self._type = _type
        self.main_box = Gtk.Box.new(1,0)
        self.set_child(self.main_box)
        
        self.main_box.set_margin_start(4)
        self.main_box.set_margin_end(4)
        self.main_box.set_margin_top(4)
        self.main_box.set_margin_bottom(4)
        
        # lbl = Gtk.Label(label="")
        
        btn_box = Gtk.Box.new(1,0)
        self.main_box.append(btn_box)
        
        if self._type == 1:
            btn_bookmark = Gtk.Button(label=WBTXT1)
            btn_box.append(btn_bookmark)
            btn_bookmark.connect("clicked", self.add_to_bookmark)
            
            if self._parent._parent.menu_editor:
                btn_menu = Gtk.Button(label=WBTXT2)
                btn_box.append(btn_menu)
                btn_menu.connect("clicked", self.modify_menu)
        
        elif self._type == 2:
            btn_bookmark = Gtk.Button(label=WBTXT3)
            btn_box.append(btn_bookmark)
            btn_bookmark.connect("clicked", self.remove_from_bookmark)
            
            if self._parent._parent.menu_editor:
                btn_menu = Gtk.Button(label=WBTXT2)
                btn_box.append(btn_menu)
                btn_menu.connect("clicked", self.modify_menu)
        
        # btn_rebuild_menu = Gtk.Button(label="Rebuild the menu")
        # btn_box.append(btn_rebuild_menu)
        # btn_rebuild_menu.connect("clicked", self.rebuild_menu)
        
        btn_close = Gtk.Button(label=WBCLOSE)
        btn_box.append(btn_close)
        btn_close.connect("clicked", lambda w: self.close())
        
        # self.set_visible(True)
        self.present(self._parent._parent)
    
    # def rebuild_menu(self, w):
        # self._parent.rebuild_menu()
        # self._parent.set_categories()
    
    def add_to_bookmark(self, btn):
        try:
            with open(_menu_favorites, "a") as _f:
                _f.write(self._item)
                _f.write("\n")
            global menu_bookmarks
            menu_bookmarks.append(self._item)
            # self._parent.bookmarks.append(self._item)
            # rebuild bookmarks
            # self._parent.populate_bookmarks_at_start()
            # self._parent.populate_category("Bookmarks")
        except Exception as E:
            self._parent.msg_simple(WBERROR+"\n"+str(E))
        self._parent._parent.MW = None
        self.close()
        
    def modify_menu(self, btn):
        if self._parent._parent.menu_editor == "__internal__":
            prog = os.path.join(_curr_dir, "appmenu", "appmenu6.py")
        else:
            prog = self._parent._parent.menu_editor
        try:
            Popen([prog, self._item])
        except Exception as E:
            self._parent.msg_simple(WBERROR+"\n"+str(E))
        self.close()
    
    def remove_from_bookmark(self, btn):
        try:
            global menu_bookmarks
            menu_bookmarks.remove(self._item)
            # self._parent.bookmarks.remove(self._item)
            with open(_menu_favorites, "w") as _f:
                # for el in self._parent.bookmarks:
                for el in menu_bookmarks:
                    _f.write(el+"\n")
            # rebuild bookmarks
            # self._parent.populate_bookmarks_at_start()
            # self._parent.populate_category("Bookmarks")
        except Exception as E:
            self._parent.msg_simple(WBERROR+"\n"+str(E))
        #
        self._parent._parent.MW = None
        self.close()
    

# class ynDialog(Gtk.Dialog):
    # def __init__(self, parent, _title1, _type):
        # super().__init__(title=_type, transient_for=parent)
        # 
        # self.add_buttons(WBOK1, Gtk.ResponseType.OK, WBCANCEL1, Gtk.ResponseType.CANCEL)
        # self.set_name(WBINFO)
        # # self.set_default_size(150, 100)
        # label = Gtk.Label(label=_title1)
        # box = self.get_child()
        # box.append(label)
        # self.set_visible(True)

# class infoDialog(Gtk.Dialog):
    # def __init__(self, parent, _title1, _type):
        # super().__init__(title=_type, transient_for=parent)
        # 
        # self.add_buttons(WBCLOSE, Gtk.ResponseType.OK)
        # self.set_name(WBINFO)
        # # self.set_default_size(150, 100)
        # label = Gtk.Label(label=_title1)
        # box = self.get_child()
        # box.append(label)
        # self.set_visible(True)

class _object(GObject.Object):
    name = GObject.Property(type=str)
    def __init__(self, name):
        super().__init__()
        self.name = name

class clipboardWin(Gtk.Window):
    def __init__(self, parent):
        super().__init__()
        global CLIP_STORAGE
        if is_wayland:
            # CLIP_STORAGE = {}
            on_load_clips()
        
        self._parent = parent
        
        self.wwidth = self._parent.clip_width
        self.wheight = self._parent.clip_height
        
        self.set_transient_for(self._parent)
        # self.set_modal(True)
        self.set_decorated(False)
        
        _win_pos = self._parent.win_position
        
        # 0 left - 1 right
        self._position = 1
        
        GtkLayerShell.init_for_window(self)
        GtkLayerShell.set_namespace(self, "clipboardwin")
        if self._position == 0:
            GtkLayerShell.set_margin(self, GtkLayerShell.Edge.LEFT, 10)
        elif self._position == 1:
            GtkLayerShell.set_margin(self, GtkLayerShell.Edge.RIGHT, 10)
        
        if _win_pos == 1:
            GtkLayerShell.set_margin(self, GtkLayerShell.Edge.BOTTOM, 10)
            GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.BOTTOM, 1)
            GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.RIGHT, 1)
        else:
            GtkLayerShell.set_margin(self, GtkLayerShell.Edge.TOP, 10)
            GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.TOP, 1)
            GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.RIGHT, 1)
        
        GtkLayerShell.set_layer(self, GtkLayerShell.Layer.OVERLAY)
        GtkLayerShell.set_keyboard_mode(self, GtkLayerShell.KeyboardMode.ON_DEMAND)
        
        self.event_controller = Gtk.EventControllerFocus.new()
        self.event_controller.connect('leave', self.on_focus_out)
        self.add_controller(self.event_controller)
        
        self.set_size_request(self.wwidth, self.wheight)
        self.main_box = Gtk.Box.new(1,0)
        self.set_child(self.main_box)
        
        self.main_box.set_margin_start(_pad)
        self.main_box.set_margin_end(_pad)
        
        scroll_win = Gtk.ScrolledWindow.new()
        scroll_win.set_vexpand(True)
        self.main_box.append(scroll_win)
        scroll_win.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)

        self.list_box = Gtk.ListBox.new()
        self.list_box.set_activate_on_single_click(True)
        self.list_box.connect('row-activated', self.on_list_box)
        scroll_win.set_child(self.list_box)
        
        # self.self_style_context = self.get_style_context()
        # self.self_style_context.add_class("clipboardwin")
        self.set_name("clipboardwin")
        
        self.list_box_items = []
        self.populate_clips()
        
        donotdisturb_btn = Gtk.ToggleButton(label=WBTXT103)
        donotdisturb_btn.set_active(self._parent.clip_do_not_track)
        donotdisturb_btn.connect("clicked",self.on_donotdisturb)
        self.main_box.append(donotdisturb_btn)
        
        empty_btn = Gtk.Button(label=WBTXT4)
        empty_btn.connect('clicked', self.on_empty_btn)
        self.main_box.append(empty_btn)
        
        self.connect("close-request", self.on_menu_close)
        
        self.set_visible(True)
    
    def on_menu_close(self, w):
        if self._parent.CW:
            self._parent.CW.close()
            self._parent.CW = None
    
    def on_donotdisturb(self, btn):
        btn.set_active(btn.get_active())
        self._parent.onclip_do_not_disturb(btn.get_active())
        
    def on_empty_btn(self, btn):
        global CLIP_STORAGE
        CLIP_STORAGE = {}
        for el in self.list_box_items:
            self.list_box.remove(el)
        _ll= os.listdir(self._parent.clips_path)
        for el in _ll:
            try:
                os.remove(os.path.join(self._parent.clips_path,el))
            except:
                pass
    
    def populate_clips(self):
        # for el in self.list_box_items:
            # self.list_box.remove(el)
        # self.list_box_items = []
        if CLIP_STORAGE:
            for _clip,_ctext in CLIP_STORAGE.items():
                __row = Gtk.ListBoxRow()
                __row.set_name("cliprow")
                __row.iid = _clip
                _tmp_box = Gtk.Box.new(0,0)
                __row.set_child(_tmp_box)
                _tmp_lbl = Gtk.Label(label=_ctext.decode().replace("\n"," ").lstrip(" "))
                _tmp_lbl.set_xalign(0)
                _tmp_lbl.set_hexpand(True)
                if is_x11:
                    _PREV = ""
                    if len(_ctext.decode()) > CLIP_CHAR_PREVIEW:
                        _PREV = _ctext.decode()[0:CLIP_CHAR_PREVIEW]+"..."
                    else:
                        _PREV = _ctext.decode()
                    _tmp_lbl.set_tooltip_text(_PREV)
                elif is_wayland:
                    _PREV = ""
                    if len(_ctext.decode()) > CLIP_CHAR_PREVIEW:
                        _PREV = _ctext.decode()[0:CLIP_CHAR_PREVIEW]+"..."
                    else:
                        _PREV = _ctext.decode()
                    _tmp_lbl.set_tooltip_text(_PREV)
                _tmp_lbl.set_ellipsize(Pango.EllipsizeMode.END)
                _tmp_box.append(_tmp_lbl)
                _tmp_btn = Gtk.Button()
                try:
                    _pb = icon_theme.lookup_icon("gtk-delete", None, 24, 1, Gtk.TextDirection.NONE, Gtk.IconLookupFlags.FORCE_REGULAR)
                    _tmp_btn.set_child(Gtk.Image.new_from_paintable(_pb))
                except:
                    _tmp_btn.set_label("X")
                _tmp_btn.iid = _clip
                _tmp_btn.connect('clicked', self.on_tmp_btn, __row)
                _tmp_box.append(_tmp_btn)
                self.list_box.insert(__row, 0)
                self.list_box_items.append(__row)
    
    # remove the clip
    def on_tmp_btn(self, btn, __row):
        _clip = btn.iid
        if _clip in CLIP_STORAGE:
            del CLIP_STORAGE[_clip]
        ii = __row.get_index()
        try:
            os.remove(os.path.join(self._parent.clips_path, _clip))
            self.list_box.remove(__row)
            if __row in self.list_box_items:
                self.list_box_items.remove(__row)
        except:
            pass
    
    def on_list_box(self, _lb, _row):
        try:
            _clip = _row.iid
            _text = None
            with open(os.path.join(self._parent.clips_path,str(_clip)), "r") as _f:
                _text = "".join(_f.readlines())
            # remove the selected clip
            if _clip in CLIP_STORAGE:
                del CLIP_STORAGE[_clip]
            if _row in self.list_box_items:
                self.list_box_items.remove(_row)
            try:
                _clip_file = os.path.join(_curr_dir, "clips", _clip)
                if os.path.exists(_clip_file):
                    os.remove(_clip_file)
                if USE_INTERNAL_CLIPBOARD == 0:
                    # clipboard.set_text(_text, -1)
                    #
                    # subprocess.Popen("wl-copy --clear",shell=True)
                    # # subprocess.Popen(f"wl-copy {_text}",shell=True)
                    # removes " and ' from the text to copy
                    cmd = 'wl-copy -- "{}"'.format(_text)
                    subprocess.Popen(cmd,shell=True)
                    # args = shlex.split(cmd)
                    # subprocess.Popen(args)
                    # subprocess.Popen('wl-copy -- "{}"'.format(_text),shell=True)
                    # subprocess.Popen("echo '{}' | wl-copy -t text".format(_text),shell=True)
                elif USE_INTERNAL_CLIPBOARD == 1:
                    self._clipboard = Gdk.Display.get_default().get_clipboard()
                    self._clipboard.set(_text)
            except:
                pass
            if self._parent.CW:
                self._parent.CW = None
            self.close()
        except:
            pass
    
    def on_focus_out(self, event):
        if self._parent.CW:
            self._parent.CW = None
        self.close()
        
    # def on_show(self, widget):
        # pass

class otherWin(Gtk.Window):
    def __init__(self, parent):
        super().__init__()
        
        self._parent = parent
        
        self.set_transient_for(self._parent)
        # self.set_modal(True)
        self.set_decorated(False)
        
        _win_pos = self._parent.win_position
        
        GtkLayerShell.init_for_window(self)
        GtkLayerShell.set_namespace(self, "servicewin")
        
        if _win_pos == 1:
            GtkLayerShell.set_margin(self, GtkLayerShell.Edge.BOTTOM, 10)
            GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.BOTTOM, 1)
            if self._parent.menu_win_position == 0:
                GtkLayerShell.set_margin(self, GtkLayerShell.Edge.RIGHT, 10)
                GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.RIGHT, 1)
            elif self._parent.menu_win_position == 1:
                GtkLayerShell.set_margin(self, GtkLayerShell.Edge.LEFT, 10)
                GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.LEFT, 1)
        else:
            GtkLayerShell.set_margin(self, GtkLayerShell.Edge.TOP, 10)
            GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.TOP, 1)
            if self._parent.menu_win_position == 0:
                GtkLayerShell.set_margin(self, GtkLayerShell.Edge.RIGHT, 10)
                GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.RIGHT, 1)
            elif self._parent.menu_win_position == 1:
                GtkLayerShell.set_margin(self, GtkLayerShell.Edge.LEFT, 10)
                GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.LEFT, 1)
        
        GtkLayerShell.set_layer(self, GtkLayerShell.Layer.OVERLAY)
        GtkLayerShell.set_keyboard_mode(self, GtkLayerShell.KeyboardMode.ON_DEMAND)
        
        # self.connect('show', self.on_show)
        
        self.event_controller = Gtk.EventControllerFocus.new()
        self.event_controller.connect('leave', self.on_focus_out)
        self.add_controller(self.event_controller)
        
        self.set_size_request(self._parent.service_width, self._parent.service_height)
        
        # self.self_style_context = self.get_style_context()
        # self.self_style_context.add_class("servicewin")
        self.set_name("servicewin")
        
        self.main_box = Gtk.Box.new(orientation=Gtk.Orientation.VERTICAL,spacing=0)
        self.main_box.set_margin_start(_pad)
        self.main_box.set_margin_end(_pad)
        self.main_box.set_margin_top(_pad)
        self.set_child(self.main_box)
        
        
        self._stack = Gtk.Stack()
        _stack_vbox1 = Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=0)
        self._stack.add_titled(_stack_vbox1,"Calendar",WBCALENDAR)
        
        _stack_vbox2 = Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=0)
        # _stack_vbox2.set_homogeneous(True)
        self._stack.add_titled(_stack_vbox2,"Notifications",WBNOTIFICATIONS)
        
        # _stack_vbox3 = Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=0)
        # self._stack.add_titled(_stack_vbox3,"Notes",WBNOTES)
        
        self._stacksw = Gtk.StackSwitcher()
        self._stacksw.set_stack(self._stack)
        
        self.main_box.append(self._stacksw)
        self.main_box.append(self._stack)
        
        # Calendar
        self._calendar = Gtk.Calendar()
        # self._calendar.connect('day-selected',self.on_selected_day)
        # self._calendar.connect('day-selected-double-click',self.on_activated_day)
        # self._calendar.mark_day(30)
        # self._calendar.props.show_details = True
        # self._calendar.set_detail_func(self.on_cal_events, None)
        # _stack_vbox1.pack_start(self._calendar, True, True, 0)
        _stack_vbox1.append(self._calendar)
        
        ## NOTIFICATIONS
        self.list_box = Gtk.ListBox()
        self.list_box.set_name("notlist")
        self.list_box.set_vexpand(True)
        self.list_box.set_selection_mode(Gtk.SelectionMode.NONE)
        # self.list_box.set_selection_mode(Gtk.SelectionMode.SINGLE)
        # self.list_box.connect('row-activated', self.on_row_activated)
        _scrolledwin0 = Gtk.ScrolledWindow()
        _scrolledwin0.set_overlay_scrolling(True)
        _scrolledwin0.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        _stack_vbox2.append(_scrolledwin0)
        _scrolledwin0.set_child(self.list_box)
        # # separator
        # separator = Gtk.Separator()
        # separator.set_orientation(Gtk.Orientation.HORIZONTAL)
        # self.main_box.append(separator)
        # # body
        # _scrolledwin = Gtk.ScrolledWindow()
        # _scrolledwin.set_overlay_scrolling(True)
        # _scrolledwin.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        # _stack_vbox2.append(_scrolledwin)
        # self.body_lbl = Gtk.Label()
        # self.body_lbl.set_use_markup(True)
        # self.body_lbl.set_markup(" ")
        # self.body_lbl.set_selectable(True)
        # self.body_lbl.connect("activate-link", self.on_link_activate)
        # self.body_lbl.set_xalign(0)
        # self.body_lbl.set_wrap(True)
        # self.body_lbl.set_wrap_mode(Pango.WrapMode.WORD_CHAR)
        # _scrolledwin.set_size_request(-1,max(int(self._parent.service_height/2),150))
        # _scrolledwin.set_child(self.body_lbl)
        
        # _clip_dir = os.path.join(_curr_dir,"mynots")
        # _not_list = sorted(os.listdir(_clip_dir), reverse=True)
        
        # self._my_nots = {}
        
        # for el in _not_list:
        # LIST_NOTIFICATIONS: [folder_name, {_app,_summ,_body}]
        for ell in LIST_NOTIFICATIONS:
            el = ell[0]
            row = Gtk.ListBoxRow()
            row.set_name("notrow")
            #
            vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
            hbox = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
            vbox.append(hbox)
            row.set_child(vbox)
            #
            # hbox = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=2)
            # row.set_child(hbox)
            
            # folder name of each notification stored
            row.iid = el
            
            _image_path = os.path.join(_clip_dir,el,"image.png")
            if not os.path.exists(_image_path):
                _image_path = os.path.join(_curr_dir,"icons","wicon.png")
            
            if os.path.exists(_image_path):
                _pix = GdkPixbuf.Pixbuf.new_from_file_at_scale(_image_path,self._parent.not_icon_size2,self._parent.not_icon_size2,True)
                _pb = Gdk.Texture.new_for_pixbuf(_pix)
                #
                if self._parent.not_rounded_img:
                    _snapshot = Gtk.Snapshot.new()
                    #
                    _r = Graphene.Rect.alloc()
                    _r.init(0,0,self._parent.not_icon_size2,self._parent.not_icon_size2)
                    #
                    _rr = Gsk.RoundedRect()
                    _rr.init_from_rect(_r, ((self._parent.not_icon_size2*self._parent.not_icon_roundeness)/2))
                    _rr.normalize()
                    #
                    _snapshot.push_rounded_clip(_rr)
                    _snapshot.append_texture(_pb, _r)
                    _snapshot.pop()
                    #
                    _rs = Graphene.Size()
                    _rs.init(self._parent.not_icon_size2,self._parent.not_icon_size2)
                    _pb = _snapshot.to_paintable(_rs)
                #
                _img = Gtk.Image.new_from_paintable(_pb)
                _img.set_pixel_size(self._parent.not_icon_size2)
                hbox.append(_img)
            
            _datetime = datetime.datetime.fromtimestamp(int(el))
            if self._parent.time_format == 0:
                _datetime2 = _datetime.strftime('%d %B %Y %H:%M:%S')
            else:
                _am_pm = ""
                try:
                    ____what = int(_datetime.strftime('%H'))
                    if self._parent.time_format == 1:
                        if 11 < ____what < 24:
                            _am_pm = " pm"
                        else:
                            _am_pm = " am"
                    elif self._parent.time_format == 2:
                        if ____what > 12:
                            _am_pm = " pm"
                        else:
                            _am_pm = " am"
                except:
                    _am_pm = ""
                _datetime2 = _datetime.strftime('%B %d %Y %I:%M:%S')+_am_pm
            
            # _not_text = ""
            # with open(os.path.join(_clip_dir,el,"notification"),"r") as _f:
                # _not_text = _f.read()
            
            # (_app,_summ,_body) = _not_text.split("\n\n\n@\n\n\n")
            #
            _app = ell[1]["_app"]
            _summ = ell[1]["_summ"]
            _body = ell[1]["_body"]
            # self._my_nots[el] = _body.encode()
            
            _summ_lbl = Gtk.Label()
            _summ_lbl.set_single_line_mode(False)
            _summ_lbl.set_wrap(True)
            _summ_lbl.set_wrap_mode(Pango.WrapMode.WORD_CHAR)
            _summ_lbl.set_use_markup(True)
            _summ_lbl.set_markup(_datetime2+"\n"+"<i>"+_app+"</i>"+"\n"+f"<b>{_summ}</b>")
            _summ_lbl.set_xalign(0)
            _summ_lbl.set_hexpand(True)
            hbox.append(_summ_lbl)
            
            _remove_btn = Gtk.Button()
            try:
                _pb = icon_theme.lookup_icon("remove",["edit-delete","gtk-delete","editdelete"], 24, 1, Gtk.TextDirection.NONE, Gtk.IconLookupFlags.FORCE_REGULAR)
                _remove_btn.set_child(Gtk.Image.new_from_paintable(_pb))
            except:
                _remove_btn.set_label("X")
            
            _remove_btn.connect('clicked', self.on_remove_btn, el, row)
            hbox.append(_remove_btn)
            
            ###########
            
            # body
            if _body != "":
                #
                _expander = Gtk.Expander.new(label=None)
                vbox.append(_expander)
                # _scrolledwin = Gtk.ScrolledWindow()
                # _scrolledwin.set_overlay_scrolling(True)
                # _scrolledwin.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
                # _stack_vbox2.append(_scrolledwin)
                body_lbl = Gtk.Label()
                body_lbl.set_use_markup(True)
                # body_lbl.set_markup(" ")
                body_lbl.set_selectable(True)
                body_lbl.connect("activate-link", self.on_link_activate)
                body_lbl.set_xalign(0)
                body_lbl.set_wrap(True)
                body_lbl.set_wrap_mode(Pango.WrapMode.WORD_CHAR)
                body_lbl.set_markup(_body)
                body_lbl.set_tooltip_text(body_lbl.get_current_uri())
                # self.self_style_context = body_lbl.get_style_context()
                # self.self_style_context.add_class("mynotbodylbl")
                body_lbl.set_name("mynotbodylbl")
                
                # _scrolledwin.set_size_request(-1,max(int(self._parent.service_height/2),150))
                # _scrolledwin.set_child(body_lbl)
                # _scrolledwin.set_hexpand(True)
                # _expander.set_child(_scrolledwin)
                #
                _expander.set_child(body_lbl)
            
            ###########
            self.list_box.append(row)
        
        # ## STICKY NOTES
        # self.path_notes = os.path.join(_curr_dir,"notes")
        # self.add_note = Gtk.Button(label=WBNOTENEW)
        # self.add_note.connect('clicked', self.on_add_note)
        # _stack_vbox3.append(self.add_note)
        # 
        # self.show_hide_notes = Gtk.Button(label=WBNOTESHOWHIDE)
        # self.show_hide_notes.connect('clicked', self.on_show_hide_notes)
        # _stack_vbox3.append(self.show_hide_notes)
        
        ##############
        
        # self.timer_btn = Gtk.Button.new()
        # if self._parent._is_timer_set == 0:
            # self.timer_btn.set_label("Set a timer")
        # elif self._parent._is_timer_set == 1:
            # self.timer_btn.set_label("Timer setted")
        # self.timer_btn.set_relief(Gtk.ReliefStyle.NONE)
        # self.timer_btn.connect('clicked', self.on_timer_btn)
        # self.main_box.pack_start(self.timer_btn,False,True,4)
        
        separator = Gtk.Separator() # was disabled
        separator.set_orientation(Gtk.Orientation.HORIZONTAL)
        self.main_box.append(separator)
        
        self.btn_box = Gtk.Box.new(0,0)
        self.btn_box.set_margin_bottom(_pad)
        self.main_box.append(self.btn_box)
        
        conf_btn = Gtk.Button(label=WBCONFIGURATOR)
        conf_btn.set_hexpand(True)
        conf_btn.connect('clicked', self.on_conf_btn)
        self.btn_box.append(conf_btn)
        
        self.dnd_btn = Gtk.Button(label=WBDONOTDISTURB)
        _dnd_file = os.path.join(_curr_dir,"do_not_disturb_mode")
        if os.path.exists(_dnd_file):
            self.dnd_btn.set_label(WBDONOTDISTURB1)
        self.dnd_btn.connect('clicked', self.on_dnd_btn)
        self.btn_box.append(self.dnd_btn)
        
        exit_btn = Gtk.Button(label=WBEXIT)
        exit_btn.connect('clicked', self.on_exit_btn)
        self.btn_box.append(exit_btn)
        
        self.connect("close-request", self.on_menu_close)
        
        self.set_visible(True)
        
        self._stack.connect("notify::visible-child", self._stack_child_changed)
        
    # the tab notification has been activated
    def _stack_child_changed(self, stack, pspec):
        _name = stack.get_visible_child_name()
        if _name == "Notifications":
            self._parent.to_show_alert_img = 0
            self._parent.not_to_read = 0
            self._parent.not_alert_img.set_visible(False)
        
    def on_menu_close(self, w):
        if self._parent.OW:
            self._parent.OW.close()
            self._parent.OW = None
    
    def on_add_note(self, btn):
        if self._parent.OW:
            self._parent.OW.close()
            self._parent.OW = None
        
        time_now = str(int(time.time()))
        while os.path.exists(os.path.join(self.path_notes, time_now)):
            sleep(0.1)
            time_now = str(int(time.time()))
            i += 1
            if i == 10:
                break
            return
        
        # for el in self._parent.list_notes:
            # el.set_visible(True)
        
        _notedialog = noteDialog(self._parent, "", time_now)
        _notedialog.set_visible(True)
    
    def on_show_hide_notes(self, btn):
        for el in self._parent.list_notes:
            if el.get_property("visible"):
                el.set_visible(False)
            elif not el.get_property("visible"):
                el.set_visible(True)
        
    def on_remove_btn(self, btn, el, row):
        global LIST_NOTIFICATIONS
        try:
            _path = os.path.join(_curr_dir,"mynots",el)
            shutil.rmtree(_path)
            # del self._my_nots[el]
            for ell in LIST_NOTIFICATIONS[:]:
                if ell[0] == el:
                    LIST_NOTIFICATIONS.remove(ell)
                    break
            _selected_row = self.list_box.get_selected_row()
            self.list_box.remove(row)
            if _selected_row == row:
                self.body_lbl.set_markup(" ")
        except:
            pass
    
    def on_link_activate(self, lbl, _url):
        if _url:
            _ul = Gtk.UriLauncher.new(_url)
            _ul.launch(None,None,None,None)
            return True
    
    # def on_row_activated(self, box, row):
        # try:
            # # _body = self._my_nots[row.iid].decode()
            # for ell in LIST_NOTIFICATIONS:
                # if ell[0] == row.iid:
                    # _body = ell[1]["_body"]
            # self.body_lbl.set_markup(" ")
            # self.body_lbl.set_markup(_body)
        # except:
            # pass
    
    # def on_timer_btn(self, btn):
        # if self._parent._is_timer_set == 1:
            # self.timer_btn.set_label("Set a timer")
            # self._parent._is_timer_set = 0
            # try:
                # GLib.source_remove(self._parent.timer_id)
            # except:
                # pass
            # return
        # 
        # _value = 1
        # if self._parent.OW:
            # _this = self._parent.OW
            # self._parent.OW = None
            # _this.destroy()
        # self._parent.on_set_timer(_value)
    
    def on_conf_btn(self, btn):
        if self._parent.OW:
            _this = self._parent.OW
            self._parent.OW = None
            _this.destroy()
        self._parent.on_button_conf_clicked(btn)
    
    # do not disturb button - notifications
    def on_dnd_btn(self, btn):
        if self._parent.not_do_not_disturb == 0:
            self._parent.not_do_not_disturb = 1
            if self._parent.not_alert_img.is_visible():
                self._parent.to_show_alert_img = 1
                self._parent.not_alert_img.set_visible(False)
            self._parent.not_disabled_img.set_visible(True)
            _dnd_file = os.path.join(_curr_dir,"do_not_disturb_mode")
            # if not os.path.exists(_dnd_file):
            try:
                _f =  open(_dnd_file,"w")
                _f.close()
                self.dnd_btn.set_label(WBDONOTDISTURB1)
            except:
                pass
        else:
            self._parent.not_do_not_disturb = 0
            self._parent.not_disabled_img.set_visible(False)
            if self._parent.to_show_alert_img == 1:
                self._parent.to_show_alert_img = 0
                self._parent.not_alert_img.set_visible(True)
            try:
                _dnd_file = os.path.join(_curr_dir,"do_not_disturb_mode")
                os.remove(_dnd_file)
                self.dnd_btn.set_label(WBDONOTDISTURB)
            except:
                pass
    
    def on_exit_btn(self, btn):
        commandWin(self, "exit")
    
    def on_selected_day(self, _calendar):
        pass
    
    def on_activated_day(self, _calendar):
        pass
    
    def on_cal_events(self, _cal, _y,_m,_d, data):
        if _y == 2024 and _m == 10 and _d == 29:
            return "10.15"
    
    def on_focus_out(self, event):
        # self.close()
        if self._parent.OW:
            self._parent.OW.close()
            self._parent.OW = None
        # self.close()
        
    # def on_show(self, widget):
        # pass

class noteDialog(Gtk.Window):
    def __init__(self, _parent, _text, _id):
        super().__init__()
        
        self._parent = _parent
        self._text = _text
        self._id = _id
        self.path_notes = os.path.join(_curr_dir,"notes")
        
        self.set_title(WBNOTE)
        self.set_decorated(False)
        # self.set_transient_for(self._parent)
        
        self.connect('destroy', self.delete_event)
        self.connect('close-request', self.delete_event)
        
        # self.self_style_context = self.get_style_context()
        # self.self_style_context.add_class("notewin")
        self.set_name("notewin")
        
        self.set_size_request(int(self._parent.note_size)+50, int(self._parent.note_size))
        
        box = Gtk.Box.new(orientation=Gtk.Orientation.VERTICAL,spacing=0)
        self.set_child(box)
        
        _scrolledwin = Gtk.ScrolledWindow()
        _scrolledwin.set_overlay_scrolling(True)
        _scrolledwin.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        _scrolledwin.set_hexpand(True)
        _scrolledwin.set_vexpand(True)
        box.append(_scrolledwin)
        
        self.text_view = Gtk.TextView()
        self.text_view.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        _scrolledwin.set_child(self.text_view)
        
        # button box
        btn_box = Gtk.Box.new(orientation=Gtk.Orientation.HORIZONTAL,spacing=0)
        box.append(btn_box)
        
        delete_btn = Gtk.Button(label=WBDELETE)
        # delete_btn.set_hexpand(True)
        delete_btn.connect('clicked', self.on_delete)
        btn_box.append(delete_btn)
        
        # accept_btn = Gtk.Button(label=WBACCEPT)
        accept_btn = Gtk.Button(label=WBCLOSE)
        accept_btn.set_hexpand(True)
        accept_btn.connect('clicked', self.on_accept)
        btn_box.append(accept_btn)
        
        # close_btn = Gtk.Button(label=WBCLOSE)
        # box.append(close_btn)
        # close_btn.connect("clicked", lambda x: self.close())
        
        self.text_buffer = self.text_view.get_buffer()
        self.text_buffer.set_text(_text)
        
        # self.connect('show', self.on_show)
        
        self.set_visible(False)
        
    # def on_show(self, widget):
        # self._surface = self.get_surface()
        # self.surface_id_connect = self._surface.connect("layout",self.on_surface)
    
    # def on_surface(self, _srf,ww,hh):
        # self.old_width = self.get_width()
        # self.old_height = self.get_height()
        # self._value = [self.old_width,self.old_height]
        # _srf.disconnect(self.surface_id_connect)
        # self.surface_id_connect = None
    
    def delete_event(self, widget=None, event=None):
        if self.get_textview_text() == "" or self.get_textview_text() == None:
            self.destroy()
        else:
            self.set_visible(False)
        
    def get_textview_text(self):
        text_view_text = self.text_buffer.get_text(self.text_buffer.get_start_iter(),self.text_buffer.get_end_iter(),False)
        return text_view_text
    
    def on_accept(self, btn=None):
        textview_text = self.get_textview_text()
        if textview_text == None or textview_text == "":
            self.close()
        else:
            try:
                with open(os.path.join(self.path_notes,self._id),"w") as ffile:
                    ffile.write(textview_text)
                if not self._id in self._parent.list_notes:
                    self._parent.list_notes.append(self)
            except:
                pass
            # only if original close button is disabled
            self.close()
    
    def on_delete(self, btn=None):
        if os.path.exists(os.path.join(self.path_notes,self._id)):
            try:
                os.remove(os.path.join(self.path_notes,self._id))
                self._parent.list_notes.remove(self)
            except:
                pass
        self.destroy()


# class timerDialog(Gtk.Dialog):
    # def __init__(self, parent):
        # super().__init__(title="Set a timer", transient_for=parent, flags=0)
        # self.add_buttons(
            # Gtk.STOCK_CANCEL, Gtk.ResponseType.CANCEL, Gtk.STOCK_OK, Gtk.ResponseType.OK
        # )
        # 
        # self._parent = parent
        # 
        # # self.self_style_context = self.get_style_context()
        # # self.self_style_context.add_class("timerwin")
        # self.set_name("timerwin")
        # 
        # self.set_default_size(100, 100)
        # box = self.get_child()
        # self.set_decorated(False)
        # 
        # for el in box.get_children()[0].get_children()[0].get_children():
            # if isinstance(el, Gtk.Button):
                # el.set_relief(Gtk.ReliefStyle.NONE)
        # 
        # _lbl = Gtk.Label(label=WBTXT104)
        # box.add(_lbl)
        # _spinbtn = Gtk.SpinButton.new_with_range(3,3000,1)
        # box.add(_spinbtn)
        # _spinbtn.connect('value-changed', self.on_spinbtn)
        # _spinbtn.set_input_purpose(Gtk.InputPurpose.DIGITS)
        # 
        # self.chk_sound = Gtk.CheckButton(label=WBTXT105)
        # self.chk_sound.set_active(True)
        # self.chk_sound.connect('toggled', self.on_toggle_toggled, "sound")
        # box.add(self.chk_sound)
        # 
        # self.chk_dialog = Gtk.CheckButton(label=WBTXT106)
        # self.chk_dialog.connect('toggled', self.on_toggle_toggled, "dialog")
        # box.add(self.chk_dialog)
        # # minutes - sound - dialog
        # self._values = [3,True,False]
        # 
        # self.show_all()
        # 
    # def on_spinbtn(self, btn):
        # self._values[0] = btn.get_value_as_int()
        # 
    # def on_toggle_toggled(self, btn, _type):
        # if _type == "sound":
            # self._values[1] = btn.get_active()
        # elif _type == "dialog":
            # self._values[2] = btn.get_active()
        # if self._values[1] == False and self._values[2] == False:
            # self._values[2] = True
        

class DialogConfiguration(Gtk.Dialog):
    def __init__(self, parent):
        super().__init__(title=WBSETTINGS, transient_for=None)
        
        self.add_buttons(WBOK1, Gtk.ResponseType.OK, WBCANCEL1, Gtk.ResponseType.CANCEL)
        
        self._parent = parent
        
        self.set_default_size(100, 100)
        
        # self.self_style_context = self.get_style_context()
        # self.self_style_context.add_class("configuratorwin")
        self.set_name("configuratorwin")
        
        box = self.get_child()
        box.set_margin_top(_pad)
        box.set_margin_bottom(_pad)
        box.set_margin_start(_pad)
        box.set_margin_end(_pad)
        
        self.set_modal(True)
        self.set_transient_for(self._parent)
        self.set_decorated(False)
        
        self.connect('close-request', self.delete_event)
        self.connect('destroy', self.delete_event)
        
        self.notebook = Gtk.Notebook.new()
        self.notebook.set_show_border(True)
        box.append(self.notebook)
        
        self.page1_box = Gtk.Grid.new()
        self.page1_box.set_column_homogeneous(True)
        page1_label = Gtk.Label(label=WBPANEL)
        self.notebook.append_page(self.page1_box, page1_label)
        #
        self.page2_box = Gtk.Grid.new()
        
        self.page2_box.set_column_homogeneous(True)
        page2_label = Gtk.Label(label=WBMENU)
        self.notebook.append_page(self.page2_box, page2_label)
        #
        self.page3_box = Gtk.Grid.new()
        self.page3_box.set_column_homogeneous(True)
        page3_label = Gtk.Label(label=WBSERVICE)
        self.notebook.append_page(self.page3_box, page3_label)
        #
        if self._parent.clipboard_use and USE_CLIPBOARD:
            self.page4_box = Gtk.Grid.new()
            self.page4_box.set_column_homogeneous(True)
            page4_label = Gtk.Label(label=WBCLIPBOARD)
            self.notebook.append_page(self.page4_box, page4_label)
        #
        self.page5_box = Gtk.Grid.new()
        self.page5_box.set_column_homogeneous(True)
        page5_label = Gtk.Label(label=WBNOTIFICATIONS1)
        self.notebook.append_page(self.page5_box, page5_label)
        
        # other settings
        self.page6_box = Gtk.Grid.new()
        self.page6_box.set_column_homogeneous(True)
        page6_label = Gtk.Label(label=WBOTHERSETTINGS)
        self.notebook.append_page(self.page6_box, page6_label)
        
        ##### PANEL
        # width - pixels to substract
        width_lbl = Gtk.Label(label=WBTXT102)
        width_lbl.set_tooltip_text(WBTXT5)
        self.page1_box.attach(width_lbl,0,0,1,1)
        width_lbl.set_halign(1)
        width_spinbtn = Gtk.SpinButton.new_with_range(0,1000,1)
        width_spinbtn.set_value(self._parent.win_width)
        self.page1_box.attach_next_to(width_spinbtn,width_lbl,1,1,1)
        width_spinbtn.connect('value-changed', self.on_width_spinbtn)
        width_spinbtn.set_numeric(True)
        # height
        size_lbl = Gtk.Label(label=WBTXT6)
        size_lbl.set_tooltip_text(WBTXT7)
        self.page1_box.attach(size_lbl,0,1,1,1)
        size_lbl.set_halign(1)
        size_spinbtn = Gtk.SpinButton.new_with_range(10,300,1)
        size_spinbtn.set_value(self._parent.win_height)
        self.page1_box.attach_next_to(size_spinbtn,size_lbl,1,1,1)
        size_spinbtn.connect('value-changed', self.on_size_spinbtn)
        size_spinbtn.set_numeric(True)
        # # corners top
        # corner_lbl = Gtk.Label(label="Corners: top")
        # self.page1_box.attach(corner_lbl,0,2,1,1)
        # corner_lbl.set_halign(1)
        # corner_spinbtn = Gtk.SpinButton.new_with_range(0,60,1)
        # corner_spinbtn.set_value(self._parent._corner_top)
        # self.page1_box.attach_next_to(corner_spinbtn,corner_lbl,1,1,1)
        # corner_spinbtn.connect('value-changed', self.on_corner_spinbtn)
        # corner_spinbtn.set_numeric(True)
        # # corners bottom
        # corner_lbl2 = Gtk.Label(label="Corners: bottom")
        # self.page1_box.attach(corner_lbl2,0,3,1,1)
        # corner_lbl2.set_halign(1)
        # corner_spinbtn2 = Gtk.SpinButton.new_with_range(0,60,1)
        # corner_spinbtn2.set_value(self._parent._corner_bottom)
        # self.page1_box.attach_next_to(corner_spinbtn2,corner_lbl2,1,1,1)
        # corner_spinbtn2.connect('value-changed', self.on_corner_spinbtn2)
        # corner_spinbtn2.set_numeric(True)
        # position
        pos_lbl = Gtk.Label(label=WBTXT8)
        pos_lbl.set_tooltip_text(WBTXT9)
        self.page1_box.attach(pos_lbl,0,4,1,1)
        pos_lbl.set_halign(1)
        # pos_combo = Gtk.ComboBoxText.new()
        # pos_combo.append_text(WBTOP)
        # pos_combo.append_text(WBBOTTOM)
        # pos_combo.set_active(self._parent.win_position)
        pos_combo = Gtk.DropDown.new_from_strings([WBTOP,WBBOTTOM])
        pos_combo.set_selected(self._parent.win_position)
        self.page1_box.attach_next_to(pos_combo,pos_lbl,1,1,1)
        # pos_combo.connect('changed', self.on_pos_combo)
        pos_combo.connect("notify::selected-item", self.on_pos_combo)
        # clipboard
        if USE_CLIPBOARD:
            clip_lbl = Gtk.Label(label=WBCLIPBOARD1)
            clip_lbl.set_tooltip_text(WBTXT10)
            self.page1_box.attach(clip_lbl,0,5,1,1)
            clip_lbl.set_halign(1)
            # clip_sw = Gtk.Switch.new()
            # clip_sw = Gtk.ComboBoxText.new()
            # clip_sw.append_text(WBNO)
            # clip_sw.append_text(WBYES)
            # clip_sw.set_active(self._parent.clipboard_use)
            clip_sw = Gtk.DropDown.new_from_strings([WBNO,WBYES])
            clip_sw.set_selected(self._parent.clipboard_use)
            # clip_sw.set_halign(1)
            # clip_sw.connect('notify::active', self.on_switch, "clipboard")
            # clip_sw.connect('changed', self.on_switch, None, "clipboard")
            clip_sw.connect("notify::selected-item", self.on_switch, "clipboard")
            self.page1_box.attach_next_to(clip_sw,clip_lbl,1,1,1)
        # # label1
        # label1_lbl = Gtk.Label(label=WBTXT11)
        # label1_lbl.set_tooltip_text(WBTXT12)
        # self.page1_box.attach(label1_lbl,0,6,1,1)
        # label1_lbl.set_halign(1)
        # # out1_sw = Gtk.Switch.new()
        # # out1_sw = Gtk.ComboBoxText.new()
        # # out1_sw.append_text(WBNO)
        # # out1_sw.append_text(WBYES)
        # # out1_sw.set_active(self._parent.label1_use)
        # out1_sw = Gtk.DropDown.new_from_strings([WBNO,WBYES])
        # out1_sw.set_selected(self._parent.label1_use)
        # # out1_sw.set_halign(1)
        # # out1_sw.connect('changed', self.on_switch, None, "out1")
        # out1_sw.connect("notify::selected-item", self.on_switch, "out1")
        # self.page1_box.attach_next_to(out1_sw,label1_lbl,1,1,1)
        # # label2
        # label2_lbl = Gtk.Label(label=WBTXT13)
        # label2_lbl.set_tooltip_text(WBTXT14)
        # self.page1_box.attach(label2_lbl,0,7,1,1)
        # label2_lbl.set_halign(1)
        # # label2_combo = Gtk.ComboBoxText.new()
        # # label2_combo.append_text(WBOFF)
        # # label2_combo.append_text(WBCENTER)
        # # label2_combo.append_text(WBRIGHT)
        # # label2_combo.set_active(self._parent.label2_use)
        # label2_combo = Gtk.DropDown.new_from_strings([WBOFF,WBCENTER,WBRIGHT])
        # label2_combo.set_selected(self._parent.label2_use)
        # self.page1_box.attach_next_to(label2_combo,label2_lbl,1,1,1)
        # # label2_combo.connect('changed', self.on_label2_combo)
        # label2_combo.connect("notify::selected-item", self.on_label2_combo)
        # # out2_sw = Gtk.Switch.new()
        # # out2_sw.set_active(self._parent.label2_use)
        # # out2_sw.set_halign(1)
        # # out2_sw.connect('notify::active', self.on_switch, "out2")
        # # self.page1_box.attach_next_to(out2_sw,label2_lbl,1,1,1)
        
        # # taskmanager
        # task_lbl = Gtk.Label(label="Task manager")
        # self.page1_box.attach(task_lbl,0,8,1,1)
        # task_lbl.set_halign(1)
        # task_sw = Gtk.Switch.new()
        # task_sw.set_active(self._parent.task_use)
        # task_sw.set_halign(1)
        # task_sw.connect('notify::active', self.on_switch, "task")
        # self.page1_box.attach_next_to(task_sw,task_lbl,1,1,1)
        # clock
        clock_lbl = Gtk.Label(label=WBTXT15)
        clock_lbl.set_tooltip_text(WBTXT16)
        self.page1_box.attach(clock_lbl,0,9,1,1)
        clock_lbl.set_halign(1)
        # clock_sw = Gtk.Switch.new()
        # clock_sw.set_active(self._parent.clock_use)
        # clock_sw.set_halign(1)
        # clock_sw.connect('notify::active', self.on_switch, "clock")
        # self.page1_box.attach_next_to(clock_sw,clock_lbl,1,1,1)
        # clock_sw = Gtk.ComboBoxText.new()
        # clock_sw.append_text(WBOFF)
        # clock_sw.append_text(WBCENTER)
        # clock_sw.append_text(WBRIGHT)
        # clock_sw.set_active(self._parent.clock_use)
        # clock_sw.connect('changed', self.on_time_combo_use)
        clock_sw = Gtk.DropDown.new_from_strings([WBOFF,WBCENTER,WBRIGHT])
        clock_sw.set_selected(self._parent.clock_use)
        clock_sw.connect("notify::selected-item", self.on_time_combo_use)
        self.page1_box.attach_next_to(clock_sw,clock_lbl,1,1,1)
        # 
        # _time_format = Gtk.ComboBoxText.new()
        # _time_format.set_tooltip_text(WBTXT17)
        # _time_format.append_text(WBTXT18)
        # _time_format.append_text(WBTXT19)
        # _time_format.append_text(WBTXT20)
        # _time_format.set_active(self._parent.time_format)
        # _time_format.connect('changed', self.on_time_combo)
        _time_format = Gtk.DropDown.new_from_strings([WBTXT18,WBTXT19,WBTXT20])
        _time_format.set_selected(self._parent.time_format)
        _time_format.connect("notify::selected-item", self.on_time_combo)
        self.page1_box.attach_next_to(_time_format,clock_sw,1,1,1)
        # if USE_TASKBAR != 0:
            # clock_sw.set_sensitive(False)
        # volume
        # if USE_VOLUME:
            # volume_lbl = Gtk.Label(label="Mixer")
            # volume_lbl.set_tooltip_text("Launch the mixer by right mouse clicking\non the volume bar, if setted")
            # self.page1_box.attach(volume_lbl,0,10,1,1)
            # volume_lbl.set_halign(1)
            # volume_entry = Gtk.Entry()
            # volume_entry.set_text(self._parent.volume_command)
            # volume_entry.connect('changed', self.on_volume_entry)
            # self.page1_box.attach_next_to(volume_entry,volume_lbl,1,1,1)
        
        # xhost
        xhost_lbl = Gtk.Label(label=WBTXT109)
        xhost_lbl.set_tooltip_text(WBTXT110)
        self.page1_box.attach(xhost_lbl,0,11,1,1)
        xhost_lbl.set_halign(1)
        xhost_sw = Gtk.DropDown.new_from_strings([WBNO,WBYES])
        xhost_sw.set_selected(USE_XHOST)
        xhost_sw.connect("notify::selected-item", self.on_xhost_combo)
        self.page1_box.attach_next_to(xhost_sw,xhost_lbl,1,1,1)
        
        ## MENU
        menu_lbl_w = Gtk.Label(label=WBTXT21)
        menu_lbl_w.set_tooltip_text(WBTXT22)
        self.page2_box.attach(menu_lbl_w,0,0,1,1)
        menu_lbl_w.set_halign(1)
        menu_w_spinbtn = Gtk.SpinButton.new_with_range(0,1000,1)
        menu_w_spinbtn.set_value(self._parent.menu_width)
        self.page2_box.attach_next_to(menu_w_spinbtn,menu_lbl_w,1,1,1)
        menu_w_spinbtn.connect('value-changed', self.on_menu_wh_spinbtn, "w")
        menu_w_spinbtn.set_numeric(True)
        
        menu_lbl_h = Gtk.Label(label=WBTXT23)
        menu_lbl_h.set_tooltip_text(WBTXT24)
        self.page2_box.attach(menu_lbl_h,0,1,1,1)
        menu_lbl_h.set_halign(1)
        menu_h_spinbtn = Gtk.SpinButton.new_with_range(0,1000,1)
        menu_h_spinbtn.set_value(self._parent.menu_height)
        self.page2_box.attach_next_to(menu_h_spinbtn,menu_lbl_h,1,1,1)
        menu_h_spinbtn.connect('value-changed', self.on_menu_wh_spinbtn, "h")
        menu_h_spinbtn.set_numeric(True)
        
        menu_lbl_ci = Gtk.Label(label=WBTXT25)
        menu_lbl_ci.set_tooltip_text(WBTXT26)
        self.page2_box.attach(menu_lbl_ci,0,2,1,1)
        menu_lbl_ci.set_halign(1)
        menu_ci_spinbtn = Gtk.SpinButton.new_with_range(24,512,1)
        menu_ci_spinbtn.set_value(self._parent.menu_cat_icon_size)
        self.page2_box.attach_next_to(menu_ci_spinbtn,menu_lbl_ci,1,1,1)
        menu_ci_spinbtn.connect('value-changed', self.on_menu_wh_spinbtn, "ci")
        menu_ci_spinbtn.set_numeric(True)
        
        menu_lbl_i = Gtk.Label(label=WBTXT27)
        menu_lbl_i.set_tooltip_text(WBTXT28)
        self.page2_box.attach(menu_lbl_i,0,3,1,1)
        menu_lbl_i.set_halign(1)
        menu_i_spinbtn = Gtk.SpinButton.new_with_range(24,512,1)
        menu_i_spinbtn.set_value(self._parent.menu_item_icon_size)
        self.page2_box.attach_next_to(menu_i_spinbtn,menu_lbl_i,1,1,1)
        menu_i_spinbtn.connect('value-changed', self.on_menu_wh_spinbtn, "ii")
        menu_i_spinbtn.set_numeric(True)
        
        menu_lbl_t = Gtk.Label(label=WBTXT107)
        menu_lbl_t.set_tooltip_text(WBTXT108)
        self.page2_box.attach(menu_lbl_t,0,4,1,1)
        menu_lbl_t.set_halign(1)
        self.entry_menu_t = Gtk.Entry.new()
        self.entry_menu_t.connect('changed', self.on_entry_menu, "t")
        self.page2_box.attach_next_to(self.entry_menu_t,menu_lbl_t,1,1,1)
        self.entry_menu_t.set_text(self._parent.menu_terminal)
        
        menu_lbl_ls = Gtk.Label(label=WBTXT29)
        menu_lbl_ls.set_tooltip_text(WBTXT30)
        self.page2_box.attach(menu_lbl_ls,0,5,1,1)
        menu_lbl_ls.set_halign(1)
        menu_ls_spinbtn = Gtk.SpinButton.new_with_range(0,20,1)
        menu_ls_spinbtn.set_value(self._parent.menu_live_search)
        self.page2_box.attach_next_to(menu_ls_spinbtn,menu_lbl_ls,1,1,1)
        menu_ls_spinbtn.connect('value-changed', self.on_menu_wh_spinbtn, "ls")
        menu_ls_spinbtn.set_numeric(True)
        
        menu_lbl_wp = Gtk.Label(label=WBTXT31)
        menu_lbl_wp.set_tooltip_text(WBTXT32)
        self.page2_box.attach(menu_lbl_wp,0,6,1,1)
        menu_lbl_wp.set_halign(1)
        menu_combo_p = Gtk.DropDown.new_from_strings([WBLEFT,WBRIGHT])
        menu_combo_p.set_selected(self._parent.menu_win_position)
        menu_combo_p.connect("notify::selected-item", self.on_menu_combo, "pos")
        self.page2_box.attach_next_to(menu_combo_p,menu_lbl_wp,1,1,1)
        
        menu_n_item_lbl = Gtk.Label(label=WBTXT33)
        menu_n_item_lbl.set_tooltip_text(WBTXT34)
        self.page2_box.attach(menu_n_item_lbl,0,7,1,1)
        menu_n_item_lbl.set_halign(1)
        menu_n_item_spinbtn = Gtk.SpinButton.new_with_range(0,20,1)
        menu_n_item_spinbtn.set_value(self._parent.menu_n_items)
        self.page2_box.attach_next_to(menu_n_item_spinbtn,menu_n_item_lbl,1,1,1)
        menu_n_item_spinbtn.connect('value-changed', self.on_menu_wh_spinbtn, "n_item")
        menu_n_item_spinbtn.set_numeric(True)
        
        menu_editor_lbl = Gtk.Label(label=WBTXT35)
        menu_editor_lbl.set_tooltip_text(WBTXT36)
        self.page2_box.attach(menu_editor_lbl,0,8,1,1)
        menu_editor_lbl.set_halign(1)
        menu_editor_e = Gtk.Entry.new()
        menu_editor_e.connect('changed', self.on_menu_editor)
        self.page2_box.attach_next_to(menu_editor_e,menu_editor_lbl,1,1,1)
        menu_editor_e.set_text(self._parent.menu_editor)
        
        
        ## SERVICE MENU
        service_lbl_w = Gtk.Label(label=WBTXT37)
        service_lbl_w.set_tooltip_text(WBTXT38)
        self.page3_box.attach(service_lbl_w,0,0,1,1)
        service_lbl_w.set_halign(1)
        service_w_spinbtn = Gtk.SpinButton.new_with_range(0,1000,1)
        service_w_spinbtn.set_value(self._parent.service_width)
        self.page3_box.attach_next_to(service_w_spinbtn,service_lbl_w,1,1,1)
        service_w_spinbtn.connect('value-changed', self.on_service_wh_spinbtn, "w")
        service_w_spinbtn.set_numeric(True)
            
        service_lbl_h = Gtk.Label(label=WBTXT6)
        service_lbl_h.set_tooltip_text(WBTXT39)
        self.page3_box.attach(service_lbl_h,0,1,1,1)
        service_lbl_h.set_halign(1)
        service_h_spinbtn = Gtk.SpinButton.new_with_range(0,1000,1)
        service_h_spinbtn.set_value(self._parent.service_height)
        self.page3_box.attach_next_to(service_h_spinbtn,service_lbl_h,1,1,1)
        service_h_spinbtn.connect('value-changed', self.on_service_wh_spinbtn, "h")
        service_h_spinbtn.set_numeric(True)
        
        # # sounds
        # timer_lbl_sound = Gtk.Label(label="Play sound")
        # timer_lbl_sound.set_sensitive(False)
        # self.page3_box.attach(timer_lbl_sound,0,2,1,1)
        # timer_lbl_sound.set_halign(1)
        # timer_combo = Gtk.ComboBoxText.new()
        # timer_combo.set_sensitive(False)
        # timer_combo.append_text("Internal player")
        # timer_combo.append_text("External player")
        # timer_combo.connect('changed', self.on_timer_combo)
        # self.page3_box.attach_next_to(timer_combo,timer_lbl_sound,1,1,1)
        
        # _entry_timer_lbl = Gtk.Label(label="Player")
        # _entry_timer_lbl.set_sensitive(False)
        # _entry_timer_lbl.set_halign(1)
        # self.page3_box.attach(_entry_timer_lbl,0,3,1,1)
        # self.entry_timer = Gtk.Entry.new()
        # self.entry_timer.set_sensitive(False)
        # self.entry_timer.connect('changed', self.on_entry_timer)
        # self.page3_box.attach_next_to(self.entry_timer,_entry_timer_lbl,1,1,1)
        # if self._parent.service_sound_player == 0:
            # timer_combo.set_active(0)
            # self.entry_timer.set_state_flags(Gtk.StateFlags.INSENSITIVE, True)
        # elif self._parent.service_sound_player == 1:
            # timer_combo.set_active(1)
            # self.entry_timer.set_text(self._parent.service_player)
        
        # # notes
        # lbl_note_show = Gtk.Label(label=WBTXT40)
        # lbl_note_show.set_tooltip_text(WBTXT41)
        # lbl_note_show.set_halign(1)
        # self.page3_box.attach(lbl_note_show,0,6,1,1)
        # # # note_sw = Gtk.Switch.new()
        # note_sw = Gtk.DropDown.new_from_strings([WBNO,WBYES])
        # note_sw.set_selected(self._parent.note_show_at_start)
        # # note_sw.set_halign(1)
        # # note_sw.connect('notify::active', self.on_switch, "note")
        # # note_sw.connect('changed', self.on_switch, None, "note")
        # note_sw.connect("notify::selected-item", self.on_switch, "note")
        # self.page3_box.attach_next_to(note_sw,lbl_note_show,1,1,1)
        # 
        # lbl_note_size = Gtk.Label(label=WBTXT42)
        # lbl_note_size.set_tooltip_text(WBTXT43)
        # lbl_note_size.set_halign(1)
        # self.page3_box.attach(lbl_note_size,0,7,1,1)
        # note_size_spinbtn = Gtk.SpinButton.new_with_range(50,1000,1)
        # note_size_spinbtn.set_value(self._parent.note_size)
        # self.page3_box.attach_next_to(note_size_spinbtn,lbl_note_size,1,1,1)
        # note_size_spinbtn.connect('value-changed', self.on_note_size)
        # note_size_spinbtn.set_numeric(True)
        
        # tray menu size
        _tray_menu_width = Gtk.Label(label=WBTXT44)
        _tray_menu_width.set_tooltip_text(WBTXT45)
        _tray_menu_width.set_halign(1)
        self.page3_box.attach(_tray_menu_width,0,4,1,1)
        tray_w_spinbtn = Gtk.SpinButton.new_with_range(0,1000,1)
        tray_w_spinbtn.set_value(self._parent.service_tray_menu_width)
        self.page3_box.attach_next_to(tray_w_spinbtn,_tray_menu_width,1,1,1)
        tray_w_spinbtn.connect('value-changed', self.on_tray_wh_spinbtn, "w")
        tray_w_spinbtn.set_numeric(True)
        
        _tray_menu_height = Gtk.Label(label=WBTXT46)
        _tray_menu_height.set_tooltip_text(WBTXT47)
        _tray_menu_height.set_halign(1)
        self.page3_box.attach(_tray_menu_height,0,5,1,1)
        tray_h_spinbtn = Gtk.SpinButton.new_with_range(0,1000,1)
        tray_h_spinbtn.set_value(self._parent.service_tray_menu_height)
        self.page3_box.attach_next_to(tray_h_spinbtn,_tray_menu_height,1,1,1)
        tray_h_spinbtn.connect('value-changed', self.on_tray_wh_spinbtn, "h")
        tray_h_spinbtn.set_numeric(True)
        
        # polkit window size
        polkit_lbl_w = Gtk.Label(label=WPTXT1)
        polkit_lbl_w.set_tooltip_text(WPTXT2)
        polkit_lbl_w.set_halign(1)
        self.page3_box.attach(polkit_lbl_w,0,8,1,1)
        polkit_spinbtn = Gtk.SpinButton.new_with_range(0,2000,1)
        polkit_spinbtn.set_value(BWIDTH)
        polkit_spinbtn.connect('value-changed', self.on_tray_wh_spinbtn, "p")
        self.page3_box.attach_next_to(polkit_spinbtn,polkit_lbl_w,1,1,1)
        
        
        
        ## CLIPBOARD
        if USE_CLIPBOARD and self._parent.clipboard_use:
            clip_lbl_w = Gtk.Label(label=WBTXT37)
            clip_lbl_w.set_tooltip_text(WBTXT48)
            self.page4_box.attach(clip_lbl_w,0,0,1,1)
            clip_lbl_w.set_halign(1)
            clip_w_spinbtn = Gtk.SpinButton.new_with_range(0,1000,1)
            clip_w_spinbtn.set_value(self._parent.clip_width)
            self.page4_box.attach_next_to(clip_w_spinbtn,clip_lbl_w,1,1,1)
            clip_w_spinbtn.connect('value-changed', self.on_clip_wh_spinbtn, "w")
            clip_w_spinbtn.set_numeric(True)
            
            clip_lbl_h = Gtk.Label(label=WBTXT6)
            clip_lbl_h.set_tooltip_text(WBTXT49)
            self.page4_box.attach(clip_lbl_h,0,1,1,1)
            clip_lbl_h.set_halign(1)
            clip_h_spinbtn = Gtk.SpinButton.new_with_range(0,1000,1)
            clip_h_spinbtn.set_value(self._parent.clip_height)
            self.page4_box.attach_next_to(clip_h_spinbtn,clip_lbl_h,1,1,1)
            clip_h_spinbtn.connect('value-changed', self.on_clip_wh_spinbtn, "h")
            clip_h_spinbtn.set_numeric(True)
            
            if is_x11:
                # max chars to get clipboard to be stored
                clip_lbl_chars = Gtk.Label(label=WBTXT50)
                clip_lbl_chars.set_tooltip_text(WBTXT51)
                self.page4_box.attach(clip_lbl_chars,0,2,1,1)
                clip_lbl_chars.set_halign(1)
                # 0 disable
                clip_chars_spinbtn = Gtk.SpinButton.new_with_range(0,100000,1)
                clip_chars_spinbtn.set_value(self._parent.clip_max_chars)
                self.page4_box.attach_next_to(clip_chars_spinbtn,clip_lbl_chars,1,1,1)
                clip_chars_spinbtn.connect('value-changed', self.on_clip_spinbtn, "chars")
                clip_chars_spinbtn.set_numeric(True)
            
            # max history
            clip_lbl_num = Gtk.Label(label=WBTXT52)
            clip_lbl_num.set_tooltip_text(WBTXT53)
            self.page4_box.attach(clip_lbl_num,0,3,1,1)
            clip_lbl_num.set_halign(1)
            clip_num_spinbtn = Gtk.SpinButton.new_with_range(1,200,1)
            clip_num_spinbtn.set_value(self._parent.clip_max_clips)
            self.page4_box.attach_next_to(clip_num_spinbtn,clip_lbl_num,1,1,1)
            clip_num_spinbtn.connect('value-changed', self.on_clip_spinbtn, "clips")
            clip_num_spinbtn.set_numeric(True)
            
            if is_x11:
                # chars preview
                clip_lbl_cp = Gtk.Label(label=WBTXT54)
                clip_lbl_cp.set_tooltip_text(WBTXT55)
                self.page4_box.attach(clip_lbl_cp,0,4,1,1)
                clip_lbl_cp.set_halign(1)
                clip_cp_spinbtn = Gtk.SpinButton.new_with_range(1,200,1)
                clip_cp_spinbtn.set_value(self._parent.chars_preview)
                self.page4_box.attach_next_to(clip_cp_spinbtn,clip_lbl_cp,1,1,1)
                clip_cp_spinbtn.connect('value-changed', self.on_clip_spinbtn, "cp")
                clip_cp_spinbtn.set_numeric(True)
        
        ## NOTIFICATIONS
        # # enable/disable
        # not_lbl_enabled = Gtk.Label(label="Enabled (need restart)")
        # self.page5_box.attach(not_lbl_enabled,0,0,1,1)
        # not_lbl_enabled.set_halign(1)
        # not_lbl_enabled_sw = Gtk.Switch.new()
        # not_lbl_enabled_sw.set_halign(1)
        # not_lbl_enabled_sw.set_active(self._parent.not_use)
        # not_lbl_enabled_sw.connect('notify::active', self.on_switch, "notification")
        # self.page5_box.attach_next_to(not_lbl_enabled_sw,not_lbl_enabled,1,1,1)
        # window width
        not_lbl_w = Gtk.Label(label=WBTXT37)
        not_lbl_w.set_tooltip_text(WBTXT56)
        self.page5_box.attach(not_lbl_w,0,1,1,1)
        not_lbl_w.set_halign(1)
        not_w_spinbtn = Gtk.SpinButton.new_with_range(0,1000,1)
        not_w_spinbtn.set_value(self._parent.not_width)
        self.page5_box.attach_next_to(not_w_spinbtn,not_lbl_w,1,1,1)
        not_w_spinbtn.connect('value-changed', self.on_not_wh_spinbtn, "w")
        not_w_spinbtn.set_numeric(True)
        # window height
        not_lbl_h = Gtk.Label(label=WBTXT6)
        not_lbl_h.set_tooltip_text(WBTXT57)
        self.page5_box.attach(not_lbl_h,0,2,1,1)
        not_lbl_h.set_halign(1)
        not_h_spinbtn = Gtk.SpinButton.new_with_range(0,600,1)
        not_h_spinbtn.set_value(self._parent.not_height)
        self.page5_box.attach_next_to(not_h_spinbtn,not_lbl_h,1,1,1)
        not_h_spinbtn.connect('value-changed', self.on_not_wh_spinbtn, "h")
        not_h_spinbtn.set_numeric(True)
        # icon size - notification window
        not_lbl_i = Gtk.Label(label=WBTXT58)
        not_lbl_i.set_tooltip_text(WBTXT59)
        self.page5_box.attach(not_lbl_i,0,3,1,1)
        not_lbl_i.set_halign(1)
        not_i_spinbtn = Gtk.SpinButton.new_with_range(0,256,1)
        not_i_spinbtn.set_value(self._parent.not_icon_size)
        self.page5_box.attach_next_to(not_i_spinbtn,not_lbl_i,1,1,1)
        not_i_spinbtn.connect('value-changed', self.on_not_wh_spinbtn, "i")
        not_i_spinbtn.set_numeric(True)
        # icon size - list
        not_i_spinbtn2 = Gtk.SpinButton.new_with_range(0,256,1)
        not_i_spinbtn2.set_value(self._parent.not_icon_size2)
        self.page5_box.attach_next_to(not_i_spinbtn2,not_i_spinbtn,1,1,1)
        not_i_spinbtn2.connect('value-changed', self.on_not_wh_spinbtn, "i2")
        not_i_spinbtn2.set_numeric(True)
        # # do not disturb
        # not_lbl_dnd = Gtk.Label(label="Do not disturb (at start)")
        # self.page5_box.attach(not_lbl_dnd,0,4,1,1)
        # not_lbl_dnd.set_halign(1)
        # dnd_combo = Gtk.ComboBoxText.new()
        # dnd_combo.append_text("Not active")
        # dnd_combo.append_text("Not for urgent")
        # dnd_combo.append_text("Active")
        # dnd_combo.set_active(self._parent.not_dnd)
        # dnd_combo.connect('changed', self.on_dnd_combo)
        # self.page5_box.attach_next_to(dnd_combo,not_lbl_dnd,1,1,1)
        #
        # rounded images
        not_lbl_rounded = Gtk.Label(label=WBROUNDEDIMG)
        not_lbl_rounded.set_tooltip_text(WBROUNDEDIMG2)
        self.page5_box.attach(not_lbl_rounded,0,4,1,1)
        not_lbl_rounded.set_halign(1)
        round_combo = Gtk.DropDown.new_from_strings([WBNO,WBROUNDEDONLYIMG,WBROUNDEDALLIMG])
        round_combo.set_selected(self._parent.not_rounded_img)
        round_combo.connect("notify::selected-item", self.on_round_combo)
        self.page5_box.attach_next_to(round_combo,not_lbl_rounded,1,1,1)
        # roundness
        roundness_spin = Gtk.SpinButton.new_with_range(0,1,0.01)
        roundness_spin.set_value(self._parent.not_icon_roundeness)
        roundness_spin.connect('value-changed', self.on_roundness_spinbtn)
        roundness_spin.set_numeric(True)
        self.page5_box.attach_next_to(roundness_spin,round_combo,1,1,1)
        # summary and body max chars lenght
        max_chars_lbl = Gtk.Label(label=WBTXT60)
        max_chars_lbl.set_tooltip_text(WBTXT61)
        self.page5_box.attach(max_chars_lbl,0,5,1,1)
        max_chars_lbl.set_halign(1)
        self.entry_max_chars = Gtk.Entry.new()
        self.entry_max_chars.set_input_purpose(Gtk.InputPurpose.DIGITS)
        self.entry_max_chars.set_text(str(self._parent.not_max_chars))
        self.entry_max_chars.connect('changed', self.on_entry_max_chars)
        self.page5_box.attach_next_to(self.entry_max_chars,max_chars_lbl,1,1,1)
        # sounds
        not_lbl_sound = Gtk.Label(label=WBTXT62)
        not_lbl_sound.set_tooltip_text(WBTXT63)
        self.page5_box.attach(not_lbl_sound,0,6,1,1)
        not_lbl_sound.set_halign(1)
        snd_combo = Gtk.DropDown.new_from_strings([WBTXT64,WBTXT65,WBTXT66])
        snd_combo.connect("notify::selected-item", self.on_snd_combo)
        self.page5_box.attach_next_to(snd_combo,not_lbl_sound,1,1,1)
        self.entry_sound = Gtk.Entry.new()
        self.entry_sound.set_tooltip_text(WBTXT67)
        self.entry_sound.connect('changed', self.on_entry_sound)
        self.page5_box.attach(self.entry_sound,1,7,1,1)
        if self._parent.not_sounds in [0,1]:
            snd_combo.set_selected(self._parent.not_sounds)
            self.entry_sound.set_state_flags(Gtk.StateFlags.INSENSITIVE, True)
        elif isinstance(self._parent.not_sounds, str):
            snd_combo.set_selected(2)
            self.entry_sound.set_text(self._parent.not_sounds)
        # pad
        not_lbl_pad = Gtk.Label(label=WBTXT68)
        not_lbl_pad.set_tooltip_text(WBTXT69)
        self.page5_box.attach(not_lbl_pad,0,8,1,1)
        not_lbl_pad.set_halign(1)
        not_pad_spinbtn = Gtk.SpinButton.new_with_range(0,100,1)
        not_pad_spinbtn.set_value(self._parent.not_pad_pixels)
        self.page5_box.attach_next_to(not_pad_spinbtn,not_lbl_pad,1,1,1)
        not_pad_spinbtn.connect('value-changed', self.on_not_padbottom_spinbtn, "pad")
        not_pad_spinbtn.set_numeric(True)
        
        # bottom limit
        not_lbl_bottom = Gtk.Label(label=WBTXT70)
        not_lbl_bottom.set_tooltip_text(WBTXT71)
        self.page5_box.attach(not_lbl_bottom,0,9,1,1)
        not_lbl_bottom.set_halign(1)
        not_bottom_spinbtn = Gtk.SpinButton.new_with_range(0,500,1)
        not_bottom_spinbtn.set_value(self._parent.not_bottom_limit)
        self.page5_box.attach_next_to(not_bottom_spinbtn,not_lbl_bottom,1,1,1)
        not_bottom_spinbtn.connect('value-changed', self.on_not_padbottom_spinbtn, "bottom")
        not_bottom_spinbtn.set_numeric(True)
        
        # # volume change
        # vol_change_lbl = Gtk.Label(label=WBTXT72)
        # vol_change_lbl.set_tooltip_text(WBTXT73)
        # self.page5_box.attach(vol_change_lbl,0,10,1,1)
        # vol_change_lbl.set_halign(1)
        # vol_change_combo = Gtk.ComboBoxText.new()
        # vol_change_combo.append_text(WBNO)
        # vol_change_combo.append_text(WBYES)
        # vol_change_combo.set_active(self._parent.not_vol_change)
        # vol_change_combo.connect('changed', self.on_vol_change_combo)
        # self.page5_box.attach_next_to(vol_change_combo,vol_change_lbl,1,1,1)
        
        # applications to be skipped
        not_skip_lbl = Gtk.Label(label=WBTXT74)
        not_skip_lbl.set_halign(1)
        not_skip_lbl.set_tooltip_text(WBTXT75)
        self.page5_box.attach(not_skip_lbl,0,11,1,1)
        not_skip_entry = Gtk.Entry.new()
        not_skip_entry.set_text(",".join(self._parent.not_skip_apps))
        not_skip_entry.connect('changed', self.on_entry_not_skip)
        self.page5_box.attach_next_to(not_skip_entry,not_skip_lbl,1,1,1)
        # applications to not register only
        not_skip_lbl2 = Gtk.Label(label=WBTXT76)
        not_skip_lbl2.set_halign(1)
        not_skip_lbl2.set_tooltip_text(WBTXT77)
        self.page5_box.attach(not_skip_lbl2,0,12,1,1)
        not_skip_entry2 = Gtk.Entry.new()
        not_skip_entry2.set_text(",".join(self._parent.not_skip_apps2))
        not_skip_entry2.connect('changed', self.on_entry_not_skip2)
        self.page5_box.attach_next_to(not_skip_entry2,not_skip_lbl2,1,1,1)
        
        ## OTHER SETTINGS
        _lbl_advice = Gtk.Label(label=WBTXT78)
        _lbl_advice.set_halign(3)
        self.page6_box.attach(_lbl_advice,0,0,2,1)
        
        _lbl_pad = Gtk.Label(label=WBTXT79)
        self.page6_box.attach(_lbl_pad,0,1,1,1)
        _lbl_pad.set_halign(1)
        _pad_spinbtn = Gtk.SpinButton.new_with_range(0,50,1)
        _pad_spinbtn.set_value(_pad)
        self.page6_box.attach_next_to(_pad_spinbtn,_lbl_pad,1,1,1)
        _pad_spinbtn.connect('value-changed', self.on_other_spinbtn, "pad")
        _pad_spinbtn.set_numeric(True)
        
        # _lbl_audio_start_lvl = Gtk.Label(label=WBTXT80)
        # _lbl_audio_start_lvl.set_tooltip_text(WBTXT81)
        # self.page6_box.attach(_lbl_audio_start_lvl,0,2,1,1)
        # _lbl_audio_start_lvl.set_halign(1)
        # _audio_lvl_spinbtn = Gtk.SpinButton.new_with_range(0,50,1)
        # _audio_lvl_spinbtn.set_value(_AUDIO_START_LEVEL)
        # self.page6_box.attach_next_to(_audio_lvl_spinbtn,_lbl_audio_start_lvl,1,1,1)
        # _audio_lvl_spinbtn.connect('value-changed', self.on_other_spinbtn, "audio_level")
        # _audio_lvl_spinbtn.set_numeric(True)
        
        _lbl_use_volume = Gtk.Label(label=WBTXT82)
        self.page6_box.attach(_lbl_use_volume,0,3,1,1)
        _lbl_use_volume.set_halign(1)
        use_volume_combo = Gtk.DropDown.new_from_strings([WBNO,WBYES])
        use_volume_combo.set_selected(USE_VOLUME)
        use_volume_combo.connect("notify::selected-item", self.on_other_combo, "volume")
        self.page6_box.attach_next_to(use_volume_combo,_lbl_use_volume,1,1,1)
        
        _lbl_use_tray = Gtk.Label(label=WBTXT83)
        self.page6_box.attach(_lbl_use_tray,0,4,1,1)
        _lbl_use_tray.set_halign(1)
        use_tray_combo = Gtk.DropDown.new_from_strings([WBNO,WBYES])
        use_tray_combo.set_selected(USE_TRAY)
        use_tray_combo.connect("notify::selected-item", self.on_other_combo, "tray")
        self.page6_box.attach_next_to(use_tray_combo,_lbl_use_tray,1,1,1)
        
        # tray enable/disable
        not_lbl_enabled = Gtk.Label(label=WBTXT84)
        not_lbl_enabled.set_tooltip_text(WBTXT85)
        self.page6_box.attach(not_lbl_enabled,0,5,1,1)
        not_lbl_enabled.set_halign(1)
        use_notif_combo = Gtk.DropDown.new_from_strings([WBNO,WBYES,WBTXT86])
        use_notif_combo.set_selected(self._parent.not_use)
        use_notif_combo.connect("notify::selected-item", self.on_other_combo, "notification")
        self.page6_box.attach_next_to(use_notif_combo,not_lbl_enabled,1,1,1)
        
        # taskbar
        taskbar_lbl = Gtk.Label(label=WBTXT87)
        taskbar_lbl.set_tooltip_text(WBTXT88)
        self.page6_box.attach(taskbar_lbl,0,6,1,1)
        taskbar_lbl.set_halign(1)
        use_taskbar_combo = Gtk.DropDown.new_from_strings([WBTXT89,WBLEFT,WBRIGHT,WBCENTER])
        use_taskbar_combo.set_selected(USE_TASKBAR)
        use_taskbar_combo.connect('notify::selected-item', self.on_other_combo, "taskbar")
        self.page6_box.attach_next_to(use_taskbar_combo,taskbar_lbl,1,1,1)
        
        # launch mode
        launch_lbl = Gtk.Label(label=WBTXT90)
        launch_lbl.set_tooltip_text(WBTXT91)
        self.page6_box.attach(launch_lbl,0,7,1,1)
        launch_lbl.set_halign(1)
        launch_combo = Gtk.DropDown.new_from_strings([WBTXT92,WBTXT922])
        launch_combo.set_selected(LAUNCH_MODE)
        launch_combo.connect('notify::selected-item', self.on_other_combo, "launch")
        self.page6_box.attach_next_to(launch_combo,launch_lbl,1,1,1)
        
        # menu position
        menu_cat_pos_lbl = Gtk.Label(label=MWMENUPOS)
        self.page6_box.attach(menu_cat_pos_lbl,0,8,1,1)
        menu_cat_pos_lbl.set_halign(1)
        menu_cat_pos_combo = Gtk.DropDown.new_from_strings([MWMENUPOS2,MWMENUPOS3,MWMENUPOS4])
        menu_cat_pos_combo.set_selected(MENU_TYPE)
        menu_cat_pos_combo.connect('notify::selected-item', self.on_other_combo, "menu-pos")
        self.page6_box.attach_next_to(menu_cat_pos_combo,menu_cat_pos_lbl,1,1,1)
        
        # menu label category position
        menu_cat_pos_lbl2 = Gtk.Label(label=MWMENULBLPOS)
        menu_cat_pos_lbl2.set_tooltip_text(MWMENULBLPOS1)
        self.page6_box.attach(menu_cat_pos_lbl2,0,9,1,1)
        menu_cat_pos_lbl2.set_halign(1)
        menu_cat_pos_combo2 = Gtk.DropDown.new_from_strings([MWMENULBLPOS2,MWMENULBLPOS3])
        menu_cat_pos_combo2.set_selected(MENU_SHOW_ITEM_LABEL)
        menu_cat_pos_combo2.connect('notify::selected-item', self.on_other_combo, "menu-item-lbl-pos")
        self.page6_box.attach_next_to(menu_cat_pos_combo2,menu_cat_pos_lbl2,1,1,1)
        #
        menu_cat_pos_combo3 = Gtk.DropDown.new_from_strings([MWMENULBLPOS4,MWMENULBLPOS2,MWMENULBLPOS3])
        menu_cat_pos_combo3.set_selected(MENU_SHOW_ITEM_LABEL)
        menu_cat_pos_combo3.connect('notify::selected-item', self.on_other_combo, "menu-cat-lbl-pos")
        self.page6_box.attach_next_to(menu_cat_pos_combo3,menu_cat_pos_combo2,1,1,1)
        
        # 
        menu_item_pos_lbl = Gtk.Label(label=MWMENUITEMTYPE)
        self.page6_box.attach(menu_item_pos_lbl,0,10,1,1)
        menu_item_pos_lbl.set_halign(1)
        menu_item_pos_combo = Gtk.DropDown.new_from_strings([MWMENUITEMTYPE2,MWMENUITEMTYPE3])
        menu_item_pos_combo.set_selected(MENU_ITEM_TYPE)
        menu_item_pos_combo.connect('notify::selected-item', self.on_other_combo, "menu-item-type")
        self.page6_box.attach_next_to(menu_item_pos_combo,menu_item_pos_lbl,1,1,1)
        
        ## polkit server
        _lbl_polkit = Gtk.Label(label=MWPOLKIT1)
        _lbl_polkit.set_tooltip_text(MWPOLKIT2)
        self.page6_box.attach(_lbl_polkit,0,11,1,1)
        _lbl_polkit.set_halign(1)
        polkit_combo = Gtk.DropDown.new_from_strings([MWPOLKITNO,MWPOLKITYES])
        polkit_combo.set_selected(USE_POLKIT)
        polkit_combo.connect('notify::selected-item', self.on_other_combo, "polkit")
        self.page6_box.attach_next_to(polkit_combo,_lbl_polkit,1,1,1)
        
        ###########
        self.set_visible(True)
    
    def delete_event(self, widget, event=None):
        self._parent.on_close_dialog_conf()
        return True
    
    ### other settings
    def on_other_spinbtn(self, btn, _type):
        if _type == "pad":
            _other_settings_conf["pad-value"] = btn.get_value_as_int()
            global _pad
            _pad = btn.get_value_as_int()
        elif _type == "audio_level":
            _other_settings_conf["audio-start-value"] = btn.get_value_as_int()
            global _AUDIO_START_LEVEL
            _AUDIO_START_LEVEL = btn.get_value_as_int()
        try:
            _ff = open(_other_settings_config_file,"w")
            _data_json = _other_settings_conf
            json.dump(_data_json, _ff, indent = 4)
            _ff.close()
        except:
            pass
        
    def on_label2_combo(self, cb, _d):
        # self._parent.on_label2_combo(cb.get_active())
        self._parent.on_label2_combo(cb.get_selected())
    
    def on_other_combo(self, cb, _d, _type):
        # _active = cb.get_active()
        _active = cb.get_selected()
        if _type == "volume":
            _other_settings_conf["use-volume"] = _active
            global USE_VOLUME
            USE_VOLUME = _active
        elif _type == "tray":
            _other_settings_conf["use-tray"] = _active
            global USE_TRAY
            USE_TRAY = _active
        elif _type == "notification":
            self._parent.on_switch_btn("notification", _active)
        # elif _type == "click":
            # _other_settings_conf["double-click"] = _active
        elif _type == "taskbar":
            _other_settings_conf["use-taskbar"] = _active
            global USE_TASKBAR
            USE_TASKBAR = _active
        elif _type == "launch":
            _other_settings_conf["launch-mode"] = _active
            global LAUNCH_MODE
            LAUNCH_MODE = _active
        elif _type == "menu-pos":
            _other_settings_conf["menu-type"] = _active
            global MENU_TYPE
            MENU_TYPE = _active
        elif _type == "menu-item-lbl-pos":
            _other_settings_conf["menu-item-label-pos"] = _active
            global MENU_SHOW_ITEM_LABEL
            MENU_SHOW_ITEM_LABEL = _active
        elif _type == "menu-cat-lbl-pos":
            _other_settings_conf["menu-show-labels"] = _active
            global MENU_SHOW_LABELS
            MENU_SHOW_LABELS = _active
        elif _type == "menu-item-type":
            _other_settings_conf["menu-item-type"] = _active
            global MENU_ITEM_TYPE
            MENU_ITEM_TYPE = _active
        elif _type == "polkit":
            _other_settings_conf["use-polkit"] = _active
            global USE_POLKIT
            USE_POLKIT = _active
        try:
            _ff = open(_other_settings_config_file,"w")
            _data_json = _other_settings_conf
            json.dump(_data_json, _ff, indent = 4)
            _ff.close()
        except:
            pass
        
    ### menu w h ci ii ls n_item
    def on_menu_wh_spinbtn(self, btn, _type):
        self._parent.set_menu_cp(_type, btn.get_value_as_int())
    
    def on_entry_menu(self, _entry, _type):
        self._parent.entry_menu(_type, _entry.get_text())
        
    def on_menu_combo(self, btn, _d, _type):
        # self._parent.on_menu_win_position(_type, btn.get_active())
        self._parent.on_menu_win_position(_type, btn.get_selected())
    
    def on_menu_editor(self, _entry):
        self._parent.on_menu_editor(_entry.get_text())
    
    ### PANEL
    def on_width_spinbtn(self, btn):
        self._parent.set_width_size( btn.get_value_as_int())
    
    def on_size_spinbtn(self, btn):
        self._parent.set_self_size(btn.get_value_as_int())
    
    def on_corner_spinbtn(self, btn):
        self._parent.set_self_corners(0, btn.get_value_as_int())
        
    def on_corner_spinbtn2(self, btn):
        self._parent.set_self_corners(1, btn.get_value_as_int())
    
    def on_pos_combo(self, cb, _d):
        # self._parent.set_win_position(cb.get_active())
        self._parent.set_win_position(cb.get_selected())
    
    def on_switch(self, btn, _state, _n):
        # self._parent.on_switch_btn(_n, btn.get_active())
        self._parent.on_switch_btn(_n, btn.get_selected())
        
    def on_time_combo_use(self, cb, _d):
        # self._parent.on_time_combo_use(cb.get_active())
        self._parent.on_time_combo_use(cb.get_selected())
        
    def on_xhost_combo(self, cb, _d):
        global USE_XHOST
        USE_XHOST = cb.get_selected()
        self._parent._configuration["panel"]["use_xhost"] = USE_XHOST
        
    def on_time_combo(self, cb, _d):
        # self._parent.on_time_combo(cb.get_active())
        self._parent.on_time_combo(cb.get_selected())
        
    def on_volume_entry(self, _entry):
        self._parent.set_volume_entry(_entry.get_text())
    
    #### service
    def on_service_wh_spinbtn(self, btn, _type):
        self._parent.set_service_window_size (_type, btn.get_value_as_int())
    
    def on_timer_combo(self, cb):
        _active = cb.get_active()
        if _active == 1:
            self.entry_timer.set_state_flags(Gtk.StateFlags.NORMAL, True)
            self.entry_timer.set_text(self._parent.service_player)
        elif _active == 0:
            self.entry_timer.set_state_flags(Gtk.StateFlags.INSENSITIVE, True)
        self._parent.set_timer_combo(cb.get_active())
    
    def on_entry_timer(self, _entry):
        self._parent.entry_timer_text(_entry.get_text())
        
    def on_note_size(self, btn):
        self._parent.on_note_size(btn.get_value_as_int())
    
    def on_tray_wh_spinbtn(self, btn, _type):
        self._parent.tray_menu_size(_type, btn.get_value_as_int())
    
    #### clipboard
    def on_clip_wh_spinbtn(self, btn, _type):
        self._parent.set_clip_window_size (_type, btn.get_value_as_int())
    
    def on_clip_spinbtn(self, btn, _type):
        self._parent.set_clip_type(_type, btn.get_value_as_int())
    
    #### NOTIFICATIONS
    def on_not_wh_spinbtn(self, btn, _type):
        self._parent.set_not_window_size (_type, btn.get_value_as_int())
    
    # def on_dnd_combo(self, cb):
        # self._parent.set_dnd_combo(cb.get_active())
    
    def on_round_combo(self, cb, _d):
        # self._parent.set_round_combo(cb.get_active())
        self._parent.set_round_combo(cb.get_selected())
    
    def on_roundness_spinbtn(self, btn):
        value = btn.get_value()
        self._parent.set_roundness_spin(value)
        
    def on_entry_max_chars(self, _entry):
        try:
            _text = _entry.get_text()
            if isinstance(int(_text),int):
                self._parent.set_not_max_chars(int(_text))
        except:
            pass
    
    def on_entry_sound(self, _entry):
        self._parent.entry_sound_text = _entry.get_text()
    
    def on_entry_not_skip(self, _entry):
        self._parent.not_skip_apps_tmp =_entry.get_text()
    
    def on_entry_not_skip2(self, _entry):
        self._parent.not_skip_apps2_tmp =_entry.get_text()
    
    def on_vol_change_combo(self, cb):
        self._parent.on_vol_change(cb.get_active())
        
    def on_not_padbottom_spinbtn(self, btn, _type):
        _value = btn.get_value_as_int()
        self._parent.not_padbottom(_type, _value)
    
    def on_snd_combo(self, cb, _d):
        # _active = cb.get_active()
        _active = cb.get_selected()
        if _active == 2:
            self.entry_sound.set_state_flags(Gtk.StateFlags.NORMAL, True)
        else:
            self.entry_sound.set_text("")
            self._parent.entry_sound_text = ""
            self.entry_sound.set_state_flags(Gtk.StateFlags.INSENSITIVE, True)
        # self._parent.set_sound_combo(cb.get_active())
        self._parent.set_sound_combo(_active)


class label1Thread(Thread):
    def __init__(self, _signal, _file, q, event, _type):
        self._signal = _signal
        self._file = _file
        self.q = q
        self.event = event
        self._type = _type
        self.run()
        
    def run(self):
        is_true = 1
        if is_true == 0:
            return
        if self.event.is_set():
            return
        #
        cmd = [self._file]
        if self._type == 2:
            try:
                p = Popen(cmd, stdout=PIPE, bufsize=1, shell=False, universal_newlines=True)
                self.q.put_nowait(p)
                _line = p.stdout.readline()
                self._signal.propList = [_line.strip("\n")]
                while _line and is_true:
                    _line = p.stdout.readline()
                    self._signal.propList = [_line.strip("\n")]
            except:
                self._signal.propList = ["Error"]

class label2Thread(Thread):
    def __init__(self, _signal, _file, q, event, _type):
        self._signal = _signal
        self._file = _file
        self.q = q
        self.event = event
        self._type = _type
        self.run()
        
    def run(self):
        is_true = 1
        if is_true == 0:
            return
        if self.event.is_set():
            return
        #
        cmd = [self._file]
        if self._type == 2:
            try:
                p = Popen(cmd, stdout=PIPE, bufsize=1, shell=False, universal_newlines=True)
                self.q.put_nowait(p)
                _line = p.stdout.readline()
                self._signal.propList = [_line.strip("\n")]
                while _line and is_true:
                    _line = p.stdout.readline()
                    self._signal.propList = [_line.strip("\n")]
            except:
                self._signal.propList = ["Error"]


# class labelThread(Thread):
    # def __init__(self, label, _file, q, event, _type):
        # self.label = label
        # self._file = _file
        # self.q = q
        # self.event = event
        # self._type = _type
        # self.run()
    # 
    # def run(self):
        # is_true = 1
        # if is_true == 0:
            # return
        # if self.event.is_set():
            # return
        # 
        # cmd = [self._file]
        # 
        # if self._type == 2:
            # p = Popen(cmd, stdout=PIPE, bufsize=1, shell=False, universal_newlines=True)
            # self.q.put_nowait(p)
            # _line = p.stdout.readline()
            # self.label.set_text(_line.strip("\n"))
            # while _line and is_true:
                # _line = p.stdout.readline()
                # self.label.set_text(_line.strip("\n"))
        
############## notifications ##############


def dbus_to_python(data):
    if isinstance(data, dbus.String):
        data = str(data)
    elif isinstance(data, dbus.Boolean):
        data = bool(data)
    elif isinstance(data, dbus.Int64):
        data = int(data)
    elif isinstance(data, dbus.Double):
        data = float(data)
    elif isinstance(data, dbus.Byte):
        data = int(data)
    elif isinstance(data, dbus.UInt32):
        data = int(data)
    elif isinstance(data, dbus.Array):
        data = [dbus_to_python(value) for value in data]
    elif isinstance(data, dbus.Dictionary):
        new_data = dict()
        for key in data.keys():
            new_data[dbus_to_python(key)] = dbus_to_python(data[key])
        data = new_data
    return data

# find and return the hint
def _on_hints(_hints, _value):
    if _value in _hints:
        return _hints[_value]
    return None



class Notifier(Service.Object):
    
    def __init__(self, conn, bus, _parent):
        Service.Object.__init__(self, object_path = "/org/freedesktop/Notifications", bus_name = Service.BusName(bus, conn))
        self._parent = _parent
        self.list_notifications = []
        # self._not_path = os.path.join(_curr_dir,"mynots")
        # # 0 no - 1 yes - 2 yes/with external player
        # # self.no_sound = self._parent.not_sounds
        # self.not_dnd = self._parent.not_dnd
        # top margin and _pad
        self.starting_y = 0
        self.not_pad = 2
        # top margin + _pad
        self.__y = self.starting_y+self.not_pad # static value
        self._y = self.__y # variable value
        #
        self._not_counter = 1
        self._not_data = self._parent.not_data
        self.this_pix = None
        #
        self.not_count = 0
    
    @Service.method("org.freedesktop.Notifications", out_signature="as")
    def GetCapabilities(self):
        return ["actions", "action-icons", "body", "body-markup", "body-hyperlinks", "body-images", "icon-static", "sound"]
        
    @Service.method("org.freedesktop.Notifications", in_signature="susssasa{sv}i", out_signature="u")
    def Notify(self, appName, replacesId, appIcon, summary, body, actions, hints, expireTimeout):
        replacesId = dbus_to_python(replacesId)
        
        # # skip these applications
        # if appName in self._parent.not_skip_apps:
            # return replacesId
        
        # skipped
        if "x-canonical-private-synchronous" in hints:
            # replacesId = 3000
            return replaceId
        
        # if not replacesId:
        #     replacesId = 0
        if self._not_counter == 4000:
            self._not_counter = 1
        if replacesId == 0 or not replacesId:
            replacesId = self._not_counter
            self._not_counter +=1
        elif replacesId == self._not_counter:
            self._not_counter += 1
        
        action_1 = dbus_to_python(actions)
        
        if not dbus_to_python(appIcon):
            appIcon = ""
        
        if action_1:
            # if expireTimeout == -1:
            expireTimeout = 10000
            ret_qw = self._qw(appName, summary, body, replacesId, action_1, hints, expireTimeout, appIcon)
        else:
            action_1 = []
            # if expireTimeout == -1:
            expireTimeout = 6000
            ret_qw = self._qw(appName, summary, body, replacesId, action_1, hints, expireTimeout, appIcon)
        
        if ret_qw == 1:
            return replacesId

    @Service.method("org.freedesktop.Notifications", in_signature="u")
    def CloseNotification(self, id):
        # reasons: 1 expired - 2 dismissed by the user - 3 from here - 4 other
        self.NotificationClosed(id, 3)

    @Service.method("org.freedesktop.Notifications", out_signature="ssss")
    def GetServerInformation(self):
        return ("mypanelnotification-server", "Homebrew", "1.0", "0.1")

    @Service.signal("org.freedesktop.Notifications", signature="uu")
    def NotificationClosed(self, id, reason):
        pass

    @Service.signal("org.freedesktop.Notifications", signature="us")
    def ActionInvoked(self, id, actionKey):
        pass
    
    @Service.signal("org.freedesktop.Notifications", signature="us")
    def ActivationToken(self, id, actionKey):
        pass
    
    def _qw(self, _appname, _summ, _body, _replaceid, _actions, _hints, _timeout, _icon):
        
        # skip these applications
        if _appname in self._parent.not_skip_apps:
            return
        
        # # hints: "desktop-entry" "image-path" "transient" "urgency" "value"
        # #  "suppress-sound" "sound-file" "sound-name"
        # _ICON_SIZE = self._parent.not_icon_size
        # self.not_width = self._parent.not_width
        # self.not_height = self._parent.not_height
        ###
        _pix = None
        ####
        _found_same_id = 0
        _found_same_el = None
        if _replaceid != 0:
            for _el in self.list_notifications:
                if _el[1] == _replaceid:
                    _found_same_id = 1
                    # _el[0].close()
                    _found_same_el = _el[0]
                    break
        # 
        # if _found_same_id == 0:
        if self.list_notifications:
            self._y = self.list_notifications[-1][2]+self.not_pad
        else:
            self._y = self.__y
        
        if self._y > self._parent.screen_height - self._parent.not_bottom_limit:
            self._y = self.__y
        
        # 0 low - 1 normal - 2 critical
        _urgency = _on_hints(_hints, "urgency")
        
        NW = None
        _dnd_file = os.path.join(_curr_dir,"do_not_disturb_mode")
        # do not show the notification if the file is setted, unless the notification is urgent
        if os.path.exists(_dnd_file) and _urgency != 2:
            # # skip applications not to show
            # if _appname not in self._parent.not_skip_apps:
                # _d = (-99999, self._y, _appname, _icon, _summ, _body, _timeout, _hints, _actions, _replaceid)
                # self.create_not_win(_d, _urgency)
            #
            # do not write on disc - do not list
            if _appname not in self._parent.not_skip_apps2:
                NOTIFICATION_DATA = [_appname,_summ, _body, self.this_pix]
                self._not_data.put(NOTIFICATION_DATA)
            return
        else:
            if _found_same_id == 1:
                _found_same_el.close()
            # skip applications not to show
            if _appname not in self._parent.not_skip_apps:
                _d = (0, self._y, _appname, _icon, _summ, _body, _timeout, _hints, _actions, _replaceid)
                self.not_count += 1
                # self.create_not_win(_d, _urgency)
                # NotWin(self, _d, _urgency)
                GLib.timeout_add((self.not_count-1)*1000+10, self.on_show_notification, _d, _urgency) 
            # # do not write on disc - do not list
            # if _appname not in self._parent.not_skip_apps2:
                # NOTIFICATION_DATA = [_appname,_summ, _body, self.this_pix]
                # self._not_data.put(NOTIFICATION_DATA)
        #
        return 1
        
    def on_show_notification(self, _d, _urgency):
        # if self.not_count == 1:
            # return True
        NotWin(self, _d, _urgency)
        return False
        
    # _data = (0, self._y, _appname, _icon, _summ, _body, _timeout, _hints, _actions, _replaceid)
    def create_not_win(self, _data, _urgency):
        _x = _data[0]
        _y = _data[1]
        _appname = dbus_to_python(_data[2])
        _icon = _data[3] # image or None
        _summary = dbus_to_python(_data[4])
        _body = dbus_to_python(_data[5])
        _timeout = dbus_to_python(_data[6])
        _hints = _data[7]
        _actions = _data[8]
        _replaceid = _data[9]
        self.__replaceid = _replaceid
        #
        _is_transient = _on_hints(_hints, "transient")
        self._not_path = os.path.join(_curr_dir,"mynots")
        _ICON_SIZE = self._parent.not_icon_size
        #
        _pixbuf = None
        _desktop_entry = _on_hints(_hints, "desktop-entry")
        ret_icon = None
        #
        if _desktop_entry:
            ret_icon = self._on_desktop_entry(os.path.basename(_desktop_entry))
        # _not_name =  str(int(time.time()))
        # _notification_path = os.path.join(self._not_path, _not_name)
        _pixbuf_data = self._find_icon(ret_icon, _icon, _hints, _ICON_SIZE)
        _pixbuf = None
        _pixbuf_rounded = 1
        if _pixbuf_data != None:
            _pixbuf = _pixbuf_data[0]
            # 0 for images - 1 from iconTheme
            _pixbuf_rounded = _pixbuf_data[1]
        #
        self.this_pix = _pixbuf
        #############
        # global LIST_NOTIFICATIONS
        # write the notification content
        if not _appname in self._parent.not_skip_apps2:
            if not _is_transient and STORE_NOTIFICATIONS:
                try:
                    # _not_item = {"_app":_appname, "_summ": _summary,"_body": _body}
                    # LIST_NOTIFICATIONS.insert(0, [_not_name, _not_item])
                    #
                    # if os.access(self._not_path,os.W_OK):
                        # os.makedirs(_notification_path)
                        # ff = open(os.path.join(_notification_path,"notification"), "w")
                        # ff.write(_appname+"\n\n\n@\n\n\n"+_summary+"\n\n\n@\n\n\n"+_body)
                        # ff.close()
                        # if _pixbuf:
                            # _pixbuf.savev(os.path.join(_notification_path,"image.png"),"png",None,None)
                        # # if not self._parent.not_alert_img.get_visible():
                        # # do not show whether do not disturb is setted - just to not make too much confusion in the bar
                    #
                    if self._parent.not_do_not_disturb == 0:
                        self._parent.not_alert_img.set_visible(True)
                    else:
                        self._parent.to_show_alert_img = 1
                    # counter 
                    self._parent.not_to_read += 1
                except:
                    pass
        # only register - do not show
        if _x == -99999:
            # self._win.destroy()
            return
        ###########
        self._win = Gtk.Window()
        self._win.set_size_request(self._parent.not_width, self._parent.not_height)
        #
        GtkLayerShell.init_for_window(self._win)
        GtkLayerShell.set_namespace(self._win, "notificationwin")
        GtkLayerShell.set_margin(self._win, GtkLayerShell.Edge.RIGHT, 6 + _x)
        GtkLayerShell.set_margin(self._win, GtkLayerShell.Edge.TOP, 6 + _y)
        GtkLayerShell.set_anchor(self._win, GtkLayerShell.Edge.TOP, 1)
        GtkLayerShell.set_anchor(self._win, GtkLayerShell.Edge.RIGHT, 1)
        GtkLayerShell.set_layer(self._win, GtkLayerShell.Layer.OVERLAY)
        GtkLayerShell.set_keyboard_mode(self._win, GtkLayerShell.KeyboardMode.NONE)
        #
        self._win.set_name("notificationwin")
        #
        self.wmain_box = Gtk.Box.new(1,0)
        self._win.set_child(self.wmain_box)
        #
        self.wbtn_icon_box = Gtk.Box.new(0,0)
        self.wbtn_icon_box.set_vexpand(True)
        self.wmain_box.append(self.wbtn_icon_box)
        #
        self._win.da_gesture_l = Gtk.GestureClick.new()
        self._win.da_gesture_l.set_button(1)
        self._win.add_controller(self._win.da_gesture_l)
        if NOTIFICATION_FADE == 0:
            self._win.da_gesture_l.connect('released', self.on_da_gesture_l, self._win)
        #
        if _pixbuf:
            texture = Gdk.Texture.new_for_pixbuf(_pixbuf)
            ##
            if (self._parent.not_rounded_img == 1 and _pixbuf_rounded == 0) or self._parent.not_rounded_img == 2:
                _snapshot = Gtk.Snapshot.new()
                #
                _r = Graphene.Rect.alloc()
                _r.init(0,0,self._parent.not_icon_size,self._parent.not_icon_size)
                #
                _rr = Gsk.RoundedRect()
                _rr.init_from_rect(_r, ((self._parent.not_icon_size2*self._parent.not_icon_roundeness)/2))
                _rr.normalize()
                #
                _snapshot.push_rounded_clip(_rr)
                _snapshot.append_texture(texture, _r)
                _snapshot.pop()
                #
                _rs = Graphene.Size()
                _rs.init(self._parent.not_icon_size,self._parent.not_icon_size)
                texture = _snapshot.to_paintable(_rs)
            ##
            _img = Gtk.Image.new_from_paintable(texture)
            _img.set_pixel_size(self._parent.not_icon_size)
            _img.set_halign(3)
            _img.set_valign(3)
            self.wbtn_icon_box.append(_img)
        #
        self.wsecond_box = Gtk.Box.new(1,0)
        self.wbtn_icon_box.append(self.wsecond_box)
        self.wsecond_box.set_hexpand(True)
        # app - summary - body : in second_box vertical
        if _summary:
            _lbl_summary = Gtk.Label(label="<b>"+_summary+"</b>")
            _lbl_summary.set_use_markup(True)
            _lbl_summary.set_margin_start(4)
            _lbl_summary.set_margin_end(4)
            _lbl_summary.set_xalign(0)
            if _body == "":
                _lbl_summary.set_vexpand(True)
            else:
                _lbl_summary.set_margin_top(4)
            _lbl_summary.set_wrap(True)
            _lbl_summary.set_wrap_mode(Pango.WrapMode.WORD_CHAR)
            # _lbl_summary.set_width_chars(self._notifier._parent.not_max_chars)
            _lbl_summary.set_max_width_chars(self._parent.not_max_chars)
            self.wsecond_box.append(_lbl_summary)
        #
        if _body:
            # _lbl_body = Gtk.Label(label=_body)
            _lbl_body = Gtk.Label()
            # _lbl_body.set_halign(1)
            _lbl_body.set_xalign(0)
            _lbl_body.set_use_markup(True)
            _lbl_body.set_margin_start(4)
            _lbl_body.set_margin_end(4)
            _lbl_body.set_wrap(True)
            _lbl_body.set_wrap_mode(Pango.WrapMode.WORD_CHAR)
            if _summary == "":
                _lbl_body.set_vexpand(True)
            _lbl_body.set_label(_body)
            # _lbl_body.set_width_chars(self._notifier._parent.not_max_chars)
            _lbl_body.set_max_width_chars(self._parent.not_max_chars)
            _lbl_body.connect('activate-link', self.on_lbl_body_clicked)
            self.wsecond_box.append(_lbl_body)
        #
        self.wmain_box.set_margin_start(_pad)
        #
        # action buttons in main_box
        if _actions:
            _actions_box = Gtk.Box.new(0,0)
            self.wmain_box.append(_actions_box)
            _actions_box.set_halign(3)
            for _ee in _actions[::2]:
                btn_name = _actions[_actions.index(_ee)+1]
                if btn_name == "":
                    btn_name = MWDEFAULT
                _btn = Gtk.Button(label=btn_name)
                _w = _btn.get_child()
                if isinstance(_w, Gtk.Label):
                    _w.set_ellipsize(Pango.EllipsizeMode.END)
                _btn.connect('clicked',self._on_button_callback, _replaceid, _ee, self._win)
                _actions_box.append(_btn)
        #
        self._win.connect('close-request', self.on_close_win,_replaceid)
        self._win.connect('destroy', self.on_close_win,_replaceid)
        self._win.connect('realize', self.on_win_realize)
        #
        self.surface_id_connect = None
        self.old_width = None
        self.old_height = None
        #
        if NOTIFICATION_FADE == 1:
            self._win.set_opacity(0)
        self._win.set_visible(True)
        if NOTIFICATION_FADE == 1:
            self._win.set_opacity(0.20)
            GLib.timeout_add(50, self.on_fade_in_opacity, self._win)
        #
        self._win.present()
        #
        if _urgency != 2 and _data[0] != -99999:
            self._close_notification(_timeout,self._win)
        #
        # 0 low - 1 normal - 2 critical
        _urgency = _on_hints(_hints, "urgency")
        # sounds
        _dnd_file = os.path.join(_curr_dir,"do_not_disturb_mode")
        if self._parent.not_sounds != 0:
            if not os.path.exists(_dnd_file) or _urgency == 2:
                _no_sound = _on_hints(_hints, "suppress-sound")
                _soundfile = _on_hints(_hints, "sound-file")
                if not _soundfile:
                    _soundfile = _on_hints(_hints, "sound-name")
                #
                if not _no_sound:
                    if _soundfile:
                        self.play_sound(_soundfile)
                    else:
                        if _urgency == 1 or _urgency == None:
                            self.play_sound(os.path.join(_curr_dir, "sounds/urgency-normal.wav"))
                        elif _urgency == 2:
                            self.play_sound(os.path.join(_curr_dir, "sounds/urgency-critical.wav"))
    
    def on_fade_in_opacity(self, win):
        _opacity = win.get_opacity()
        if _opacity < 1:
            win.set_opacity(_opacity+0.20)
            return True
        else:
            self._win.da_gesture_l.connect('released', self.on_da_gesture_l, self._win)
            return False
    
    # action button pressed
    def _on_button_callback(self, _btn, _replaceid, _action, win):
        self.ActionInvoked(_replaceid, _action)
        win.close()
    
    def on_lbl_body_clicked(self, lbl, _url):
        if _url:
            _ul = Gtk.UriLauncher.new(_url)
            _ul.launch(None,None,None,None)
            #
            self._parent.not_to_read -= 1
            if self._parent.not_to_read == 0:
                self._parent.not_alert_img.set_visible(False)
            self.close()
            #
            return True
    
    def on_da_gesture_l(self, o,n,x,y, win):
        self._parent.not_to_read -= 1
        # if self._parent.not_to_read == 0 and self._parent.to_show_alert_img == 1:
        if self._parent.not_to_read == 0:
            self._parent.not_alert_img.set_visible(False)
        #
        if NOTIFICATION_FADE == 1:
            GLib.timeout_add(60, self.on_fade_out_notification, win)
        else:
            win.close()
    
    def on_close(self,win,_replaceid):
        self.NotificationClosed(_replaceid, 3)
        for el in self.list_notifications[:]:
            if el[0] == win:
                self.list_notifications.remove(el)
                if len(self.list_notifications) == 0:
                    self._y = 0
                break
    
    def on_close_win(self,w,_replaceid):
        self.on_close(w,_replaceid)
        # # self._win.close()
        # w.close()
    
    # def on_show(self, widget):
        # # self._surface = self.get_surface()
        # self._surface = widget.get_surface()
        # self.surface_id_connect = self._surface.connect("layout",self.on_surface)
    
    def on_surface(self, _srf,ww,hh):
        # self.old_width = self.get_width()
        # self.old_height = self.get_height()
        # self._value = [self.old_width,self.old_height]
        #
        _srf.disconnect(self.surface_id_connect)
        self.surface_id_connect = None
        #
        # _NW_height = self._value[1]
        # _NW_height = self.old_height
        _NW_height = self._win.get_height()
        self._y += (_NW_height+self._parent.not_pad_pixels)
        #
        self.list_notifications.append([self._win, self.__replaceid, self._y])
        #
        self.not_count -= 1
        self.not_count = max(0, self.not_count)
        
    def on_win_realize(self, w):
        # self._surface = self.get_surface()
        self._surface = w.get_surface()
        self.surface_id_connect = self._surface.connect("layout",self.on_surface)
    
    # find the icon from the desktop file
    def _on_desktop_entry(self, _desktop):
        app_dirs_user = [os.path.join(os.path.expanduser("~"), ".local/share/applications")]
        app_dirs_system = ["/usr/share/applications", "/usr/local/share/applications"]
        _ddir = app_dirs_user+app_dirs_system
        _icon = None
        for dd in _ddir:
            if os.path.exists(dd):
                for ff in os.listdir(dd):
                    if os.path.basename(ff) == _desktop+".desktop":
                        try:
                            _ap = Gio.DesktopAppInfo.new_from_filename(os.path.join(dd,ff))
                            _icon = _ap.get_icon()
                            if _icon:
                                if isinstance(_icon,Gio.ThemedIcon):
                                    _icon = _icon.to_string()
                                elif isinstance(_icon,Gio.FileIcon):
                                    _icon = _icon.get_file().get_path()
                                return _icon
                            else:
                                return None
                        except:
                            return None
        return None
    
    # desktop_icon _icon _hints user_icon_size
    # priority: image-data image-path/application_icon
    # return: 0 for images - 1 from iconTheme
    def _find_icon(self, ret_icon, _icon, _hints, ICON_SIZE):
        _image_data = _on_hints(_hints, "image-data")
        _icon_data = _on_hints(_hints, "icon_data")
        pixbuf = None
        
        if _image_data or _icon_data:
            if _image_data:
                _image_data = _image_data
            else:
                _image_data = _icon_data
            try:
                pixbuf = GdkPixbuf.Pixbuf.new_from_bytes(
                        width=_image_data[0],
                        height=_image_data[1],
                        has_alpha=_image_data[3],
                        data=GLib.Bytes.new(_image_data[6]),
                        colorspace=GdkPixbuf.Colorspace.RGB,
                        rowstride=_image_data[2],
                        bits_per_sample=_image_data[4],
                        )
            except:
                pass
            if pixbuf:
                return [pixbuf.scale_simple(ICON_SIZE,ICON_SIZE,GdkPixbuf.InterpType.BILINEAR), 0]
        
        _image_path = _on_hints(_hints, "image-path")
        if _image_path:
            if _image_path[0:7] == "file://":
                _image_path = _image_path[7:]
            _base_dir = os.path.dirname(_image_path)
            _base_name = os.path.basename(_image_path)
            if os.path.exists(_base_dir) and os.path.exists(_image_path):
                try:
                    pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(_image_path, ICON_SIZE, ICON_SIZE, 1)
                except:
                    pass
                if pixbuf:
                    return [pixbuf,0]
            else:
                try:
                    _ret = icon_theme.has_icon(_image_path)
                    if _ret:
                        _icon = icon_theme.lookup_icon(_image_path, None, ICON_SIZE, 1, Gtk.TextDirection.NONE, Gtk.IconLookupFlags.FORCE_REGULAR)
                        # _icon = icon_theme.lookup_icon(_image_path, None, ICON_SIZE, 1, Gtk.TextDirection.NONE, Gtk.IconLookupFlags.FORCE_SYMBOLIC)
                        file_path = _icon.get_file().get_path()
                        if os.path.exists(file_path):
                            pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(file_path, ICON_SIZE, ICON_SIZE, 1)
                except:
                    pass
                if pixbuf:
                    return [pixbuf,1]
        
        if _icon:
            try:
                _ret = icon_theme.has_icon(_icon)
                if _ret:
                    _iicon = icon_theme.lookup_icon(_icon, None, ICON_SIZE, 1, Gtk.TextDirection.NONE, Gtk.IconLookupFlags.FORCE_REGULAR)
                    # _iicon = icon_theme.lookup_icon(_icon, None, ICON_SIZE, 1, Gtk.TextDirection.NONE, Gtk.IconLookupFlags.FORCE_SYMBOLIC)
                    file_path = _iicon.get_file().get_path()
                    if os.path.exists(file_path):
                        pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(file_path, ICON_SIZE, ICON_SIZE, 1)
                else:
                    _ret = icon_theme.has_icon(_icon+"-symbolic")
                    if _ret:
                        _iicon = icon_theme.lookup_icon(_icon+"-symbolic", None, ICON_SIZE, 1, Gtk.TextDirection.NONE, Gtk.IconLookupFlags.FORCE_REGULAR)
                        # _iicon = icon_theme.lookup_icon(_icon+"-symbolic", None, ICON_SIZE, 1, Gtk.TextDirection.NONE, Gtk.IconLookupFlags.FORCE_SYMBOLIC)
                        file_path = _iicon.get_file().get_path()
                        if os.path.exists(file_path):
                            pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(file_path, ICON_SIZE, ICON_SIZE, 1)
                    else:
                        if os.path.exists(_icon):
                            try:
                                pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(_icon, ICON_SIZE, ICON_SIZE, 1)
                            except:
                                pass
            except:
                try:
                    pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(_icon, ICON_SIZE, ICON_SIZE, 1)
                except:
                    pass
                    # try:
                        # pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(os.path.join(_curr_dir,"icons","wicon.png"), ICON_SIZE, ICON_SIZE, 1)
                    # except:
                        # pass
            
            if pixbuf:
                return [pixbuf,0]
        
        if ret_icon:
            _pix_data = None
            try:
                _ret = icon_theme.has_icon(ret_icon)
                if _ret:
                    _icon = icon_theme.lookup_icon(ret_icon, None, ICON_SIZE, 1, Gtk.TextDirection.NONE, Gtk.IconLookupFlags.FORCE_REGULAR)
                    # _icon = icon_theme.lookup_icon(ret_icon, None, ICON_SIZE, 1, Gtk.TextDirection.NONE, Gtk.IconLookupFlags.FORCE_SYMBOLIC)
                    file_path = _icon.get_file().get_path()
                    if os.path.exists(file_path):
                        pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(file_path, ICON_SIZE, ICON_SIZE, 1)
                        if pixbuf:
                            _pix_data = [pixbuf, 1]
                else:
                    pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(ret_icon, ICON_SIZE, ICON_SIZE, 1)
                    if pixbuf:
                        _pix_data = [pixbuf, 0]
            except:
                pass
                # try:
                    # pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(os.path.join(_curr_dir,"icons","wicon.png"), ICON_SIZE, ICON_SIZE, 1)
                    # _pix_data = [pixbuf, 0]
                # except:
                    # pass
            #
            if _pix_data:
                return _pix_data
        
        # try:
            # pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(os.path.join(_curr_dir,"icons","wicon.png"), ICON_SIZE, ICON_SIZE, 1)
            # if pixbuf:
                # return [pixbuf,1]
        # except:
            # pass
        
        return None
    
    def play_sound(self, _sound):
        if self._parent.not_sounds == 1 and SOUND_PLAYER == 1:
            try:
                ctx = GSound.Context()
                ctx.init()
                ret = ctx.play_full({GSound.ATTR_EVENT_ID: _sound})
                if ret == None:
                    ret = ctx.play_full({GSound.ATTR_MEDIA_FILENAME: _sound})
            except:
                pass
        elif self._parent.not_sounds not in [1,2] and SOUND_PLAYER == 1:
            _player = self._parent.not_sounds
            try:
                os.system("{0} {1} &".format(_player, _sound))
            except:
                pass
    
    def on_fade_out_notification(self, nw):
        _opacity = nw.get_opacity()
        if _opacity > 0:
            nw.set_opacity(_opacity-0.20)
            return True
        else:
            nw.close()
            return False
    
    def on_close_notification(self, nw):
        if NOTIFICATION_FADE == 1:
            GLib.timeout_add(50, self.on_fade_out_notification, nw)
        else:
            nw.close()
        
    def _close_notification(self,_t,nw):
        GLib.timeout_add(_t, self.on_close_notification, nw)
    

class NotWin():
    def __init__(self, _parent, _data, _urgency):
    # # _data = (0, self._y, _appname, _icon, _summ, _body, _timeout, _hints, _actions, _replaceid)
    # def create_not_win(self, _data, _urgency):
        self._parent = _parent
        _x = _data[0]
        # if self._parent.list_notifications:
            # # _y = self._parent.list_notifications[-1][-1]
            # _y = self._parent._y
        # else:
            # _y = _data[1]
        _y = self._parent._y
        _appname = dbus_to_python(_data[2])
        _icon = _data[3] # path or None
        _summary = dbus_to_python(_data[4])
        _body = dbus_to_python(_data[5])
        _timeout = dbus_to_python(_data[6])
        _hints = _data[7]
        _actions = _data[8]
        _replaceid = _data[9]
        self.__replaceid = _replaceid
        #
        _is_transient = _on_hints(_hints, "transient")
        self._not_path = os.path.join(_curr_dir,"mynots")
        _ICON_SIZE = self._parent._parent.not_icon_size
        #
        _pixbuf = None
        _desktop_entry = _on_hints(_hints, "desktop-entry")
        ret_icon = None
        #
        if _desktop_entry:
            ret_icon = self._on_desktop_entry(os.path.basename(_desktop_entry))
        # _not_name =  str(int(time.time()))
        # _notification_path = os.path.join(self._not_path, _not_name)
        _pixbuf_data = self._find_icon(ret_icon, _icon, _hints, _ICON_SIZE)
        _pixbuf = None
        _pixbuf_rounded = 1
        if _pixbuf_data != None:
            _pixbuf = _pixbuf_data[0]
            # 0 for images - 1 from iconTheme
            _pixbuf_rounded = _pixbuf_data[1]
        #
        self.this_pix = _pixbuf
        #############
        # global LIST_NOTIFICATIONS
        # write the notification content
        if not _appname in self._parent._parent.not_skip_apps2:
            if not _is_transient and STORE_NOTIFICATIONS:
                try:
                    # _not_item = {"_app":_appname, "_summ": _summary,"_body": _body}
                    # LIST_NOTIFICATIONS.insert(0, [_not_name, _not_item])
                    #
                    # if os.access(self._not_path,os.W_OK):
                        # os.makedirs(_notification_path)
                        # ff = open(os.path.join(_notification_path,"notification"), "w")
                        # ff.write(_appname+"\n\n\n@\n\n\n"+_summary+"\n\n\n@\n\n\n"+_body)
                        # ff.close()
                        # if _pixbuf:
                            # _pixbuf.savev(os.path.join(_notification_path,"image.png"),"png",None,None)
                        # # if not self._parent.not_alert_img.get_visible():
                        # # do not show whether do not disturb is setted - just to not make too much confusion in the bar
                    #
                    if self._parent._parent.not_do_not_disturb == 0:
                        self._parent._parent.not_alert_img.set_visible(True)
                    else:
                        self._parent._parent.to_show_alert_img = 1
                    # counter
                    self._parent._parent.not_to_read += 1
                except:
                    pass
        # only register - do not show
        if _x == -99999:
            # self._win.destroy()
            return
        ###########
        self._win = Gtk.Window()
        self._win.set_size_request(self._parent._parent.not_width, self._parent._parent.not_height)
        #
        GtkLayerShell.init_for_window(self._win)
        GtkLayerShell.set_namespace(self._win, "notificationwin")
        GtkLayerShell.set_margin(self._win, GtkLayerShell.Edge.RIGHT, 6 + _x)
        GtkLayerShell.set_margin(self._win, GtkLayerShell.Edge.TOP, 6 + _y)
        GtkLayerShell.set_anchor(self._win, GtkLayerShell.Edge.TOP, 1)
        GtkLayerShell.set_anchor(self._win, GtkLayerShell.Edge.RIGHT, 1)
        GtkLayerShell.set_layer(self._win, GtkLayerShell.Layer.OVERLAY)
        GtkLayerShell.set_keyboard_mode(self._win, GtkLayerShell.KeyboardMode.NONE)
        #
        self._win.set_name("notificationwin")
        #
        self.wmain_box = Gtk.Box.new(1,0)
        self._win.set_child(self.wmain_box)
        #
        self.wbtn_icon_box = Gtk.Box.new(0,0)
        self.wbtn_icon_box.set_vexpand(True)
        self.wmain_box.append(self.wbtn_icon_box)
        #
        self._win.da_gesture_l = Gtk.GestureClick.new()
        self._win.da_gesture_l.set_button(1)
        self._win.add_controller(self._win.da_gesture_l)
        if NOTIFICATION_FADE == 0:
            self._win.da_gesture_l.connect('released', self.on_da_gesture_l, self._win)
        #
        if _pixbuf:
            texture = Gdk.Texture.new_for_pixbuf(_pixbuf)
            ##
            if (self._parent._parent.not_rounded_img == 1 and _pixbuf_rounded == 0) or self._parent._parent.not_rounded_img == 2:
                _snapshot = Gtk.Snapshot.new()
                #
                _r = Graphene.Rect.alloc()
                _r.init(0,0,self._parent._parent.not_icon_size,self._parent._parent.not_icon_size)
                #
                _rr = Gsk.RoundedRect()
                _rr.init_from_rect(_r, ((self._parent._parent.not_icon_size2*self._parent._parent.not_icon_roundeness)/2))
                _rr.normalize()
                #
                _snapshot.push_rounded_clip(_rr)
                _snapshot.append_texture(texture, _r)
                _snapshot.pop()
                #
                _rs = Graphene.Size()
                _rs.init(self._parent._parent.not_icon_size,self._parent._parent.not_icon_size)
                texture = _snapshot.to_paintable(_rs)
            ##
            _img = Gtk.Image.new_from_paintable(texture)
            _img.set_pixel_size(self._parent._parent.not_icon_size)
            _img.set_halign(3)
            _img.set_valign(3)
            self.wbtn_icon_box.append(_img)
        #
        self.wsecond_box = Gtk.Box.new(1,0)
        self.wbtn_icon_box.append(self.wsecond_box)
        self.wsecond_box.set_hexpand(True)
        # app - summary - body : in second_box vertical
        if _summary:
            _lbl_summary = Gtk.Label(label="<b>"+_summary+"</b>")
            _lbl_summary.set_use_markup(True)
            _lbl_summary.set_margin_start(4)
            _lbl_summary.set_margin_end(4)
            _lbl_summary.set_xalign(0)
            if _body == "":
                _lbl_summary.set_vexpand(True)
            else:
                _lbl_summary.set_margin_top(4)
            _lbl_summary.set_wrap(True)
            _lbl_summary.set_wrap_mode(Pango.WrapMode.WORD_CHAR)
            # _lbl_summary.set_width_chars(self._notifier._parent.not_max_chars)
            _lbl_summary.set_max_width_chars(self._parent._parent.not_max_chars)
            self.wsecond_box.append(_lbl_summary)
        #
        if _body:
            # _lbl_body = Gtk.Label(label=_body)
            _lbl_body = Gtk.Label()
            # _lbl_body.set_halign(1)
            _lbl_body.set_xalign(0)
            _lbl_body.set_use_markup(True)
            _lbl_body.set_margin_start(4)
            _lbl_body.set_margin_end(4)
            _lbl_body.set_wrap(True)
            _lbl_body.set_wrap_mode(Pango.WrapMode.WORD_CHAR)
            if _summary == "":
                _lbl_body.set_vexpand(True)
            _lbl_body.set_label(_body)
            # _lbl_body.set_width_chars(self._notifier._parent.not_max_chars)
            _lbl_body.set_max_width_chars(self._parent._parent.not_max_chars)
            _lbl_body.connect('activate-link', self.on_lbl_body_clicked)
            self.wsecond_box.append(_lbl_body)
        #
        self.wmain_box.set_margin_start(_pad)
        #
        # action buttons in main_box
        if _actions:
            _actions_box = Gtk.Box.new(0,0)
            self.wmain_box.append(_actions_box)
            _actions_box.set_halign(3)
            for _ee in _actions[::2]:
                btn_name = _actions[_actions.index(_ee)+1]
                if btn_name == "":
                    btn_name = MWDEFAULT
                _btn = Gtk.Button(label=btn_name)
                _w = _btn.get_child()
                if isinstance(_w, Gtk.Label):
                    _w.set_ellipsize(Pango.EllipsizeMode.END)
                _btn.connect('clicked',self._on_button_callback, _replaceid, _ee, self._win)
                _actions_box.append(_btn)
        #
        self._win.connect('close-request', self.on_close_win,_replaceid)
        self._win.connect('destroy', self.on_close_win,_replaceid)
        self._win.connect('realize', self.on_win_realize)
        #
        self.surface_id_connect = None
        self.old_width = None
        self.old_height = None
        #
        if NOTIFICATION_FADE == 1:
            self._win.set_opacity(0)
        self._win.set_visible(True)
        if NOTIFICATION_FADE == 1:
            self._win.set_opacity(0.20)
            GLib.timeout_add(50, self.on_fade_in_opacity, self._win)
        #
        self._win.present()
        #
        if _urgency != 2 and _data[0] != -99999:
            self._close_notification(_timeout,self._win)
        #
        # 0 low - 1 normal - 2 critical
        _urgency = _on_hints(_hints, "urgency")
        # sounds
        _dnd_file = os.path.join(_curr_dir,"do_not_disturb_mode")
        if self._parent._parent.not_sounds != 0:
            if not os.path.exists(_dnd_file) or _urgency == 2:
                _no_sound = _on_hints(_hints, "suppress-sound")
                _soundfile = _on_hints(_hints, "sound-file")
                if not _soundfile:
                    _soundfile = _on_hints(_hints, "sound-name")
                #
                if not _no_sound:
                    if _soundfile:
                        self.play_sound(_soundfile)
                    else:
                        if _urgency == 1 or _urgency == None:
                            self.play_sound(os.path.join(_curr_dir, "sounds/urgency-normal.wav"))
                        elif _urgency == 2:
                            self.play_sound(os.path.join(_curr_dir, "sounds/urgency-critical.wav"))
        #
        # do not write on disc - do not list
        if _appname not in self._parent._parent.not_skip_apps2:
            NOTIFICATION_DATA = [_appname,_summary, _body, self.this_pix]
            self._parent._not_data.put(NOTIFICATION_DATA)
        
    def on_fade_in_opacity(self, win):
        _opacity = win.get_opacity()
        if _opacity < 1:
            win.set_opacity(_opacity+0.20)
            return True
        else:
            self._win.da_gesture_l.connect('released', self.on_da_gesture_l, self._win)
            return False
    
    # action button pressed
    def _on_button_callback(self, _btn, _replaceid, _action, win):
        self._parent.ActionInvoked(_replaceid, _action)
        win.close()
    
    def on_lbl_body_clicked(self, lbl, _url):
        if _url:
            _ul = Gtk.UriLauncher.new(_url)
            _ul.launch(None,None,None,None)
            #
            self._parent._parent.not_to_read -= 1
            if self._parent._parent.not_to_read < 0:
                self._parent._parent.not_to_read = 0
            if self._parent._parent.not_to_read == 0:
                self._parent._parent.not_alert_img.set_visible(False)
            self.close()
            #
            return True
    
    def on_da_gesture_l(self, o,n,x,y, win):
        self._parent._parent.not_to_read -= 1
        if self._parent._parent.not_to_read < 0:
            self._parent._parent.not_to_read = 0
        # if self._parent._parent.not_to_read == 0 and self._parent._parent.to_show_alert_img == 1:
        if self._parent._parent.not_to_read == 0:
            self._parent._parent.not_alert_img.set_visible(False)
        #
        if NOTIFICATION_FADE == 1:
            GLib.timeout_add(60, self.on_fade_out_notification, win)
        else:
            win.close()
    
    def on_close(self,win,_replaceid):
        self._parent.NotificationClosed(_replaceid, 3)
        for el in self._parent.list_notifications[:]:
            if el[0] == win:
                self._parent.list_notifications.remove(el)
                if len(self._parent.list_notifications) == 0:
                    self._parent._y = 0
                break
    
    def on_close_win(self,w,_replaceid):
        self.on_close(w,_replaceid)
        # # self._win.close()
        # w.close()
    
    # def on_show(self, widget):
        # # self._surface = self.get_surface()
        # self._surface = widget.get_surface()
        # self.surface_id_connect = self._surface.connect("layout",self.on_surface)
    
    def on_surface(self, _srf,ww,hh):
        # self.old_width = self.get_width()
        # self.old_height = self.get_height()
        # self._value = [self.old_width,self.old_height]
        #
        if self.surface_id_connect != None:
            _srf.disconnect(self.surface_id_connect)
        self.surface_id_connect = None
        #
        # _NW_height = self._value[1]
        # _NW_height = self.old_height
        _NW_height = self._win.get_height()
        self._parent._y += (_NW_height+self._parent._parent.not_pad_pixels)
        #
        self._parent.list_notifications.append([self._win, self.__replaceid, self._parent._y])
        #
        self._parent.not_count -= 1
        self._parent.not_count = max(0, self._parent.not_count)
        
    def on_win_realize(self, w):
        # self._surface = self.get_surface()
        self._surface = w.get_surface()
        self.surface_id_connect = self._surface.connect("layout",self.on_surface)
        
        
    # find the icon from the desktop file
    def _on_desktop_entry(self, _desktop):
        app_dirs_user = [os.path.join(os.path.expanduser("~"), ".local/share/applications")]
        app_dirs_system = ["/usr/share/applications", "/usr/local/share/applications"]
        _ddir = app_dirs_user+app_dirs_system
        _icon = None
        for dd in _ddir:
            if os.path.exists(dd):
                for ff in os.listdir(dd):
                    if os.path.basename(ff) == _desktop+".desktop":
                        try:
                            _ap = Gio.DesktopAppInfo.new_from_filename(os.path.join(dd,ff))
                            _icon = _ap.get_icon()
                            if _icon:
                                if isinstance(_icon,Gio.ThemedIcon):
                                    _icon = _icon.to_string()
                                elif isinstance(_icon,Gio.FileIcon):
                                    _icon = _icon.get_file().get_path()
                                return _icon
                            else:
                                return None
                        except:
                            return None
        return None
    
    # desktop_icon _icon _hints user_icon_size
    # priority: image-data image-path/application_icon
    # return: 0 for images - 1 from iconTheme
    def _find_icon(self, ret_icon, _icon, _hints, ICON_SIZE):
        _image_data = _on_hints(_hints, "image-data")
        _icon_data = _on_hints(_hints, "icon_data")
        pixbuf = None
        #
        if _image_data or _icon_data:
            if _image_data:
                _image_data = _image_data
            else:
                _image_data = _icon_data
            try:
                pixbuf = GdkPixbuf.Pixbuf.new_from_bytes(
                        width=_image_data[0],
                        height=_image_data[1],
                        has_alpha=_image_data[3],
                        data=GLib.Bytes.new(_image_data[6]),
                        colorspace=GdkPixbuf.Colorspace.RGB,
                        rowstride=_image_data[2],
                        bits_per_sample=_image_data[4],
                        )
            except:
                pass
            if pixbuf:
                return [pixbuf.scale_simple(ICON_SIZE,ICON_SIZE,GdkPixbuf.InterpType.BILINEAR), 0]
        
        _image_path = _on_hints(_hints, "image-path")
        if _image_path:
            if _image_path[0:7] == "file://":
                _image_path = _image_path[7:]
            _base_dir = os.path.dirname(_image_path)
            _base_name = os.path.basename(_image_path)
            if os.path.exists(_base_dir) and os.path.exists(_image_path):
                try:
                    pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(_image_path, ICON_SIZE, ICON_SIZE, 1)
                except:
                    pass
                if pixbuf:
                    return [pixbuf,0]
            else:
                try:
                    _ret = icon_theme.has_icon(_image_path)
                    if _ret:
                        _icon = icon_theme.lookup_icon(_image_path, None, ICON_SIZE, 1, Gtk.TextDirection.NONE, Gtk.IconLookupFlags.FORCE_REGULAR)
                        # _icon = icon_theme.lookup_icon(_image_path, None, ICON_SIZE, 1, Gtk.TextDirection.NONE, Gtk.IconLookupFlags.FORCE_SYMBOLIC)
                        file_path = _icon.get_file().get_path()
                        # 7689 <Gtk.IconPaintable object at 0x7f69a24148c0 (GtkIconPaintable at 0x1449c700)>
                        # /usr/share/icons/Tela-light/24@2x/panel/nm-signal-100.svg
                        if os.path.exists(file_path):
                            pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(file_path, ICON_SIZE, ICON_SIZE, 1)
                except:
                    pass
                if pixbuf:
                    return [pixbuf,1]
        
        if _icon:
            try:
                _ret = icon_theme.has_icon(_icon)
                if _ret:
                    _iicon = icon_theme.lookup_icon(_icon, None, ICON_SIZE, 1, Gtk.TextDirection.NONE, Gtk.IconLookupFlags.FORCE_REGULAR)
                    # _iicon = icon_theme.lookup_icon(_icon, None, ICON_SIZE, 1, Gtk.TextDirection.NONE, Gtk.IconLookupFlags.FORCE_SYMBOLIC)
                    file_path = _iicon.get_file().get_path()
                    if os.path.exists(file_path):
                        pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(file_path, ICON_SIZE, ICON_SIZE, 1)
                else:
                    _ret = icon_theme.has_icon(_icon+"-symbolic")
                    if _ret:
                        _iicon = icon_theme.lookup_icon(_icon+"-symbolic", None, ICON_SIZE, 1, Gtk.TextDirection.NONE, Gtk.IconLookupFlags.FORCE_REGULAR)
                        # _iicon = icon_theme.lookup_icon(_icon+"-symbolic", None, ICON_SIZE, 1, Gtk.TextDirection.NONE, Gtk.IconLookupFlags.FORCE_SYMBOLIC)
                        file_path = _iicon.get_file().get_path()
                        if os.path.exists(file_path):
                            pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(file_path, ICON_SIZE, ICON_SIZE, 1)
                    else:
                        if os.path.exists(_icon):
                            try:
                                pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(_icon, ICON_SIZE, ICON_SIZE, 1)
                            except:
                                pass
            except:
                try:
                    pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(_icon, ICON_SIZE, ICON_SIZE, 1)
                except:
                    pass
                    # try:
                        # pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(os.path.join(_curr_dir,"icons","wicon.png"), ICON_SIZE, ICON_SIZE, 1)
                    # except:
                        # pass
            
            if pixbuf:
                return [pixbuf,0]
        
        if ret_icon:
            _pix_data = None
            try:
                _ret = icon_theme.has_icon(ret_icon)
                if _ret:
                    _icon = icon_theme.lookup_icon(ret_icon, None, ICON_SIZE, 1, Gtk.TextDirection.NONE, Gtk.IconLookupFlags.FORCE_REGULAR)
                    # _icon = icon_theme.lookup_icon(ret_icon, None, ICON_SIZE, 1, Gtk.TextDirection.NONE, Gtk.IconLookupFlags.FORCE_SYMBOLIC)
                    file_path = _icon.get_file().get_path()
                    if os.path.exists(file_path):
                        pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(file_path, ICON_SIZE, ICON_SIZE, 1)
                        if pixbuf:
                            _pix_data = [pixbuf, 1]
                else:
                    pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(ret_icon, ICON_SIZE, ICON_SIZE, 1)
                    if pixbuf:
                        _pix_data = [pixbuf, 0]
            except:
                pass
                # try:
                    # pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(os.path.join(_curr_dir,"icons","wicon.png"), ICON_SIZE, ICON_SIZE, 1)
                    # _pix_data = [pixbuf, 0]
                # except:
                    # pass
            #
            if _pix_data:
                return _pix_data
        
        # try:
            # pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(os.path.join(_curr_dir,"icons","wicon.png"), ICON_SIZE, ICON_SIZE, 1)
            # if pixbuf:
                # return [pixbuf,1]
        # except:
            # pass
        
        return None
    
    def play_sound(self, _sound):
        if self._parent._parent.not_sounds == 1 and SOUND_PLAYER == 1:
            try:
                ctx = GSound.Context()
                ctx.init()
                ret = ctx.play_full({GSound.ATTR_EVENT_ID: _sound})
                if ret == None:
                    ret = ctx.play_full({GSound.ATTR_MEDIA_FILENAME: _sound})
            except:
                pass
        elif self._parent._parent.not_sounds not in [1,2] and SOUND_PLAYER == 1:
            _player = self._parent.not_sounds
            try:
                os.system("{0} {1} &".format(_player, _sound))
            except:
                pass
    
    def on_fade_out_notification(self, nw):
        _opacity = nw.get_opacity()
        if _opacity > 0:
            nw.set_opacity(_opacity-0.20)
            return True
        else:
            nw.close()
            return False
    
    def on_close_notification(self, nw):
        if NOTIFICATION_FADE == 1:
            GLib.timeout_add(50, self.on_fade_out_notification, nw)
        else:
            nw.close()
        
    def _close_notification(self,_t,nw):
        GLib.timeout_add(_t, self.on_close_notification, nw)
    

## clipboard daemon wayland
class daemonClipW():
    def __init__(self, _clips_path, _parent):
        self.clipboardpid = None
        
    def _start(self):
        try:
            os.system("killall wl-paste")
        except:
            pass
        # cmd = "/usr/bin/wl-paste -t text/plain -w ./wclipboard.sh".split()
        cmd = "/usr/bin/wl-paste -t text -w ./wclipboard.py".split()
        (self.clipboardpid, _in, _out, _err) = GLib.spawn_async(cmd,flags=GLib.SpawnFlags.DEFAULT, standard_output=True, standard_error=True)
        
    def _stop(self):
        try:
            # os.system(f"kill -9 {self.clipboardpid}")
            os.system("kill -9 {}".format(self.clipboardpid))
        except:
            pass

## clipboard daemon x11
class daemonClip():

    def __init__(self, _clips_path, _parent):
        clipboard.connect('owner-change', self.clipb)
        self.clips_path = _clips_path
        self._parent = _parent
        
    def clipb(self, clipboard, EventOwnerChange):
        # if SKIP_FILES:
            # target_atoms = clipboard.get(Gdk.atom_intern("CLIPBOARD", True)).wait_for_targets()[1]
            # targets = [item.name() for item in target_atoms ]
            # if ("text/uri-list" not in targets) or ("x-special/gnome-copied-files" not in targets):
                # clipboard.request_text(self.callback1, None)
        # else:
        clipboard.request_text(self.callback1, None)
    
    def callback1(self, clipboard, text, data):
        if text:
            if self._parent.clip_max_chars:
                if len(text) <= self._parent.clip_max_chars:
                    self.ccontent(text, None)
            else:
                self.ccontent(text, None)

    def ccontent(self, ctdata, cidata):
        if not ctdata:
            return
        if self._parent.clipboard_use == 0:
            return
        
        global _tmp_text
        
        if _tmp_text == ctdata:
            return
        else:
            if self._parent.CW:
                self._parent.CW.close()
                self._parent.CW = None
            time_now = str(int(time.time()))
            while os.path.exists(os.path.join(self.clips_path, time_now)):
                sleep(0.1)
                time_now = str(int(time.time()))
                i += 1
                if i == 10:
                    break
                return
            
            try:
                with open(os.path.join(self.clips_path, time_now), "w") as ffile:
                    ffile.write(ctdata)
                # store the preview for faster loading
                if len(ctdata) > int(self._parent.chars_preview):
                    text_prev = ctdata[0:int(self._parent.chars_preview)]+" [...]"
                else:
                    text_prev = ctdata
                CLIP_STORAGE[time_now] = text_prev.encode()
            except:
                pass
                
            # remove redundand clipboards
            list_clips = sorted(os.listdir(self.clips_path), reverse=True)
            num_clips = len(list_clips)
            #
            if num_clips > int(self._parent.clip_max_clips):
                iitem = list_clips[-1]
                try:
                    os.remove(os.path.join(self.clips_path, iitem))
                except:
                    pass
            
            _tmp_text = ctdata
        
        return

############ taskbar

if USE_TASKBAR:
    # Signal hub + Wayland connection
    class taskbarContext(GObject.Object, WaylandConnection):
        def __init__(self):
            GObject.Object.__init__(self)
            WaylandConnection.__init__(self, eventloop_integration=GLibIntegration())
            # self.add_signal('periodic_update', tuple())
            self.add_signal('wayland_sync')
            self.manager = TaskManager(self)

        def add_signal(self, signal_name, signal_args=None):
            if signal_args is None:
                signal_args = (GObject.TYPE_PYOBJECT,)
            GObject.signal_new(
                signal_name, self,
                GObject.SignalFlags.RUN_LAST,
                GObject.TYPE_PYOBJECT, signal_args
            )

        def on_initial_sync(self, data):
            super().on_initial_sync(data)
            self.seat = self.display.seat
            self.emit('wayland_sync', self)

if USE_TASKBAR:
    # Foreign Toplevel / GObject signal emitter bridge
    class ToplevelManager(ForeignTopLevel):
        def __init__(self, wl_connection, context):
            super().__init__(wl_connection)
            self.context = context

        def on_toplevel_created(self, toplevel):
            self.context.emit('toplevel_new', toplevel)

        def on_toplevel_synced(self, toplevel):
            self.context.emit('toplevel_synced', toplevel)

        def on_toplevel_closed(self, toplevel):
            self.context.emit('toplevel_closed', toplevel)

# Foreign Toplevel API
# Supports direct calls or being used as event handler for a GTK widget:
# - manager.app_toggle(toplevel)
# - some_button.connect('clicked', manager.app_toggle, toplevel)
class TaskManager:
    def __init__(self, context):
        context.add_signal('toplevel_new')
        context.add_signal('toplevel_synced')
        context.add_signal('toplevel_closed')
        context.connect('wayland_sync', self.on_wl_sync)
        self.context = context
        self.manager = None

    def on_wl_sync(self, context, wl_connection):
        self.manager = ToplevelManager(wl_connection, context)

    def app_toggle(self, *args):
        toplevel = args[-1]
        if 'activated' in toplevel.states:
            toplevel.set_minimize(True)
        else:
            self.app_activate(toplevel)

    def app_activate(self, *args):
        toplevel = args[-1]
        toplevel.activate(self.context.seat)

    def app_minimize(self, *args):
        toplevel = args[-1]
        if 'minimized' in toplevel.states:
            return
        toplevel.set_minimize(True)

    def app_toggle_minimize(self, *args):
        toplevel = args[-1]
        toplevel.set_minimize('minimized' not in toplevel.states)

    def app_toggle_maximize(self, *args):
        toplevel = args[-1]
        toplevel.set_maximize('maximized' not in toplevel.states)

    def app_toggle_fullscreen(self, *args):
        toplevel = args[-1]
        toplevel.set_fullscreen('fullscreen' not in toplevel.states)

    def app_close(self, *args):
        toplevel = args[-1]
        toplevel.close()

####################

class clockThread(Thread):
    
    def __init__(self, _signal, _clock_started):
        super(clockThread, self).__init__()
        self._signal = _signal
        self._clock_started = _clock_started
    
    def run(self):
        while self._clock_started:
            time.sleep(60)
            self._signal.propList = ["new"]
        else:
            self._signal.propList = ["stopped"]

#####################

class NotThread(Thread):
    def __init__(self, not_data):
        super().__init__()
        # queue: [application - summary - body - _pix]
        self.not_data = not_data
        
    def run(self):
        while 1:
            # if too fast, time.time does not change at the new notification
            time.sleep(1)
            _Data = self.not_data.get()
            if isinstance(_Data, str) and _Data == "not_stop":
                return
            elif isinstance(_Data, list):
                global LIST_NOTIFICATIONS
                _appname = dbus_to_python(_Data[0])
                _summ = dbus_to_python(_Data[1])
                _body = dbus_to_python(_Data[2])
                _pix = _Data[3]
                #
                _not_name =  str(int(time.time()))
                _not_item = {"_app":_appname, "_summ": _summ,"_body": _body}
                LIST_NOTIFICATIONS.insert(0, [_not_name, _not_item])
                #
                try:
                    _notification_path = os.path.join(_curr_dir, "mynots",_not_name)
                    os.makedirs(_notification_path)
                    ff = open(os.path.join(_notification_path,"notification"), "w")
                    ff.write(_appname+"\n\n\n@\n\n\n"+_summ+"\n\n\n@\n\n\n"+_body)
                    ff.close()
                    #
                    if _pix != None:
                        _pix.savev(os.path.join(_notification_path,"image.png"), "png", None, None)
                except:
                    pass
                # self.not_data.task_done()

#####################

def _identity(kind: str, details: dict):
    try:
        if kind == "unix-user" and "uid" in details:
            return Polkit.UnixUser.new(int(details["uid"]))
        if kind == "unix-group" and "gid" in details:
            return Polkit.UnixGroup.new(int(details["gid"]))
    except (TypeError, ValueError):
        pass
    return None

def _user(identity) -> str:
    if isinstance(identity, Polkit.UnixUser):
        try:
            return pwd.getpwuid(identity.get_uid()).pw_name
        except KeyError:
            return str(identity.get_uid())
    return identity.to_string()


def _real_name(name: str) -> str:
    try:
        gecos = pwd.getpwnam(name).pw_gecos.split(",")[0]
    except KeyError:
        gecos = ""
    return gecos or name

class Agent:
    
    def __init__(self, app):
        self.app = app
        self.dialogs = {}
        self.bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
        try:
            self.polkitd = self.bus.call_sync("org.freedesktop.DBus", "/org/freedesktop/DBus",
                                              "org.freedesktop.DBus", "GetNameOwner",
                                              GLib.Variant("(s)", (AUTHORITY[0],)), None,
                                              Gio.DBusCallFlags.NONE, 2000, None).unpack()[0]
        except GLib.Error:
            self.polkitd = None
        
        self.watch = Gio.bus_watch_name_on_connection(
            self.bus, AUTHORITY[0], Gio.BusNameWatcherFlags.NONE,
            lambda _c, _n, owner: setattr(self, "polkitd", owner),
            lambda *_a: setattr(self, "polkitd", None))
        node = Gio.DBusNodeInfo.new_for_xml(AGENT_XML)
        self.reg = self.bus.register_object(OBJECT_PATH, node.interfaces[0], self._call, None, None)
        
    def _call(self, _conn, sender, _path, _iface, method, params, invocation):
        if sender is None or sender != self.polkitd:
            invocation.return_dbus_error("org.freedesktop.PolicyKit1.Error.NotAuthorized",
                                         "Only polkitd may call the authentication agent")
            return
        if method == "CancelAuthentication":
            (cookie,) = params.unpack()
            dlg = self.dialogs.get(cookie)
            invocation.return_value(None)
            if dlg:
                dlg.finish(False)
            return
        action_id, message, _icon, _details, cookie, identities = params.unpack()
        ids = [i for i in (_identity(kind, det) for kind, det in identities) if i is not None]
        if not ids:
            invocation.return_dbus_error("org.freedesktop.PolicyKit1.Error.Failed", "No identity to authenticate")
            return

        def done(ok):
            self.dialogs.pop(cookie, None)
            if ok:
                invocation.return_value(None)
            else:
                invocation.return_dbus_error("org.freedesktop.PolicyKit1.Error.Cancelled",
                                             "Authentication was cancelled")
        self.dialogs[cookie] = PolkitWindow(self.app, message, ids, cookie, done)
        
def _session_id():
    try:
        subj = Polkit.UnixSession.new_for_process_sync(os.getpid(), None)
        if subj is not None:
            return subj.get_session_id()
    except GLib.Error:
        pass
    return os.environ.get("XDG_SESSION_ID")


def register(app):
    sid = _session_id()
    if not sid:
        # print("polkitgtk4: no login session found")
        return None
    try:
        agent = Agent(app)
    except GLib.Error as e:
        # print("polkitgtk4: no system bus: {}".format(e.message))
        return None
    subject = ("unix-session", {"session-id": GLib.Variant("s", sid)})
    locale = os.environ.get("LC_ALL") or os.environ.get("LC_MESSAGES") or os.environ.get("LANG") or "C"
    try:
        agent.bus.call_sync(*AUTHORITY, "RegisterAuthenticationAgent",
                            GLib.Variant("((sa{sv})ss)", (subject, locale, OBJECT_PATH)),
                            None, Gio.DBusCallFlags.NONE, 5000, None)
    except GLib.Error as e:
        print("polkitgtk4: couldn't register: {}".format(e.message))
        return None
    
    return agent

def avatar(size=108, user=None, real_name=None, icon=None):
    own = user is None
    user = user or GLib.get_user_name()
    real_name = real_name or (GLib.get_real_name() if own else "") or user
    paths = [icon] if icon else []
    if own:
        paths.append(os.path.expanduser("~/.face"))
    
    paths.append("/var/lib/AccountsService/icons/{}".format(user))
    for p in paths:
        if os.path.isfile(p):
            av = Adw.Avatar(size=size, show_initials=False)
            try:
                av.set_custom_image(Gdk.Texture.new_from_filename(p))
                return av
            except GLib.Error:
                pass
    return Adw.Avatar(size=size, text=real_name, show_initials=True)

def password_field(placeholder="Enter Password") -> Gtk.PasswordEntry:
    return Gtk.PasswordEntry(placeholder_text=placeholder,
                             halign=Gtk.Align.CENTER, show_peek_icon=False)

def push_button(label: str, on_click=None, style: str = "", **props) -> Gtk.Button:
    b = Gtk.Button(label=label, **props)
    if on_click:
        b.connect("clicked", lambda _b: on_click())
    return b

def popup_button(options, selected: int = 0, on_change=None) -> Gtk.DropDown:
    dd = Gtk.DropDown.new_from_strings(list(options))
    dd.set_selected(selected)
    if on_change:
        dd.connect("notify::selected", lambda d, _p: on_change(d.get_selected()))
    return dd

class PolkitWindow(Gtk.Window):
    def __init__(self, app, message, identities, cookie, done):
        super().__init__()
        self.app, self.cookie, self.done_cb = app, cookie, done
        self.connect("destroy", self.on_close)
        self.set_decorated(False)
        self.set_title("Authenticate")
        self.set_name("polkitgtk4")
        #
        self.identities = list(identities)
        me = GLib.get_user_name()
        names = [_user(i) for i in self.identities]
        self.index = names.index(me) if me in names else 0
        self.session = None
        self.finished = False
        ##
        GtkLayerShell.init_for_window(self)
        GtkLayerShell.set_namespace(self, "polkitgtk4")
        GtkLayerShell.set_layer(self, GtkLayerShell.Layer.OVERLAY)
        GtkLayerShell.set_keyboard_mode(self, GtkLayerShell.KeyboardMode.ON_DEMAND)
        #
        self.mainbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10,
                        halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER, width_request=BWIDTH)
        self.set_default_size(BWIDTH, 100)
        ##  lock image and text and main message
        box_auth = Gtk.Box(spacing=14)
        box_auth.append(Gtk.Image(icon_name="system-lock-screen-symbolic", pixel_size=40, valign=Gtk.Align.START))
        #
        box_text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        box_text.append(Gtk.Label(label="Authentication Required", xalign=0))
        box_text.append(Gtk.Label(label=message or "An application wants to make changes.", xalign=0, wrap=True,
                               max_width_chars=40))
        box_text.append(Gtk.Label(label="Enter the password to allow this.", xalign=0))
        box_auth.append(box_text)
        self.mainbox.append(box_auth)
        ## user: icon and name
        box_user = Gtk.Box(spacing=10, margin_top=6)
        self.box_user, self.names = box_user, names
        self.face = avatar(28, names[self.index], _real_name(names[self.index]))
        self.box_user.append(self.face)
        if len(names) > 1:
            self.account = popup_button([_real_name(n) for n in names], self.index, self._pick)
            self.account.set_hexpand(True)
            self.box_user.append(self.account)
        else:
            self.box_user.append(Gtk.Label(label=_real_name(names[self.index]), xalign=0, hexpand=True))
        self.mainbox.append(self.box_user)
        ##
        self.entry = password_field("Password")
        self.entry.remove_css_class("lk-field")
        self.entry.set_halign(Gtk.Align.FILL)
        self.entry.connect("activate", lambda *_: self._ok())
        self.mainbox.append(self.entry)
        self.error = Gtk.Label(xalign=0, visible=False, wrap=True)
        self.mainbox.append(self.error)
        ##
        buttons = Gtk.Box(spacing=8, halign=Gtk.Align.END, margin_top=4)
        cancel = push_button("Cancel", lambda: self.finish(False))
        self.ok = push_button("OK", self._ok, "default")
        buttons.append(cancel)
        buttons.append(self.ok)
        self.mainbox.append(buttons)
        ##
        self.set_child(self.mainbox)
        keys = Gtk.EventControllerKey()
        keys.connect("key-pressed", lambda _c, kv, *_: kv == 0xff1b and (self.finish(False), True)[1])
        self.add_controller(keys)
        #
        # signal.signal(signal.SIGINT, self.sigtype_handler)
        # signal.signal(signal.SIGTERM, self.sigtype_handler)
        #
        self.connect("realize", self.on_realize)
        ###########
        self.connect("unmap", self.on_unmap)
        #
        if USE_XHOST:
            try:
                subprocess.Popen(["xhost","+SI:localuser:root"], env=os.environ.copy()) # xhost + local: # xhost +SI:localuser:root
            except:
                pass
        ###########
        ret = self.check_permissions("org.freedesktop.policykit.exec")
        if ret == "pkauthorized":
            self.present()
            self.entry.grab_focus()
        else:
            self.destroy()
    
    def on_unmap(self, _w):
        GLib.timeout_add(10000, self.on_unmap_f)
        
    def on_unmap_f(self):
        if USE_XHOST:
            try:
                subprocess.Popen(["xhost","-SI:localuser:root"], env=os.environ.copy()) # xhost + local: # xhost +SI:localuser:root
            except:
                pass
    
    def check_permissions(self, action_id):
        authority = Polkit.Authority.get_sync(None)
        # Polkit.Authority.get_async(None, callback_funzione, data)
        subject = Polkit.UnixProcess.new_for_owner(os.getpid(), 0, -1)
        try:
            result = authority.check_authorization_sync(
                subject,
                action_id,
                None,
                Polkit.CheckAuthorizationFlags.NONE,
                None
            )
            if result.get_is_authorized():
                # print("✅ The user is already authorized for: {}".format(action_id))
                return True
            elif result.get_is_challenge():
                # print("🔑 The user is authorized for: {}".format(action_id))
                return "pkauthorized"
            else:
                # print("❌ The user cannot access for: {}".format(action_id))
                main_app.msg_simple(PKNOAUTH)
                return False
        except Exception as E:
            main_app.msg_simple("{}:\n{}".format(PKERROR,str(E)))
            return False
    
    # def sigtype_handler(self, sig, frame):
        # if sig == signal.SIGINT or sig == signal.SIGTERM:
            # self.on_close()
    
    def on_realize(self, w):
        self.set_default_size(BWIDTH, 100)
    
    def on_close(self, w=None):
        quit_()
        self.close()
    
    def _pick(self, i):
        self.index = i
        self._cancel_session()
        face = avatar(28, self.names[i], _real_name(self.names[i]))
        self.box_user.insert_child_after(face, self.face)
        self.box_user.remove(self.face)
        self.face = face

    def _ok(self):
        if not self.entry.get_text():
            return
        self.ok.set_sensitive(False)
        self.entry.set_sensitive(False)
        self.error.set_visible(False)
        self._cancel_session()
        s = self.session = PolkitAgent.Session.new(self.identities[self.index], self.cookie)
        s.connect("request", lambda sess, _prompt, _echo: sess.response(self.entry.get_text()))
        s.connect("show-error", lambda _s, text: self._say(text))
        s.connect("completed", self._completed)
        s.initiate()

    def _completed(self, _s, gained):
        done_session, self.session = self.session, None
        GLib.idle_add(lambda: (done_session and None, False)[1])
        if gained:
            self.finish(True)
            return
        self.ok.set_sensitive(True)
        self.entry.set_sensitive(True)
        self.entry.set_text("")
        self.entry.grab_focus()
        if not self.error.get_visible():
            self._say("Sorry, try again.")
        # shake(self.entry)

    def _say(self, text):
        self.error.set_label(text)
        self.error.set_visible(True)

    def _cancel_session(self):
        if self.session is not None:
            s, self.session = self.session, None
            try:
                s.cancel()
            except GLib.Error:
                pass

    def finish(self, ok: bool) -> None:
        if self.finished:
            return
        self.finished = True
        self._cancel_session()
        self.destroy()
        self.done_cb(ok)

if USE_POLKIT:
    register(None)

#####################
owner_id = None

class Application(Gtk.Application):
    """ Main Aplication class """

    def __init__(self):
        super().__init__(application_id='org.example.wbar4',
                         flags=Gio.ApplicationFlags.FLAGS_NONE)

    def do_activate(self):
        win = self.props.active_window
        if not win:
            win = MyWindow(application=self)
            
            if USE_TRAY:
                global owner_id
                owner_id = Gio.bus_own_name(
                        Gio.BusType.SESSION,
                        NODE_INFO.interfaces[0].name,
                        Gio.BusNameOwnerFlags.NONE,
                        win.on_bus_acquired,
                        None,
                        win.on_name_lost,
                        )
            
        win.present()
        

def main():
    """ Run the main application"""
    app = Application()
    return app.run(sys.argv)


def main2():
    win = MyWindow(application=None)
            
    if USE_TRAY:
        global owner_id
        owner_id = Gio.bus_own_name(
                Gio.BusType.SESSION,
                NODE_INFO.interfaces[0].name,
                Gio.BusNameOwnerFlags.NONE,
                win.on_bus_acquired,
                None,
                win.on_name_lost,
                )
        
    win.present()
    loop = GLib.MainContext().default()
    while QUIT:
        loop.iteration(True)

try:
    if USE_VOLUME == 1:
        asyncio.set_event_loop_policy(GLibEventLoopPolicy())
    #
    # main()
    main2()
    
finally:
    if USE_TRAY and owner_id != None:
        Gio.bus_unown_name(owner_id)
