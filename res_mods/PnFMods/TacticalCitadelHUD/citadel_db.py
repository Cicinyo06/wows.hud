# -*- coding: utf-8 -*-
# Static citadel, armor plating and 14.3 overmatch lookup tables.

import math
import re

import localization

try:
    import ship_codes
    SHIP_CODE_TO_NAME = ship_codes.SHIP_CODE_TO_NAME
except Exception:
    SHIP_CODE_TO_NAME = {}


# Citadel categories
CITADEL_CATEGORIES = {
    'underwater':    {'labelKey': 'cat_underwater',    'tipKey': 'tip_underwater',    'color': 0x4FC3F7},
    'turtleback':    {'labelKey': 'cat_turtleback',    'tipKey': 'tip_turtleback',    'color': 0xFFB74D},
    'high':          {'labelKey': 'cat_high',          'tipKey': 'tip_high',          'color': 0xFF5252},
    'spaced':        {'labelKey': 'cat_spaced',        'tipKey': 'tip_spaced',        'color': 0xCE93D8},
    'low_cruiser':   {'labelKey': 'cat_low_cruiser',   'tipKey': 'tip_low_cruiser',   'color': 0x4DD0E1},
    'no_citadel':    {'labelKey': 'cat_no_citadel',    'tipKey': 'tip_no_citadel',    'color': 0xB0BEC5},
    'class_default': {'labelKey': 'cat_class_default', 'tipKey': 'tip_class_default', 'color': 0xCBD5E1},
}


# Nation aliases and shortName prefixes
NATION_ALIASES = {
    'germany': 'germany', 'german': 'germany', 'de': 'germany',
    'uk': 'uk', 'britain': 'uk', 'great_britain': 'uk', 'united_kingdom': 'uk', 'gb': 'uk',
    'usa': 'usa', 'us': 'usa', 'america': 'usa', 'united_states': 'usa',
    'france': 'france', 'french': 'france', 'fr': 'france',
    'ussr': 'ussr', 'russia': 'ussr', 'soviet': 'ussr', 'ru': 'ussr',
    'japan': 'japan', 'japanese': 'japan', 'jp': 'japan',
    'italy': 'italy', 'italian': 'italy', 'it': 'italy',
    'pan_america': 'pan_america', 'panamerica': 'pan_america', 'pan_american': 'pan_america', 'south_america': 'pan_america',
    'pan_asia': 'pan_asia', 'panasia': 'pan_asia', 'pan_asian': 'pan_asia',
    'europe': 'europe', 'eu': 'europe',
    'netherlands': 'netherlands', 'holland': 'netherlands', 'nl': 'netherlands',
    'spain': 'spain', 'es': 'spain',
    'commonwealth': 'commonwealth', 'cw': 'commonwealth',
}

SHORTNAME_NATION_PREFIX = {
    'PG': 'germany', 'PB': 'uk', 'PA': 'usa', 'PF': 'france',
    'PR': 'ussr', 'PJ': 'japan', 'PI': 'italy', 'PV': 'pan_america',
    'PZ': 'pan_asia', 'PW': 'europe', 'PH': 'netherlands',
    'PS': 'spain', 'PU': 'commonwealth',
}

# Optional manual code overrides
SHIP_CODE_ALIASES = {}


# Nation + class citadel defaults
NATION_CLASS_CITADEL_DEFAULTS = {
    ('germany', 'Battleship'):     {'category': 'turtleback',  'labelKey': 'nc_de_bb',    'tipKey': 'tip_turtleback',  'color': 0xFFB74D},
    ('uk', 'Battleship'):          {'category': 'underwater',  'labelKey': 'nc_uk_bb',    'tipKey': 'tip_underwater',  'color': 0x4FC3F7},
    ('usa', 'Battleship'): [
        {'minTier': 8, 'maxTier': 11, 'category': 'underwater',    'labelKey': 'nc_us_bb_hi', 'tipKey': 'tip_us_bb_hi', 'color': 0x4FC3F7},
        {'minTier': 1, 'maxTier': 7,  'category': 'class_default', 'labelKey': 'nc_us_bb_lo', 'tipKey': 'tip_us_bb_lo', 'color': 0x90CAF9},
    ],
    ('france', 'Battleship'):      {'category': 'spaced',      'labelKey': 'nc_fr_bb',    'tipKey': 'tip_spaced',      'color': 0xCE93D8},
    ('ussr', 'Battleship'):        {'category': 'high',        'labelKey': 'nc_ru_bb',    'tipKey': 'tip_ru_bb',       'color': 0xFF5252},
    ('japan', 'Battleship'):       {'category': 'high',        'labelKey': 'nc_jp_bb',    'tipKey': 'tip_jp_bb',       'color': 0xFF6B6B},
    ('italy', 'Battleship'):       {'category': 'underwater',  'labelKey': 'nc_it_bb',    'tipKey': 'tip_underwater',  'color': 0x4FC3F7},
    ('pan_america', 'Battleship'): {'category': 'low_cruiser', 'labelKey': 'nc_pa_bb',    'tipKey': 'tip_low_cruiser', 'color': 0x4DD0E1},
    ('germany', 'Cruiser'):        {'category': 'turtleback',  'labelKey': 'nc_de_ca',    'tipKey': 'tip_de_ca',       'color': 0xFFB74D},
    ('france', 'Cruiser'):         {'category': 'spaced',      'labelKey': 'nc_fr_ca',    'tipKey': 'tip_spaced',      'color': 0xCE93D8},
    ('uk', 'Cruiser'):             {'category': 'high',        'labelKey': 'nc_uk_ca',    'tipKey': 'tip_high',        'color': 0xFF5252},
    ('ussr', 'Cruiser'):           {'category': 'high',        'labelKey': 'nc_ru_ca',    'tipKey': 'tip_high',        'color': 0xFF5252},
    ('japan', 'Cruiser'):          {'category': 'high',        'labelKey': 'nc_jp_ca',    'tipKey': 'tip_high',        'color': 0xFF5252},
    ('italy', 'Cruiser'):          {'category': 'high',        'labelKey': 'nc_it_ca',    'tipKey': 'tip_high',        'color': 0xFF5252},
}


