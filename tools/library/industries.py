"""Map Commons categories, titles and source tags to a fixed industry vocabulary and to countries."""
import re

# (industry, regex on lower-cased category names / titles / tags). Order matters only for readability.
INDUSTRY_RULES = [
    ("finance", r"\bbank|banking|credit union|financial|finance|insurance|insurer|payment|fintech|stock exchange|"
                r"investment|asset management|credit card|brokerage|cryptocurrenc|savings"),
    ("aviation", r"airline|airways|airport|aviation|aerospace|air force|aircraft"),
    ("sports", r"football|soccer|futbol|basketball|baseball|hockey|rugby|cricket|volleyball|handball|tennis|golf|"
               r"sports? (club|team|league|federation|event|brand)|sports|olympic|athletic|cycling team|motorsport|"
               r"racing team|formula one|\besports?\b|esporte|esportivo|deportivo|desportivo|sportiv|\bf\.?c\.?\b|league|"
               r"stadium|paralympic|fifa|uefa"),
    ("media", r"television|\btv\b|tv channel|broadcast|radio|newspaper|magazine|news agenc|publishing|publisher|"
              r"media company|streaming service|film (studio|production|distribut)|production compan|cinema chain|"
              r"podcast|news website"),
    ("education", r"universit|college|school|academy|educational|education|institute of technology|polytechnic|"
                  r"seminary|kindergarten"),
    ("government", r"government|ministry|ministries|municipal|municipality|city council|"
                   r"\bcounty(?! cricket| football| hockey| fc)|police|"
                   r"public agenc|federal agenc|agencies of|department of|state agenc|public administration|"
                   r"courts? of|parliament|embassy|postal|post office|fire department|coast guard|census"),
    ("politics", r"political part|politics|election|campaign logo|trade union|labor union|labour union"),
    ("military", r"military|(?<!salvation )\barmy\b|(?<!old )\bnavy\b|armed forces|marine corps|defence force|"
                 r"defense force"),
    ("retail", r"retail|supermarket|department store|\bshops?\b|store chain|stores|e-commerce|ecommerce|marketplace|"
               r"hypermarket|convenience store|shopping"),
    ("fashion & beauty", r"fashion|clothing|apparel|footwear|\bshoes?\b|cosmetic|beauty|perfume|jewel|watchmaker|"
                         r"luxury (brand|goods|fashion)|textile|sportswear|eyewear"),
    # word boundaries matter here: "burger" is inside Hamburger / Augsburger / Salzburger
    # ("burgers", plural, still catches chains like Wahlburgers; "food" stays loose for Axfood / Indofood / Foodland)
    ("food & drink", r"food|restaurant|beverage|drink|\bbeers?\b|brewer|brewery|\bwines?\b|winer|coffee|"
                     r"tea company|dairy|bakery|bakeries|confectioner|chocolate|snack|\bspirits\b|whisk|vodka|"
                     r"pizza|\bburger\b|burgers\b|hamburger restaurant|catering|grocery|cuisine"),
    ("automotive", r"automobile|automotive|car manufacturer|car brand|motorcycle|motor vehicle|truck manufacturer|"
                   r"vehicle manufacturer|car rental|\btyres\b|\btires\b|tyre (company|companies|manufacturer)|"
                   r"tire (company|companies|manufacturer)|tire and rubber|electric vehicle"),
    ("transport", r"railway|railroad|\brail\b|\bmetro\b|subway|\btrams?\b|tramway|tramlink|"
                  r"bus (company|operator|transport)|"
                  r"public transport|"
                  r"transit|shipping|ferry|logistics|courier|delivery|freight|transport|taxi|ride-hailing|"
                  r"cruise line|port authorit|bike sharing"),
    ("tech", r"software|internet|website|web service|technology compan|computer|electronics|semiconductor|"
             r"programming|open source|open-source|(?<!estate )(?<!property )developer|framework|database|cloud|"
             r"web application|"
             r"information technology|\bit compan|artificial intelligence|social network|search engine|mobile app|"
             r"operating system|hardware|video hosting|javascript|python|devops|saas"),
    ("telecom", r"telecommunication|telecom|broadband|mobile network|mobile phone operator|internet service provider|"
                r"wireless|cable operator|telephone"),
    ("gaming", r"video game|game developer|game publisher|gaming|board game|\besports?\b|casino|lottery|betting|"
               r"gambling"),
    ("energy", r"energy|oil compan|petroleum|natural gas|gas station|filling station|electricity|electric utilit|"
               r"power compan|utility compan|utilities|solar|wind power|nuclear|mining compan|fuel"),
    ("health", r"hospital|health|medical|pharmaceutical|pharmacy|clinic|healthcare|biotech|dental|"
               r"medicine|red cross|red crescent|ambulance|veterinar"),
    ("hospitality & travel", r"hotel|hospitality|travel|tourism|tour operator|resort|holiday|booking|hostel|"
                             r"theme park|amusement park|airline alliance"),
    ("music & entertainment", r"music|record label|\bbands?\b|musical group|musician|singer|festival|concert|"
                              r"entertainment|theatre|theater|circus|museum|orchestra|comedy|nightclub"),
    ("non-profit", r"non-profit|nonprofit|charit|foundation|ngo\b|non-governmental|association|humanitarian|"
                   r"volunteer|scouting|scout\b|international organi[sz]ation|united nations"),
    # "christian" alone would catch Christian Dior, "hindu" Hindustan, "islam" Islamabad
    ("religion", r"religio|\bchurch(es)?\b|christianity|christian (church|denomination|organi[sz]ation|ministr|"
                 r"mission|school|universit|college|radio|television|broadcast|music)|\bislam(ic|i|ist)?\b|muslim|"
                 r"jewish|judaism|"
                 r"buddhis|\bhindu(ism)?\b|diocese|mosque|\btemples?\b|\bparish"),
    ("industry & manufacturing", r"manufactur|industrial|chemical|steel|engineering compan|machinery|conglomerate|"
                                 r"construction equipment|aerospace manufacturer|tool manufacturer|packaging"),
    ("real estate & construction", r"real estate|construction compan|property|architecture|architect|"
                                   r"building materials|homebuilder|housing"),
    ("science & research", r"research|science|scientific|laborator|observatory|space agenc|space program"),
    ("agriculture", r"agricultur|farm|farming|seed compan|fishing|forestry"),
]
INDUSTRY_RE = [(name, re.compile(rx)) for name, rx in INDUSTRY_RULES]

