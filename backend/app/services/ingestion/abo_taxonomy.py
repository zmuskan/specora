"""Which Amazon Berkeley Objects records belong in the shop, and in which category.

The source gives each record one product type. Precise types map straight to a category. Broad
types (HOME, KITCHEN, TOOLS) mix many kinds of product, so those are read from the title. A type
that is in neither list is left out, and the audit reports it. Nothing falls into a category by
default.
"""

from __future__ import annotations

import re

_TYPES = {
    "headphones": "HEADPHONES",
    "speakers": "SPEAKERS COMPUTER_SPEAKER MICROPHONE RADIO RECEIVER_OR_AMPLIFIER AV_RECEIVER",
    "computer-accessories": (
        "INPUT_MOUSE KEYBOARDS MOUSE_PAD MONITOR NOTEBOOK_COMPUTER COMPUTER FLASH_DRIVE "
        "COMPUTER_COOLING_DEVICE MEMORY_READER COMPUTER_INPUT_DEVICE_ACCESSORY INPUT_PEN "
        "COMPUTER_DRIVE_OR_STORAGE MULTIPORT_HUB FLASH_MEMORY NETWORKING_DEVICE "
        "NETWORK_INTERFACE_CONTROLLER_ADAPTER ELECTRONIC_DEVICE_DOCKING_STATION PRINTER "
        "VIDEO_GAME_ACCESSORIES ABIS_VIDEO_GAMES BLANK_MEDIA"
    ),
    "cables-power": (
        "BATTERY CHARGING_ADAPTER POWER_STRIP POWER_BANK POWER_CONVERTER ELECTRONIC_CABLE "
        "SYSTEM_POWER_DEVICE"
    ),
    "phone-cases": "CELLULAR_PHONE_CASE SCREEN_PROTECTOR",
    "cameras": (
        "CAMERA_TRIPOD CAMERA_BAGS_AND_CASES CAMERA_LENS_FILTERS CAMERA_OTHER_ACCESSORIES "
        "CAMERA_SUPPORT CAMCORDER BINOCULAR"
    ),
    "tv-mounts": "FLAT_SCREEN_DISPLAY_MOUNT TELEVISION VIDEO_PROJECTOR ANTENNA REMOTE_CONTROL",
    "smart-home": "SAFE LOCK ELECTRONIC_SWITCH",
    "kitchen-appliances": (
        "FOOD_BLENDER ELECTRIC_WATER_BOILER TOASTER RICE_COOKERS PRESSURE_COOKER REFRIGERATOR "
        "FOOD_PROCESSOR JUICER FOOD_MIXER VACUUM_SEALER_MACHINE COUNTERTOP_OVEN DISHWASHER "
        "COUNTERTOP_GRIDDLE_APPLIANCE MICROWAVE_OVEN COUNTERTOP_BURNER BREAD_MAKING_MACHINE "
        "SLOW_COOKER COOKING_OVEN REFRIGERATION_APPLIANCE DEEP_FRYER"
    ),
    "home-appliances": (
        "ELECTRIC_FAN AIR_CONDITIONER HUMIDIFIER DEHUMIDIFIER VACUUM_CLEANER AIR_PURIFIER "
        "WASHER_DRYER_COMBINATION LAUNDRY_APPLIANCE ROBOTIC_VACUUM_CLEANER"
    ),
    "cookware": (
        "SAUTE_FRY_PAN DUTCH_OVENS DRINKING_CUP JAR FLATWARE DISHWARE_PLATE BOTTLE DISHWARE_BOWL "
        "DISHWARE_PLACE_SETTING KITCHEN_KNIFE BAKING_PAN SHEET_PAN PITCHER CAN_OPENER CASSEROLES "
        "THERMOS KNIFE_BLOCK_SET MEASURING_CUP ICE_CUBE_TRAY CUTTING_BOARD KITCHEN_TOOLS "
        "GARLIC_PRESS COOKIE_CUTTER BOTTLE_OPENER FOOD_PREPARATION_MOLD DRINK_COASTER "
        "POT_HOLDER PLACEMAT FOOD_SLICER BAKING_CUP"
    ),
    "seating": "CHAIR SOFA STOOL_SEATING OTTOMAN BENCH BEAN_BAG_CHAIR",
    "tables": "TABLE DESK",
    "beds": "HEADBOARD BED BED_FRAME MATTRESS AIR_MATTRESS",
    "storage": (
        "SHELF CABINET STORAGE_HOOK STORAGE_BIN STORAGE_BOX DRESSER CLOTHES_HANGER BASKET "
        "CLOTHES_RACK STORAGE_BAG STORAGE_RACK STORAGE_DRAWER LAUNDRY_HAMPER TRASH_CAN "
        "BOTTLE_RACK MEDIA_STORAGE HOME_ORGANIZERS_AND_STORAGE JEWELRY_STORAGE AV_FURNITURE "
        "DRYING_RACK CADDY UTILITY_CART_WAGON"
    ),
    "lighting": ("LIGHT_FIXTURE LAMP LIGHT_BULB STRING_LIGHT LIGHT_SOURCE HOME_LIGHTING_ACCESSORY"),
    "rugs": "RUG RUG_PAD",
    "decor": (
        "WALL_ART PLANTER CLOCK HOME_MIRROR VASE CANDLE CANDLE_HOLDER PICTURE_FRAME FIGURINE "
        "SCULPTURE ARTIFICIAL_PLANT ARTIFICIAL_TREE BOOKEND STICKER_DECAL ROOM_DIVIDER FOUNTAIN"
    ),
    "bedding-bath": (
        "PILLOW FLAT_SHEET CURTAIN BLANKET WINDOW_SHADE FURNITURE_COVER TOOTHBRUSH_HOLDER "
        "PUMP_DISPENSER"
    ),
    "home-improvement": (
        "HARDWARE_HANDLE HARDWARE_HINGE WRENCH FAUCET SCREWDRIVER DRILL_BITS LADDER PLIERS "
        "SHOWERHEAD PLUMBING_FIXTURE TOILET_SEAT MULTITOOL PORTABLE_TOOL_BOX UTILITY_KNIFE "
        "SAW_BLADE DRILL FASTENER_DRIVE_BIT TOWEL_HOLDER TOILET_PAPER_HOLDER "
        "PAPER_TOWEL_HOLDER DOORSTOP MECHANICAL_COMPONENTS PAINT_BRUSH AIR_COMPRESSOR "
        "WATER_PURIFICATION_UNIT"
    ),
    "outdoor": (
        "FREESTANDING_SHELTER TENT BARBECUE_GRILL WILDLIFE_FEEDER PORTABLE_STOVE SLEEPING_BAG "
        "ICE_CHEST OUTBUILDING"
    ),
    "office": (
        "FILE_FOLDER LABEL ENVELOPE PRINT_COPY_PAPER WRITING_INSTRUMENT WRITING_BOARD STAPLER "
        "MARKING_PEN INK_OR_TONER SHIPPING_BOX SCISSORS SELF_STICK_NOTE INKJET_PRINTER_INK "
        "CARD_STOCK PINBOARD BADGE_HOLDER CALCULATOR WRITING_PAPER LANDLINE_PHONE PHONE "
        "THERMOPLASTIC_FILAMENT"
    ),
    "pets": "PET_TOY ANIMAL_COLLAR LITTER_BOX",
    "fitness": (
        "RECREATION_BALL EXERCISE_MAT MUSCLE_ROLLER EXERCISE_BAND FITNESS_BENCH BARBELL "
        "PUNCHING_BAG BOXING_GLOVE GOLF_CLUB_BAG KICK_SCOOTER"
    ),
    "luggage": "SUITCASE LUGGAGE BACKPACK",
    "car": (
        "AUTO_ACCESSORY CARGO_STRAP STEERING_WHEEL_COVER VEHICLE_SEAT_COVER CAR_ELECTRONICS "
        "VEHICLE_INTERIOR_SHADE TRANSPORT_RACK LICENSE_PLATE_ATTACHMENT"
    ),
    "toys-baby": (
        "TOY_FIGURE TOYS_AND_GAMES PUZZLES TOY_BUILDING_BLOCK NON_RIDING_TOY_VEHICLE "
        "TABLETOP_GAME GAME_DICE STROLLER"
    ),
}
PRECISE = {t: key for key, types in _TYPES.items() for t in types.split()}

