"""Bouwt de HTML-pagina's van de site uit bron/.

Kop, menu en voet staan hier één keer; de inhoud per
pagina staat in bron/pagina-*.html. Draai na een wijziging:

    python3 bron/bouw.py

De gegenereerde .html-bestanden in de hoofdmap worden meegecommit; de CI
controleert dat ze actueel zijn.
"""
import json
import math
import re
from html import unescape
from pathlib import Path

BRON = Path(__file__).parent
ROOT = BRON.parent
SITE = "https://suriname-soc.github.io/"
SITENAAM = "Cyber Academy (SOC Suriname)"
ORG_ID = SITE + "#organisatie"

# SEO-rapport #9-#11, #17: "Cyber Academy" voorop, geen "SOC Suriname" in titels.
# "SOC-analist" (de beroepsnaam) mag wel: dat is het hoofdzoekwoord.
# Titels tot 60 tekens, beschrijvingen 120 tot 160 tekens (de test bewaakt dit).
PAGINAS = [
    # bestand, menu-sleutel, titel, beschrijving
    ("index.html", "home", "Cyber Academy Suriname: opleiding richting SOC-analist",
     "Praktijkopleiding richting SOC-analist niveau 1 voor mensen die al in IT werken. Eerst een Nederlandstalige avondopleiding, daarna besloten groepen."),
    ("academy.html", "academy", "Cyber Academy: instapopleiding SOC-analist niveau 1",
     "Circa 110 uur studie in tien weken plus twee weken praktijk, in kleine besloten groepen. Voorinschrijving open; via deze site betaal je niets."),
    ("avondopleiding.html", "avondopleiding", "Cyber Academy: cybersecurity opleiding in de avond",
     "Naast je werk van IT naar security. Tien weken, circa 11 uur studie per week, in het Nederlands. Gaat door bij minstens 8 betaalde plaatsen."),
    ("werkgevers.html", "werkgevers", "Cyber Academy: cybersecurity training voor medewerkers",
     "Cybersecurity training voor uw IT-medewerkers, richting SOC-analist niveau 1: in een besloten groep van circa tien of in uw organisatie. Met vooruitbetaling."),
    ("diensten.html", "diensten", "Cyber Academy: aanbod nu en later",
     "Wat we nu aanbieden: besloten opleidingen en een voorinschrijving voor de Nederlandstalige avondopleiding. Wat daarna kan komen, en wat we niet beloven."),
    ("cybersecurity-suriname.html", "artikel-suriname", "Cybersecurity in Suriname: de stand van zaken",
     "Wat openbare metingen en berichten zeggen over cybersecurity in Suriname: aanvallen, indexscores, wetgeving en het tekort aan eigen kennis. Met bronnen."),
    ("wat-doet-een-soc-analist.html", "artikel-analist", "Wat doet een SOC-analist? Werk, taken en opleiding",
     "Een SOC-analist bewaakt alarmen, onderzoekt incidenten en zet ze door. Wat het werk inhoudt, welke beroepsprofielen het beschrijven en hoe je erin komt."),
    ("over.html", "over", "Cyber Academy: wie we zijn en waarom we klein beginnen",
     "Wie de Cyber Academy opzet: twee oprichters en een beoogde derde oprichter in Paramaribo. Waarom we eerst opleiden en waarom we werken met open source."),
    ("contact.html", "contact", "Cyber Academy: contact en voorinschrijving",
     "Schrijf je voor in voor de Nederlandstalige avondopleiding, laat medewerkers opleiden in een besloten groep of word partner. Via deze site betaal je niets."),
    ("privacy.html", "privacy", "Cyber Academy: privacyverklaring",
     "Deze site plaatst geen cookies, gebruikt geen trackers en laadt niets van andere servers. Hier staat wat er wel gebeurt, ook als u ons een e-mail stuurt."),
]

MENU = [
    ("academy", "academy.html", "Academy"),
    ("avondopleiding", "avondopleiding.html", "Avondopleiding"),
    ("werkgevers", "werkgevers.html", "Werkgevers"),
    ("diensten", "diensten.html", "Aanbod"),
    ("over", "over.html", "Over ons"),
]

OG_BEELD = SITE + "assets/og-beeld.png"

