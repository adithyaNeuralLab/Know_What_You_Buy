"""Sample curated product catalog (Food, Cosmetics, Household) + Offline Cache Seed."""
from __future__ import annotations

from typing import Dict, List, Optional

from app.models.schemas import NutritionFacts, ProductRecord


PRODUCTS_CATALOG: List[ProductRecord] = [
    # ---------------- PACKAGED FOODS ----------------
    ProductRecord(
        product_id="prod_choco_cereal_01",
        barcode="8901058851234",
        name="CrunchBurst Choco-Fudge Breakfast Loops",
        brand="SnackWave India",
        category="food",
        sub_category="breakfast_cereal",
        ingredients_raw=(
            "Refined Wheat Flour (Maida) (42%), Sugar (31%), Refined Palm Oil, "
            "Cocoa Solids (4.5%), High-Fructose Corn Syrup, Maltodextrin, "
            "Soy Lecithin (E322), Iodized Salt, Tartrazine (E102), Sodium Benzoate (E211), "
            "Titanium Dioxide (E171), Artificial Chocolate Flavour"
        ),
        country_of_sale="IN",
        price_inr=245.0,
        price_usd=2.95,
        availability_regions=["IN", "US", "EU"],
        front_of_pack_claims=["Natural Cocoa Goodness", "No Preservatives", "Energy Boost for Kids"],
        nutrition=NutritionFacts(
            serving_size_g=100.0,
            energy_kcal=428.0,
            total_sugar_g=33.5,
            added_sugar_g=31.0,
            sodium_mg=540.0,
            saturated_fat_g=8.4,
            trans_fat_g=0.2,
            fiber_g=2.1,
            protein_g=5.8,
            glycemic_index_est=84,
        ),
        sustainability={
            "palm_oil_free": False,
            "rspo_certified": False,
            "microplastic_free": True,
            "cruelty_free": True,
            "carbon_footprint_tier": "moderate_high",
            "packaging_recyclable": False,
        },
        source="verified_catalog",
    ),
    ProductRecord(
        product_id="prod_oat_cereal_02",
        barcode="8901058859990",
        name="PureHarvest Whole Rolled Oats & Raw Cacao Muesli",
        brand="PureHarvest",
        category="food",
        sub_category="breakfast_cereal",
        ingredients_raw=(
            "Whole Grain Rolled Oats (78%), Roasted Peanuts (12%), "
            "Cocoa Solids (6%), Stevia Leaf Extract (E960), Sea Salt (0.2%)"
        ),
        country_of_sale="IN",
        price_inr=290.0,
        price_usd=3.50,
        availability_regions=["IN", "US", "EU"],
        front_of_pack_claims=["No Added Sugar", "Whole Grain", "High Fiber"],
        nutrition=NutritionFacts(
            serving_size_g=100.0,
            energy_kcal=372.0,
            total_sugar_g=2.4,
            added_sugar_g=0.0,
            sodium_mg=85.0,
            saturated_fat_g=2.1,
            trans_fat_g=0.0,
            fiber_g=11.4,
            protein_g=14.2,
            glycemic_index_est=46,
        ),
        sustainability={
            "palm_oil_free": True,
            "rspo_certified": True,
            "microplastic_free": True,
            "cruelty_free": True,
            "carbon_footprint_tier": "low",
            "packaging_recyclable": True,
        },
        source="verified_catalog",
    ),
    ProductRecord(
        product_id="prod_oat_plain_03",
        barcode="8901058860019",
        name="NutriSimple Plain Whole Rolled Oats (Nut-Free)",
        brand="PureHarvest",
        category="food",
        sub_category="breakfast_cereal",
        ingredients_raw="Whole Grain Rolled Oats (100%)",
        country_of_sale="IN",
        price_inr=185.0,
        price_usd=2.25,
        availability_regions=["IN", "US", "EU"],
        front_of_pack_claims=["100% Whole Grain", "No Added Sugar", "No Preservatives"],
        nutrition=NutritionFacts(
            serving_size_g=100.0,
            energy_kcal=368.0,
            total_sugar_g=1.1,
            added_sugar_g=0.0,
            sodium_mg=6.0,
            saturated_fat_g=1.2,
            trans_fat_g=0.0,
            fiber_g=10.6,
            protein_g=13.5,
            glycemic_index_est=51,
        ),
        sustainability={
            "palm_oil_free": True,
            "rspo_certified": True,
            "microplastic_free": True,
            "cruelty_free": True,
            "carbon_footprint_tier": "very_low",
            "packaging_recyclable": True,
        },
        source="verified_catalog",
    ),
    ProductRecord(
        product_id="prod_diet_soda_04",
        barcode="012000161155",
        name="FizzZero Citrus Energy Spark",
        brand="VoltBev",
        category="food",
        sub_category="beverage",
        ingredients_raw=(
            "Carbonated Water, Citric Acid (E330), Aspartame (E951), "
            "Caffeine (32 mg/100ml), Sodium Benzoate (E211), Ascorbic Acid (E300), "
            "Tartrazine (E102), Maltodextrin"
        ),
        country_of_sale="IN",
        price_inr=95.0,
        price_usd=1.50,
        availability_regions=["IN", "US", "EU"],
        front_of_pack_claims=["Sugar-Free", "Zero Calorie", "Natural Vitamin C"],
        nutrition=NutritionFacts(
            serving_size_g=250.0,
            energy_kcal=4.0,
            total_sugar_g=0.0,
            added_sugar_g=0.0,
            sodium_mg=110.0,
            saturated_fat_g=0.0,
            trans_fat_g=0.0,
            fiber_g=0.0,
            protein_g=0.0,
            glycemic_index_est=10,
        ),
        sustainability={
            "palm_oil_free": True,
            "rspo_certified": True,
            "microplastic_free": True,
            "cruelty_free": True,
            "carbon_footprint_tier": "moderate",
            "packaging_recyclable": True,
        },
        source="open_food_facts",
    ),
    ProductRecord(
        product_id="prod_sparkling_lime_05",
        barcode="012000169991",
        name="Botanica Sparkling Lime & Mint Infusion",
        brand="Botanica Co.",
        category="food",
        sub_category="beverage",
        ingredients_raw="Carbonated Water, Citric Acid (E330), Ascorbic Acid (E300), Stevia Leaf Extract (E960)",
        country_of_sale="IN",
        price_inr=85.0,
        price_usd=1.35,
        availability_regions=["IN", "US", "EU"],
        front_of_pack_claims=["Sugar-Free", "No Preservatives"],
        nutrition=NutritionFacts(
            serving_size_g=250.0,
            energy_kcal=2.0,
            total_sugar_g=0.0,
            added_sugar_g=0.0,
            sodium_mg=10.0,
            saturated_fat_g=0.0,
            trans_fat_g=0.0,
            fiber_g=0.0,
            protein_g=0.0,
            glycemic_index_est=0,
        ),
        sustainability={
            "palm_oil_free": True,
            "rspo_certified": True,
            "microplastic_free": True,
            "cruelty_free": True,
            "carbon_footprint_tier": "low",
            "packaging_recyclable": True,
        },
        source="open_food_facts",
    ),
    ProductRecord(
        product_id="prod_biscuit_transfat_06",
        barcode="8901491101837",
        name="GoldenBake Butter-Style Cream Biscuits",
        brand="ClassicCrunch",
        category="food",
        sub_category="snacks",
        ingredients_raw=(
            "Refined Wheat Flour (Maida), Sugar, Partially Hydrogenated Vegetable Oil, "
            "Refined Palm Oil, Milk Solids, Invert Sugar, Soy Lecithin (E322), "
            "Iodized Salt, Monosodium Glutamate (E621), Gelatin"
        ),
        country_of_sale="IN",
        price_inr=40.0,
        price_usd=0.60,
        availability_regions=["IN"],
        front_of_pack_claims=["Wholesome Family Snack", "Zero Cholesterol"],
        nutrition=NutritionFacts(
            serving_size_g=100.0,
            energy_kcal=502.0,
            total_sugar_g=28.0,
            added_sugar_g=26.5,
            sodium_mg=680.0,
            saturated_fat_g=14.5,
            trans_fat_g=1.9,
            fiber_g=1.4,
            protein_g=5.2,
            glycemic_index_est=78,
        ),
        sustainability={
            "palm_oil_free": False,
            "rspo_certified": False,
            "microplastic_free": True,
            "cruelty_free": False,
            "carbon_footprint_tier": "high",
            "packaging_recyclable": False,
        },
        source="verified_catalog",
    ),

    # ---------------- COSMETICS & PERSONAL CARE ----------------
    ProductRecord(
        product_id="prod_serum_retinol_07",
        barcode="3337875597357",
        name="GlowMax Night Renewal Retinol + AHA Serum",
        brand="LuxeDerm",
        category="cosmetics",
        sub_category="facial_serum",
        ingredients_raw=(
            "Aqua, Glycerin, Glycolic Acid (8%), Retinol (0.5%), Salicylic Acid (1%), "
            "Parfum (Fragrance), Methylparaben, Butylparaben, Oxybenzone"
        ),
        country_of_sale="IN",
        price_inr=1299.0,
        price_usd=18.00,
        availability_regions=["IN", "US", "EU"],
        front_of_pack_claims=["Clean Beauty", "Hypoallergenic", "Paraben-Free", "Natural Glow"],
        sustainability={
            "palm_oil_free": True,
            "microplastic_free": True,
            "cruelty_free": False,
            "reef_safe": False,
            "carbon_footprint_tier": "moderate",
            "packaging_recyclable": True,
        },
        source="open_beauty_facts",
    ),
    ProductRecord(
        product_id="prod_serum_barrier_08",
        barcode="3337875599900",
        name="DermaCalm 5% Niacinamide + Ceramide Barrier Serum",
        brand="BareScience",
        category="cosmetics",
        sub_category="facial_serum",
        ingredients_raw="Aqua, Glycerin, Niacinamide (5%), Ceramide NP, Citric Acid",
        country_of_sale="IN",
        price_inr=649.0,
        price_usd=11.00,
        availability_regions=["IN", "US", "EU"],
        front_of_pack_claims=["Fragrance-Free", "Paraben-Free", "Dermatologist Tested"],
        sustainability={
            "palm_oil_free": True,
            "microplastic_free": True,
            "cruelty_free": True,
            "reef_safe": True,
            "carbon_footprint_tier": "low",
            "packaging_recyclable": True,
        },
        source="open_beauty_facts",
    ),
    ProductRecord(
        product_id="prod_sunscreen_mineral_09",
        barcode="3337875601122",
        name="SolShield Non-Nano Mineral SPF 50 Lotion",
        brand="BareScience",
        category="cosmetics",
        sub_category="sunscreen",
        ingredients_raw="Aqua, Zinc Oxide (18%), Titanium Dioxide (4%), Glycerin, Niacinamide, Ceramide NP",
        country_of_sale="IN",
        price_inr=599.0,
        price_usd=12.50,
        availability_regions=["IN", "US", "EU"],
        front_of_pack_claims=["Reef-Safe", "Fragrance-Free", "Paraben-Free"],
        sustainability={
            "palm_oil_free": True,
            "microplastic_free": True,
            "cruelty_free": True,
            "reef_safe": True,
            "carbon_footprint_tier": "low",
            "packaging_recyclable": True,
        },
        source="open_beauty_facts",
    ),
    ProductRecord(
        product_id="prod_scrub_microbead_10",
        barcode="8901030865432",
        name="DeepPore Polishing Face Wash",
        brand="FreshSpark",
        category="cosmetics",
        sub_category="facial_cleanser",
        ingredients_raw=(
            "Aqua, Sodium Lauryl Sulfate, Polyethylene Microbeads, Parfum, "
            "Methylisothiazolinone, Methylparaben"
        ),
        country_of_sale="IN",
        price_inr=220.0,
        price_usd=3.20,
        availability_regions=["IN"],
        front_of_pack_claims=["Gentle Daily Wash", "Eco-Fresh", "Hypoallergenic"],
        sustainability={
            "palm_oil_free": False,
            "microplastic_free": False,
            "cruelty_free": False,
            "reef_safe": False,
            "carbon_footprint_tier": "high",
            "packaging_recyclable": False,
        },
        source="open_beauty_facts",
    ),
    ProductRecord(
        product_id="prod_cleanser_gentle_11",
        barcode="8901030869997",
        name="CloudSoft Gentle Barrier Cleanser",
        brand="BareScience",
        category="cosmetics",
        sub_category="facial_cleanser",
        ingredients_raw="Aqua, Coco-Glucoside, Glycerin, Niacinamide, Ceramide NP, Citric Acid",
        country_of_sale="IN",
        price_inr=349.0,
        price_usd=6.00,
        availability_regions=["IN", "US", "EU"],
        front_of_pack_claims=["Sulfate-Free", "Fragrance-Free", "Microplastic-Free"],
        sustainability={
            "palm_oil_free": True,
            "microplastic_free": True,
            "cruelty_free": True,
            "reef_safe": True,
            "carbon_footprint_tier": "low",
            "packaging_recyclable": True,
        },
        source="open_beauty_facts",
    ),

    # ---------------- HOUSEHOLD PRODUCTS ----------------
    ProductRecord(
        product_id="prod_cleaner_bleach_12",
        barcode="019200793292",
        name="UltraShine Heavy-Duty Bathroom & Tile Cleaner",
        brand="PowerSpark Home",
        category="household",
        sub_category="surface_cleaner",
        ingredients_raw=(
            "Aqua, Sodium Hypochlorite (4.5%), Sodium Lauryl Sulfate, "
            "Parfum, Methylisothiazolinone"
        ),
        country_of_sale="IN",
        price_inr=180.0,
        price_usd=3.49,
        availability_regions=["IN", "US", "EU"],
        front_of_pack_claims=["Fresh Botanical Scent", "Safe Around Home"],
        sustainability={
            "palm_oil_free": True,
            "microplastic_free": True,
            "cruelty_free": False,
            "biodegradable": False,
            "carbon_footprint_tier": "high",
            "packaging_recyclable": True,
        },
        source="open_products_facts",
    ),
    ProductRecord(
        product_id="prod_cleaner_plant_13",
        barcode="019200799997",
        name="EcoPure Plant-Based Multi-Surface & Descaling Spray",
        brand="GreenHome",
        category="household",
        sub_category="surface_cleaner",
        ingredients_raw="Aqua, Coco-Glucoside, Citric Acid, Glycerin",
        country_of_sale="IN",
        price_inr=210.0,
        price_usd=3.99,
        availability_regions=["IN", "US", "EU"],
        front_of_pack_claims=["Plant-Based", "Biodegradable", "Fragrance-Free", "No Harsh Fumes"],
        sustainability={
            "palm_oil_free": True,
            "microplastic_free": True,
            "cruelty_free": True,
            "biodegradable": True,
            "carbon_footprint_tier": "very_low",
            "packaging_recyclable": True,
        },
        source="open_products_facts",
    ),
]

CATALOG_BY_BARCODE: Dict[str, ProductRecord] = {p.barcode: p for p in PRODUCTS_CATALOG}
CATALOG_BY_ID: Dict[str, ProductRecord] = {p.product_id: p for p in PRODUCTS_CATALOG}


def find_product_by_barcode(barcode: str) -> Optional[ProductRecord]:
    cleaned = "".join(ch for ch in barcode if ch.isdigit())
    return CATALOG_BY_BARCODE.get(cleaned)


def find_product_by_id(product_id: str) -> Optional[ProductRecord]:
    return CATALOG_BY_ID.get(product_id)


def list_all_products() -> List[ProductRecord]:
    return list(PRODUCTS_CATALOG)
