# -*- coding: utf-8 -*-
# TacticalCitadelHUD - ModsAPI backend (API_v1.0)

API_VERSION = 'API_v1.0'
MOD_NAME = 'TacticalCitadelHUD'
MOD_VERSION = '1.2.1'
COMPONENT_KEY = 'modTacticalCitadelHUD'
SHIP_COMP_PREFIX = 'modTchShip_'
CODE_COMP_PREFIX = 'modTchCode_'
CONFIG_FILE = 'config.json'

try:
    import Keys
except Exception:
    Keys = None

try:
    import events, ui, utils, dataHub, constants, battle, callbacks
except Exception:
    pass

import math
import re

import citadel_db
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

PANEL_WIDTH = 296.0
PANEL_HEIGHT = 195.0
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


def _extract_numeric(val):
    if val is None:
        return 0.0
    if isinstance(val, (int, float)):
        return float(val)
    inner = _safe_get(val, 'value', None)
    if isinstance(inner, (int, float)):
        return float(inner)
    try:
        return float(val)
    except Exception:
        return 0.0


def _normalize_caliber_mm(raw_val):
    v = _extract_numeric(raw_val)
    if v <= 0:
        return 0
    if v < 5.0:
        v = v * 1000.0
    if 20.0 <= v <= 1000.0:
        return int(round(v))
    return 0


def _try_localize(name_ids, short_name=''):
    keys_to_try = []
    if name_ids:
        nid = str(name_ids)
        keys_to_try.append(nid + '_FULL')
        keys_to_try.append(nid)
    if short_name:
        sn = str(short_name)
        if not sn.startswith('IDS_'):
            sn = 'IDS_' + sn
        if (sn + '_FULL') not in keys_to_try:
            keys_to_try.append(sn + '_FULL')
        if sn not in keys_to_try:
            keys_to_try.append(sn)
    if not keys_to_try:
        return ''
    for fn_name in ('localize', 'getLocalizedText', 'tr'):
        fn = getattr(utils, fn_name, None)
        if callable(fn):
            for k in keys_to_try:
                try:
                    res = fn(k)
                    if res and str(res) != k and ('_FULL' not in str(res)):
                        return res
                except Exception:
                    pass
    return ''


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