HOOFD = """<!DOCTYPE html>
<html lang="nl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{titel}</title>
<meta name="description" content="{beschrijving}">
<meta property="og:title" content="{titel}">
<meta property="og:description" content="{beschrijving}">
<meta property="og:type" content="{og_type}">
<meta property="og:url" content="{url}">
<meta property="og:site_name" content="{sitenaam}">
<meta property="og:locale" content="nl_NL">
<meta property="og:image" content="{og_beeld}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="Cyber Academy: opleiding richting SOC-analist. Een kompas met vijf genummerde stappen en een hangslot op de zesde.">
<meta name="twitter:card" content="summary_large_image">
<link rel="canonical" href="{url}">
<link rel="icon" href="favicon.ico" sizes="48x48">
<link rel="icon" href="assets/favicon.svg" type="image/svg+xml">
<link rel="preload" href="assets/fonts/bricolage.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="assets/fonts/public-sans.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="assets/style.css">
<script>document.documentElement.classList.add("js")</script>
{jsonld}</head>
<body>
<a class="skip" href="#inhoud">Naar de inhoud</a>
"""

# SEO-rapport #4: geen privacypoort meer. De site plaatst geen cookies, dus een
# blokkerende melding is niet nodig; de voet zegt het in één regel.

KOP = """
<header class="top">
  <div class="wrap top-in">
    <a class="merk" href="./">
      <img src="assets/logo.svg" alt="" width="34" height="38">
      <span class="merk-naam">Cyber Academy <small>SOC Suriname</small></span>
    </a>
    <button type="button" class="menu-knop" id="menu-knop" aria-expanded="false" aria-controls="hoofdmenu">Menu</button>
    <nav id="hoofdmenu" aria-label="Hoofdmenu">
      <ul>
{items}
        <li><a class="nav-cta" href="contact.html"{cta_huidig}>Contact</a></li>
      </ul>
    </nav>
  </div>
</header>
"""

# SEO-rapport #2, #15, #21, #25: geen link meer naar de oude presentatie, beschrijvende
# linkteksten, geen h2 in de voet, één label ("Aanbod") voor diensten.html.
VOET = """
<footer class="voet">
  <div class="wrap">
    <div class="voet-raster">
      <div>
        <a class="merk" href="./"><img src="assets/logo.svg" alt="" width="26" height="29"><span class="merk-naam">Cyber Academy <small>SOC Suriname</small></span></a>
        <p>Cyber Academy in oprichting, in Nederland en Suriname. SOC Suriname is de naam van deze site. Het bedrijf heet voorlopig KOMPAS (werknaam, onder voorbehoud van de KKF-controle) en bestaat nog niet.</p>
      </div>
      <div>
        <p class="voet-kop">Opleiden</p>
        <ul>
          <li><a href="academy.html">Opleiding SOC-analist niveau 1</a></li>
          <li><a href="avondopleiding.html">Avondopleiding cybersecurity</a></li>
          <li><a href="werkgevers.html">Medewerkers laten opleiden</a></li>
          <li><a href="diensten.html">Aanbod</a></li>
          <li><a href="contact.html#voorinschrijving">Voorinschrijving</a></li>
        </ul>
      </div>
      <div>
        <p class="voet-kop">Lezen</p>
        <ul>
          <li><a href="cybersecurity-suriname.html">Cybersecurity in Suriname</a></li>
          <li><a href="wat-doet-een-soc-analist.html">Wat doet een SOC-analist?</a></li>
        </ul>
      </div>
      <div>
        <p class="voet-kop">Organisatie</p>
        <ul>
          <li><a href="over.html">Over ons</a></li>
          <li><a href="pitch/">Presentatie</a></li>
          <li><a href="contact.html">Contact</a></li>
          <li><a href="privacy.html">Privacy</a></li>
        </ul>
      </div>
    </div>
    <div class="klein">
      <p>Geen cookies, geen trackers, niets van andere servers. <a href="privacy.html">Privacyverklaring</a>. Lettertypen Bricolage Grotesque en Public Sans onder de SIL Open Font License.</p>
      <p><a href="https://github.com/Suriname-SOC/Suriname-SOC.github.io">Broncode op GitHub</a></p>
    </div>
  </div>
</footer>

<script src="assets/site.js" defer></script>
</body>
</html>
"""


# --- Gestructureerde data (SEO-rapport #12, #26). Alleen feiten die op de site staan:
# geen adres, telefoon, e-mail, rechtspersoon of prijs (oprichters: naam en rol, met akkoord).
ORGANISATIE = {
    "@context": "https://schema.org",
    "@type": "EducationalOrganization",
    "@id": ORG_ID,
    "name": "Cyber Academy",
    "alternateName": "SOC Suriname",
    "description": "Cyber Academy in oprichting. Nederlandstalige avondopleiding richting SOC-analist niveau 1 en besloten groepen voor werkgevers.",
    "url": SITE,
    "logo": SITE + "assets/logo.svg",
    "image": OG_BEELD,
    "areaServed": [{"@type": "Country", "name": "Suriname"}, {"@type": "Country", "name": "Nederland"}],
    # Oprichters: akkoord oprichters 20-11-2026; alleen naam en rol zoals op over.html
    "founder": [
        {"@type": "Person", "name": "Christiaan Verhoef", "jobTitle": "Oprichter, opleiden"},
        {"@type": "Person", "name": "Erwin Hendriks", "jobTitle": "Oprichter, security operations"},
    ],
}

