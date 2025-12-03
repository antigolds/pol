from colour import Color
from nicegui import ui, app

from config import PARTY_COLOR
from model import Affaire, EtatRecours, EnrichedAffaire, Politician, Party
import re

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


def row():
    return ui.row().classes('gap-1')

CHIP_COLOR="123"
RECOURS_COLOR="#ccff99"


def format_affaire(affaire: EnrichedAffaire):
    titre = format_titre(affaire)
    ui.markdown(f"#### {titre}")

    format_sanctions(affaire)

    format_infractions(affaire)

    ui.markdown(f"""{affaire.description}""")


def format_infractions(affaire:EnrichedAffaire) :
    if affaire.norm_infractions :
        with row():
            for infraction in affaire.norm_infractions :
                ui.chip(text=infraction, color="#FFCC99")


def format_party(party:Party) :

    color_css = ""
    if party.id in PARTY_COLOR :
        color = PARTY_COLOR[party.id]
        color = lighten_color(color, amount=0.4)
        color_css = f"style='background-color:{color}'"
    ui.link(text=party.shortname).props(f"title='{party.name}' {color_css}").classes("px-0.5 party")

def format_parties(polit:Politician, label=False):

    if polit.memberships:
        if label:
            ui.label("Parti :")
        for member in polit.memberships :
            format_party(member.party)

def link_to_polit(politician:Politician):
    return f"/p/{politician.name}"


def lighten_color(hex_color, amount=0.2):
    color = Color(hex_color)
    white = Color("white")
    new_rgb = tuple((1 - amount) * c + amount * w for c, w in zip(color.rgb, white.rgb))
    return Color(rgb=new_rgb).hex