"""Core data models and domain enumerations for Know What You Buy."""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from enum import Enum
from typing import Any, Dict, List, Optional


class ProductCategory(str, Enum):
    FOOD = "food"
    COSMETICS = "cosmetics"
    HOUSEHOLD = "household"


class EvidenceLevel(str, Enum):
    STRONG = "strong"
    MODERATE = "moderate"
    LIMITED = "limited"


class TrafficLight(str, Enum):
    GREEN = "green"
    AMBER = "amber"
    RED = "red"


class Severity(str, Enum):
    INFO = "info"
    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"
    CRITICAL = "critical"


class Jurisdiction(str, Enum):
    IN = "IN"  # India (FSSAI / BIS / CDSCO)
    US = "US"  # United States (FDA / CPSC / EPA)
    EU = "EU"  # European Union (EFSA / EU CosIng / ECHA)
    GLOBAL = "GLOBAL"  # WHO / JECFA / Codex Alimentarius


@dataclass
class Citation:
    source: str
    title: str
    url: str
    year: int
    authority: str  # e.g., FDA, EFSA, FSSAI, WHO/JECFA, EU CosIng, PubChem, EWG

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class RegulatoryStatus:
    jurisdiction: str
    status: str  # approved, restricted, banned, warning_required, under_review
    max_limit: Optional[str] = None
    notes: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class IngredientEntry:
    canonical_id: str
    canonical_name: str
    category: str  # food, cosmetics, household, multi
    function: str  # preservative, emulsifier, sweetener, surfactant, humectant, active, etc.
    plain_language_summary: str
    why_it_matters: str
    hazard_vs_exposure_note: str
    evidence_level: str  # strong, moderate, limited
    dose_context: str
    cas_number: Optional[str] = None
    e_number: Optional[str] = None
    inci_name: Optional[str] = None
    synonyms: List[str] = field(default_factory=list)
    allergen_groups: List[str] = field(default_factory=list)
    dietary_exclusions: List[str] = field(default_factory=list)  # non_vegan, non_vegetarian, non_halal, contains_gluten
    condition_flags: Dict[str, str] = field(default_factory=dict)  # e.g. {"diabetes": "...", "pregnancy": "..."}
    risk_tags: List[str] = field(default_factory=list)  # endocrine_disruptor, carcinogen_2a, high_glycemic, etc.
    base_risk_penalty: int = 0  # 0 to 35 transparent scoring weight
    nova_marker: int = 1  # 1 (unprocessed) to 4 (ultra-processed marker)
    sustainability_flags: List[str] = field(default_factory=list)  # palm_oil, microplastic, aquatic_toxicity
    regulatory_statuses: List[RegulatoryStatus] = field(default_factory=list)
    citations: List[Citation] = field(default_factory=list)
    version: str = "2026.4"
    reviewed_by: str = "Clinical Toxicology & Nutrition Advisory Board"
    last_reviewed: str = "2026-11-15"

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        return d


@dataclass
class ParsedIngredient:
    raw_text: str
    normalized_name: str
    canonical_id: Optional[str]
    rank_position: int
    percentage: Optional[float] = None
    parent_ingredient: Optional[str] = None
    match_confidence: float = 1.0
    matched_via: str = "exact"  # exact, synonym, e_number, inci, cas, fuzzy, unknown
    entry: Optional[IngredientEntry] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "raw_text": self.raw_text,
            "normalized_name": self.normalized_name,
            "canonical_id": self.canonical_id,
            "rank_position": self.rank_position,
            "percentage": self.percentage,
            "parent_ingredient": self.parent_ingredient,
            "match_confidence": round(self.match_confidence, 3),
            "matched_via": self.matched_via,
            "entry": self.entry.to_dict() if self.entry else None,
        }


@dataclass
class NutritionFacts:
    serving_size_g: float = 100.0
    energy_kcal: float = 0.0
    total_sugar_g: float = 0.0
    added_sugar_g: float = 0.0
    sodium_mg: float = 0.0
    saturated_fat_g: float = 0.0
    trans_fat_g: float = 0.0
    fiber_g: float = 0.0
    protein_g: float = 0.0
    glycemic_index_est: Optional[int] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class ProductRecord:
    product_id: str
    barcode: str
    name: str
    brand: str
    category: str  # food, cosmetics, household
    sub_category: str
    ingredients_raw: str
    country_of_sale: str = "IN"
    price_inr: float = 0.0
    price_usd: float = 0.0
    availability_regions: List[str] = field(default_factory=lambda: ["IN", "US", "EU"])
    front_of_pack_claims: List[str] = field(default_factory=list)
    nutrition: Optional[NutritionFacts] = None
    sustainability: Dict[str, Any] = field(default_factory=dict)
    source: str = "verified_catalog"  # open_food_facts, open_beauty_facts, open_products_facts, crowdsourced
    image_url: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        return d


@dataclass
class UserProfile:
    profile_id: str = "default"
    display_name: str = "Primary User"
    jurisdiction: str = "IN"
    language: str = "en"
    reading_level: str = "plain"  # simple, plain, clinical
    age_group: str = "adult"  # infant, child, teen, adult, elderly
    allergies: List[str] = field(default_factory=list)  # peanut, tree_nut, milk, egg, soy, wheat, fish, shellfish, sesame, fragrance, sulfites
    dietary_preferences: List[str] = field(default_factory=list)  # vegan, vegetarian, halal, gluten_free, jain
    medical_conditions: List[str] = field(default_factory=list)  # diabetes, hypertension, celiac, eczema, asthma, thyroid
    is_pregnant_or_lactating: bool = False
    skin_type: str = "normal"  # normal, sensitive, oily, dry, acne_prone
    children_in_household: bool = False
    consent_health_processing: bool = True
    on_device_only: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class ScoreFactor:
    code: str
    label: str
    delta: float  # positive raises score, negative lowers score
    category: str  # nutrition, additive, regulatory, processing, allergen, eco
    explanation: str
    evidence_level: str
    citations: List[Dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class RiskFlag:
    flag_id: str
    title: str
    flag_type: str  # allergen, additive, regulatory, nutrition, medical_personalization, dietary, interaction
    severity: str
    ingredient_name: str
    hazard_summary: str
    exposure_risk_context: str
    evidence_level: str
    regulatory_source: str
    citations: List[Dict[str, Any]] = field(default_factory=list)
    personalized: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