# Several kinds of product share these types, so the title decides.
BROAD = frozenset(
    "HOME HOME_BED_AND_BATH HOME_FURNITURE_AND_DECOR KITCHEN FURNITURE OFFICE_PRODUCTS "
    "SPORTING_GOODS OUTDOOR_LIVING TOOLS HARDWARE BISS HOME_LIGHTING_AND_LAMPS COMPUTER_ADD_ON "
    "WIRELESS_ACCESSORY ELECTRONIC_ADAPTER ACCESSORY_OR_PART_OR_SUPPLY OFFICE_ELECTRONICS "
    "CONSUMER_ELECTRONICS ABIS_ELECTRONICS SECURITY_ELECTRONICS COMPUTER_COMPONENT CE_ACCESSORY "
    "PORTABLE_ELECTRONIC_DEVICE_COVER PORTABLE_ELECTRONIC_DEVICE_STAND CARRYING_CASE_OR_BAG "
    "PORTABLE_ELECTRONIC_DEVICE_MOUNT PHONE_ACCESSORY CE_CARRYING_CASE_OR_BAG PORTABLE_AUDIO "
    "INSTRUMENT_PARTS_AND_ACCESSORIES SOUND_AND_RECORDING_EQUIPMENT PERSONAL_COMPUTER "
    "COMPUTER_INPUT_DEVICE AMAZON_TABLET_ACCESSORY POWER_SUPPLIES_OR_PROTECTION COFFEE_MAKER "
    "ABIS_KITCHEN ABIS_LAWN_AND_GARDEN ABIS_HOME_IMPROVEMENT PET_SUPPLIES MAJOR_HOME_APPLIANCES "
    "TEACHING_EQUIPMENT OUTDOOR_RECREATION_PRODUCT FOOD_SERVICE_SUPPLY AUDIO_OR_VIDEO "
    "PORTABLE_AV_DEVICE BUCKET TRAVEL_BAG AMAZON_BOOK_READER_ACCESSORY".split()
)