LESSTOF = ["Logbestanden lezen", "Alarmen onderzoeken in Wazuh", "Alarmen koppelen aan MITRE ATT&CK",
           "Incidentafhandeling", "AI veilig gebruiken"]


def cursus(naam: str, beschrijving: str) -> dict:
    return {
        "@context": "https://schema.org",
        "@type": "Course",
        "name": naam,
        "description": beschrijving,
        "inLanguage": "nl",
        "timeRequired": "PT110H",
        "teaches": LESSTOF,
        "provider": {"@type": "EducationalOrganization", "name": "Cyber Academy", "url": SITE},
    }


SCHEMA = {
    "index.html": [ORGANISATIE],
    "academy.html": [cursus(
        "SOC-analist niveau 1: instapopleiding",
        "Praktijkopleiding voor mensen die al in IT werken. Circa 110 uur studie in tien weken, waarvan 50 uur live les, daarna twee weken "
        "praktijk in een afgeschermd oefenlab. Leerdoelen afgeleid van de beroepsprofielen NICE en ECSF; geen "
        "erkenning of certificering.")],
    "avondopleiding.html": [cursus(
        "SOC-analist niveau 1: Nederlandstalige avondopleiding",
        "Avondopleiding in het Nederlands voor mensen die al in IT werken. Circa 110 uur studie in tien weken, "
        "ongeveer 11 uur per week, daarna twee weken praktijk. Gaat alleen door bij minstens 8 betaalde plaatsen.")],
}


def _platte_tekst(html: str) -> str:
    return re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", "", html))).strip()


def faq(inhoud: str) -> dict | None:
    """FAQPage uit de zichtbare vragen op de pagina, woord voor woord."""
    paren = re.findall(r"<details><summary>(.*?)</summary><p>(.*?)</p></details>", inhoud, re.S)
    if not paren:
        return None
    return {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": _platte_tekst(v),
             "acceptedAnswer": {"@type": "Answer", "text": _platte_tekst(a)}}
            for v, a in paren
        ],
    }


def jsonld(bestand: str, inhoud: str) -> str:
    blokken = list(SCHEMA.get(bestand, []))
    if (f := faq(inhoud)):
        blokken.append(f)
    return "".join(
        '<script type="application/ld+json">' + json.dumps(b, ensure_ascii=False, separators=(",", ":"))
        .replace("</", "<\\/") + "</script>\n"
        for b in blokken
    )


# --- Kompas: de wijzerplaat wordt getekend uit de stappen in bron/deel-route*.html.
# Elke <li class="deur ..." data-hoek="..."> krijgt een punt op de rand; de naald
# wijst naar de laatste deur die open kan. Een deur met klasse op-slot gaat nooit open.
def _p(r: float, hoek: float) -> tuple[float, float]:
    a = math.radians(hoek)
    return round(120 + r * math.sin(a), 1), round(120 - r * math.cos(a), 1)


SLOT = ('<path d="M-3.2 -1.2v-2a3.2 3.2 0 0 1 6.4 0v2" fill="none" stroke="currentColor" stroke-width="1.6"/>'
        '<rect x="-4.6" y="-1.4" width="9.2" height="7" rx="1.4" fill="currentColor"/>')