# Title-only hints (abbreviations that would be too noisy in categories).
TITLE_HINTS = [
    # Unambiguous club markers only: SC / SK / CD / AC / BK / IF / CF also start company names (SC Johnson,
    # SK Telecom, CD Projekt), and the clubs that use them are caught by their football categories anyway.
    ("sports", r"\b(fc|f\.c\.|afc|fk|united fc|calcio|sporting|athletic)\b"),
    ("aviation", r"\b(airlines?|airways|air lines)\b"),
    ("finance", r"\bbank\b|\bbanco\b|\bbanque\b|\bsparkasse\b"),
    ("education", r"\buniversit|\bcollege\b|\bschool\b"),
    ("media", r"\b(tv|fm|radio|channel|news)\b"),
    ("politics", r"\bparty\b|\bpartido\b|\bpartei\b|\bparti\b"),
]
TITLE_RE = [(name, re.compile(rx)) for name, rx in TITLE_HINTS]

COUNTRIES = [
    "afghanistan", "albania", "algeria", "andorra", "angola", "argentina", "armenia", "australia", "austria",
    "azerbaijan", "bahamas", "bahrain", "bangladesh", "barbados", "belarus", "belgium", "belize", "benin", "bhutan",
    "bolivia", "bosnia and herzegovina", "botswana", "brazil", "brunei", "bulgaria", "burkina faso", "burundi",
    "cambodia", "cameroon", "canada", "cape verde", "chad", "chile", "china", "colombia", "costa rica", "croatia",
    "cuba", "cyprus", "czech republic", "czechia", "denmark", "djibouti", "dominican republic", "ecuador", "egypt",
    "el salvador", "estonia", "eswatini", "ethiopia", "fiji", "finland", "france", "gabon", "gambia", "georgia",
    "germany", "ghana", "greece", "guatemala", "guinea", "guyana", "haiti", "honduras", "hong kong", "hungary",
    "iceland", "india", "indonesia", "iran", "iraq", "ireland", "israel", "italy", "ivory coast", "jamaica", "japan",
    "jordan", "kazakhstan", "kenya", "kosovo", "kuwait", "kyrgyzstan", "laos", "latvia", "lebanon", "lesotho",
    "liberia", "libya", "liechtenstein", "lithuania", "luxembourg", "macau", "madagascar", "malawi", "malaysia",
    "maldives", "mali", "malta", "mauritania", "mauritius", "mexico", "moldova", "monaco", "mongolia", "montenegro",
    "morocco", "mozambique", "myanmar", "namibia", "nepal", "netherlands", "new zealand", "nicaragua", "niger",
    "nigeria", "north korea", "north macedonia", "norway", "oman", "pakistan", "palestine", "panama",
    "papua new guinea", "paraguay", "peru", "philippines", "poland", "portugal", "puerto rico", "qatar", "romania",
    "russia", "rwanda", "san marino", "saudi arabia", "senegal", "serbia", "seychelles", "sierra leone",
    "singapore", "slovakia", "slovenia", "somalia", "south africa", "south korea", "south sudan", "spain",
    "sri lanka", "sudan", "suriname", "sweden", "switzerland", "syria", "taiwan", "tajikistan", "tanzania",
    "thailand", "togo", "trinidad and tobago", "tunisia", "turkey", "türkiye", "turkmenistan", "uganda", "ukraine",
    "united arab emirates", "united kingdom", "united states", "uruguay", "uzbekistan", "venezuela", "vietnam",
    "yemen", "zambia", "zimbabwe", "england", "scotland", "wales", "northern ireland", "catalonia", "basque country",
    "quebec", "soviet union", "european union",
]
ALIASES = {"the united states": "united states", "usa": "united states", "the united kingdom": "united kingdom",
           "the netherlands": "netherlands", "the philippines": "philippines", "czechia": "czech republic",
           "türkiye": "turkey", "the czech republic": "czech republic", "the united arab emirates":
           "united arab emirates", "the bahamas": "bahamas", "the gambia": "gambia", "côte d'ivoire": "ivory coast",
           "the people's republic of china": "china", "the soviet union": "soviet union",
           "the european union": "european union", "korea": "south korea", "republic of ireland": "ireland"}
