from django import template

from ..services import ICONES

register = template.Library()


@register.filter
def icone(groupe):
    """Émoji du type de véhicule (ex. « Moto » -> 🏍️)."""
    return ICONES.get(str(groupe), "🚗")
