"""Football conference names -> keys that match logo files (shared by the conference scripts)."""
import re

KEYS = {'american athletic': 'american', 'american': 'american', 'mid-american': 'mac', 'conference usa': 'conference-usa',
        'fbs independents': 'fbs-independents', 'fcs independents': 'fcs-independents', 'pac-12': 'pac-12', 'pac-10': 'pac-10',
        'big ten': 'big-ten', 'big 12': 'big-12', 'sec': 'sec', 'acc': 'acc', 'sun belt': 'sun-belt', 'mountain west': 'mountain-west',
        'big sky': 'big-sky', 'missouri valley': 'missouri-valley', 'southern': 'socon', 'southland': 'southland', 'swac': 'swac',
        'meac': 'meac', 'ohio valley': 'ovc', 'northeast': 'nec', 'big south': 'big-south', 'ivy': 'ivy-league', 'patriot': 'patriot-league',
        'pioneer': 'pioneer', 'caa': 'caa', 'colonial': 'caa', 'united athletic': 'uac', 'wac': 'wac', 'western athletic': 'wac',
        'big south-ovc': 'big-south-ovc', 'big east': 'big-east', 'atlantic 10': 'atlantic-10', 'maac': 'maac'}

def key(name):
    n = (name or '').strip()
    if not n: return None
    return KEYS.get(n.lower()) or re.sub(r'[^a-z0-9]+', '-', n.lower()).strip('-')