# Never sold here, whatever the source type says. Clothing and fashion come from the brief. Food,
# medicine and personal care are left out because the shop is for durable goods.
FASHION = re.compile(
    r"\b(?:shirts?|t-?shirts?|tees?|dress(?:es)?|skirts?|jeans|trousers|pants|leggings|hoodies?|"
    r"sweat(?:shirt|pants|er)s?|sweaters?|cardigans?|jackets?|blouses?|lingerie|bras?|underwear|"
    r"boxers|socks?|tights|pyjamas?|pajamas?|swim(?:suit|wear)s?|bikinis?|kurtas?|sarees?|"
    r"shoes?|sneakers?|sandals?|boots?|slippers?|loafers?|heels|necklaces?|earrings?|bracelets?|"
    r"handbags?|wallets?|purses?|scar(?:f|ves)|hats?|beanies?|neckties?|bow ?ties?|belts?|"
    r"gaiters?|mittens?|(?<!oven )gloves|sunglasses|wrist ?watch(?:es)?|costumes?|"
    r"swatch(?:es)?)\b",
    re.I,
)
# Words above that are harmless here: "shoe rack", "dress hanger", "weight lifting belt".
NOT_FASHION = re.compile(
    r"\b(?:racks?|hangers?|organi[sz]ers?|storage|cabinets?|bench(?:es)?|shel(?:f|ves)|hooks?|"
    r"stands?|dressers?|mats?|trays?|box(?:es)?|ottomans?|wall|print|art|dumbbells?|table|lamps?|"
    r"closets?|baskets?|bins?|cases? for|covers?)\b",
    re.I,
)
CONSUMABLE = re.compile(
    r"\b(?:dry dog food|dog food|cat food|treats?|supplements?|vitamins?|tablets? \d+|wipes|"
    r"diapers?|nappies|detergents?|shampoos?|conditioner|sanitizers?|soaps?|toilet (?:paper|"
    r"rolls?|tissues?)|facial tissues?|paper towels?|napkins|cleaner,|cleaning liquid|"
    r"fabric softener|coffee,|ground coffee|coffee beans|filter coffee|k-cups?|coffee pods|"
    r"disposable|compostable|plastic (?:soup )?spoons|light-weight plastic|trash bags?|garbage bags?|foil|cling film|deodori[sz]er|"
    r"litter|flea|topical treatment|cat sand|toilet paper|swim caps?|ear defenders|pee pads?|training pads?|puppy pads|ice melt|fertili[sz]er|face masks?|"
    r"surgical|incontinence|take-out|plastic (?:forks|knives|spoons|cutlery))\b",
    re.I,
)