# Class defaults and base plating table (mm)
CLASS_DEFAULT_CITADEL = {
    'Battleship': {'category': 'class_default', 'labelKey': 'cat_bb_general', 'tipKey': 'tip_bb_general', 'color': 0x90CAF9},
    'Cruiser':    {'category': 'high',          'labelKey': 'cat_ca_general', 'tipKey': 'tip_ca_general', 'color': 0xFF7043},
    'Destroyer':  {'category': 'no_citadel',    'labelKey': 'cat_dd_none',    'tipKey': 'tip_dd_general', 'color': 0xB0BEC5},
    'AirCarrier': {'category': 'high',          'labelKey': 'cat_cv_general', 'tipKey': 'tip_cv_general', 'color': 0xFF8A65},
    'Submarine':  {'category': 'no_citadel',    'labelKey': 'cat_ss_none',    'tipKey': 'tip_ss_general', 'color': 0xB0BEC5},
}

CLASS_TIER_ARMOR_DEFAULTS = {
    'Battleship': {11: (32, 32), 10: (32, 32), 9: (32, 32), 8: (32, 32), 7: (26, 26), 6: (26, 26), 5: (19, 19), 4: (16, 16), 3: (16, 16)},
    'Cruiser':    {11: (25, 25), 10: (25, 25), 9: (25, 25), 8: (25, 25), 7: (16, 16), 6: (16, 16), 5: (13, 13), 4: (10, 10), 3: (10, 10)},
    'Destroyer':  {11: (19, 19), 10: (19, 19), 9: (19, 19), 8: (19, 19), 7: (16, 16), 6: (16, 16), 5: (13, 13), 4: (10, 10), 3: (10, 10)},
    'AirCarrier': {11: (21, 21), 10: (21, 21), 9: (19, 19), 8: (19, 19), 7: (16, 16), 6: (16, 16), 5: (13, 13), 4: (13, 13)},
    'Submarine':  {11: (19, 19), 10: (19, 19), 9: (19, 19), 8: (16, 16), 7: (16, 16), 6: (16, 16)},
}


