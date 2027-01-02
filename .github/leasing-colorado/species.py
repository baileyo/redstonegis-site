"""What each CPW Species Activity Mapping layer is: its species, its activity, and how the assessment uses it.

KEY   where animals breed, gather, winter hard or move through: production, nesting and brood areas, roosts, severe winter range, concentration areas,
      migration corridors, mineral licks and water sources, and what CPW itself calls priority or core
RANGE where the species lives now, or in a season
PAST  where it used to live. Measured, but left out of a species' totals
SKIP  not habitat (human conflict areas, highway crossings) or not an area (migration patterns are lines)
The split is Redstone GIS's, made from the layer names and, where one layer holds several kinds of habitat, from its fields (SPLIT). It is not a CPW ranking.
"""
import re

KEY, RANGE, PAST, SKIP = 'key', 'range', 'past', 'skip'
# the first rule that fits the end of the layer's name wins, so longer names come first
RULES = [
    (r'human conflict areas?', SKIP), (r'highway crossings?', SKIP), (r'migration patterns?', SKIP),
    (r'historic (overall range|range|habitat|nest areas?)', PAST),
    (r'(brood|summer|winter|fall|spring) concentration( areas?)?', KEY), (r'concentration areas?', KEY), (r'migration corridors?', KEY), (r'severe winter range', KEY),
    (r'potential nesting', RANGE), (r'(production|nesting|brood|molting) areas?', KEY), (r'(nest|roost|release|lek) sites?', KEY), (r'communal roosts?', KEY),
    (r'mineral licks?', KEY), (r'(water sources?|perennial water)', KEY), (r'(chat )?priority (habitat|areas?)', KEY), (r'pinch points?', KEY),
    (r'foraging areas?', RANGE), (r'(summer|winter) (forage|range)', RANGE), (r'(breeding|migration|peripheral|overall|estimated occupied) range', RANGE), (r'(occupied|potential) habitat', RANGE),
    (r'colony potential occurrence', RANGE), (r'resident population areas?', RANGE), (r'limited use areas?', RANGE), (r'linkages?', RANGE), (r'huc 12 presence', RANGE), (r'(range|habitat)', RANGE)]
RULES = [(re.compile(r'^(.+?) (' + p + r')$', re.I), use) for p, use in RULES]

# layers that hold several kinds of habitat: the field that tells them apart, and (activity, use, values) for each. Other values are left out.
SPLIT = {
    'Greater Sage Grouse Priority and General Habitat': ('Greater Sage Grouse', 'Habitat', [('Priority Habitat (PHMA)', KEY, ['PHMA']), ('General and Linkage Habitat (GHMA, LCHMA)', RANGE, ['GHMA', 'LCHMA'])], 'undesignated habitat'),
    'Lynx Habitat': ('Canada Lynx', 'Type', [('Core Habitat', KEY, ['Core']), ('Likely Habitat', RANGE, ['Likely'])], 'areas CPW rates as unlikely habitat')}
# nests that are gone, and ferret releases on private land, which CPW draws as the whole county to protect the owners' privacy
DROP = {'Bald Eagle Nest Sites': ('STATUS', r'^DESTROYED$'), 'Osprey Nest Sites': ('STATUS', r'^DESTROYED$'), 'Black-footed Ferret Release Sites': ('Descriptio', r'generalized to the county')}
RENAME = {'Greater Sandhilll Crane': 'Greater Sandhill Crane', 'Big Game': 'Big Game (Several Species)', 'Bighorn': 'Bighorn Sheep', 'Northern Bobwhite': 'Bobwhite Quail', "Gunnison's Sage Grouse": 'Gunnison Sage Grouse', 'Texas-horned Lizard': 'Texas Horned Lizard'}

GROUPS = [('Fish', r'darter|sucker|bonytail|minnow|pikeminnow|shiner|trout|chub|dace|sunfish|topminnow|stonecat'), ('Amphibians', r'\btoad|frog|spadefoot'),
          ('Reptiles', r'snake|coachwhip|lizard|whiptail|skink|racer|massasauga|turtle|softshell|racerunner'), ('Bats', r'\bbat\b|myotis'),
          ('Big game', r'^(bighorn|elk|moose|mule deer|white-tailed deer|pronghorn|mountain goat|black bear|mountain lion|big game)'),
          ('Other mammals', r'squirrel|ferret|prairie dog|kit fox|swift fox|lynx|\bmouse|otter|gopher|shrew|pika|rabbit|vole|\bhare|wolverine|marten|gerbil|mole|rat\b|chipmunk|marmot|badger|weasel|wolf')]
GROUPS = [(g, re.compile(p, re.I)) for g, p in GROUPS]


def group(species):
    return next((g for g, p in GROUPS if p.search(species)), 'Birds')


def read(name):
    """The parts of a layer: [{species, activity, use, field, values}], with field None for a whole layer. An activity of '' means no rule knew the name;
    it is taken as range, with the whole name as the species, and build.py reports it."""
    clean = re.sub(r'\s+', ' ', name.replace('_', ' ')).strip()
    if clean in SPLIT:
        species, field, kinds, _ = SPLIT[clean]
        return [dict(species=species, activity=a, use=u, field=field, values=v) for a, u, v in kinds]
    for rule, use in RULES:
        m = rule.match(clean)
        if m:
            return [dict(species=RENAME.get(m[1], m[1]), activity=m[2], use=use, field=None, values=None)]
    return [dict(species=clean, activity='', use=RANGE, field=None, values=None)]


def keep(name, part, properties):
    """whether a feature belongs to a part of a layer"""
    name = re.sub(r'\s+', ' ', name).strip()
    if name in DROP and re.search(DROP[name][1], properties.get(DROP[name][0]) or ''):
        return False
    return not part['field'] or properties.get(part['field']) in part['values']