# Colour words that are also product words: "Light Grey", "Espresso" table.
COLOUR_WORDS = re.compile(
    r"\blight[- ](?:gr[ae]y|brown|blue|pink|green|oak|wood|beige|purple|yellow|walnut|natural)\b|"
    r"\bespresso\b(?! (?:machines?|makers?|coffee))|\bglass (?:jar )?light\b(?= blue)",
    re.I,
)

# A few records carry the wrong source type. These titles leave no doubt, so they win over it.
_PLAIN: tuple[tuple[str, str], ...] = (
    ("cookware", r"\b(?:baking|cookie) sheets?\b"),
    (
        "seating",
        r"^(?!.*\bcovers?\b).*\b(?:sofa|couch|loveseat|love seat)\b.*\bslipcover\b|^(?!.*\bcovers?\b).*\bslipcover (?:studio |love seat |chair )?sofa\b",
    ),
    ("computer-accessories", r"\bstanding desk converter\b"),
    ("storage", r"\butility cart\b"),
    (
        "home-improvement",
        r"\b(?:multimeter|clamp meter|drawer slides|lint rollers?|cabinet pull)\b",
    ),
    ("headphones", r"^(?:\w+ ){1,3}wireless headphones\b"),
    ("decor", r"\bartificial (?:\w+ )*(?:flowers?|plants?|trees?)\b"),
    ("office", r"\blaminators?\b"),
    ("tables", r"\btv stand\b(?!.*\bmount\b)"),
)
PLAIN = tuple((key, re.compile(pattern, re.I)) for key, pattern in _PLAIN)