# Ship-specific armor and citadel table
SHIP_CITADEL_DB = {
    # BATTLESHIPS - UNDERWATER / SPACED / THIN-BOW (25-27mm)
    'conqueror':          {'category': 'underwater', 'bow': 32, 'stern': 32, 'icebreaker': 0,  'caliber': 419, 'speed': 805},
    'thunderer':          {'category': 'underwater', 'bow': 32, 'stern': 32, 'icebreaker': 0,  'caliber': 457, 'speed': 762},
    'st vincent':         {'category': 'underwater', 'bow': 25, 'stern': 25, 'icebreaker': 0,  'tipKey': 'tip_soft_bow_bb', 'caliber': 457, 'speed': 762},
    'duncan':             {'category': 'underwater', 'bow': 25, 'stern': 25, 'icebreaker': 0,  'tipKey': 'tip_soft_bow_bb', 'caliber': 419, 'speed': 805},
    'hawke':              {'category': 'underwater', 'bow': 25, 'stern': 25, 'icebreaker': 0,  'tipKey': 'tip_soft_bow_bb', 'caliber': 406, 'speed': 782},
    'devastation':        {'category': 'underwater', 'bow': 32, 'stern': 32, 'icebreaker': 0,  'caliber': 419, 'speed': 805},
    'lion':               {'category': 'underwater', 'bow': 32, 'stern': 32, 'icebreaker': 0,  'caliber': 406, 'speed': 782},
    'monarch':            {'category': 'underwater', 'bow': 32, 'stern': 32, 'icebreaker': 0,  'caliber': 381, 'speed': 836},
    'king george v':      {'category': 'underwater', 'bow': 26, 'stern': 26, 'icebreaker': 0,  'caliber': 356, 'speed': 757},
    'vanguard':           {'category': 'high',       'bow': 32, 'stern': 32, 'icebreaker': 0,  'caliber': 381, 'speed': 804},
    'montana':            {'category': 'underwater', 'bow': 32, 'stern': 32, 'icebreaker': 0,  'caliber': 406, 'speed': 762},
    'ohio':               {'category': 'underwater', 'bow': 32, 'stern': 32, 'icebreaker': 0,  'caliber': 457, 'speed': 732},
    'vermont':            {'category': 'underwater', 'bow': 32, 'stern': 32, 'icebreaker': 0,  'caliber': 457, 'speed': 732},
    'maine':              {'category': 'underwater', 'bow': 32, 'stern': 32, 'icebreaker': 0,  'caliber': 406, 'speed': 762},
    'iowa':               {'category': 'underwater', 'bow': 32, 'stern': 32, 'icebreaker': 0,  'caliber': 406, 'speed': 762},
    'missouri':           {'category': 'underwater', 'bow': 32, 'stern': 32, 'icebreaker': 0,  'caliber': 406, 'speed': 762},
    'wisconsin':          {'category': 'underwater', 'bow': 32, 'stern': 32, 'icebreaker': 0,  'caliber': 406, 'speed': 762},
    'north carolina':     {'category': 'underwater', 'bow': 32, 'stern': 32, 'icebreaker': 0,  'caliber': 406, 'speed': 701},
    'massachusetts':      {'category': 'underwater', 'bow': 32, 'stern': 32, 'icebreaker': 0,  'caliber': 406, 'speed': 701},
    'alabama':            {'category': 'underwater', 'bow': 32, 'stern': 32, 'icebreaker': 0,  'caliber': 406, 'speed': 701},
    'georgia':            {'category': 'underwater', 'bow': 32, 'stern': 32, 'icebreaker': 0,  'caliber': 457, 'speed': 732},
    'louisiana':          {'category': 'underwater', 'bow': 32, 'stern': 32, 'icebreaker': 0,  'caliber': 406, 'speed': 762},
    'rhode island':       {'category': 'underwater', 'bow': 27, 'stern': 27, 'icebreaker': 0,  'tipKey': 'tip_soft_bow_bb', 'caliber': 356, 'speed': 823},
    'illinois':           {'category': 'underwater', 'bow': 32, 'stern': 32, 'icebreaker': 0,  'caliber': 203, 'speed': 823},
    'republique':         {'category': 'spaced',     'bow': 32, 'stern': 32, 'icebreaker': 0,  'caliber': 431, 'speed': 840},
    'bourgogne':          {'category': 'spaced',     'bow': 32, 'stern': 32, 'icebreaker': 0,  'caliber': 380, 'speed': 830},
    'patrie':             {'category': 'spaced',     'bow': 32, 'stern': 32, 'icebreaker': 0,  'caliber': 431, 'speed': 840},
    'alsace':             {'category': 'spaced',     'bow': 32, 'stern': 32, 'icebreaker': 0,  'caliber': 380, 'speed': 830},
    'jean bart':          {'category': 'spaced',     'bow': 32, 'stern': 32, 'icebreaker': 0,  'caliber': 380, 'speed': 830},
    'richelieu':          {'category': 'spaced',     'bow': 32, 'stern': 32, 'icebreaker': 0,  'caliber': 380, 'speed': 830},
    'flandre':            {'category': 'spaced',     'bow': 32, 'stern': 32, 'icebreaker': 0,  'caliber': 380, 'speed': 830},
    'cristoforo colombo': {'category': 'underwater', 'bow': 32, 'stern': 32, 'icebreaker': 0,  'caliber': 381, 'speed': 850},
    'ruggiero di lauria': {'category': 'high',       'bow': 32, 'stern': 32, 'icebreaker': 0,  'caliber': 457, 'speed': 800},
    'roma':               {'category': 'high',       'bow': 32, 'stern': 32, 'icebreaker': 0,  'caliber': 381, 'speed': 850},
    'libertad':           {'category': 'underwater', 'bow': 32, 'stern': 32, 'icebreaker': 0,  'caliber': 419, 'speed': 805},
    'los andes':          {'category': 'underwater', 'bow': 32, 'stern': 32, 'icebreaker': 0,  'caliber': 381, 'speed': 836},
    'ipiranga':           {'category': 'underwater', 'bow': 32, 'stern': 32, 'icebreaker': 0,  'caliber': 356, 'speed': 792},

    # BATTLESHIPS - TURTLEBACK (GERMAN BB / BC)
    'bismarck':             {'category': 'turtleback', 'bow': 32, 'stern': 32, 'icebreaker': 60, 'tipKey': 'tip_turtleback_ice', 'caliber': 380, 'speed': 820},
    'tirpitz':              {'category': 'turtleback', 'bow': 32, 'stern': 32, 'icebreaker': 60, 'tipKey': 'tip_turtleback_ice', 'caliber': 380, 'speed': 820},
    'friedrich der grosse': {'category': 'turtleback', 'bow': 32, 'stern': 32, 'icebreaker': 60, 'tipKey': 'tip_turtleback_ice', 'caliber': 406, 'speed': 810},
    'grosser kurfurst':     {'category': 'turtleback', 'bow': 32, 'stern': 32, 'icebreaker': 60, 'tipKey': 'tip_turtleback_ice', 'caliber': 406, 'speed': 810},
    'preussen':             {'category': 'turtleback', 'bow': 32, 'stern': 32, 'icebreaker': 60, 'tipKey': 'tip_turtleback_ice', 'caliber': 457, 'speed': 810},
    'hannover':             {'category': 'turtleback', 'bow': 32, 'stern': 32, 'icebreaker': 60, 'tipKey': 'tip_turtleback_ice', 'caliber': 483, 'speed': 810},
    'pommern':              {'category': 'turtleback', 'bow': 32, 'stern': 32, 'icebreaker': 60, 'tipKey': 'tip_turtleback_ice', 'caliber': 380, 'speed': 820},
    'mecklenburg':          {'category': 'turtleback', 'bow': 32, 'stern': 32, 'icebreaker': 60, 'tipKey': 'tip_turtleback_ice', 'caliber': 305, 'speed': 865},
    'schlieffen':           {'category': 'turtleback', 'bow': 27, 'stern': 27, 'icebreaker': 50, 'tipKey': 'tip_turtleback_ice', 'caliber': 420, 'speed': 800},
    'prinz rupprecht':      {'category': 'turtleback', 'bow': 27, 'stern': 27, 'icebreaker': 40, 'tipKey': 'tip_turtleback_ice', 'caliber': 406, 'speed': 810},
    'zieten':               {'category': 'turtleback', 'bow': 27, 'stern': 27, 'icebreaker': 40, 'tipKey': 'tip_turtleback_ice', 'caliber': 406, 'speed': 810},
    'brandenburg':          {'category': 'turtleback', 'bow': 32, 'stern': 32, 'icebreaker': 60, 'tipKey': 'tip_turtleback_ice', 'caliber': 305, 'speed': 865},
    'odin':                 {'category': 'turtleback', 'bow': 32, 'stern': 32, 'icebreaker': 60, 'tipKey': 'tip_turtleback_ice', 'caliber': 305, 'speed': 865},
    'scharnhorst':          {'category': 'turtleback', 'bow': 26, 'stern': 26, 'icebreaker': 70, 'tipKey': 'tip_turtleback_ice', 'caliber': 283, 'speed': 890},
    'gneisenau':            {'category': 'turtleback', 'bow': 26, 'stern': 26, 'icebreaker': 70, 'tipKey': 'tip_turtleback_ice', 'caliber': 380, 'speed': 820},

    # BATTLESHIPS - HIGH CITADEL (JAPANESE / SOVIET / SPECIAL)
    'yamato':          {'category': 'high',       'bow': 32, 'stern': 32, 'icebreaker': 0,   'tipKey': 'tip_yamato_cheek', 'caliber': 460, 'speed': 780},
    'musashi':         {'category': 'high',       'bow': 32, 'stern': 32, 'icebreaker': 0,   'tipKey': 'tip_yamato_cheek', 'caliber': 460, 'speed': 780},
    'shikishima':      {'category': 'high',       'bow': 32, 'stern': 32, 'icebreaker': 0,   'tipKey': 'tip_yamato_cheek', 'caliber': 510, 'speed': 765},
    'satsuma':         {'category': 'high',       'bow': 32, 'stern': 32, 'icebreaker': 0,   'tipKey': 'tip_yamato_cheek', 'caliber': 510, 'speed': 765},
    'bungo':           {'category': 'high',       'bow': 32, 'stern': 32, 'icebreaker': 0,   'caliber': 457, 'speed': 806},
    'izumo':           {'category': 'high',       'bow': 32, 'stern': 32, 'icebreaker': 0,   'caliber': 410, 'speed': 870},
    'amagi':           {'category': 'turtleback', 'bow': 32, 'stern': 32, 'icebreaker': 0,   'caliber': 410, 'speed': 806},
    'nagato':          {'category': 'high',       'bow': 26, 'stern': 26, 'icebreaker': 0,   'caliber': 410, 'speed': 806},
    'kremlin':         {'category': 'high',       'bow': 32, 'stern': 32, 'icebreaker': 60,  'tipKey': 'tip_icebreaker', 'caliber': 457, 'speed': 800},
    'slava':           {'category': 'high',       'bow': 25, 'stern': 25, 'icebreaker': 0,   'tipKey': 'tip_soft_bow_high', 'caliber': 406, 'speed': 870},
    'admiral ushakov': {'category': 'high',       'bow': 32, 'stern': 32, 'icebreaker': 60,  'tipKey': 'tip_icebreaker', 'caliber': 457, 'speed': 800},
    'ushakov':         {'category': 'high',       'bow': 32, 'stern': 32, 'icebreaker': 60,  'tipKey': 'tip_icebreaker', 'caliber': 457, 'speed': 800},
    'sovetsky soyuz':  {'category': 'high',       'bow': 32, 'stern': 32, 'icebreaker': 60,  'tipKey': 'tip_icebreaker', 'caliber': 406, 'speed': 830},
    'vladivostok':     {'category': 'high',       'bow': 32, 'stern': 32, 'icebreaker': 50,  'tipKey': 'tip_icebreaker', 'caliber': 406, 'speed': 830},
    'sinop':           {'category': 'high',       'bow': 26, 'stern': 26, 'icebreaker': 40,  'tipKey': 'tip_icebreaker', 'caliber': 406, 'speed': 830},
    'lenin':           {'category': 'high',       'bow': 32, 'stern': 32, 'icebreaker': 100, 'tipKey': 'tip_icebreaker', 'caliber': 406, 'speed': 830},
    'incomparable':    {'category': 'high',       'bow': 32, 'stern': 32, 'icebreaker': 0,   'caliber': 508, 'speed': 762},

    # CRUISERS - 16mm ULTRA-LIGHT (CL — OVERMATCHED BY ALL BBs)
    'austin':           {'category': 'high',        'bow': 16, 'stern': 16, 'icebreaker': 0,  'tipKey': 'tip_paper_cl', 'caliber': 127, 'speed': 808},
    'minotaur':         {'category': 'high',        'bow': 16, 'stern': 16, 'icebreaker': 0,  'tipKey': 'tip_paper_cl', 'caliber': 152, 'speed': 768},
    'neptune':          {'category': 'high',        'bow': 16, 'stern': 16, 'icebreaker': 0,  'tipKey': 'tip_paper_cl', 'caliber': 152, 'speed': 768},
    'edinburgh':        {'category': 'high',        'bow': 16, 'stern': 16, 'icebreaker': 0,  'tipKey': 'tip_paper_cl', 'caliber': 152, 'speed': 768},
    'plymouth':         {'category': 'high',        'bow': 16, 'stern': 16, 'icebreaker': 0,  'tipKey': 'tip_paper_cl', 'caliber': 152, 'speed': 768},
    'brisbane':         {'category': 'high',        'bow': 16, 'stern': 16, 'icebreaker': 0,  'tipKey': 'tip_paper_cl', 'caliber': 152, 'speed': 768},
    'edgar':            {'category': 'high',        'bow': 16, 'stern': 16, 'icebreaker': 0,  'tipKey': 'tip_paper_cl', 'caliber': 152, 'speed': 768},
    'smolensk':         {'category': 'high',        'bow': 16, 'stern': 16, 'icebreaker': 0,  'tipKey': 'tip_paper_cl', 'caliber': 130, 'speed': 950},
    'colbert':          {'category': 'high',        'bow': 16, 'stern': 16, 'icebreaker': 0,  'tipKey': 'tip_paper_cl', 'caliber': 127, 'speed': 808},
    'jinan':            {'category': 'high',        'bow': 16, 'stern': 16, 'icebreaker': 0,  'tipKey': 'tip_paper_cl', 'caliber': 127, 'speed': 808},
    'sejong':           {'category': 'high',        'bow': 16, 'stern': 16, 'icebreaker': 0,  'tipKey': 'tip_paper_cl', 'caliber': 127, 'speed': 808},

    # CRUISERS - 25mm BOW (380mm+ OVERMATCH; WITH & WITHOUT ICEBREAKER)
    'petropavlovsk':    {'category': 'low_cruiser', 'bow': 25, 'stern': 25, 'icebreaker': 50, 'tipKey': 'tip_low_ice',       'caliber': 220, 'speed': 995},
    'novosibirsk':      {'category': 'low_cruiser', 'bow': 25, 'stern': 25, 'icebreaker': 50, 'tipKey': 'tip_low_ice',       'caliber': 254, 'speed': 950},
    'moskva':           {'category': 'high',        'bow': 25, 'stern': 25, 'icebreaker': 50, 'tipKey': 'tip_icebreaker',    'caliber': 220, 'speed': 985},
    'stalingrad':       {'category': 'high',        'bow': 25, 'stern': 25, 'icebreaker': 50, 'tipKey': 'tip_icebreaker',    'caliber': 305, 'speed': 950},
    'napoli':           {'category': 'low_cruiser', 'bow': 25, 'stern': 25, 'icebreaker': 40, 'tipKey': 'tip_low_ice',       'caliber': 254, 'speed': 920},
    'worcester':        {'category': 'low_cruiser', 'bow': 25, 'stern': 25, 'icebreaker': 0,  'caliber': 152, 'speed': 812},
    'alexander nevsky': {'category': 'high',        'bow': 25, 'stern': 25, 'icebreaker': 0,  'tipKey': 'tip_soft_bow_high', 'caliber': 180, 'speed': 1000},
    'zao':              {'category': 'high',        'bow': 25, 'stern': 25, 'icebreaker': 0,  'tipKey': 'tip_soft_bow_high', 'caliber': 203, 'speed': 920},
    'yodo':             {'category': 'high',        'bow': 25, 'stern': 25, 'icebreaker': 0,  'tipKey': 'tip_soft_bow_high', 'caliber': 150, 'speed': 925},
    'yoshino':          {'category': 'high',        'bow': 25, 'stern': 25, 'icebreaker': 0,  'tipKey': 'tip_soft_bow_high', 'caliber': 310, 'speed': 920},
    'azuma':            {'category': 'high',        'bow': 25, 'stern': 25, 'icebreaker': 0,  'tipKey': 'tip_soft_bow_high', 'caliber': 310, 'speed': 920},
    'atago':            {'category': 'high',        'bow': 25, 'stern': 25, 'icebreaker': 0,  'caliber': 203, 'speed': 840},
    'henri iv':         {'category': 'spaced',      'bow': 25, 'stern': 25, 'icebreaker': 0,  'caliber': 240, 'speed': 845},
    'conde':            {'category': 'spaced',      'bow': 25, 'stern': 25, 'icebreaker': 0,  'caliber': 240, 'speed': 845},
    'marseille':        {'category': 'high',        'bow': 25, 'stern': 25, 'icebreaker': 0,  'tipKey': 'tip_soft_bow_high', 'caliber': 330, 'speed': 870},
    'venezia':          {'category': 'high',        'bow': 25, 'stern': 25, 'icebreaker': 0,  'tipKey': 'tip_soft_bow_high', 'caliber': 203, 'speed': 950},
    'piemonte':         {'category': 'high',        'bow': 25, 'stern': 25, 'icebreaker': 0,  'caliber': 254, 'speed': 920},
    'goliath':          {'category': 'high',        'bow': 25, 'stern': 25, 'icebreaker': 0,  'tipKey': 'tip_soft_bow_high', 'caliber': 234, 'speed': 841},
    'drake':            {'category': 'high',        'bow': 25, 'stern': 25, 'icebreaker': 0,  'tipKey': 'tip_soft_bow_high', 'caliber': 234, 'speed': 841},
    'castilla':         {'category': 'high',        'bow': 25, 'stern': 25, 'icebreaker': 0,  'tipKey': 'tip_soft_bow_high', 'caliber': 254, 'speed': 920},
    'san martin':       {'category': 'high',        'bow': 25, 'stern': 25, 'icebreaker': 0,  'tipKey': 'tip_soft_bow_high', 'caliber': 152, 'speed': 768},
    'gouden leeuw':     {'category': 'low_cruiser', 'bow': 25, 'stern': 25, 'icebreaker': 0,  'caliber': 283, 'speed': 900},
    'mainz':            {'category': 'turtleback',  'bow': 25, 'stern': 25, 'icebreaker': 0,  'caliber': 150, 'speed': 960},

    # CRUISERS - 27mm HEAVY / LARGE (406mm+ OVERMATCH)
    'des moines':       {'category': 'high',        'bow': 27, 'stern': 27, 'icebreaker': 0,  'tipKey': 'tip_soft_bow_high', 'caliber': 203, 'speed': 823},
    'salem':            {'category': 'high',        'bow': 27, 'stern': 27, 'icebreaker': 0,  'tipKey': 'tip_soft_bow_high', 'caliber': 203, 'speed': 823},
    'annapolis':        {'category': 'high',        'bow': 27, 'stern': 27, 'icebreaker': 0,  'tipKey': 'tip_soft_bow_high', 'caliber': 203, 'speed': 823},
    'baltimore':        {'category': 'high',        'bow': 27, 'stern': 27, 'icebreaker': 0,  'tipKey': 'tip_soft_bow_high', 'caliber': 203, 'speed': 823},
    'buffalo':          {'category': 'high',        'bow': 27, 'stern': 27, 'icebreaker': 0,  'tipKey': 'tip_soft_bow_high', 'caliber': 203, 'speed': 823},
    'tulsa':            {'category': 'high',        'bow': 27, 'stern': 27, 'icebreaker': 0,  'tipKey': 'tip_soft_bow_high', 'caliber': 203, 'speed': 823},
    'wichita':          {'category': 'high',        'bow': 27, 'stern': 27, 'icebreaker': 0,  'tipKey': 'tip_soft_bow_high', 'caliber': 203, 'speed': 823},
    'alaska':           {'category': 'underwater',  'bow': 27, 'stern': 27, 'icebreaker': 0,  'tipKey': 'tip_soft_bow_bb',   'caliber': 305, 'speed': 762},
    'puerto rico':      {'category': 'underwater',  'bow': 27, 'stern': 27, 'icebreaker': 0,  'tipKey': 'tip_soft_bow_bb',   'caliber': 305, 'speed': 762},
    'hindenburg':       {'category': 'turtleback',  'bow': 27, 'stern': 27, 'icebreaker': 0,  'tipKey': 'tip_turtleback',    'caliber': 203, 'speed': 925},
    'clausewitz':       {'category': 'turtleback',  'bow': 27, 'stern': 27, 'icebreaker': 0,  'tipKey': 'tip_turtleback',    'caliber': 210, 'speed': 925},
    'roon':             {'category': 'turtleback',  'bow': 27, 'stern': 27, 'icebreaker': 0,  'tipKey': 'tip_turtleback',    'caliber': 203, 'speed': 925},
    'admiral hipper':   {'category': 'turtleback',  'bow': 27, 'stern': 27, 'icebreaker': 0,  'tipKey': 'tip_turtleback',    'caliber': 203, 'speed': 925},
    'prinz eugen':      {'category': 'turtleback',  'bow': 27, 'stern': 27, 'icebreaker': 0,  'tipKey': 'tip_turtleback',    'caliber': 203, 'speed': 925},
    'agir':             {'category': 'turtleback',  'bow': 27, 'stern': 27, 'icebreaker': 0,  'tipKey': 'tip_turtleback',    'caliber': 305, 'speed': 865},
    'siegfried':        {'category': 'turtleback',  'bow': 27, 'stern': 27, 'icebreaker': 0,  'tipKey': 'tip_turtleback',    'caliber': 380, 'speed': 820},

    # DESTROYERS (NOTABLE ARMORED / LARGE HULLS)
    'khabarovsk': {'category': 'no_citadel', 'bow': 19, 'stern': 19, 'icebreaker': 50, 'tipKey': 'tip_dd_armored', 'caliber': 130, 'speed': 900},
    'delny':      {'category': 'no_citadel', 'bow': 19, 'stern': 19, 'icebreaker': 50, 'tipKey': 'tip_dd_armored', 'caliber': 130, 'speed': 950},
    'elbing':     {'category': 'no_citadel', 'bow': 19, 'stern': 19, 'icebreaker': 25, 'tipKey': 'tip_dd_armored', 'caliber': 150, 'speed': 960},
    'ragnar':     {'category': 'no_citadel', 'bow': 19, 'stern': 19, 'icebreaker': 25, 'tipKey': 'tip_dd_armored', 'caliber': 152, 'speed': 900},
    'harugumo':   {'category': 'no_citadel', 'bow': 19, 'stern': 19, 'icebreaker': 0,  'tipKey': 'tip_dd_fat',     'caliber': 100, 'speed': 1000},
    'shimakaze':  {'category': 'no_citadel', 'bow': 19, 'stern': 19, 'icebreaker': 0,  'caliber': 127, 'speed': 915},
    'halland':    {'category': 'no_citadel', 'bow': 19, 'stern': 19, 'icebreaker': 0,  'caliber': 120, 'speed': 825},
    'daring':     {'category': 'no_citadel', 'bow': 19, 'stern': 19, 'icebreaker': 0,  'caliber': 113, 'speed': 746},
    'gearing':    {'category': 'no_citadel', 'bow': 19, 'stern': 19, 'icebreaker': 21, 'caliber': 127, 'speed': 792},
    'marceau':    {'category': 'no_citadel', 'bow': 19, 'stern': 19, 'icebreaker': 0,  'caliber': 127, 'speed': 808},
    'kleber':     {'category': 'no_citadel', 'bow': 19, 'stern': 19, 'icebreaker': 0,  'caliber': 139, 'speed': 840},
    'smaland':    {'category': 'no_citadel', 'bow': 19, 'stern': 19, 'icebreaker': 0,  'caliber': 120, 'speed': 825},
}


