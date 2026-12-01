# -*- coding: utf-8 -*-
# ApproxAngleHUD - ModsAPI backend (API_v1.0)

API_VERSION = 'API_v1.0'
MOD_NAME = 'ApproxAngleHUD'
MOD_VERSION = '1.0.0'
COMPONENT_KEY = 'modApproxAngleHUD'
CONFIG_FILE = 'config.json'

try:
    import Keys
except Exception:
    Keys = None

try:
    import events, ui, utils, dataHub, constants
except Exception:
    pass

import re

import localization


# Language order matching Unbound 2 IDS_BATTLES probe (1..11)
EU_LANG_ORDER = ('en', 'tr', 'de', 'fr', 'pl', 'es', 'it', 'cs', 'nl', 'uk', 'ru')

# DirectInput key code fallbacks
_KEY_H = getattr(Keys, 'KEY_H', 35)
_KEY_L = getattr(Keys, 'KEY_L', 38)
_KEY_R = getattr(Keys, 'KEY_R', 19)
_KEY_UP = getattr(Keys, 'KEY_UPARROW', 200)
_KEY_DOWN = getattr(Keys, 'KEY_DOWNARROW', 208)
_KEY_LEFT = getattr(Keys, 'KEY_LEFTARROW', 203)
_KEY_RIGHT = getattr(Keys, 'KEY_RIGHTARROW', 205)
_KEY_LEFTMOUSE = getattr(Keys, 'KEY_LEFTMOUSE', 256)
_KEY_LCONTROL = getattr(Keys, 'KEY_LCONTROL', 29)
_KEY_RCONTROL = getattr(Keys, 'KEY_RCONTROL', 157)

PANEL_WIDTH = 276.0
PANEL_HEIGHT = 128.0
DRAG_SNAP_PX = 20.0

DEFAULT_CONFIG = {
    'offsetX': 205,
    'offsetY': 115,
    'visible': True,
    'language': 'auto',
}


def logInfo(msg):
    try:
        utils.logInfo('[%s] %s' % (MOD_NAME, str(msg)))
    except Exception:
        pass


def logError(msg):
    try:
        utils.logError('[%s] ERROR: %s' % (MOD_NAME, str(msg)))
    except Exception:
        pass


def _safe_get(obj, attr, default=None):
    if obj is None:
        return default
    try:
        if isinstance(obj, dict):
            return obj.get(attr, default)
    except Exception:
        pass
    try:
        val = getattr(obj, attr)
        if val is not None:
            return val
    except Exception:
        pass
    try:
        return obj[attr]
    except Exception:
        return default


def _get_game_root_dir():
    try:
        mod_dir = str(utils.getModDir() or '').replace('\\', '/')
        marker = '/res_mods/'
        idx = mod_dir.lower().find(marker)
        if idx != -1:
            base = mod_dir[:idx]
            parts = [p for p in base.split('/') if p]
            if len(parts) >= 2:
                root_dir = '/'.join(parts[:-2])
                if base.startswith('/'):
                    root_dir = '/' + root_dir
                return root_dir
    except Exception:
        pass
    return ''


def _detect_client_language(config_lang='auto'):
    if config_lang and str(config_lang).strip().lower() != 'auto':
        norm = localization.normalize_lang(config_lang)
        return (norm, 'config.json', str(config_lang))

    for obj_name, obj in (('utils', utils), ('constants', constants)):
        for attr in ('getLanguage', 'getLocale', 'getClientLanguage', 'LANGUAGE', 'LOCALE'):
            val = getattr(obj, attr, None)
            if callable(val):
                try:
                    val = val()
                except Exception:
                    val = None
            if val and isinstance(val, basestring):
                norm = localization.normalize_lang(val)
                if norm:
                    return (norm, '%s.%s' % (obj_name, attr), str(val))

    root_dir = _get_game_root_dir()
    if root_dir:
        xml_probes = (
            (root_dir + '/game_info.xml', r'<(?:localization|language)>\s*([A-Za-z0-9_-]+)\s*</(?:localization|language)>'),
            (root_dir + '/preferences.xml', r'<locale>\s*([A-Za-z0-9_-]+)\s*</locale>'),
        )
        for path, pattern in xml_probes:
            try:
                if utils.isPathExists(path):
                    with open(path, 'rb') as f:
                        head = f.read(4096)
                    m = re.search(pattern, head)
                    if m:
                        raw = m.group(1)
                        return (localization.normalize_lang(raw), path.rsplit('/', 1)[-1], raw)
            except Exception:
                pass

    return (localization.DEFAULT_LANG, 'fallback_awaiting_ui_probe', 'none')


