from urllib.parse import quote_plus, quote

from colour import Color
from starlette.requests import Request

from nicegui import ui, app

from config import PARTY_COLOR, OTHER_COLOR
from model import Affaire, EtatRecours, EnrichedAffaire, Politician, Party
import re

from nicegui.storage import request_contextvar
import user_agents
import os

from nicegui import ui

def format_sanctions(affaire):
    with row():

        amende = affaire.format_amende()
        if amende:
            ui.chip(icon="💰", text=amende, color=CHIP_COLOR).props("title='Amende'")

        prison = affaire.format_prison()
        if prison:
            ui.chip(text=f"{prison}", color=CHIP_COLOR).props("title='Prison'").classes("prison-icon")

        inel = affaire.format_ineligibilite()
        if inel:
            ui.chip(icon="🗳️", text=f"{inel}", color=CHIP_COLOR).props("title='Inéligibilité'")# .classes("no-vote")

def format_titre(affaire:Affaire):

    titre = affaire.titre
    if "(" in titre:
        titre = re.sub(r"\([^)]*\)", "", titre)

    titre = f"**{affaire.date_condamnation.year}** {titre}"

    if affaire.etat_recours is None or affaire.etat_recours == EtatRecours.DEFINITIF:
        return titre

    if affaire.etat_recours == EtatRecours.CASSATION :
        label = "en cassation"
    elif affaire.etat_recours == EtatRecours.APPEL:
        label = "en appel"
    else:
        return titre

    return titre + f" [⌛ {label}]"


def is_mobile(request:Request) :
    ua = user_agents.parse(request.headers.get("User-Agent"))
    return ua.is_mobile

def row():
    return ui.row().classes('gap-1')

CHIP_COLOR="123"
RECOURS_COLOR="#ccff99"


def format_affaire(affaire: EnrichedAffaire):
    titre = format_titre(affaire)
    ui.markdown(f"#### {titre}")

    format_sanctions(affaire)

    format_infractions(affaire)

    ui.markdown(f"""{affaire.description}""").style("margin-bottom:3em")


def format_infractions(affaire:EnrichedAffaire) :
    if affaire.norm_infractions :
        with row():
            for infraction in affaire.norm_infractions :
                ui.chip(text=infraction, color="#FFCC99")


def format_party(party:Party) :
    color= party_color(party)
    light_color = lighten_color(color, amount=0.4)
    txt_color = text_color_for_bg(light_color)
    color_css = f"style='background-color:{light_color}; border: 2px solid {color}; color:{txt_color}'"
    ui.link(text=party.shortname, target=link_to_party(party)).props(f"title='{party.name}' {color_css}").classes("px-0.2 party")

def format_parties(polit:Politician, label=False):

    if polit.memberships:
        if label:
            ui.label("Parti :")
        for member in polit.memberships :
            format_party(member.party)

def link_to_polit(politician:Politician):
    return f"/p/{politician.id}_{politician.name}"


def link_to_party(party:Party):
    shortname = quote(party.shortname, safe="")
    return f"/parti/{party.id}_{shortname}"


def text_color_for_bg(hex_color):
    """Return white or black text color based on background luminance (WCAG formula)."""
    color = Color(hex_color)
    r, g, b = color.rgb
    luminance = 0.2126 * r + 0.7152 * g + 0.0722 * b
    return "#fff" if luminance < 0.45 else "#111"


def lighten_color(hex_color, amount=0.2):
    color = Color(hex_color)
    white = Color("white")
    new_rgb = tuple((1 - amount) * c + amount * w for c, w in zip(color.rgb, white.rgb))
    return Color(rgb=new_rgb).hex


def party_color(party:Party):
    if party is None:
        return OTHER_COLOR
    if party.id in PARTY_COLOR :
        return PARTY_COLOR[party.id]
    else:
        return OTHER_COLOR

def base_url():
    return os.environ.get(
        "NICEGUI_BASEURL",
        str(ui.context.client.request.base_url))

def get_attr_or_key(obj, key, default):
    if hasattr(obj, key):
        return getattr(obj, key, default)
    else:
        return obj.get(key, default)