# Name normalization
_ACCENT_MAP = (
    (u'\xa0', u' '),
    (u'\xe9', u'e'), (u'\xe8', u'e'), (u'\xea', u'e'), (u'\xeb', u'e'),
    (u'\xe1', u'a'), (u'\xe0', u'a'), (u'\xe2', u'a'), (u'\xe4', u'a'), (u'\xe5', u'a'),
    (u'\xf3', u'o'), (u'\xf2', u'o'), (u'\xf4', u'o'), (u'\xf6', u'o'), (u'\xf8', u'o'),
    (u'\u014d', u'o'), (u'\u016b', u'u'),
    (u'\xfa', u'u'), (u'\xf9', u'u'), (u'\xfb', u'u'), (u'\xfc', u'u'),
    (u'\xed', u'i'), (u'\xec', u'i'), (u'\xee', u'i'), (u'\xef', u'i'),
    (u'\xdf', u'ss'), (u'\xe6', u'ae'), (u'\xe7', u'c'), (u'\xf1', u'n'),
    (u'\u015f', u's'), (u'\u011f', u'g'), (u'\u0131', u'i'),
    (u'\u0142', u'l'), (u'\u0159', u'r'), (u'\u010d', u'c'),
    (u'\u017e', u'z'), (u'\u0161', u's'), (u'\u011b', u'e'),
    (u'\u0144', u'n'), (u'\u015b', u's'), (u'\u0107', u'c'),
    (u'\u017c', u'z'), (u'\u0105', u'a'), (u'\u0119', u'e'),
    (u'\u2019', u"'"), (u'\u2013', u'-'), (u'\u2014', u'-'),
)