class TacticalCitadelHUDController(object):

    def __init__(self):
        self._metaEntityId = None
        self._shipEntityIds = {}
        self._inBattle = False
        self._refreshTimers = []
        self._config = dict(DEFAULT_CONFIG)
        self._lastMetaPayload = {}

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
            'Locale detected: %s=%s -> active: %s (config=%s)'
            % (lang_src, lang_raw, self._lang, self._config.get('language', 'auto'))
        )
        logInfo(
            'Loaded Standalone v%s (%s) | Lang: %s | Citadel DB: %d | Ship codes: %d | Nation+Class: %d'
            % (
                MOD_VERSION,
                API_VERSION,
                self._lang,
                len(citadel_db.SHIP_CITADEL_DB),
                len(citadel_db.SHIP_CODE_TO_NAME),
                len(citadel_db.NATION_CLASS_CITADEL_DEFAULTS),
            )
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
                self._lastDragStartNonce = _safe_get(cbw, 'tchDragStart', 0)
                self._lastDragStopNonce = _safe_get(cbw, 'tchDragStop', 0)
                self._lastLangCycleNonce = _safe_get(cbw, 'tchLangCycle', 0)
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
            logInfo(
                'Locale updated (%s): active=%s (saved=%s)'
                % (reason or 'manual', self._lang, str(save_to_config))
            )
            if self._inBattle:
                self._syncBattleData(logSummary=False)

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
            det_idx = _safe_get(cbw, 'tchDetectedLang', 0)
            if det_idx and det_idx != self._lastDetectedLangIdx:
                self._lastDetectedLangIdx = det_idx
                if str(self._config.get('language', 'auto')).strip().lower() == 'auto':
                    i = int(det_idx) - 1
                    if 0 <= i < len(EU_LANG_ORDER):
                        detected_code = EU_LANG_ORDER[i]
                        if detected_code != self._lang:
                            self._applyLanguage(detected_code, save_to_config=False, reason='ui_IDS_BATTLES')

            # Language button click
            lang_nonce = _safe_get(cbw, 'tchLangCycle', 0)
            if self._lastLangCycleNonce is not None and lang_nonce != self._lastLangCycleNonce:
                self._lastLangCycleNonce = lang_nonce
                self._cycleLanguage(reason='hud_button')

            # Drag stop
            stop_nonce = _safe_get(cbw, 'tchDragStop', 0)
            if self._lastDragStopNonce is not None and stop_nonce != self._lastDragStopNonce:
                self._lastDragStopNonce = stop_nonce
                if self._isDragging:
                    self._stopDrag(save=True)

            # Drag start
            start_nonce = _safe_get(cbw, 'tchDragStart', 0)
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
        self._pushMetaPosition()

    def _stopDrag(self, save=True):
        if not self._isDragging:
            return
        self._isDragging = False
        self._dragGrabOffset = None
        if save:
            self._saveConfig()
        self._pushMetaPosition()

    def _pushMetaPosition(self):
        if not self._lastMetaPayload:
            return
        self._lastMetaPayload['offsetX'] = int(self._config['offsetX'])
        self._lastMetaPayload['offsetY'] = int(self._config['offsetY'])
        self._lastMetaPayload['visible'] = bool(self._config['visible'])
        self._lastMetaPayload['isDragging'] = bool(self._isDragging)
        self._publishMeta(self._lastMetaPayload)

    # DataHub publishing
    def _publishMeta(self, data):
        try:
            if self._metaEntityId is None:
                self._metaEntityId = ui.createUiElement()
                ui.addDataComponentWithId(self._metaEntityId, COMPONENT_KEY, dict(data))
            else:
                ui.updateUiElementData(self._metaEntityId, dict(data))
        except Exception as e:
            logError('DataHub publishMeta failed: %r' % (e,))

    def _publishShipComponent(self, comp_key, entry_dict):
        try:
            eid = self._shipEntityIds.get(comp_key)
            if eid is None:
                eid = ui.createUiElement()
                ui.addDataComponentWithId(eid, comp_key, dict(entry_dict))
                self._shipEntityIds[comp_key] = eid
            else:
                ui.updateUiElementData(eid, dict(entry_dict))
        except Exception as e:
            logError('DataHub publishShipComponent(%s) failed: %r' % (comp_key, e))

    def _removeUiEntities(self):
        if self._metaEntityId is not None:
            try:
                ui.deleteUiElement(self._metaEntityId)
            except Exception:
                pass
            self._metaEntityId = None
        for comp_key, eid in self._shipEntityIds.items():
            try:
                ui.deleteUiElement(eid)
            except Exception:
                pass
        self._shipEntityIds = {}

    def _cancelTimers(self):
        for handle in self._refreshTimers:
            try:
                callbacks.cancel(handle)
            except Exception:
                pass
        self._refreshTimers = []

    def _scheduleRefresh(self, delaySec):
        try:
            handle = callbacks.callback(delaySec, self._onDelayedRefresh)
            self._refreshTimers.append(handle)
        except Exception:
            pass

    # Battle Lifecycle
    def _onBattleEnter(self, *args):
        self._inBattle = True
        self._isDragging = False
        self._dragGrabOffset = None
        self._cancelTimers()
        self._attachUserPrefsListener()
        self._syncBattleData(logSummary=True)
        self._scheduleRefresh(1.5)
        self._scheduleRefresh(4.0)

    def _onDelayedRefresh(self):
        if not self._inBattle:
            return
        self._syncBattleData(logSummary=False)

    def _onBattleLeave(self, *args):
        self._inBattle = False
        self._stopDrag(save=True)
        self._detachUserPrefsListener()
        self._cancelTimers()
        self._removeUiEntities()
        self._lastMetaPayload = {}

    # Caliber and shell speed extraction
    def _extractCaliberFromTTX(self, shipTTX):
        caliber_mm = 0
        shell_speed = 0
        if shipTTX is None:
            return (0, 0)

        artillery = _safe_get(shipTTX, 'artillery', None)
        if artillery is None:
            return (0, 0)

        for field in ('caliber', 'mgCaliber', 'mainCaliber', 'barrelDiameter', 'gunCaliber'):
            cal = _normalize_caliber_mm(_safe_get(artillery, field, None))
            if cal > 0:
                caliber_mm = cal
                break

        shell_candidates = []
        for sfield in ('shellAP', 'apShell', 'AP', 'mainShell', 'shell', 'shellHE', 'shellCS'):
            s_obj = _safe_get(artillery, sfield, None)
            if s_obj is not None:
                shell_candidates.append(s_obj)

        shells_list = _safe_get(artillery, 'shells', None)
        if shells_list is not None:
            try:
                for item in shells_list:
                    shell_candidates.append(item)
            except Exception:
                pass

        for s_obj in shell_candidates:
            if caliber_mm <= 0:
                for cfield in ('caliber', 'bulletDiametr', 'bulletDiameter', 'diameter'):
                    cal = _normalize_caliber_mm(_safe_get(s_obj, cfield, None))
                    if cal > 0:
                        caliber_mm = cal
                        break
            if shell_speed <= 0:
                for vfield in ('speed', 'bulletSpeed', 'shellSpeed', 'muzzleVelocity'):
                    spd = _extract_numeric(_safe_get(s_obj, vfield, None))
                    if 200.0 <= spd <= 2500.0:
                        shell_speed = int(round(spd))
                        break

        if caliber_mm <= 0:
            for gfield in ('guns', 'mainGuns', 'turrets', 'artilleryTurrets'):
                g_list = _safe_get(artillery, gfield, None)
                if g_list is not None:
                    try:
                        for gun in g_list:
                            for cfield in ('caliber', 'barrelDiameter', 'diameter'):
                                cal = _normalize_caliber_mm(_safe_get(gun, cfield, None))
                                if cal > 0:
                                    caliber_mm = cal
                                    break
                            if caliber_mm > 0:
                                break
                    except Exception:
                        pass
                if caliber_mm > 0:
                    break

        return (caliber_mm, shell_speed)

    def _extractCaliberFromShipObj(self, ship_obj):
        if ship_obj is None:
            return 0
        for cfield in ('caliber', 'mainCaliber', 'mgCaliber', 'barrelDiameter', 'gunCaliber'):
            cal = _normalize_caliber_mm(_safe_get(ship_obj, cfield, None))
            if cal > 0:
                return cal
        for nested in ('shipTTX', 'params', 'ttx'):
            sub = _safe_get(ship_obj, nested, None)
            if sub is not None:
                cal, _ = self._extractCaliberFromTTX(sub)
                if cal > 0:
                    return cal
        if _safe_get(ship_obj, 'artillery', None) is not None:
            cal, _ = self._extractCaliberFromTTX(ship_obj)
            if cal > 0:
                return cal
        return 0

    def _collectAllShipTTXCalibers(self):
        cal_map = {}
        CC = getattr(constants, 'UiComponents', None)
        if CC is None:
            return cal_map

        for comp_name in ('shipBattleInfo', 'mods_ShipParamsInBattle'):
            try:
                comp_key = getattr(CC, comp_name, None)
                if comp_key is None:
                    continue
                for entity in dataHub.getEntityCollections(comp_name):
                    comp = entity[comp_key]
                    ttx = _safe_get(comp, 'shipTTX', None)
                    if ttx is None:
                        continue
                    cal, spd = self._extractCaliberFromTTX(ttx)
                    if cal <= 0 and spd <= 0:
                        continue
                    for id_field in ('avatarId', 'playerId', 'shipId', 'vehicleId', 'id'):
                        cid = _safe_get(comp, id_field, None)
                        if cid is not None and cid != '' and cid != 0:
                            skey = str(cid)
                            prev = cal_map.get(skey)
                            if prev is None or (cal > 0 and prev[0] <= 0):
                                cal_map[skey] = (cal, spd)
            except Exception:
                pass
        return cal_map

    def _findSelfTTX(self, selfPlayerId):
        CC = getattr(constants, 'UiComponents', None)
        if CC is None:
            return None

        for comp_name in ('shipBattleInfo', 'mods_ShipParamsInBattle'):
            try:
                comp_key = getattr(CC, comp_name, None)
                if comp_key is None:
                    continue
                for entity in dataHub.getEntityCollections(comp_name):
                    comp = entity[comp_key]
                    pid = _safe_get(comp, 'playerId', None)
                    if pid is None:
                        pid = _safe_get(comp, 'avatarId', None)
                    if pid == selfPlayerId:
                        ttx = _safe_get(comp, 'shipTTX', None)
                        if ttx is not None:
                            return ttx
            except Exception:
                pass
        return None

    def _collectPlayersFromApi(self):
        by_key = {}

        def _merge_record(id_keys, ship_id, short_name, name_ids, raw_name, subtype, level, nation, caliber_mm=0):
            primary = None
            for k in id_keys:
                if k in by_key:
                    primary = k
                    break
            if primary is None:
                primary = id_keys[0] if id_keys else (short_name or str(ship_id))
            if not primary:
                return

            existing = by_key.get(primary)
            if existing is None:
                by_key[primary] = {
                    'idKeys': list(id_keys),
                    'shipId': ship_id,
                    'shortName': short_name,
                    'nameIDS': name_ids,
                    'name': str(raw_name),
                    'subtype': subtype,
                    'level': level,
                    'nation': nation,
                    'caliberMm': int(caliber_mm or 0),
                }
            else:
                for k in id_keys:
                    if k not in existing['idKeys']:
                        existing['idKeys'].append(k)
                if ship_id and not existing['shipId']:
                    existing['shipId'] = ship_id
                if short_name and not existing['shortName']:
                    existing['shortName'] = short_name
                if name_ids and not existing['nameIDS']:
                    existing['nameIDS'] = name_ids
                if raw_name and (not existing['name'] or existing['name'].startswith('IDS_')):
                    existing['name'] = str(raw_name)
                if nation and not existing['nation']:
                    existing['nation'] = nation
                if subtype and existing['subtype'] == 'Cruiser' and subtype != 'Cruiser':
                    existing['subtype'] = subtype
                if level and level != 8 and existing['level'] == 8:
                    existing['level'] = level
                if caliber_mm and caliber_mm > 0 and existing.get('caliberMm', 0) <= 0:
                    existing['caliberMm'] = int(caliber_mm)

        try:
            CC = getattr(constants, 'UiComponents', None)
            if CC is not None:
                av_key = getattr(CC, 'avatar', None)
                if av_key is not None:
                    for entity in dataHub.getEntityCollections('avatar'):
                        av = entity[av_key]
                        avatar_id = _safe_get(av, 'id', None)
                        ship_ref = _safe_get(av, 'ship', None)
                        ship_obj = _safe_get(_safe_get(ship_ref, 'ref', None), 'ship', None)
                        if ship_obj is None:
                            continue
                        ship_id = _safe_get(ship_obj, 'id', 0) or 0
                        short_name = str(_safe_get(ship_obj, 'shortName', '') or '')
                        name_ids = str(_safe_get(ship_obj, 'nameIDS', '') or '')
                        loc_name = _try_localize(name_ids, short_name)
                        raw_name = loc_name or _safe_get(ship_obj, 'name', '') or name_ids or short_name
                        subtype = str(_safe_get(ship_obj, 'subtype', 'Cruiser') or 'Cruiser')
                        level = int(_safe_get(ship_obj, 'level', 8) or 8)
                        nation = str(
                            _safe_get(ship_obj, 'nation', '')
                            or _safe_get(ship_obj, 'flagName', '')
                            or ''
                        )
                        cal_mm = self._extractCaliberFromShipObj(ship_obj)
                        id_keys = [str(avatar_id)] if avatar_id is not None else []
                        _merge_record(id_keys, ship_id, short_name, name_ids, raw_name, subtype, level, nation, cal_mm)
        except Exception:
            pass

        try:
            players = battle.getPlayersInfo()
            if players:
                iter_pairs = players.iteritems() if isinstance(players, dict) else [(None, p) for p in players]
                for dict_key, p in iter_pairs:
                    ship_info = _safe_get(p, 'shipInfo', None)
                    if ship_info is None:
                        continue
                    p_id = _safe_get(p, 'id', None)
                    av_id = _safe_get(p, 'avatarId', None)
                    veh_id = _safe_get(p, 'vehicleId', None)
                    ship_id = _safe_get(ship_info, 'id', 0) or _safe_get(p, 'shipId', 0) or 0
                    short_name = str(_safe_get(ship_info, 'shortName', '') or '')
                    name_ids = str(_safe_get(ship_info, 'nameIDS', '') or '')
                    loc_name = _try_localize(name_ids, short_name)
                    raw_name = (
                        loc_name
                        or _safe_get(ship_info, 'fullName', '')
                        or _safe_get(ship_info, 'name', '')
                        or name_ids
                        or short_name
                    )
                    subtype = str(_safe_get(ship_info, 'subtype', 'Cruiser') or 'Cruiser')
                    level = int(_safe_get(ship_info, 'level', 8) or 8)
                    nation = str(
                        _safe_get(ship_info, 'nation', '')
                        or _safe_get(ship_info, 'flagName', '')
                        or ''
                    )
                    cal_mm = self._extractCaliberFromShipObj(ship_info)
                    id_keys = []
                    for candidate_id in (dict_key, av_id, p_id, veh_id):
                        if candidate_id is not None and candidate_id != '':
                            s = str(candidate_id)
                            if s not in id_keys:
                                id_keys.append(s)
                    _merge_record(id_keys, ship_id, short_name, name_ids, raw_name, subtype, level, nation, cal_mm)
        except Exception as e:
            logError('getPlayersInfo read warning: %r' % (e,))

        return list(by_key.values())

    def _resolveSelfInfo(self):
        self_id = 0
        self_ship_name = ''
        self_short_name = ''
        self_subtype = ''
        self_level = 8
        self_nation = ''
        caliber_mm = 0
        shell_speed = 0

        try:
            self_player = battle.getSelfPlayerInfo()
            if self_player is not None:
                self_id = _safe_get(self_player, 'id', 0) or 0
                ship_info = _safe_get(self_player, 'shipInfo', None)
                if ship_info is not None:
                    self_short_name = str(_safe_get(ship_info, 'shortName', '') or '')
                    name_ids = str(_safe_get(ship_info, 'nameIDS', '') or '')
                    self_ship_name = str(
                        _try_localize(name_ids, self_short_name)
                        or _safe_get(ship_info, 'name', '')
                        or name_ids
                        or self_short_name
                    )
                    self_subtype = str(_safe_get(ship_info, 'subtype', '') or '')
                    self_level = int(_safe_get(ship_info, 'level', 8) or 8)
                    self_nation = str(
                        _safe_get(ship_info, 'nation', '')
                        or _safe_get(ship_info, 'flagName', '')
                        or ''
                    )
                    for cfield in ('caliber', 'mainCaliber', 'mgCaliber', 'barrelDiameter'):
                        cal = _normalize_caliber_mm(_safe_get(ship_info, cfield, None))
                        if cal > 0:
                            caliber_mm = cal
                            break
        except Exception as e:
            logError('getSelfPlayerInfo warning: %r' % (e,))

        if self_id:
            ttx = self._findSelfTTX(self_id)
            ttx_cal, ttx_spd = self._extractCaliberFromTTX(ttx)
            if ttx_cal > 0:
                caliber_mm = ttx_cal
            if ttx_spd > 0:
                shell_speed = ttx_spd

        db_self = citadel_db.lookup_ship(
            self_ship_name,
            short_name=self_short_name,
            nation=self_nation,
            subtype=self_subtype,
            tier=self_level,
            lang=self._lang,
        )
        if caliber_mm <= 0 and db_self.get('caliberMm', 0) > 0:
            caliber_mm = int(db_self['caliberMm'])
        if shell_speed <= 0 and db_self.get('shellSpeed', 0) > 0:
            shell_speed = int(db_self['shellSpeed'])

        om_ratio = round(caliber_mm / 14.3, 1) if caliber_mm > 0 else 0.0
        om_max_mm = int(math.floor(caliber_mm / 14.3)) if caliber_mm > 0 else 0

        return {
            'selfId': self_id,
            'selfShipName': self_ship_name,
            'selfResolvedName': db_self.get('resolvedName', self_short_name),
            'selfShortName': self_short_name,
            'selfCaliberMm': int(caliber_mm),
            'selfOvermatchMm': int(om_max_mm),
            'selfOvermatchExact': float(om_ratio),
            'selfShellSpeed': int(shell_speed),
        }

    def _syncBattleData(self, logSummary=False):
        try:
            player_records = self._collectPlayersFromApi()
            ttx_calibers = self._collectAllShipTTXCalibers()
            self_info = self._resolveSelfInfo()
            self_caliber = self_info['selfCaliberMm']
            ice_word = localization.t(self._lang, 'ice_short')

            sample_logs = []
            published_keys = set()

            for rec in player_records:
                target_cal = int(rec.get('caliberMm', 0) or 0)
                if target_cal <= 0 and ttx_calibers:
                    for cid in list(rec['idKeys']) + ([str(rec['shipId'])] if rec.get('shipId') else []):
                        pair = ttx_calibers.get(str(cid))
                        if pair and pair[0] > 0:
                            target_cal = int(pair[0])
                            break

                info = citadel_db.lookup_ship(
                    rec['name'],
                    short_name=rec['shortName'],
                    nation=rec['nation'],
                    subtype=rec['subtype'],
                    tier=rec['level'],
                    lang=self._lang,
                    caliber_mm=target_cal,
                )
                om = citadel_db.calc_overmatch(
                    self_caliber,
                    info['bowMm'],
                    info['sternMm'],
                    info['icebreakerMm'],
                    lang=self._lang,
                )

                if info['icebreakerMm'] > 0:
                    armor_text = '%d/%dmm (+%dmm %s)' % (
                        info['bowMm'], info['sternMm'], info['icebreakerMm'], ice_word
                    )
                else:
                    armor_text = '%d / %d mm' % (info['bowMm'], info['sternMm'])

                entry = {
                    'ready': True,
                    'bowMm': int(info['bowMm']),
                    'sternMm': int(info['sternMm']),
                    'icebreakerMm': int(info['icebreakerMm']),
                    'armorText': str(armor_text),
                    'canOvermatch': bool(om['canOvermatch']),
                    'omState': str(om['omState']),
                    'omText': str(om['omText']),
                    'omColor': int(om['omColor']),
                    'citadelLabel': str(info['citadelLabel']),
                    'citadelTip': str(info['citadelTip']),
                    'citadelColor': int(info['citadelColor']),
                    'matchSource': str(info.get('matchSource', 'class_default')),
                }

                # Publish per-ship flat components
                for k in rec['idKeys']:
                    if k:
                        ckey = SHIP_COMP_PREFIX + str(k)
                        if ckey not in published_keys:
                            self._publishShipComponent(ckey, entry)
                            published_keys.add(ckey)

                if rec['shortName']:
                    ckey = CODE_COMP_PREFIX + str(rec['shortName'])
                    if ckey not in published_keys:
                        self._publishShipComponent(ckey, entry)
                        published_keys.add(ckey)

                if len(sample_logs) < 4:
                    sample_logs.append(
                        'sn=%s -> %s | av=%s | bow=%dmm | src=%s | citadel=%s'
                        % (
                            rec['shortName'],
                            info.get('resolvedName', '?'),
                            ','.join(rec['idKeys'][:1]),
                            info['bowMm'],
                            info.get('matchSource', '?'),
                            info['citadelLabel'],
                        )
                    )

            # Include localized labels on meta component
            meta_payload = {
                'ready': True,
                'lang': str(self._lang),
                'langUpper': str(self._lang).upper(),
                'offsetX': int(self._config['offsetX']),
                'offsetY': int(self._config['offsetY']),
                'visible': bool(self._config['visible']),
                'isDragging': bool(self._isDragging),
                'selfCaliberMm': self_info['selfCaliberMm'],
                'selfOvermatchMm': self_info['selfOvermatchMm'],
                'selfOvermatchExact': self_info['selfOvermatchExact'],
                'selfShellSpeed': self_info['selfShellSpeed'],
            }
            for lk, lv in self._locBundle.items():
                meta_payload['loc_' + str(lk)] = str(lv)

            self._lastMetaPayload = meta_payload
            self._publishMeta(meta_payload)

            if logSummary:
                logInfo(
                    'Battle sync complete | Lang: %s | Self: %s -> %s (%dmm, OM %dmm) | Players: %d | Ship components: %d | Sample: [%s]'
                    % (
                        self._lang,
                        self_info['selfShortName'] or 'Unknown',
                        self_info['selfResolvedName'] or 'Unknown',
                        self_info['selfCaliberMm'],
                        self_info['selfOvermatchMm'],
                        len(player_records),
                        len(published_keys),
                        '; '.join(sample_logs),
                    )
                )
        except Exception as e:
            logError('_syncBattleData failed: %r' % (e,))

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
                self._pushMetaPosition()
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
                self._pushMetaPosition()
        except Exception as e:
            logError('Key event handler error: %r' % (e,))


gTacticalCitadelHUD = TacticalCitadelHUDController()