class ApproxAngleHUDController(object):

    def __init__(self):
        self._metaEntityId = None
        self._inBattle = False
        self._config = dict(DEFAULT_CONFIG)

        # Drag and UI pref-nonce state
        self._userPrefsComp = None
        self._isDragging = False
        self._shiftDown = False
        self._dragGrabOffset = None
        self._cursorX = None
        self._cursorY = None
        self._lastDragStartNonce = None
        self._lastDragStopNonce = None
        self._lastLangCycleNonce = None
        self._lastDetectedLangIdx = None

        self._loadConfig()
        self._lang, lang_src, lang_raw = _detect_client_language(self._config.get('language', 'auto'))
        self._locBundle = localization.get_bundle(self._lang)
        self._registerEvents()

        logInfo(
            'Loaded v%s (%s) | Locale: %s=%s -> %s'
            % (MOD_VERSION, API_VERSION, lang_src, lang_raw, self._lang)
        )

    # Config persistence
    def _loadConfig(self):
        try:
            modDir = utils.getModDir()
            if modDir and utils.isPathExists(modDir + '/' + CONFIG_FILE):
                with open(CONFIG_FILE, 'rb') as f:
                    loaded = utils.jsonDecode(f.read())
                if isinstance(loaded, dict):
                    if 'offsetX' in loaded:
                        self._config['offsetX'] = int(loaded['offsetX'])
                    if 'offsetY' in loaded:
                        self._config['offsetY'] = int(loaded['offsetY'])
                    if 'visible' in loaded:
                        self._config['visible'] = bool(loaded['visible'])
                    if 'language' in loaded and loaded['language']:
                        self._config['language'] = str(loaded['language'])
        except Exception as e:
            logError('Failed to load config.json: %r' % (e,))

    def _saveConfig(self):
        try:
            with open(CONFIG_FILE, 'wb') as f:
                f.write(utils.jsonEncode(self._config))
        except Exception as e:
            logError('Failed to save config.json: %r' % (e,))

    # Event registration
    def _registerEvents(self):
        try:
            events.onBattleStart(self._onBattleEnter)
            events.onBattleShown(self._onBattleEnter)
            events.onBattleEnd(self._onBattleLeave)
            events.onBattleQuit(self._onBattleLeave)
            events.onKeyEvent(self._onKeyEvent)
            events.onMouseEvent(self._onMouseEvent)
        except Exception as e:
            logError('Failed to register events: %r' % (e,))

    # Stage, mouse and userPrefs bridge
    def _getStageSize(self):
        try:
            entity = dataHub.getSingleEntity('stage')
            if entity:
                comp = entity[constants.UiComponents.stage]
                w = float(comp.width or 0)
                h = float(comp.height or 0)
                if w > 0 and h > 0:
                    return (w, h)
        except Exception:
            pass
        return (1920.0, 1080.0)

    def _isMouseActive(self):
        try:
            entity = dataHub.getSingleEntity('mouse')
            if entity:
                return bool(entity[constants.UiComponents.mouse].active)
        except Exception:
            pass
        return False

    def _readCbwPrefs(self):
        if self._userPrefsComp is None:
            return {}
        try:
            prefs = _safe_get(self._userPrefsComp, 'userPrefs', {}) or {}
            return _safe_get(prefs, 'chatBoxWidth', {}) or {}
        except Exception:
            return {}

    def _attachUserPrefsListener(self):
        self._detachUserPrefsListener()
        try:
            entity = dataHub.getSingleEntity('userPrefs')
            if entity:
                comp = entity[constants.UiComponents.userPrefs]
                self._userPrefsComp = comp
                # Snapshot existing nonces so persisted prefs do not fire on battle start
                cbw = self._readCbwPrefs()
                self._lastDragStartNonce = _safe_get(cbw, 'aahDragStart', 0)
                self._lastDragStopNonce = _safe_get(cbw, 'aahDragStop', 0)
                self._lastLangCycleNonce = _safe_get(cbw, 'aahLangCycle', 0)
                self._lastDetectedLangIdx = None
                comp.evUserPrefsChanged.add(self._onUserPrefsChanged)
        except Exception as e:
            logError('attachUserPrefsListener error: %r' % (e,))
            self._userPrefsComp = None

    def _detachUserPrefsListener(self):
        if self._userPrefsComp is not None:
            try:
                self._userPrefsComp.evUserPrefsChanged.remove(self._onUserPrefsChanged)
            except Exception:
                pass
            self._userPrefsComp = None

    def _applyLanguage(self, new_lang, save_to_config=False, reason=''):
        norm = localization.normalize_lang(new_lang)
        changed = (norm != self._lang)
        self._lang = norm
        self._locBundle = localization.get_bundle(self._lang)
        if save_to_config:
            self._config['language'] = self._lang
            self._saveConfig()
        if changed or save_to_config:
            logInfo('Locale updated (%s): %s (saved=%s)' % (reason or 'manual', self._lang, str(save_to_config)))
            if self._inBattle:
                self._publishState()

    def _cycleLanguage(self, reason='button'):
        try:
            idx = EU_LANG_ORDER.index(self._lang)
        except ValueError:
            idx = 0
        next_lang = EU_LANG_ORDER[(idx + 1) % len(EU_LANG_ORDER)]
        self._applyLanguage(next_lang, save_to_config=True, reason=reason)

    def _onUserPrefsChanged(self, *args):
        if not self._inBattle or self._userPrefsComp is None:
            return
        try:
            cbw = self._readCbwPrefs()

            # Client language from IDS_BATTLES probe
            det_idx = _safe_get(cbw, 'aahDetectedLang', 0)
            if det_idx and det_idx != self._lastDetectedLangIdx:
                self._lastDetectedLangIdx = det_idx
                if str(self._config.get('language', 'auto')).strip().lower() == 'auto':
                    i = int(det_idx) - 1
                    if 0 <= i < len(EU_LANG_ORDER):
                        detected_code = EU_LANG_ORDER[i]
                        if detected_code != self._lang:
                            self._applyLanguage(detected_code, save_to_config=False, reason='ui_IDS_BATTLES')

            # Language button click
            lang_nonce = _safe_get(cbw, 'aahLangCycle', 0)
            if self._lastLangCycleNonce is not None and lang_nonce != self._lastLangCycleNonce:
                self._lastLangCycleNonce = lang_nonce
                self._cycleLanguage(reason='hud_button')

            # Drag stop
            stop_nonce = _safe_get(cbw, 'aahDragStop', 0)
            if self._lastDragStopNonce is not None and stop_nonce != self._lastDragStopNonce:
                self._lastDragStopNonce = stop_nonce
                if self._isDragging:
                    self._stopDrag(save=True)

            # Drag start
            start_nonce = _safe_get(cbw, 'aahDragStart', 0)
            if self._lastDragStartNonce is not None and start_nonce != self._lastDragStartNonce:
                self._lastDragStartNonce = start_nonce
                if self._isMouseActive():
                    self._startDrag()
        except Exception as e:
            logError('_onUserPrefsChanged error: %r' % (e,))

    def _startDrag(self):
        self._isDragging = True
        self._dragGrabOffset = None
        if self._cursorX is not None and self._cursorY is not None:
            sw, sh = self._getStageSize()
            panel_left = (sw * 0.5) + float(self._config['offsetX'])
            panel_top = (sh * 0.5) + float(self._config['offsetY'])
            self._dragGrabOffset = (self._cursorX - panel_left, self._cursorY - panel_top)
        self._publishState()

    def _stopDrag(self, save=True):
        if not self._isDragging:
            return
        self._isDragging = False
        self._dragGrabOffset = None
        if save:
            self._saveConfig()
        self._publishState()

    # DataHub publishing (UI state and labels only)
    def _publishState(self):
        payload = {
            'ready': True,
            'lang': str(self._lang),
            'langUpper': str(self._lang).upper(),
            'offsetX': int(self._config['offsetX']),
            'offsetY': int(self._config['offsetY']),
            'visible': bool(self._config['visible']),
            'isDragging': bool(self._isDragging),
        }
        for lk, lv in self._locBundle.items():
            payload['loc_' + str(lk)] = str(lv)

        try:
            if self._metaEntityId is None:
                self._metaEntityId = ui.createUiElement()
                ui.addDataComponentWithId(self._metaEntityId, COMPONENT_KEY, payload)
            else:
                ui.updateUiElementData(self._metaEntityId, payload)
        except Exception as e:
            logError('DataHub publish failed: %r' % (e,))

    def _removeUiEntities(self):
        if self._metaEntityId is not None:
            try:
                ui.deleteUiElement(self._metaEntityId)
            except Exception:
                pass
            self._metaEntityId = None

    # Battle Lifecycle
    def _onBattleEnter(self, *args):
        self._inBattle = True
        self._isDragging = False
        self._dragGrabOffset = None
        self._attachUserPrefsListener()
        self._publishState()

    def _onBattleLeave(self, *args):
        self._inBattle = False
        self._stopDrag(save=True)
        self._detachUserPrefsListener()
        self._removeUiEntities()

    # Mouse drag and keyboard shortcuts
    def _onMouseEvent(self, event):
        if not self._inBattle or event is None:
            return
        try:
            cp = getattr(event, 'cursorPosition', None)
            if cp is None:
                return
            sw, sh = self._getStageSize()
            cx = (float(cp[0]) + 1.0) * 0.5 * sw
            cy = (1.0 - float(cp[1])) * 0.5 * sh
            self._cursorX = cx
            self._cursorY = cy

            if not self._isDragging:
                return

            if not self._isMouseActive():
                self._stopDrag(save=True)
                return

            if self._dragGrabOffset is None:
                panel_left = (sw * 0.5) + float(self._config['offsetX'])
                panel_top = (sh * 0.5) + float(self._config['offsetY'])
                self._dragGrabOffset = (cx - panel_left, cy - panel_top)

            new_left = cx - self._dragGrabOffset[0]
            new_top = cy - self._dragGrabOffset[1]

            if self._shiftDown:
                new_left = round(new_left / DRAG_SNAP_PX) * DRAG_SNAP_PX
                new_top = round(new_top / DRAG_SNAP_PX) * DRAG_SNAP_PX

            max_left = max(0.0, sw - PANEL_WIDTH)
            max_top = max(0.0, sh - PANEL_HEIGHT)
            new_left = max(0.0, min(new_left, max_left))
            new_top = max(0.0, min(new_top, max_top))

            new_ox = int(round(new_left - (sw * 0.5)))
            new_oy = int(round(new_top - (sh * 0.5)))
            if new_ox != self._config['offsetX'] or new_oy != self._config['offsetY']:
                self._config['offsetX'] = new_ox
                self._config['offsetY'] = new_oy
                self._publishState()
        except Exception as e:
            logError('Mouse event handler error: %r' % (e,))

    def _onKeyEvent(self, event):
        if not self._inBattle or event is None:
            return
        try:
            key = getattr(event, 'key', None)
            is_down = event.isKeyDown() if hasattr(event, 'isKeyDown') else True
            self._shiftDown = bool(event.isShiftDown()) if hasattr(event, 'isShiftDown') else self._shiftDown

            # Stop dragging when LMB or Ctrl is released
            if self._isDragging and not is_down and key in (_KEY_LEFTMOUSE, _KEY_LCONTROL, _KEY_RCONTROL):
                self._stopDrag(save=True)
                return

            if not is_down:
                return
            if not (hasattr(event, 'isAltDown') and event.isAltDown()):
                return

            step = 50 if self._shiftDown else 15
            changed = False

            if key == _KEY_L:
                self._cycleLanguage(reason='hotkey_AltL')
                return
            elif key == _KEY_H:
                self._config['visible'] = not self._config['visible']
                changed = True
            elif key == _KEY_R:
                self._config['offsetX'] = DEFAULT_CONFIG['offsetX']
                self._config['offsetY'] = DEFAULT_CONFIG['offsetY']
                self._config['visible'] = True
                changed = True
            elif key == _KEY_LEFT:
                self._config['offsetX'] -= step
                changed = True
            elif key == _KEY_RIGHT:
                self._config['offsetX'] += step
                changed = True
            elif key == _KEY_UP:
                self._config['offsetY'] -= step
                changed = True
            elif key == _KEY_DOWN:
                self._config['offsetY'] += step
                changed = True

            if changed:
                self._saveConfig()
                self._publishState()
        except Exception as e:
            logError('Key event handler error: %r' % (e,))


gApproxAngleHUD = ApproxAngleHUDController()