_VARIANT_PREFIXES = ('arp ', 'al ', 'hsf ', 'ba ', 'azur lane ', 'clr ')
_VARIANT_SUFFIXES = (' b', ' black', ' clr', ' (b)', ' golden', ' g', ' arp', ' al')


def _to_unicode(value):
    if value is None:
        return u''
    if isinstance(value, unicode):
        return value
    try:
        return str(value).decode('utf-8', 'ignore')
    except Exception:
        return u''


def normalize_ship_name(name):
    text = _to_unicode(name).strip().lower()
    if not text:
        return ''
    for src, dst in _ACCENT_MAP:
        if src in text:
            text = text.replace(src, dst)
    text = text.replace(u'.', u' ').replace(u'_', u' ').replace(u'-', u' ')
    text = re.sub(r'\s+', ' ', text).strip()
    try:
        return text.encode('ascii', 'ignore')
    except Exception:
        return ''


def _strip_variant_tokens(norm_name):
    cleaned = norm_name
    for prefix in _VARIANT_PREFIXES:
        if cleaned.startswith(prefix):
            cleaned = cleaned[len(prefix):].strip()
    for suffix in _VARIANT_SUFFIXES:
        if cleaned.endswith(suffix) and len(cleaned) > len(suffix) + 2:
            cleaned = cleaned[:-len(suffix)].strip()
    return cleaned