def roos(html: str) -> tuple[str, int]:
    stappen = [(int(h), "op-slot" in k) for k, h in re.findall(r'<li class="([^"]*)" data-hoek="(-?\d+)"', html)]
    open_ = [h for h, slot in stappen if not slot]
    d = ['<svg class="kompas-svg" viewBox="0 0 240 240" aria-hidden="true" focusable="false">',
         '<circle cx="120" cy="120" r="116" class="k-schijf"/>',
         '<circle cx="120" cy="120" r="108" class="k-ring"/>',
         '<circle cx="120" cy="120" r="92" class="k-ring zacht"/>']
    for i in range(72):  # streepjes per 5 graden, lang per 45
        lang = i % 9 == 0
        (x1, y1), (x2, y2) = _p(92, i * 5), _p(84 if lang else 88, i * 5)
        d.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" class="k-streep{" lang" if lang else ""}"/>')
    for i in range(8):  # windroos: punten met een lichte en een donkere helft
        r = 62 if i % 2 == 0 else 40
        tip, l, rr = _p(r, i * 45), _p(13, i * 45 - 45), _p(13, i * 45 + 45)
        d.append(f'<path d="M120 120L{tip[0]} {tip[1]}L{l[0]} {l[1]}Z" class="k-blad licht"/>')
        d.append(f'<path d="M120 120L{tip[0]} {tip[1]}L{rr[0]} {rr[1]}Z" class="k-blad donker"/>')
    for letter, hoek in (("N", 0), ("O", 90), ("Z", 180), ("W", 270)):
        x, y = _p(73, hoek)
        d.append(f'<text x="{x}" y="{y + 4}" class="k-letter">{letter}</text>')
    # de route over de rand: doorgetrokken tot de laatste open deur, gestippeld naar het slot
    if len(stappen) > 1:
        a, b = _p(100, stappen[0][0]), _p(100, open_[-1])
        d.append(f'<path d="M{a[0]} {a[1]}A100 100 0 0 1 {b[0]} {b[1]}" class="k-route"/>')
        if stappen[-1][1]:
            c = _p(100, stappen[-1][0])
            d.append(f'<path d="M{b[0]} {b[1]}A100 100 0 0 1 {c[0]} {c[1]}" class="k-route dicht"/>')
    for i, (hoek, slot) in enumerate(stappen):
        x, y = _p(100, hoek)
        inhoud = (f'<g transform="translate({x} {y})">{SLOT}</g>' if slot
                  else f'<text x="{x}" y="{y + 4}">{i + 1}</text>')
        d.append(f'<g class="k-punt{" slot" if slot else ""}" data-stap="{i}">'
                 f'<circle cx="{x}" cy="{y}" r="10.5"/>{inhoud}</g>')
    d += ['<g class="kompas-naald">',
          '<path d="M120 46L128 120H112Z" class="n-noord"/><path d="M120 46L120 120H112Z" class="n-noord schaduw"/>',
          '<path d="M120 194L128 120H112Z" class="n-zuid"/><path d="M120 194L120 120H112Z" class="n-zuid schaduw"/>',
          '</g>',
          '<circle cx="120" cy="120" r="10" class="k-as"/>',
          '<path transform="translate(112.6 112.4) scale(.62)" class="k-ster" '
          'd="M12 2l2.9 6.9 7.1.6-5.4 4.7 1.7 7-6.3-3.9-6.3 3.9 1.7-7L2 9.5l7.1-.6z"/>',
          '</svg>']
    return "".join(d), (open_[-1] if open_ else 0)


def route(html: str) -> str:
    svg, hoek = roos(html)
    return html.replace("{{roos}}", svg).replace("{{naald}}", str(hoek)).replace("{{slot}}", SLOT)


def bouw() -> list[str]:
    stukken = {p.stem: p.read_text(encoding="utf-8").strip() for p in BRON.glob("*.svg")}
    stukken |= {p.stem.removeprefix("deel-"): p.read_text(encoding="utf-8").strip() for p in BRON.glob("deel-*.html")}
    # Tweede exemplaar van de analist op dezelfde pagina: unieke id's.
    a = stukken["analist"]
    for oud in ("clip-log", "clip-radar", "illus-analist-t"):
        a = a.replace(oud, oud + "-2")
    stukken["analist-klein"] = a
    for naam in [n for n in stukken if n.startswith("route")]:
        stukken[naam] = route(stukken[naam])
    geschreven = []
    for bestand, sleutel, titel, beschrijving in PAGINAS:
        inhoud = (BRON / f"pagina-{Path(bestand).stem}.html").read_text(encoding="utf-8")
        for naam, html in stukken.items():
            inhoud = inhoud.replace("{{" + naam + "}}", html)
        inhoud = inhoud.replace("{{slot}}", SLOT)
        items = "\n".join(
            f'        <li><a href="{href}"{" aria-current=\"page\"" if k == sleutel else ""}>{tekst}</a></li>'
            for k, href, tekst in MENU
        )
        url = SITE if bestand == "index.html" else SITE + bestand
        og_type = "article" if sleutel.startswith("artikel") else "website"
        html = (
            HOOFD.format(titel=titel, beschrijving=beschrijving, url=url, og_type=og_type, sitenaam=SITENAAM,
                         og_beeld=OG_BEELD, jsonld=jsonld(bestand, inhoud))
            + KOP.format(items=items, cta_huidig=' aria-current="page"' if sleutel == "contact" else "")
            + '\n<main id="inhoud">\n' + inhoud.strip() + "\n</main>\n"
            + VOET
        )
        (ROOT / bestand).write_text(html, encoding="utf-8")
        geschreven.append(bestand)
    return geschreven


if __name__ == "__main__":
    print("\n".join(bouw()))