# Checked in order. The first group settles phrases whose last word would mislead.
_RULES: tuple[tuple[str, str], ...] = (
    (
        "decor",
        r"\b(?:wall art|art print|prints? of|print on|canvas (?:print|wall|panels?)|stretched canvas|vintage book art|(?:re)prints?|picture frames?|photo (?:glass )?(?:frames?|albums?)|wood frame|wall mirror|watercolou?r (?:art|print|painting|wall))\b",
    ),
    (
        "bedding-bath",
        r"\b(?:curtain rods?|finials?|bed[- ]in[- ]a[- ]bag|mattress encasements?|flat sheets?|fitted sheets?|(?:bed ?)?sheet sets?|towel sets?|bedding)\b",
    ),
    (
        "office",
        r"\b(?:shredders?|filler paper|clip ?boards?|binder dividers?|loose leaf|pencil sharpeners?|pen holders?|desk (?:tray|organi[sz]er)|letter (?:organi[sz]er|tray)|file (?:desk|sorter))\b",
    ),
    (
        "cookware",
        r"\b(?:meal prep|baking (?:mats?|dish(?:es)?)|steam table|hotel pans?|tea ?pots?)\b",
    ),
    (
        "home-appliances",
        r"\b(?:ironing boards?|oil diffusers?|vacuum dust bags|vacuum cleaner bags|patio (?:outdoor )?heaters?)\b",
    ),
    (
        "storage",
        r"\b(?:vacuum storage bags?|storage bags?|bathroom storage cabinet|barn door hanger)\b",
    ),
    (
        "tables",
        r"\b(?:tv (?:bench|board|stand|unit|cabinet|media|console)|(?:storage |wood )?tv console|entertainment (?:center|console|unit)|laptop table|computer (?:table|desk)|training/computer table|side table|dining table|coffee table)\b(?!.*\bwall mount\b)",
    ),
    (
        "outdoor",
        r"\b(?:umbrellas?|grill covers?|bbq cover|barbecue cover|kettle grill|gazebos?|patio cover)\b",
    ),
    (
        "cables-power",
        r"\b(?:splitters?|headphone jack adapter|aux(?:iliary)? .*adapter|microphone cable|(?:aux|stereo|audio) .*\b(?:cable|adapter)|docking)\b(?!.*\bspeaker\b)",
    ),
    ("speakers", r"\b(?:boombox|speaker\b.*\bcable)\b"),
    ("computer-accessories", r"\b(?:pc case fan|case fan)\b"),
    (
        "office",
        r"\b(?:index cards|tab dividers|art easel|display (?:stand )?easel|tabletop .*easel|table easel)\b",
    ),
    (
        "car",
        r"\b(?:car (?:mount|air vent|phone holder|vent)|(?:phone|mobile) holder|ring holder|smartphone ring|air vent)\b",
    ),
    ("computer-accessories", r"\b(?:ipad|macbook|galaxy tab|kindle|laptop sleeve|fire tablet)\b"),
    ("fitness", r"\b(?:gym bag|golf (?:travel )?bag|(?:baseball|football|basketball) equipment)\b"),
    (
        "rugs",
        r"\b(?:rugs?|runner rug|carpets?|(?:door|bath|entrance|floor|anti-fatigue|comfort) ?mats?|bath ?mats?|doormats?)\b",
    ),
    ("pets", r"\b(?:pets?|dogs?|cats?|kitten|puppy|aquarium|bird cage|hamster|metal cage)\b"),
    ("home-improvement", r"\b(?:(?:water|air) filters?|filter cartridges?|replacement filters?)\b"),
    (
        "phone-cases",
        r"\b(?:screen protectors?|(?:tpu|silicone|protective|flip|pc|leather) (?:/ silicone )?case|case (?:cover )?for (?:samsung|iphone|apple iphone|galaxy|nokia|moto|lg|sony xperia)|phone case)\b",
    ),
    (
        "speakers",
        r"\b(?:speakers?|microphones?|mic|turntables?|soundbars?|amplifiers?|clock radio|guitars?|piano|keyboard stand|metronome|music stand|tuner|capo|drum)\b",
    ),
    ("headphones", r"\b(?:headphones?|earphones?|earbuds?|headsets?)\b"),
    (
        "cameras",
        r"\b(?:dslr|slr|tripods?|monopods?|camera|gopro|(?<!clear )lens(?:es)?|binoculars?|camcorders?)\b",
    ),
    (
        "tv-mounts",
        r"\b(?:tv|television|projectors?|media player|monitor mount)\b(?!.*\b(?:console|cabinet|table|unit|stand)\b)",
    ),
    (
        "smart-home",
        r"\b(?:smart (?:plug|switch|bulb|lock|home)|works with alexa|safes?|padlocks?|security camera|door ?bell|surveillance|key (?:lock )?box)\b",
    ),
    (
        "cables-power",
        r"\b(?:cables?|chargers?|charging|batter(?:y|ies)|power banks?|adapters?|adaptors?|extension (?:cord|lead)s?|surge|power strips?|converters?|lightning to)\b(?!.*\b(?:lamp|drill|lantern)\b)",
    ),
    (
        "computer-accessories",
        r"\b(?:laptops?|notebook computer|keyboards?|mouse|mice|usb|hub|monitors?|tablets?|ipad|kindle|macbook|computer|nintendo|playstation|ps4|ps5|xbox|gaming|stylus|privacy (?:filter|screen)|hard drives?|hdd|webcams?)\b",
    ),
    (
        "kitchen-appliances",
        r"\b(?:air fryers?|blenders?|toasters?|kettles?|microwaves?|coffee (?:maker|machine|grinder|bean grinder)s?|espresso|juicers?|rice cookers?|food processors?|(?:hand|stand) mixers?|mixer grinders?|slow cookers?|electric pressure cooker|induction (?:hob|cooktop)|hot plates?|waffle (?:maker|iron)s?|sandwich (?:maker|toaster)s?|food steamers?|yogh?urt makers?|deep fryers?|refrigerators?|fridges?|freezers?|ovens?(?! (?:mitts?|gloves?))|electric grills?|griddles?|dishwashers?|ice makers?|milk frothers?|kitchen scales?|egg (?:cooker|boiler)s?|vacuum sealers?|food dehydrators?)\b",
    ),
    (
        "home-appliances",
        r"\b(?:fans?|heaters?|humidifiers?|dehumidifiers?|air (?:conditioners?|purifiers?|coolers?)|vacuums?(?: cleaners?)?|(?:steam|dry|clothes) irons?|garment steamers?|washing machines?|geysers?|water heaters?)\b",
    ),
    (
        "lighting",
        r"\b(?:lamps?|lights?|lighting|chandeliers?|pendants?|sconces?|(?:led|light) ?bulbs?|lanterns?|flashlights?|torch(?:es)?)\b",
    ),
    (
        "bedding-bath",
        r"\b(?:(?<!baking )(?<!cookie )(?<!\d )(?<!\d-)sheets?(?! (?:protector|pan))|duvets?|comforters?|quilts?|coverlets?|bedspreads?|blankets?|throws?|pillows?|pillow ?cases?|shams?|towels?|washcloths?|curtains?|drapes?|valances?|blinds?|mattress (?:toppers?|pads?|protectors?)|bed ?(?:skirts?|covers?|runners?)|bedding|bath ?robes?|cushions?(?: covers?)?|slip ?covers?(?! (?:(?:accent|dining) )?(?:sofas?|chairs?|couch|sectional|loveseat|ottoman)\b(?! covers?))|sofa covers?|chair covers?|table ?cloths?|protector|soap dish|bath(?:room)? (?:set|accessories)|tumbler holder)\b(?!.*\b(?:rack|bar|holder|stand)\b)",
    ),
    (
        "decor",
        r"\b(?:wall (?:art|stickers?|decals?|decor|clocks?|hangings?)|art(?:work)? prints?|prints? (?:on|in)|print|canvas|paintings?|posters?|mirrors?|clocks?|vases?|picture frames?|photo (?:frames?|albums?)|planters?|plant pots?|candles?|candle ?holders?|terrariums?|sculptures?|figurines?|statues?|d[eé]cor(?:ative)?(?: accent| object| bowl)?|hurricane|wreaths?|garlands?|christmas)\b(?!.*\b(?:table|chair|ottoman|sofa|bed|desk|cabinet|shelf)\b)",
    ),
    (
        "outdoor",
        r"\b(?:patio|garden(?:ing)?|outdoor|hammocks?|camping|tents?|grills?|bbq|barbecue|umbrellas?|fire pits?|hose|canopy|gazebos?|picnic|snow|lawn|sandbags?|ski)\b",
    ),
    (
        "beds",
        r"\b(?:headboards?|bed ?frames?|platform beds?|mattress(?:es)?|box springs?|beds?|cot|bunk)\b",
    ),
    (
        "seating",
        r"\b(?:sofas?|couch(?:es)?|loveseats?|sectionals?|(?:arm)?chairs?|recliners?|(?:bar|counter|step|foot)? ?stools?|ottomans?|bench(?:es)?|bean ?bags?|pouf(?:fe)?s?|footrests?)\b",
    ),
    ("tables", r"\b(?:tables?|desks?|nightstands?|consoles?|sideboards?)\b(?! lamp)"),
    (
        "storage",
        r"\b(?:shel(?:f|ves)|shelving|cabinets?|bookcases?|bookshel(?:f|ves)|dressers?|wardrobes?|drawers?(?! (?:slides?|pulls?|knobs?))|racks?|organi[sz]ers?|storage|baskets?|bins?|hangers?|hooks?|hampers?|trash cans?|waste(?:basket| bin)s?|carts?|trolleys?|crates?|caddy|(?:coat|blazer|suit|garment) covers?|closets?|trunks?)\b",
    ),
    (
        "cookware",
        r"\b(?:pans?|pots?|cookware|saucepans?|stock ?pots?|skillets?|woks?|tawa|kadhai|kadai|frypan|dutch oven|casseroles?|pressure cookers?|bakeware|baking|cake|muffin|roasting|plates?|bowls?|mugs?|cups?|glass(?:es)? (?:set|beer|wine)|tumblers?|wine glasses|dinner(?:ware)?|cutlery|flatware|silverware|forks?|spoons?|(?<!tape )(?<!utility )(?<!putty )(?<!pocket )kni(?:fe|ves)|peelers?|graters?|whisks?|spatulas?|tongs|utensils?|ladles?|turners?|cutting boards?|chopping boards?|colanders?|strainers?|canisters?|jars?|containers?|lunch ?box(?:es)?|bottles?|flasks?|pitchers?|carafes?|trays?|trivets?|coasters?|placemats?|oven mitts?|can openers?|corkscrews?|measuring|salt|pepper|dish ?(?:rack|drainer)|kitchen|food storage|tea ?pots?|french press|ramekins?)\b",
    ),
    (
        "fitness",
        r"\b(?:dumbbells?|kettlebells?|barbells?|yoga|exercise|fitness|workout|weights?|weight(?:ed)?[- ](?:lifting|vest|plate)|resistance|foam rollers?|gym|push-?ups?|pull-?ups?|jump ropes?|skipping ropes?|football|basketball|soccer|volleyball|badminton|tennis|cricket|golf|boxing|ankle|plyo(?:metric)?|agility|pilates|(?<!band )ball|battle rope|trampoline)\b",
    ),
    (
        "luggage",
        r"\b(?:suitcases?|luggage|back ?packs?|duffels?|duffles?|travel (?:bags?|cubes?|pillows?|wallets?)|packing cubes?|trolley bags?|carry-?on|messenger bags?)\b",
    ),
    (
        "office",
        r"\b(?:shredders?|binders?|folders?|paper|pens?|pencils?|markers?|staplers?|staples|envelopes?|labels?|whiteboards?|dry erase|bulletin|cork ?board|laminat(?:or|ing)|toner|(?<!metallic )ink|printer|notebooks?|notepads?|calculators?|tape(?! (?:knife|measure))|index|dividers?|clipboards?|scissors|office|file|files|mailers?|document|rubber bands?|paper clips?|hole punch|binding|sheet protectors?|easels?|stamps?)\b",
    ),
    (
        "home-improvement",
        r"\b(?:tools?|screwdrivers?|wrench(?:es)?|hammers?|mallets?|pliers|clamps?|chisels?|punch(?:es)?|drills?|drill bits?|saws?|sockets?|hex|ladders?|knobs?|pulls?|handles?|hinges?|latch(?:es)?|bolts?|brackets?|door (?:closer|stop|lever)s?|drawer slides?|faucets?|taps?|shower ?heads?|towel (?:bars?|rings?|racks?|holders?)|toilet paper holders?|robe hooks?|wall plates?|switch|caulk|paint|level|tape measure|tarps?|casters?|felt pads?|cord cover|cable sleeves?|sink|toilet seats?|plunger|mop|broom|brush(?:es)?|bucket|squeegee|duster|hand trucks?|dolly|knee ?pads?|goggles?|safety|(?:tape|utility|putty|pocket) kni(?:fe|ves))\b",
    ),
    (
        "toys-baby",
        r"\b(?:toys?|puzzles?|play(?:set| kitchen)?|dolls?|building blocks?|kids|baby|nursery|toddler|games?)\b",
    ),
    (
        "car",
        r"\b(?:car|vehicle|automotive|trunk organizer|windshield|motorcycle|tow|ratchet|bungee)\b",
    ),
)
RULES = tuple((key, re.compile(pattern, re.I)) for key, pattern in _RULES)