def _strip_short_name_code(short_name):
    if not short_name:
        return ''
    parts = str(short_name).split('_')
    if len(parts) >= 2:
        body = parts[1:]
        if body and body[-1].isdigit():
            body = body[:-1]
        return normalize_ship_name(' '.join(body))
    return normalize_ship_name(short_name)


def normalize_nation(nation, short_name=''):
    if nation:
        raw = _to_unicode(nation).strip().lower().replace(u'-', u'_').replace(u' ', u'_')
        try:
            key = raw.encode('ascii', 'ignore')
        except Exception:
            key = ''
        if key in NATION_ALIASES:
            return NATION_ALIASES[key]
        if key:
            return key
    if short_name:
        prefix = str(short_name).strip().upper()[:2]
        if prefix in SHORTNAME_NATION_PREFIX:
            return SHORTNAME_NATION_PREFIX[prefix]
    return ''


def lookup_nation_class(nation, subtype, tier=8, short_name=''):
    norm_nation = normalize_nation(nation, short_name)
    if not norm_nation or not subtype:
        return None
    rule = NATION_CLASS_CITADEL_DEFAULTS.get((norm_nation, str(subtype)))
    if rule is None:
        return None
    if isinstance(rule, dict):
        return rule
    t = int(tier or 8)
    for item in rule:
        if int(item.get('minTier', 1)) <= t <= int(item.get('maxTier', 11)):
            return item
    return None


