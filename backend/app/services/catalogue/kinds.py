"""Kinds of product: what a shopper names when they say "coffee machine" or "monitor".

A category is a shelf; a kind is the thing itself. The importer gives each product the one kind
its title names, and a request for a kind only shows that kind. So "monitor" never returns a
monitor stand, and when the catalogue has one monitor the shop says one.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Kind:
    key: str
    noun: str
    plural: str
    category: str
    names: str  # regular expression for the product's name, in titles and in requests
    types: str = ""  # source product types that are always this kind
    title_not: str = ""  # a title with these words is something else
    rule: re.Pattern[str] = field(init=False, repr=False)
    title_not_rule: re.Pattern[str] | None = field(init=False, repr=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "rule", re.compile(rf"\b(?:{self.names})\b", re.I))
        object.__setattr__(
            self,
            "title_not_rule",
            re.compile(rf"\b(?:{self.title_not})\b", re.I) if self.title_not else None,
        )


def _k(
    key: str, noun: str, category: str, names: str, types: str = "", no: str = "", plural: str = ""
) -> Kind:
    return Kind(key, noun, plural or f"{noun}s", category, names, types, no)


_PART = "covers?|cases?|bags?|stands?|mounts?|clips?|cables?|straps?|filters?|parts?|replacement"

# Within a category the first match wins, so the more specific kind comes first.
KINDS: tuple[Kind, ...] = (
    _k("headphones", "pair of headphones", "headphones", r"head ?phones?|ear ?phones?|ear ?buds?|headsets?|earpods?", "HEADPHONES", plural="headphones"),
    _k("microphone", "microphone", "speakers", r"microphones?|mics?", "MICROPHONE", f"speakers?|{_PART}"),
    _k("speaker", "speaker", "speakers", r"speakers?|sound ?bars?|boombox(?:es)?", "", f"speaker connectors?|banana plugs?|speaker wires?|{_PART}"),
    _k("turntable", "turntable", "speakers", r"turntables?|record players?"),
    _k("guitar-accessory", "music accessory", "speakers", r"guitars?|piano|metronomes?|capos?|music stands?", plural="music accessories"),
    _k("mouse-pad", "mouse pad", "computer-accessories", r"mouse ?(?:pads?|mats?)", "MOUSE_PAD"),
    _k("keyboard", "keyboard", "computer-accessories", r"keyboards?", "KEYBOARDS", "pads?|stands?|trays?"),
    _k("mouse", "computer mouse", "computer-accessories", r"mouse|mice", "INPUT_MOUSE", "pads?", plural="computer mice"),
    _k("usb-hub", "USB hub", "computer-accessories", r"(?:usb |port )?hubs?", "MULTIPORT_HUB"),
    _k("monitor-stand", "monitor stand", "computer-accessories", r"(?:monitor|screen) (?:stands?|arms?|mounts?|risers?)"),
    _k("privacy-screen", "privacy screen", "computer-accessories", r"privacy (?:screens?|filters?)|screen filters?|anti-glare"),
    _k("monitor", "monitor", "computer-accessories", r"(?:computer |pc |gaming )?monitors?|computer displays?", "MONITOR", "stands?|arms?|mounts?|filters?|screens?|privacy|risers?|cleaner"),
    _k("laptop-sleeve", "laptop sleeve", "computer-accessories", r"(?:laptop|macbook|tablet)[a-z /'-]{0,22}(?:sleeves?|cases?|bags?|briefcases?)"),
    _k("laptop-stand", "laptop stand", "computer-accessories", r"(?:laptop|notebook|tablet|ipad)[a-z /'-]{0,20}(?:stands?|risers?|desk stand)"),
    _k("tablet-case", "tablet case", "computer-accessories", r"(?:ipad|kindle|tablet|galaxy tab|fire hd?)[^,]{0,45}(?:cases?|covers?|folio)"),
    _k("external-drive", "external drive", "computer-accessories", r"(?:external |portable )?hard (?:drives?|disks?)|hdd|usb (?:flash|stick)|flash drives?|memory cards?", "COMPUTER_DRIVE_OR_STORAGE FLASH_DRIVE FLASH_MEMORY"),
    _k("laptop", "laptop", "computer-accessories", r"laptops?|notebook computers?", "NOTEBOOK_COMPUTER", "sleeves?|bags?|cases?|stands?|tables?|backpacks?|locks?|filters?|screens?|coolers?|desks?|inch|chargers?|covers?"),
    _k("printer", "printer", "computer-accessories", r"printers?", "PRINTER", "ink|toner|paper|labels?|cables?|filament"),
    _k("gaming-accessory", "gaming accessory", "computer-accessories", r"nintendo|playstation|xbox|ps4|gaming", "VIDEO_GAME_ACCESSORIES", plural="gaming accessories"),
    _k("power-bank", "power bank", "cables-power", r"power ?banks?|portable chargers?", "POWER_BANK"),
    _k("surge-protector", "surge protector or power strip", "cables-power", r"surge protectors?|power strips?|extension (?:cords?|leads?)", "POWER_STRIP", plural="surge protectors and extension leads"),
    _k("battery-charger", "battery charger", "cables-power", r"battery chargers?"),
    _k("battery", "battery", "cables-power", r"batter(?:y|ies)", "BATTERY", "chargers?|cases?", plural="batteries"),
    _k("hdmi-cable", "HDMI cable", "cables-power", r"hdmi(?: to hdmi)?[a-z0-9 .-]{0,30}cables?|hdmi cords?"),
    _k("charging-cable", "charging cable", "cables-power", r"(?:lightning|usb|type[- ]c|micro|charg)[^,|]{0,45}cables?|charging cables?|charger cables?"),
    _k("adapter", "adapter", "cables-power", r"adapt[eo]rs?|splitters?|converters?|docking"),
    _k("charger", "charger", "cables-power", r"(?:wall |car |phone |usb )?chargers?|charging (?:docks?|stations?|stands?|pads?)", "CHARGING_ADAPTER", "cables?"),
    _k("cable", "cable", "cables-power", r"cables?|cords?", "ELECTRONIC_CABLE", "ties?|sleeves?|clips?|management"),
    _k("screen-protector", "screen protector", "phone-cases", r"screen (?:protectors?|guards?)|tempered glass", "SCREEN_PROTECTOR"),
    _k("phone-case", "phone case", "phone-cases", r"(?:phone|mobile|iphone|galaxy)[a-z0-9 ]{0,12} (?:cases?|covers?)|back (?:cases?|covers?)", "CELLULAR_PHONE_CASE"),
    _k("tripod", "tripod", "cameras", r"(?:camera )?tripods?|monopods?", "CAMERA_TRIPOD", "easels?|mounts? for"),
    _k("camera-bag", "camera bag", "cameras", r"(?:camera|dslr|slr|gopro)[a-z /-]{0,30}(?:bags?|cases?|backpacks?|hardcase)|gadget bags?", "CAMERA_BAGS_AND_CASES"),
    _k("lens-filter", "lens filter", "cameras", r"(?:lens|uv)[a-z /-]{0,18}filters?", "CAMERA_LENS_FILTERS"),
    _k("binoculars", "pair of binoculars", "cameras", r"binoculars?", "BINOCULAR", plural="binoculars"),
    _k("camera", "camera", "cameras", r"(?:digital |action |security |dslr |web)?cameras?|camcorders?|webcams?", "", f"{_PART}|backpacks?|bagpacks?|batter(?:y|ies)|for|tripods?|lens|cleaning|flash|hardcase|dslr|blower|strips?|pouch(?:es)?|tie|card|clip|adventure"),
    _k("tv-mount", "TV mount", "tv-mounts", r"(?:tv|television)[a-z ,-]{0,30}(?:mounts?|brackets?|stands?)|wall mounts?", "FLAT_SCREEN_DISPLAY_MOUNT", "projectors?|remote|antennas?"),
    _k("projector-screen", "projector screen", "tv-mounts", r"projector screens?"),
    _k("projector", "projector", "tv-mounts", r"(?:video |mini )?projectors?", "", "screens?|mounts?|brackets?"),
    _k("tv", "television", "tv-mounts", r"(?:smart |led )?(?:tvs?|televisions?)", "TELEVISION", "mounts?|brackets?|stands?|antennas?|remote|hardware|cases?|stick"),
    _k("antenna", "TV antenna", "tv-mounts", r"antennas?|aerials?", "ANTENNA"),
    _k("safe", "safe", "smart-home", r"safes?(?! )|(?:security|home|book|fire resistant|fireproof|keypad|biometric)[a-z ,-]{0,25}safes?", "SAFE"),
    _k("door-lock", "door lock", "smart-home", r"deadbolts?|door locks?|smart locks?"),
    _k("padlock", "padlock", "smart-home", r"padlocks?|(?:combination|luggage|bike|cable) locks?"),
    _k("coffee-maker", "coffee maker", "kitchen-appliances", r"coffee (?:makers?|machines?)|espresso machines?", "", "filters?|paper"),
    _k("coffee-grinder", "coffee grinder", "kitchen-appliances", r"coffee (?:bean )?grinders?"),
    _k("kettle", "kettle", "kitchen-appliances", r"kettles?", "ELECTRIC_WATER_BOILER"),
    _k("air-fryer", "air fryer", "kitchen-appliances", r"air fryers?"),
    _k("rice-cooker", "rice cooker", "kitchen-appliances", r"rice cookers?", "RICE_COOKERS"),
    _k("pressure-cooker", "pressure cooker", "kitchen-appliances", r"pressure cookers?", "PRESSURE_COOKER"),
    _k("slow-cooker", "slow cooker", "kitchen-appliances", r"slow cookers?", "SLOW_COOKER"),
    _k("blender", "blender", "kitchen-appliances", r"(?:hand |immersion |stick )?blenders?|smoothie makers?", "FOOD_BLENDER"),
    _k("juicer", "juicer", "kitchen-appliances", r"juicers?|juice extractors?", "JUICER"),
    _k("mixer", "mixer", "kitchen-appliances", r"(?:stand |hand )?mixers?|mixer grinders?", "FOOD_MIXER"),
    _k("food-processor", "food processor", "kitchen-appliances", r"food processors?|choppers?", "FOOD_PROCESSOR"),
    _k("toaster", "toaster", "kitchen-appliances", r"toasters?(?! ovens?)", "TOASTER", "sandwich|ovens?|otg"),
    _k("sandwich-maker", "sandwich maker", "kitchen-appliances", r"sandwich (?:makers?|toasters?)|waffle (?:makers?|irons?)"),
    _k("microwave", "microwave", "kitchen-appliances", r"microwaves?", "MICROWAVE_OVEN", "safe"),
    _k("refrigerator", "refrigerator", "kitchen-appliances", r"refrigerators?|fridges?", "REFRIGERATOR REFRIGERATION_APPLIANCE", "filters?|mats?|covers?|bins?|organi[sz]ers?"),
    _k("oven", "oven", "kitchen-appliances", r"(?:toaster )?ovens?|otg", "COUNTERTOP_OVEN COOKING_OVEN", "dutch|mitts?|dish(?:es)?|liners?"),
    _k("hob", "hob or hot plate", "kitchen-appliances", r"induction (?:cooktops?|hobs?|cookers?)|hot plates?|countertop burners?", "COUNTERTOP_BURNER", plural="hobs and hot plates"),
    _k("dishwasher", "dishwasher", "kitchen-appliances", r"dishwashers?", "DISHWASHER", "safe"),
    _k("fan", "fan", "home-appliances", r"(?:ceiling |table |pedestal |tower |floor )?fans?", "ELECTRIC_FAN", "heaters?|cases?"),
    _k("heater", "heater", "home-appliances", r"(?:space |room |patio |fan )?heaters?|radiators?"),
    _k("air-conditioner", "air conditioner", "home-appliances", r"air[- ]?conditioners?", "AIR_CONDITIONER", "covers?"),
    _k("vacuum", "vacuum cleaner", "home-appliances", r"(?:robot(?:ic)? )?vacuums?(?: cleaners?)?", "VACUUM_CLEANER ROBOTIC_VACUUM_CLEANER", "bags?|filters?"),
    _k("vacuum-bags", "vacuum bag", "home-appliances", r"vacuum(?: cleaner)?(?: dust)? bags?"),
    _k("dehumidifier", "dehumidifier", "home-appliances", r"de-?humidifiers?", "DEHUMIDIFIER"),
    _k("humidifier", "humidifier", "home-appliances", r"humidifiers?|(?:oil |aroma )?diffusers?", "HUMIDIFIER"),
    _k("air-purifier", "air purifier", "home-appliances", r"air purifiers?", "AIR_PURIFIER"),
    _k("ironing-board", "ironing board", "home-appliances", r"ironing boards?"),
    _k("iron", "iron", "home-appliances", r"(?:steam |dry |clothes )irons?|irons?", "", "boards?|covers?|cast"),
    _k("washing-machine", "washing machine", "home-appliances", r"washing machines?|washers?", "WASHER_DRYER_COMBINATION"),
    _k("dutch-oven", "Dutch oven", "cookware", r"dutch ovens?", "DUTCH_OVENS"),
    _k("cookware-set", "cookware set", "cookware", r"cookware sets?|pots? and pans?(?: sets?)?|kitchen sets?"),
    _k("frying-pan", "frying pan", "cookware", r"(?:frying|fry|saute|saut[eé]) ?pans?|skillets?|frypans?|woks?|tawas?|kadha?is?", "SAUTE_FRY_PAN"),
    _k("saucepan", "saucepan", "cookware", r"sauce ?pans?|stock ?pots?|sauce pots?|casseroles?", "CASSEROLES"),
    _k("bakeware", "piece of bakeware", "cookware", r"bakeware|bak(?:e|ing) ?(?:pans?|sheets?|mats?|dish(?:es)?|trays?)|cake (?:pans?|tins?)|muffin (?:pans?|tins?)", "BAKING_PAN SHEET_PAN", plural="bakeware"),
    _k("dinnerware-set", "dinnerware set", "cookware", r"dinner(?:ware)? sets?|dinnerware", "DISHWARE_PLACE_SETTING"),
    _k("plate", "plate", "cookware", r"(?:dinner |side )?plates?", "DISHWARE_PLATE"),
    _k("bowl", "bowl", "cookware", r"bowls?", "DISHWARE_BOWL"),
    _k("water-bottle", "water bottle", "cookware", r"(?:water |shaker |sipper |drinking )?bottles?|flasks?|thermos", "BOTTLE THERMOS", "openers?|racks?"),
    _k("mug", "mug", "cookware", r"mugs?|(?:coffee |tea )?cups?", "", "measuring|muffin"),
    _k("drinking-glass", "drinking glass", "cookware", r"(?:drinking |wine |beer |whisk(?:e)?y |tumbler )glass(?:es)?|tumblers?|glassware|glass(?:es)? sets?", plural="drinking glasses"),
    _k("cutlery", "cutlery set", "cookware", r"cutlery(?: sets?)?|flatware|silverware|(?:dinner |table )?(?:forks?|spoons?)", "FLATWARE", plural="cutlery"),
    _k("knife", "kitchen knife", "cookware", r"(?:kitchen |chef'?s? |steak |santoku )?(?:knife|knives)(?: sets?)?", "KITCHEN_KNIFE KNIFE_BLOCK_SET", plural="kitchen knives"),
    _k("food-container", "food container", "cookware", r"(?:food |storage |meal prep |container )?(?:containers?|canisters?|jars?)(?: sets?)?|lunch ?box(?:es)?", "JAR"),
    _k("pitcher", "pitcher", "cookware", r"pitchers?|jugs?|carafes?", "PITCHER"),
    _k("bean-bag", "bean bag", "seating", r"bean ?bags?", "BEAN_BAG_CHAIR"),
    _k("ottoman", "ottoman", "seating", r"ottomans?|pouf(?:fe)?s?|foot ?stools?", "OTTOMAN"),
    _k("recliner", "recliner", "seating", r"recliners?|recliner chairs?"),
    _k("bar-stool", "bar stool", "seating", r"(?:bar|counter|kitchen)[a-z -]{0,18}stools?|bar ?stools?|stools?|barstools?", "STOOL_SEATING"),
    _k("office-chair", "office chair", "seating", r"(?:office|desk|gaming|computer|task|executive|mesh|swivel)[a-z -]{0,22}chairs?"),
    _k("dining-chair", "dining chair", "seating", r"dining[a-z -]{0,18}(?:chairs?|armchairs?)"),
    _k("sofa", "sofa", "seating", r"sofas?|couch(?:es)?|loveseats?|sectionals?|settees?|futons?", "SOFA"),
    _k("bench", "bench", "seating", r"bench(?:es)?", "BENCH"),
    _k("armchair", "armchair", "seating", r"(?:arm|accent|lounge|wingback|club)[a-z -]{0,18}chairs?|armchairs?"),
    _k("chair", "chair", "seating", r"chairs?", "CHAIR"),
    _k("coffee-table", "coffee table", "tables", r"coffee tables?"),
    _k("side-table", "side table", "tables", r"(?:side|end|bedside|accent|night)[a-z -]{0,10}tables?|nightstands?|night ?stands?"),
    _k("dining-table", "dining table", "tables", r"(?:dining|kitchen|bistro|seater)[a-z -]{0,14}tables?"),
    _k("console-table", "console or TV stand", "tables", r"consoles?(?: tables?)?|tv (?:stands?|bench(?:es)?|units?|boards?|cabinets?)|entertainment (?:centers?|units?)|media[a-z -]{0,12}(?:stands?|cabinets?)|sideboards?|buffets?", plural="consoles and TV stands"),
    _k("desk", "desk", "tables", r"desks?|(?:computer|laptop|study|writing) tables?", "DESK", "chairs?|organi[sz]ers?|organi[sz]ation|desk shel(?:f|ves)|pedestals?|trays?|lamps?|pads?"),
    _k("table", "table", "tables", r"tables?", "TABLE", "covers?|cloths?|lamps?"),
    _k("headboard", "headboard", "beds", r"headboards?", "HEADBOARD"),
    _k("mattress", "mattress", "beds", r"mattress(?:es)?|air beds?|air ?mattress(?:es)?", "MATTRESS AIR_MATTRESS", "foundations?|frames?|box spring|base", plural="mattresses"),
    _k("bed", "bed or bed frame", "beds", r"(?:platform |sofa )?beds?|bed ?frames?|box springs?|mattress foundations?", "BED BED_FRAME", "linen", plural="beds and bed frames"),
    _k("bookcase", "bookcase or shelf", "storage", r"bookcases?|book ?shel(?:f|ves)|shel(?:f|ves)|shelving(?: units?)?", "SHELF", plural="shelves and bookcases"),
    _k("dresser", "dresser", "storage", r"dressers?|chest of drawers", "DRESSER"),
    _k("wardrobe", "wardrobe", "storage", r"wardrobes?|armoires?"),
    _k("cabinet", "cabinet", "storage", r"cabinets?|cupboards?", "CABINET"),
    _k("trash-can", "bin", "storage", r"trash cans?|garbage cans?|waste (?:bins?|baskets?)|wastebaskets?|dust ?bins?|pedal bins?|rubbish bins?", "TRASH_CAN"),
    _k("laundry-hamper", "laundry basket", "storage", r"(?:laundry|clothes) (?:hampers?|baskets?|bags?|bins?)|hampers?", "LAUNDRY_HAMPER"),
    _k("hanger", "hanger", "storage", r"hangers?", "CLOTHES_HANGER", "barn|door"),
    _k("drying-rack", "drying rack", "storage", r"(?:laundry |clothes )?(?:drying|dryer) (?:racks?|stands?)", "DRYING_RACK"),
    _k("shoe-rack", "shoe rack", "storage", r"shoe (?:racks?|organi[sz]ers?|cabinets?|shel(?:f|ves))"),
    _k("hook", "hook", "storage", r"(?:coat |robe |wall )?hooks?|coat racks?", "STORAGE_HOOK"),
    _k("storage-box", "storage box or basket", "storage", r"(?:storage |fabric |nesting )?(?:box(?:es)?|bins?|baskets?|cubes?|crates?|drawers?)|organi[sz]ers?|storage bags?", "STORAGE_BOX STORAGE_BIN BASKET STORAGE_DRAWER STORAGE_BAG", plural="storage boxes and baskets"),
    _k("light-bulb", "light bulb", "lighting", r"(?:led |light )*bulbs?|led tubes?|tube lights?", "LIGHT_BULB", "lamps?|sconces?|pendants?|chandeliers?|fixtures?"),
    _k("string-lights", "set of string lights", "lighting", r"(?:string|fairy|rice|patio|decorative) lights?", "STRING_LIGHT", plural="string lights"),
    _k("floor-lamp", "floor lamp", "lighting", r"floor[a-z -]{0,14}lamps?|tripod lamps?"),
    _k("table-lamp", "table lamp", "lighting", r"(?:table|desk|bedside|nightstand)[a-z -]{0,18}lamps?"),
    _k("chandelier", "chandelier", "lighting", r"chandeliers?"),
    _k("pendant-light", "pendant light", "lighting", r"pendants?(?: lights?)?"),
    _k("wall-light", "wall light", "lighting", r"(?:wall )?sconces?|wall (?:lights?|lamps?)"),
    _k("flashlight", "torch", "lighting", r"flash ?lights?|torch(?:es)?|head ?lamps?", plural="torches"),
    _k("ceiling-light", "ceiling light", "lighting", r"(?:ceiling|flush)[a-z -]{0,14}(?:lights?|lamps?|mounts?|fixtures?)|downlights?"),
    _k("lamp", "lamp", "lighting", r"lamps?", "LAMP"),
    _k("bath-mat", "bath mat", "rugs", r"bath(?:room)?[a-z -]{0,20}(?:mats?|rugs?)"),
    _k("floor-mat", "floor mat", "rugs", r"(?:door|floor|entrance|anti-fatigue|comfort|kitchen|scraper)[a-z -]{0,20}mats?|doormats?"),
    _k("rug", "rug", "rugs", r"rugs?|carpets?|runners?", "RUG"),
    _k("mirror", "mirror", "decor", r"mirrors?", "HOME_MIRROR"),
    _k("clock", "clock", "decor", r"(?:wall |alarm )?clocks?", "CLOCK"),
    _k("picture-frame", "picture frame", "decor", r"(?:picture|photo) frames?", "PICTURE_FRAME"),
    _k("planter", "planter", "decor", r"planters?|plant (?:pots?|stands?)|flower ?pots?", "PLANTER"),
    _k("vase", "vase", "decor", r"vases?", "VASE"),
    _k("candle-holder", "candle holder", "decor", r"candle ?(?:holders?|sticks?)|hurricanes?|votives?", "CANDLE_HOLDER"),
    _k("candle", "candle", "decor", r"candles?", "CANDLE"),
    _k("wall-sticker", "wall sticker", "decor", r"wall (?:stickers?|decals?)", "STICKER_DECAL"),
    _k("wall-art", "piece of wall art", "decor", r"wall art|art ?prints?|prints?|paintings?|posters?|canvas(?:es)?|artwork", "WALL_ART", plural="wall art"),
    _k("curtain-rod", "curtain rod", "bedding-bath", r"curtain (?:rods?|poles?)|finials?|tension rods?"),
    _k("curtain", "curtain", "bedding-bath", r"(?:blackout |shower |window )?curtains?|drapes?|blinds?", "CURTAIN WINDOW_SHADE", "rods?"),
    _k("duvet-cover", "duvet cover", "bedding-bath", r"(?:duvet|quilt) (?:covers?|sets?)(?: sets?)?|bed ?linen"),
    _k("sheets", "bed sheet", "bedding-bath", r"(?:bed |fitted |flat )?sheets?(?: sets?)?|bedsheets?", "FLAT_SHEET"),
    _k("comforter", "comforter or quilt", "bedding-bath", r"comforters?|quilts?|duvets?|coverlets?|bedspreads?|bed[- ]in[- ]a[- ]bag", plural="comforters and quilts"),
    _k("blanket", "blanket", "bedding-bath", r"blankets?|throws?(?! pillows?)", "BLANKET", "pillows?"),
    _k("pillowcase", "pillowcase", "bedding-bath", r"pillow ?(?:cases?|covers?|shams?|protectors?)|shams?"),
    _k("pillow", "pillow", "bedding-bath", r"(?:throw |bed |body )?pillows?|cushions?", "PILLOW"),
    _k("towel", "towel", "bedding-bath", r"(?:bath |hand |beach |face )?towels?(?: sets?)?|washcloths?", "", "racks?|bars?|holders?|rings?"),
    _k("mattress-protector", "mattress protector", "bedding-bath", r"mattress (?:protectors?|pads?|toppers?|covers?|encasements?)"),
    _k("slipcover", "furniture cover", "bedding-bath", r"(?:chair|sofa|couch|furniture|ottoman|table) ?covers?|slip ?covers?", "FURNITURE_COVER"),
    _k("faucet", "tap", "home-improvement", r"faucets?|(?:basin |kitchen )taps?", "FAUCET"),
    _k("shower-head", "shower head", "home-improvement", r"shower ?heads?|hand showers?", "SHOWERHEAD"),
    _k("water-filter", "water filter", "home-improvement", r"(?:water |air |refrigerator )?filters?(?: cartridges?)?", "WATER_PURIFICATION_UNIT"),
    _k("towel-rail", "towel bar", "home-improvement", r"towel (?:bars?|racks?|rings?|holders?|rails?)", "TOWEL_HOLDER"),
    _k("door-handle", "door handle", "home-improvement", r"door (?:handles?|levers?|knobs?|pulls?)|entry knobs?"),
    _k("cabinet-handle", "cabinet knob or pull", "home-improvement", r"(?:cabinet|drawer)[a-z ]{0,14}(?:knobs?|pulls?|handles?)|knobs?|pulls?", "HARDWARE_HANDLE", plural="cabinet knobs and pulls"),
    _k("ladder", "ladder", "home-improvement", r"ladders?|step stools?", "LADDER"),
    _k("tool-set", "tool set", "home-improvement", r"tool (?:sets?|kits?)|(?:socket|wrench|screwdriver|drill bit|hex key|allen key)[a-z -]{0,14}(?:sets?|kits?)"),
    _k("screwdriver", "screwdriver", "home-improvement", r"screwdrivers?", "SCREWDRIVER"),
    _k("hammer", "hammer", "home-improvement", r"hammers?|mallets?"),
    _k("umbrella", "umbrella", "outdoor", r"umbrellas?", "", "stands?|bases?|covers?"),
    _k("grill-cover", "grill cover", "outdoor", r"(?:grill|bbq|barbecue|patio|furniture)[a-z -]{0,22}covers?"),
    _k("grill", "grill", "outdoor", r"grills?|barbecues?|bbqs?", "BARBECUE_GRILL", "covers?|tools?|brush(?:es)?|thermometer"),
    _k("tent", "tent", "outdoor", r"tents?|canop(?:y|ies)|gazebos?", "TENT FREESTANDING_SHELTER"),
    _k("sleeping-bag", "sleeping bag", "outdoor", r"sleeping bags?", "SLEEPING_BAG"),
    _k("patio-furniture", "patio furniture set", "outdoor", r"(?:patio|outdoor|garden)[a-z0-9 -]{0,30}(?:sets?|chairs?|sofas?|tables?|furniture)"),
    _k("shredder", "shredder", "office", r"(?:paper )?shredders?", "", "bags?|oil|sharpening|lubricant"),
    _k("binder", "binder or folder", "office", r"(?:ring )?binders?|(?:file |hanging |project )?folders?", "FILE_FOLDER", "clips?|dividers?", plural="binders and folders"),
    _k("pen", "pen or marker", "office", r"pens?|markers?|highlighters?|pencils?", "WRITING_INSTRUMENT MARKING_PEN", "holders?|organi[sz]ers?|sharpeners?|stands?", plural="pens and markers"),
    _k("ink", "ink or toner cartridge", "office", r"(?:ink|toner)(?: cartridges?)?", "INK_OR_TONER INKJET_PRINTER_INK", plural="ink and toner cartridges"),
    _k("printer-paper", "pack of paper", "office", r"(?:printer|copy|photo|filler|multipurpose) ?paper", "PRINT_COPY_PAPER", plural="paper"),
    _k("notebook", "notebook", "office", r"notebooks?|notepads?|journals?|legal pads?"),
    _k("whiteboard", "whiteboard", "office", r"white ?boards?|dry[- ]erase boards?|bulletin boards?|cork boards?", "WRITING_BOARD PINBOARD"),
    _k("stapler", "stapler", "office", r"staplers?", "STAPLER"),
    _k("calculator", "calculator", "office", r"calculators?", "CALCULATOR"),
    _k("telephone", "telephone", "office", r"(?:home |cordless |corded |landline )?(?:telephones?)|(?:home|cordless|landline) phones?", "LANDLINE_PHONE PHONE"),
    _k("pet-bed", "pet bed", "pets", r"(?:pet|dog|cat)[a-z -]{0,20}beds?"),
    _k("pet-crate", "pet crate or carrier", "pets", r"(?:pet|dog|cat|animal)[a-z -]{0,30}(?:crates?|carriers?|cages?|kennels?|pens?|playpens?)", plural="pet crates and carriers"),
    _k("cat-tree", "cat tree", "pets", r"cat (?:trees?|condos?|towers?)|scratching posts?"),
    _k("pet-collar", "collar or harness", "pets", r"(?:dog|pet|puppy|cat)[a-z ,-]{0,25}(?:collars?|harness(?:es)?|leash(?:es)?|leads?)", "ANIMAL_COLLAR", plural="collars and harnesses"),
    _k("kettlebell", "kettlebell", "fitness", r"kettle ?bells?"),
    _k("dumbbell", "dumbbell", "fitness", r"dumb ?bells?|hand weights?"),
    _k("yoga-mat", "yoga or exercise mat", "fitness", r"(?:yoga|exercise|fitness|gym|pilates)[a-z ,-]{0,25}mats?", "EXERCISE_MAT", plural="yoga and exercise mats"),
    _k("foam-roller", "foam roller", "fitness", r"(?:foam |muscle )rollers?", "MUSCLE_ROLLER"),
    _k("resistance-band", "resistance band", "fitness", r"(?:resistance|exercise) (?:bands?|tubes?|loops?)", "EXERCISE_BAND"),
    _k("ball", "ball", "fitness", r"(?:foot|basket|volley|medicine |slam |exercise |soccer |tennis )?balls?|footballs?|basketballs?|volleyballs?", "RECREATION_BALL"),
    _k("backpack", "backpack", "luggage", r"back ?packs?|rucksacks?", "BACKPACK"),
    _k("duffel", "duffel bag", "luggage", r"duff(?:el|le)s?(?: bags?)?"),
    _k("suitcase", "suitcase", "luggage", r"suitcases?|luggage(?: sets?)?|spinners?|trolley bags?|carry-?ons?", "SUITCASE", "toiletry|packing cubes?|pouch(?:es)?|luggage wheels|replacement|laptop|racks?|scales?|locks?|tags?|straps?|covers?"),
    _k("car-seat-cover", "car seat cover", "car", r"(?:car )?seat covers?", "VEHICLE_SEAT_COVER"),
    _k("phone-holder", "phone holder", "car", r"(?:phone|mobile|smartphone)[a-z -]{0,10}(?:holders?|mounts?|rings?|stands?)"),
    _k("car-mat", "car mat", "car", r"(?:car |floor )mats?"),
    _k("car-cover", "car cover", "car", r"car (?:body )?covers?"),
    _k("toy", "toy", "toys-baby", r"toys?|teddy|dolls?|plush|soft toys?|action figures?", "TOY_FIGURE TOYS_AND_GAMES"),
    _k("puzzle", "puzzle or game", "toys-baby", r"puzzles?|(?:board )?games?", "PUZZLES TABLETOP_GAME", plural="puzzles and games"),
)  # fmt: skip
BY_KIND = {kind.key: kind for kind in KINDS}


def kind_of(category: str, title: str, product_type: str = "") -> str | None:
    """The kind a title names, or the kind its source type always is."""
    title = re.sub(r"^\s*\([^)]*\)\s*", "", title)  # "(Renewed) ..."
    head = re.split(r"\b(?:for|with|and|includes?)\b|[,(|+&]", title, maxsplit=1, flags=re.I)[0]
    here = [kind for kind in KINDS if kind.category == category]
    for text in (head, title):
        for kind in here:
            if kind.rule.search(text) and not (
                kind.title_not_rule and kind.title_not_rule.search(text)
            ):
                return kind.key
    return next(
        (
            k.key
            for k in here
            if product_type in k.types.split()
            and not (k.title_not_rule and k.title_not_rule.search(head))
        ),
        None,
    )


def label(keys: list[str]) -> str:
    return " or ".join(BY_KIND[k].plural for k in keys if k in BY_KIND)
