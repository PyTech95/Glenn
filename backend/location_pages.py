"""Builds the location pages: one per municipality and one per place up to about 50 km from the Alverca shop.

locations.json holds the facts (distance, direction, postcodes and neighbours, from the official postcode list and
parish map) and location_texts.py the wording. The pages are written to the database once and then belong to the team.
"""
import itertools, json
from pathlib import Path
import local_service_texts as l
import location_texts as t

PLACES = json.loads((Path(__file__).parent / 'locations.json').read_text(encoding='utf-8'))
NEAR_KM = 25
SHOP_SLUG = 'vila-franca-de-xira/alverca-do-ribatejo'
DIRECTIONS = {'n': ('a norte', 'north'), 'ne': ('a nordeste', 'north-east'), 'e': ('a leste', 'east'), 'se': ('a sudeste', 'south-east'), 's': ('a sul', 'south'), 'sw': ('a sudoeste', 'south-west'), 'w': ('a oeste', 'west'), 'nw': ('a noroeste', 'north-west')}

def words(place, name=None):
    """The place name with the right Portuguese preposition: em Sintra, no Barreiro, na Amadora."""
    name, art, km = name or place['name'], place['art'], max(1, round(place['km']))
    the_x = f'{art} {name}' if art else name
    return {'x': name, 'the_x': the_x, 'X': the_x[0].upper() + the_x[1:], 'fica': 'ficam' if art in ('os', 'as') else 'fica', 'em': ('n' + art if art else 'em') + ' ' + name, 'de': ('d' + art if art else 'de') + ' ' + name,
            'km': km, 'dir': DIRECTIONS[place['dir']][0], 'dir_en': DIRECTIONS[place['dir']][1], 'shop': SHOP_SLUG}

def seo_title(i, place, lang):
    values = words(place, place['label'])
    for step in range(len(t.SEO_TITLES)):
        option = t.SEO_TITLES[(i + step) % len(t.SEO_TITLES)]
        text = option[lang].format(**values)
        # On the other side of the river the straight line says little about the trip, so it stays out of the title.
        if len(text) <= 52 and values['km'] <= option[2] and not (option[2] < 99 and place['municipality'] in t.ACROSS_THE_RIVER):
            return text
    return t.SEO_TITLE_SHORT[lang].format(**values)

def seo_description(i, place, lang):
    values = words(place, place['label'])
    options = [t.SEO_DESCRIPTIONS[(i + step) % len(t.SEO_DESCRIPTIONS)][lang].format(**values) for step in range(len(t.SEO_DESCRIPTIONS))]
    return next((o for o in options if len(o) <= 160), min(options, key=len))

def listed(names, lang):
    return names[0] if len(names) == 1 else ', '.join(names[:-1]) + (' or ' if lang else ' ou ') + names[-1]

def has_services(municipality):
    return any(p['hub'] and p['municipality'] == municipality and p['km'] <= NEAR_KM for p in PLACES)

def services(i, lang, municipality=None):
    rows = [row[lang] for row in t.SERVICES]
    if municipality and has_services(municipality):
        hub = next(p['slug'] for p in PLACES if p['hub'] and p['municipality'] == municipality)
        for item in l.SERVICES:
            rows = [row.replace(f'(/{item["slug"]}/)', f'(/{hub}/{item["slug"]}/)') for row in rows]
    turn = i % len(rows)
    return f'## {t.SERVICES_HEADING[i % len(t.SERVICES_HEADING)][lang]}\n\n' + '\n'.join('- ' + r for r in rows[turn:] + rows[:turn])

def advice(i, lang):
    item = t.ADVICE[i % len(t.ADVICE)]
    return f'## {item[2 * lang]}\n\n{item[2 * lang + 1]}'

def links(rows, lang):
    return '\n'.join(f'- [{name}](/{slug}/)' + (f' – {km:g} km'.replace('.', '.' if lang else ',') if km else '') for slug, name, km in rows)

def travel(place, lang):
    text = t.TRAVEL[place['municipality']][lang]
    station = t.STATIONS.get((place['municipality'], place['name']))
    return text + (' ' + t.LINES[station[1]][lang].format(s=station[0]) if station else '')