def get_default_armor(subtype, tier, nation='', caliber_mm=0, short_name=''):
    sub = str(subtype or 'Cruiser')
    t = int(tier or 8)

    if sub == 'Cruiser' and t >= 8:
        norm_nation = normalize_nation(nation, short_name)
        cal = int(caliber_mm or 0)
        if cal > 0:
            if cal <= 155:
                if norm_nation in ('uk', 'pan_asia'):
                    return (16, 16)
                return (25, 25)
            elif cal >= 200:
                if norm_nation in ('usa', 'germany'):
                    return (27, 27)
                return (25, 25)
            else:
                return (25, 25)
        return (25, 25)

    tier_map = CLASS_TIER_ARMOR_DEFAULTS.get(sub)
    if not tier_map:
        return (25, 25)
    if t in tier_map:
        return tier_map[t]
    if t > 11:
        return tier_map.get(11, (32, 32))
    return tier_map.get(min(tier_map.keys()), (16, 16))


def lookup_ship(ship_name, short_name='', nation='', subtype='Cruiser', tier=8, lang='en', caliber_mm=0):
    candidates = []
    n1 = normalize_ship_name(ship_name)
    if n1:
        candidates.append(n1)
        s1 = _strip_variant_tokens(n1)
        if s1 and s1 != n1:
            candidates.append(s1)

    n2 = _strip_short_name_code(short_name)
    if n2 and n2 not in candidates:
        candidates.append(n2)
        s2 = _strip_variant_tokens(n2)
        if s2 and s2 not in candidates:
            candidates.append(s2)

    raw_codes = []
    if short_name:
        code_token = str(short_name).strip().lower().split('_')[0]
        if code_token:
            raw_codes.append(code_token)
    if ship_name:
        sn_low = normalize_ship_name(ship_name).replace('ids ', '').strip()
        if sn_low:
            first_tok = sn_low.split(' ')[0]
            if first_tok and first_tok not in raw_codes:
                raw_codes.append(first_tok)

    resolved_display = ''
    for code in raw_codes:
        resolved = SHIP_CODE_ALIASES.get(code) or SHIP_CODE_TO_NAME.get(code)
        if resolved:
            if not resolved_display:
                try:
                    resolved_display = _to_unicode(resolved).encode('utf-8', 'ignore')
                except Exception:
                    resolved_display = str(resolved)
            rn = normalize_ship_name(resolved)
            if rn:
                rs = _strip_variant_tokens(rn)
                if rs and rs not in candidates:
                    candidates.insert(0, rs)
                if rn not in candidates:
                    candidates.insert(0, rn)

    entry = None
    for key in candidates:
        if key in SHIP_CITADEL_DB:
            entry = SHIP_CITADEL_DB[key]
            break

    # Whole-word match fallback
    if entry is None:
        for key in candidates:
            if len(key) < 4:
                continue
            key_padded = ' ' + key + ' '
            for db_key, db_val in SHIP_CITADEL_DB.iteritems():
                if len(db_key) >= 4 and ((' ' + db_key + ' ') in key_padded):
                    entry = db_val
                    break
            if entry is not None:
                break

    if entry is not None:
        cat_key = entry.get('category', 'class_default')
        cat = CITADEL_CATEGORIES.get(cat_key, CITADEL_CATEGORIES['class_default'])
        bow_mm = int(entry.get('bow', 25))
        stern_mm = int(entry.get('stern', bow_mm))
        ice_mm = int(entry.get('icebreaker', 0))
        tip_key = entry.get('tipKey') or cat['tipKey']
        return {
            'matched': True,
            'matchSource': 'ship',
            'resolvedName': resolved_display or ship_name or short_name,
            'category': cat_key,
            'citadelLabel': localization.t(lang, cat['labelKey']),
            'citadelTip': localization.t(lang, tip_key, bow=bow_mm, stern=stern_mm, ice=ice_mm),
            'citadelColor': cat['color'],
            'bowMm': bow_mm,
            'sternMm': stern_mm,
            'icebreakerMm': ice_mm,
            'caliberMm': int(entry.get('caliber', 0)),
            'shellSpeed': int(entry.get('speed', 0)),
        }

    bow_mm, stern_mm = get_default_armor(
        subtype, tier, nation=nation, caliber_mm=caliber_mm, short_name=short_name
    )

    nation_def = lookup_nation_class(nation, subtype, tier=tier, short_name=short_name)
    if nation_def is not None:
        return {
            'matched': False,
            'matchSource': 'nation_class',
            'resolvedName': resolved_display or ship_name or short_name,
            'category': nation_def.get('category', 'class_default'),
            'citadelLabel': localization.t(lang, nation_def['labelKey']),
            'citadelTip': localization.t(lang, nation_def['tipKey'], bow=bow_mm, stern=stern_mm, ice=0),
            'citadelColor': nation_def['color'],
            'bowMm': bow_mm,
            'sternMm': stern_mm,
            'icebreakerMm': 0,
            'caliberMm': 0,
            'shellSpeed': 0,
        }

    cls_def = CLASS_DEFAULT_CITADEL.get(str(subtype or ''), None)
    if cls_def is None:
        cat = CITADEL_CATEGORIES['class_default']
        label_key = cat['labelKey']
        tip_key = cat['tipKey']
        color = cat['color']
        cat_key = 'class_default'
    else:
        label_key = cls_def['labelKey']
        tip_key = cls_def['tipKey']
        color = cls_def['color']
        cat_key = cls_def['category']

    return {
        'matched': False,
        'matchSource': 'class_default',
        'resolvedName': resolved_display or ship_name or short_name,
        'category': cat_key,
        'citadelLabel': localization.t(lang, label_key),
        'citadelTip': localization.t(lang, tip_key, bow=bow_mm, stern=stern_mm, ice=0),
        'citadelColor': color,
        'bowMm': bow_mm,
        'sternMm': stern_mm,
        'icebreakerMm': 0,
        'caliberMm': 0,
        'shellSpeed': 0,
    }


