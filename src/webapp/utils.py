from nicegui import ui, app

from model import Affaire, EtatRecours, EnrichedAffaire, Politician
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


def format_parties(polit:Politician, label=False):

    if polit.memberships:
        if label:
            ui.label("Parti :")
        for member in polit.memberships :
            ui.link(text=member.party.shortname).props(f"title='{member.party.name}'").classes("px-0.5")

def link_to_polit(politician:Politician):
    return f"/p/{politician.name}"