PLACEHOLDER = re.compile(r"[- ]parent\b|\bdummy\b|\bcase pack\b|\bdo not (?:use|buy)\b", re.I)


def exclusion(product_type: str, title: str, node: str) -> str | None:
    """Why this record is not for the shop, or None."""
    if PLACEHOLDER.search(title):
        return "placeholder_listing"
    if product_type not in PRECISE and product_type not in BROAD:
        return "product_type_not_in_scope"
    if product_type == "CELLULAR_PHONE_CASE":
        return None
    clothing_node = re.search(r"/(?:Clothing|Shoes|Jewel(?:le)?ry|Women|Men|Watches)\b", node)
    if (clothing_node or FASHION.search(title)) and not NOT_FASHION.search(title):
        return "clothing_or_fashion"
    if CONSUMABLE.search(title):
        return "food_health_or_consumable"
    return None


def categorise(product_type: str, title: str) -> str | None:
    """The category, or None when a broad type's title does not say what the product is."""
    for key, rule in PLAIN:
        if rule.search(title):
            return key
    if product_type in PRECISE:
        return PRECISE[product_type]
    # What a thing is comes before "for", "with" and "compatible".
    title = COLOUR_WORDS.sub(" ", title)
    head = re.split(
        r"\b(?:for|with|compatible|and fits|includes?)\b", title, maxsplit=1, flags=re.I
    )[0]
    for text in (head, title):
        for key, rule in RULES:
            if rule.search(text):
                return key
    return None