def calc_overmatch(self_caliber_mm, bow_mm, stern_mm=None, icebreaker_mm=0, lang='en'):
    cal = float(self_caliber_mm or 0)
    bow = int(bow_mm or 0)
    ice = int(icebreaker_mm or 0)

    if cal <= 0 or bow <= 0:
        return {
            'canOvermatch': False,
            'omRatio': 0.0,
            'omMaxMm': 0,
            'omState': 'unknown',
            'omText': localization.t(lang, 'om_na'),
            'omColor': 0x94A3B8,
        }

    ratio = cal / 14.3
    ratio_str = '%.1f' % ratio
    max_mm = int(math.floor(ratio))
    can_bow = (bow < ratio)
    can_ice = (ice > 0 and ice < ratio)

    if can_bow and ice > 0 and not can_ice:
        return {
            'canOvermatch': True,
            'omRatio': round(ratio, 1),
            'omMaxMm': max_mm,
            'omState': 'partial',
            'omText': localization.t(lang, 'om_partial', bow=bow, ratio=ratio_str, ice=ice),
            'omColor': 0xFFD147,
        }
    elif can_bow:
        return {
            'canOvermatch': True,
            'omRatio': round(ratio, 1),
            'omMaxMm': max_mm,
            'omState': 'yes',
            'omText': localization.t(lang, 'om_yes', bow=bow, ratio=ratio_str, ice=ice),
            'omColor': 0x4CE88A,
        }
    else:
        return {
            'canOvermatch': False,
            'omRatio': round(ratio, 1),
            'omMaxMm': max_mm,
            'omState': 'no',
            'omText': localization.t(lang, 'om_no', bow=bow, ratio=ratio_str, ice=ice),
            'omColor': 0xFF6B6B,
        }