def content(i, place, lang):
    values = words(place)
    first = t.NEAR_TEXTS[i % len(t.NEAR_TEXTS)][lang].format(**values)
    if place['municipality'] in t.ACROSS_THE_RIVER:
        first += ' ' + t.RIVER_NOTE[lang]
    areas = (t.NEIGHBOURHOODS.get(place['name'], []) if place['municipality'] == 'Lisboa' else []) + place['areas']
    if areas and not place['hub']:
        first += ' ' + t.AREAS[i % len(t.AREAS)][lang].format(list=listed(areas[:8], lang))
    visits = next(texts for limit, texts in t.VISIT if place['km'] <= limit)
    parts = [f'## {t.NEAR_HEADINGS[i % len(t.NEAR_HEADINGS)][lang].format(**values)}', first, visits[i // 2 % len(visits)][lang]]
    if place['hub']:
        own = sorted((p['km'], p['slug'], p['name']) for p in PLACES if p['municipality'] == place['municipality'] and not p['hub'])
        if own:
            parts += [f'## {t.HUB_HEADING[lang].format(**values)}', t.HUB_TEXT[lang], links([(slug, name, 0) for _, slug, name in own], lang)]
    parts += [f'## {t.TRAVEL_HEADING[lang].format(**values)}', travel(place, lang), services(i, lang, place['municipality']), advice(i, lang)]
    if not place['hub']:
        hub = next(p for p in PLACES if p['hub'] and p['municipality'] == place['municipality'])
        second = i * 5 + 3 + i // len(t.ADVICE)
        parts += [advice(second if (second - i) % len(t.ADVICE) else i + 7, lang), f'## {t.NEARBY_HEADING[lang].format(**values)}',
                  links(place['near'][:5], lang), f'[{t.HUB_LINK[lang].format(**words(hub))}](/{hub["slug"]}/)']
    return '\n\n'.join(parts)

def faqs(i, place):
    values = words(place)
    chosen = [t.SHOP_FAQ, t.FAQS[i % 5], t.FAQS[(i + 2) % 5]]
    return [dict(zip(('q', 'a', 'q_en', 'a_en'), (text.format(**values) for text in f))) for f in chosen]

REPEATED = {name for name in (p['name'] for p in PLACES) if sum(p['name'] == name for p in PLACES) > 1}

def pick(options, i, place):
    values = words(place, place['label'] if options is t.TITLES and place['name'] in REPEATED else None)
    return [text.format(**values) for text in options[i % len(options)]]

def shop_page(place):
    page = dict(t.SHOP)
    for lang, key in enumerate(('content', 'content_en')):
        near = f'## {"Other areas near the shop" if lang else "Zonas perto da loja"}\n\n{links(place["near"], lang)}'
        page[key] = page[key].replace('{services}', services(0, lang)) + '\n\n' + near
    return {**page, 'kind': 'location', 'physical': True}

def build_pages():
    for i, place in enumerate(PLACES):
        common = {'slug': place['slug'], 'place': place['name'], 'municipality': place['municipality'], 'district': place['district'], 'distance_km': place['km'], 'lat': place['lat'], 'lon': place['lon'], 'postal_prefixes': place['postcodes'], 'status': 'published', 'verified': True, 'image': '/images/repair-hero.webp'}
        if place['slug'] == SHOP_SLUG:
            yield {**common, **shop_page(place)}
            continue
        title, title_en = pick(t.TITLES, i, place)
        intro, intro_en = pick(t.INTROS, i, place)
        coverage, coverage_en = pick([t.COVERAGE], 0, place)
        yield {**common, 'kind': 'municipality' if place['hub'] else 'service_area', 'title': title, 'title_en': title_en, 'intro': intro, 'intro_en': intro_en,
               'seo_title': seo_title(i, place, 0), 'seo_title_en': seo_title(i, place, 1), 'seo_description': seo_description(i, place, 0), 'seo_description_en': seo_description(i, place, 1),
               'content': content(i, place, 0), 'content_en': content(i, place, 1), 'coverage': coverage, 'coverage_en': coverage_en,
               'service_method': t.METHOD[0], 'service_method_en': t.METHOD[1], 'faqs': faqs(i, place)}

def build_service_pages():
    """One page for each main service in each municipality near the shop."""
    combinations = list(itertools.combinations(range(5), 3))
    for i, place in enumerate(p for p in PLACES if p['hub'] and p['km'] <= NEAR_KM):
        around = sorted((p['km'], p['name'], p['slug']) for p in PLACES if p['municipality'] == place['municipality'] and not p['hub'] and p['slug'] != SHOP_SLUG)[:6]
        values = words(place)
        for j, item in enumerate(l.SERVICES):
            chosen = [item['blocks'][b] for b in sorted(combinations[(i * 3 + j) % len(combinations)], key=lambda b: (b - i) % 5)]
            page = {'slug': f'{place["slug"]}/{item["slug"]}', 'kind': 'service_location', 'status': 'published', 'verified': True, 'noindex': False, 'place': place['name'], 'municipality': place['municipality'], 'district': place['district'],
                    'service': item['service'], 'device': item['device'], 'distance_km': place['km'], 'lat': place['lat'], 'lon': place['lon'], 'image': '/images/repair-hero.webp'}
            for lang, suffix in enumerate(('', '_en')):
                for key in ('title', 'seo_title', 'seo_description', 'intro'):
                    page[key + suffix] = item[key][lang].format(**values)
                where = l.WHERE_TEXT[lang].format(**values) + (' ' + t.RIVER_NOTE[lang] if place['municipality'] in t.ACROSS_THE_RIVER else '')
                parts = []
                for block in chosen:
                    parts += [f'## {block[2 * lang]}', block[2 * lang + 1]]
                others = '\n'.join(f'- [{o["title"][lang].format(**values)}](/{place["slug"]}/{o["slug"]}/)' for o in l.SERVICES if o is not item)
                towns = [f'[{name}](/{slug}/)' for _, name, slug in around]
                where += ' ' + l.TOWNS[lang].format(list=', '.join(towns[:-1]) + (' and ' if lang else ' e ') + towns[-1])
                visit = next(texts for limit, texts in t.VISIT if place['km'] <= limit)[(i + j) % 2][lang]
                parts += [f'## {l.WHERE[lang].format(**values)}', where, travel(place, lang), visit, f'## {l.MORE[lang].format(**values)}', others, l.MORE_INFO[lang].format(name=l.NAMES[item['slug']][lang], slug=item['slug'], hub=place['slug'], **values)]
                page['content' + suffix] = '\n\n'.join(parts)
                page['coverage' + suffix] = t.COVERAGE[lang].format(**values)
                page['service_method' + suffix] = t.METHOD[lang]
            page['faqs'] = [dict(zip(('q', 'a', 'q_en', 'a_en'), (text.format(**values) for text in f))) for f in [*item['faqs'], t.FAQS[0]]]
            yield page