# the negative lookahead keeps the US state of Georgia (Commons: "Georgia (U.S. state)") out of the country
COUNTRY_RE = re.compile(r"\b(?:of|in|from)\s+((?:the\s+)?(?:%s))\b(?!\s*\(u\.s\. state\))" % "|".join(
    re.escape(c) for c in sorted(COUNTRIES + list(ALIASES), key=len, reverse=True)))

NOT_LOGO_CATS = re.compile(r"^(svg|pd[- ]|public domain|trademark|files? |images? |media |pages? |uploaded|"
                           r"self-published|valid svg|invalid svg|created with|text logos|logos$|svg logos$)")


def classify(categories, title="", tags=()):
    text = " | ".join(c.lower() for c in categories)
    found = []
    for name, rx in INDUSTRY_RE:
        if rx.search(text) and name not in found:
            found.append(name)
    t = title.lower()
    for name, rx in TITLE_RE:
        if rx.search(t) and name not in found:
            found.append(name)
    tag_text = " | ".join(x.lower() for x in tags)
    if tag_text:
        for name, rx in INDUSTRY_RE:
            if rx.search(tag_text) and name not in found:
                found.append(name)
    countries = []
    for m in COUNTRY_RE.finditer(text):
        c = m.group(1)
        c = ALIASES.get(c, c)
        c = ALIASES.get(c.replace("the ", "", 1), c.replace("the ", "", 1)) if c.startswith("the ") else c
        if c not in countries:
            countries.append(c)
    return found[:4], countries[:3]
