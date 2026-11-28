"""
AllerGuard Comprehensive Allergen Knowledge Base.
Contains taxonomies, scientific nomenclature, common aliases, and precautionary patterns.
"""

from app.models.allergy import AllergyCategory, Allergen, AllergenAlias

# Default Category Definitions
CATEGORIES_DATA = [
    {
        'code': 'food',
        'name': 'Food Allergens',
        'description': 'Common food allergens including the FDA Big 9 and international standard allergens.',
        'icon_name': 'utensils',
        'display_order': 1
    },
    {
        'code': 'skin',
        'name': 'Skin & Contact Allergens',
        'description': 'Cosmetics, skincare ingredients, preservatives, fragrances, and contact irritants.',
        'icon_name': 'sparkles',
        'display_order': 2
    },
    {
        'code': 'medication',
        'name': 'Medication Allergens',
        'description': 'Common pharmaceutical active ingredients, antibiotic classes, and drug families.',
        'icon_name': 'pill',
        'display_order': 3
    },
    {
        'code': 'environmental',
        'name': 'Environmental Allergens',
        'description': 'Airborne allergens including pollen, dust mites, animal dander, and mold spores.',
        'icon_name': 'wind',
        'display_order': 4
    },
    {
        'code': 'custom',
        'name': 'Custom Allergens',
        'description': 'User-defined personal triggers, sensitivities, or rare intolerances.',
        'icon_name': 'shield-alert',
        'display_order': 5
    }
]

# Canonical Allergen Taxonomy with Aliases
ALLERGENS_DATA = {
    'food': [
        {
            'canonical_name': 'Peanut',
            'scientific_name': 'Arachis hypogaea',
            'severity_default': 'anaphylactic',
            'description': 'Legume allergen distinct from tree nuts; common cause of severe anaphylaxis.',
            'aliases': [
                'peanuts', 'peanut butter', 'peanut flour', 'peanut oil', 'arachis oil',
                'groundnuts', 'monkey nuts', 'beer nuts', 'valencias', 'virginia peanuts', 'spanish peanuts'
            ]
        },
        {
            'canonical_name': 'Tree Nuts',
            'scientific_name': 'Juglandaceae / Rosaceae / Anacardiaceae',
            'severity_default': 'anaphylactic',
            'description': 'Includes almonds, walnuts, cashews, pecans, pistachios, hazelnuts, macadamia, and brazil nuts.',
            'aliases': [
                'tree nut', 'tree nuts', 'almond', 'almonds', 'almond butter', 'almond milk', 'almond flour',
                'walnut', 'walnuts', 'black walnut', 'cashew', 'cashews', 'cashew nut',
                'pecan', 'pecans', 'pistachio', 'pistachios', 'hazelnut', 'hazelnuts', 'filbert', 'filberts',
                'macadamia', 'macadamia nut', 'brazil nut', 'brazil nuts', 'chestnut', 'pine nut', 'pine nuts',
                'pignoli', 'praline', 'marzipan', 'gianduja', 'nougat'
            ]
        },
        {
            'canonical_name': 'Cow Milk & Dairy',
            'scientific_name': 'Bos taurus proteins (Casein, Whey)',
            'severity_default': 'severe',
            'description': 'Immunoglobulin E (IgE) mediated allergy to bovine milk proteins, distinct from lactose intolerance.',
            'aliases': [
                'milk', 'dairy', 'cow milk', 'butter', 'buttermilk', 'butterfat', 'cheese', 'cheddar', 'mozzarella',
                'parmesan', 'gouda', 'cream', 'heavy cream', 'sour cream', 'curds', 'custard', 'ghee',
                'casein', 'caseinate', 'sodium caseinate', 'calcium caseinate', 'potassium caseinate',
                'whey', 'whey protein', 'whey protein concentrate', 'whey protein isolate', 'delactosed whey',
                'lactalbumin', 'lactoglobulin', 'lactoferrin', 'hydrolyzed whey', 'milk solids', 'nonfat milk',
                'skim milk', 'condensed milk', 'evaporated milk', 'milk powder', 'yogurt', 'yoghurt', 'kefir'
            ]
        },
        {
            'canonical_name': 'Egg',
            'scientific_name': 'Gallus domesticus (Ovalbumin, Ovomucoid)',
            'severity_default': 'severe',
            'description': 'Allergy to proteins found primarily in egg whites or yolks.',
            'aliases': [
                'egg', 'eggs', 'egg white', 'egg whites', 'egg yolk', 'egg yolks', 'dried egg', 'egg powder',
                'albumin', 'albumen', 'ovalbumin', 'ovomucoid', 'ovomucin', 'ovovitellin', 'livetin',
                'lysozyme', 'globulin', 'mayonnaise', 'meringue', 'surimi', 'binder (egg)'
            ]
        },
        {
            'canonical_name': 'Wheat & Gluten',
            'scientific_name': 'Triticum aestivum (Gliadin, Glutenin)',
            'severity_default': 'moderate',
            'description': 'Wheat allergy is an immune reaction to wheat proteins; gluten is also relevant to celiac disease.',
            'aliases': [
                'wheat', 'wheat flour', 'whole wheat', 'wheat gluten', 'vital wheat gluten', 'wheat germ',
                'wheat starch', 'wheat grass', 'spelt', 'kamut', 'durum', 'semolina', 'farina', 'graham flour',
                'bulgur', 'couscous', 'emmer', 'einkorn', 'farro', 'gliadin', 'glutenin', 'modified wheat starch',
                'hydrolyzed wheat protein', 'seitan'
            ]
        },
        {
            'canonical_name': 'Soy',
            'scientific_name': 'Glycine max',
            'severity_default': 'moderate',
            'description': 'Legume allergy triggered by storage proteins in soybeans.',
            'aliases': [
                'soy', 'soya', 'soybean', 'soybeans', 'soy milk', 'soy sauce', 'soy protein', 'soy isolate',
                'soy protein isolate', 'soy lecithin', 'lecithin (soy)', 'tofu', 'tempeh', 'edamame', 'miso',
                'natto', 'tamari', 'shoyu', 'textured vegetable protein', 'tvp', 'hydrolyzed soy protein'
            ]
        },
        {
            'canonical_name': 'Fish',
            'scientific_name': 'Actinopterygii (Parvalbumin)',
            'severity_default': 'anaphylactic',
            'description': 'Vertebrate fish allergy, commonly persisting throughout life.',
            'aliases': [
                'fish', 'finfish', 'cod', 'salmon', 'tuna', 'halibut', 'trout', 'haddock', 'pollock',
                'flounder', 'bass', 'snapper', 'anchovy', 'anchovies', 'sardine', 'sardines', 'mackerel',
                'tilapia', 'swordfish', 'fish sauce', 'fish gelatin', 'worcestershire sauce', 'isinglass'
            ]
        },
        {
            'canonical_name': 'Crustacean Shellfish',
            'scientific_name': 'Crustacea (Tropomyosin)',
            'severity_default': 'anaphylactic',
            'description': 'Allergy to crustacean marine invertebrates; major cause of severe adult food anaphylaxis.',
            'aliases': [
                'shellfish', 'crustacean', 'crustaceans', 'shrimp', 'prawn', 'prawns', 'crab', 'crabs',
                'crabmeat', 'lobster', 'lobsters', 'crayfish', 'crawfish', 'krill', 'langoustine'
            ]
        },
        {
            'canonical_name': 'Sesame',
            'scientific_name': 'Sesamum indicum',
            'severity_default': 'severe',
            'description': 'Recognized as the 9th major food allergen in the United States under the FASTER Act.',
            'aliases': [
                'sesame', 'sesame seed', 'sesame seeds', 'sesame oil', 'tahini', 'tahina', 'sesamol',
                'sesamum indicum', 'benne', 'benne seed', 'gingelly', 'til', 'halvah', 'hummus'
            ]
        },
        {
            'canonical_name': 'Mustard',
            'scientific_name': 'Sinapis alba / Brassica nigra',
            'severity_default': 'moderate',
            'description': 'Recognized major allergen in the EU and Canada, common in dressings and sauces.',
            'aliases': [
                'mustard', 'mustard seed', 'mustard flour', 'mustard powder', 'mustard oil', 'dijon'
            ]
        },
        {
            'canonical_name': 'Molluscs',
            'scientific_name': 'Mollusca (Tropomyosin)',
            'severity_default': 'severe',
            'description': 'Molluscan shellfish including clams, oysters, mussels, squid, and octopus.',
            'aliases': [
                'mollusc', 'molluscs', 'mollusk', 'mollusks', 'clam', 'clams', 'mussel', 'mussels',
                'oyster', 'oysters', 'scallop', 'scallops', 'squid', 'calamari', 'octopus', 'cuttlefish', 'snail', 'escargot'
            ]
        },
        {
            'canonical_name': 'Sulfites',
            'scientific_name': 'Sulfur dioxide / Sulfites',
            'severity_default': 'moderate',
            'description': 'Chemical preservative causing bronchospasm or sensitivity in asthmatic individuals.',
            'aliases': [
                'sulfite', 'sulfites', 'sulphite', 'sulphites', 'sulfur dioxide', 'sulphur dioxide',
                'sodium sulfite', 'sodium bisulfite', 'sodium metabisulfite', 'potassium bisulfite', 'potassium metabisulfite'
            ]
        }
    ],
    'skin': [
        {
            'canonical_name': 'Fragrance Mix & Perfumes',
            'scientific_name': 'Fragrance compounds / Balsam of Peru',
            'severity_default': 'moderate',
            'description': 'Top cause of cosmetic contact dermatitis; covers both synthetic aroma chemicals and essential oils.',
            'aliases': [
                'fragrance', 'parfum', 'perfume', 'aroma', 'linalool', 'limonene', 'citronellol',
                'geraniol', 'eugenol', 'cinnamal', 'cinnamyl alcohol', 'coumarin', 'hydroxycitronellal',
                'amyl cinnamal', 'benzyl alcohol', 'benzyl salicylate', 'balsam of peru', 'myroxylon pereirae',
                'oakmoss', 'evernia prunastri', 'tree moss', 'evernia furfuracea', 'essential oil', 'lavender oil'
            ]
        },
        {
            'canonical_name': 'Isothiazolinone Preservatives',
            'scientific_name': 'Methylisothiazolinone (MI / MIT) & Methylchloroisothiazolinone (MCI)',
            'severity_default': 'severe',
            'description': 'Potent contact sensitizers widely restricted in leave-on cosmetic products.',
            'aliases': [
                'methylisothiazolinone', 'methylchloroisothiazolinone', 'kathon cg', 'mit', 'mci',
                'neolone', 'microcare', 'isothiazolinone'
            ]
        },
        {
            'canonical_name': 'Formaldehyde Releasers',
            'scientific_name': 'Formaldehyde-donor preservatives',
            'severity_default': 'moderate',
            'description': 'Preservatives that slowly release antimicrobial formaldehyde into formulations.',
            'aliases': [
                'formaldehyde', 'dmdm hydantoin', 'imidazolidinyl urea', 'diazolidinyl urea',
                'quaternium-15', 'bronopol', '2-bromo-2-nitropropane-1,3-diol', 'sodium hydroxymethylglycinate'
            ]
        },
        {
            'canonical_name': 'Parabens',
            'scientific_name': 'Alkyl para-hydroxybenzoate esters',
            'severity_default': 'mild',
            'description': 'Preservatives commonly monitored by consumers for sensitivity or contact allergy.',
            'aliases': [
                'paraben', 'parabens', 'methylparaben', 'ethylparaben', 'propylparaben', 'butylparaben',
                'isobutylparaben', 'isopropylparaben'
            ]
        },
        {
            'canonical_name': 'Phenoxyethanol',
            'scientific_name': '2-Phenoxyethanol',
            'severity_default': 'mild',
            'description': 'Broad-spectrum synthetic preservative, can cause contact urticaria or dermatitis in sensitive individuals.',
            'aliases': [
                'phenoxyethanol', '2-phenoxyethanol', 'ethylhexylglycerin and phenoxyethanol'
            ]
        },
        {
            'canonical_name': 'Sulfates & Harsh Surfactants',
            'scientific_name': 'Alkyl sulfate surfactants',
            'severity_default': 'mild',
            'description': 'Cleansing agents capable of stripping skin barrier lipids and triggering irritant reactions.',
            'aliases': [
                'sodium lauryl sulfate', 'sls', 'sodium laureth sulfate', 'sles', 'ammonium lauryl sulfate',
                'ammonium laureth sulfate', 'sodium coco-sulfate'
            ]
        },
        {
            'canonical_name': 'Nickel & Metal Ions',
            'scientific_name': 'Nickel / Cobalt / Chromium',
            'severity_default': 'severe',
            'description': 'Common metallic contact allergens found in costume jewelry, pigments, and cosmetic tools.',
            'aliases': [
                'nickel', 'nickel sulfate', 'cobalt', 'cobalt chloride', 'chromium', 'potassium dichromate'
            ]
        },
        {
            'canonical_name': 'Latex & Rubber Accelerators',
            'scientific_name': 'Natural rubber latex (Hevea brasiliensis) / Thiurams',
            'severity_default': 'severe',
            'description': 'Proteins from natural rubber and chemical accelerators used in vulcanization.',
            'aliases': [
                'latex', 'natural rubber latex', 'thiuram', 'carba mix', 'mercapto mix', 'black rubber mix'
            ]
        }
    ],
    'medication': [
        {
            'canonical_name': 'Penicillins & Beta-Lactams',
            'scientific_name': 'Beta-lactam antibiotics',
            'severity_default': 'anaphylactic',
            'description': 'Antibiotic class associated with IgE-mediated reactions and anaphylaxis.',
            'aliases': [
                'penicillin', 'penicillin v', 'penicillin g', 'amoxicillin', 'ampicillin',
                'augmentin', 'amoxicillin/clavulanate', 'piperacillin', 'tazobactam', 'cloxacillin',
                'dicloxacillin', 'nafcillin', 'oxacillin', 'methicillin'
            ]
        },
        {
            'canonical_name': 'Cephalosporins',
            'scientific_name': 'Cephalosporin antibiotics',
            'severity_default': 'severe',
            'description': 'Beta-lactam class with varying potential for cross-reactivity with penicillins.',
            'aliases': [
                'cephalosporin', 'cephalexin', 'cefazolin', 'ceftriaxone', 'cefdinir', 'cefuroxime',
                'cefepime', 'cefaclor', 'cefotaxime', 'ceftazidime'
            ]
        },
        {
            'canonical_name': 'Sulfonamides (Sulfa Drugs)',
            'scientific_name': 'Antimicrobial sulfonamides',
            'severity_default': 'severe',
            'description': 'Antibiotics containing sulfonamide groups, often causing delayed cutaneous drug eruptions.',
            'aliases': [
                'sulfa', 'sulfonamide', 'sulfamethoxazole', 'bactrim', 'septra', 'trimethoprim/sulfamethoxazole',
                'sulfasalazine', 'sulfadiazine', 'sulfisoxazole'
            ]
        },
        {
            'canonical_name': 'NSAIDs & Aspirin',
            'scientific_name': 'Nonsteroidal anti-inflammatory drugs',
            'severity_default': 'severe',
            'description': 'COX-1 / COX-2 inhibitors that can trigger respiratory or cutaneous pseudoallergic reactions.',
            'aliases': [
                'aspirin', 'acetylsalicylic acid', 'ibuprofen', 'advil', 'motrin', 'naproxen', 'aleve',
                'diclofenac', 'indomethacin', 'meloxicam', 'ketorolac', 'celecoxib'
            ]
        },
        {
            'canonical_name': 'Opioids',
            'scientific_name': 'Opiates & synthetic opioids',
            'severity_default': 'moderate',
            'description': 'Analgesics that can cause non-allergic histamine release (pruritus) as well as rare true allergies.',
            'aliases': [
                'codeine', 'morphine', 'oxycodone', 'hydrocodone', 'tramadol', 'fentanyl',
                'hydromorphone', 'oxymorphone', 'meperidine'
            ]
        }
    ],
    'environmental': [
        {
            'canonical_name': 'Tree Pollen',
            'scientific_name': 'Betula / Quercus / Fraxinus',
            'severity_default': 'moderate',
            'description': 'Spring pollen from trees such as birch, oak, and cedar; can cause oral allergy syndrome (OAS).',
            'aliases': ['tree pollen', 'birch pollen', 'oak pollen', 'cedar pollen', 'elm pollen', 'alder pollen']
        },
        {
            'canonical_name': 'Grass Pollen',
            'scientific_name': 'Poaceae (Phl p 1, Phl p 5)',
            'severity_default': 'moderate',
            'description': 'Late spring and summer airborne pollen from timothy, bermuda, and kentucky bluegrass.',
            'aliases': ['grass pollen', 'timothy grass', 'bermuda grass', 'orchard grass', 'rye grass']
        },
        {
            'canonical_name': 'Weed Pollen & Ragweed',
            'scientific_name': 'Ambrosia artemisiifolia',
            'severity_default': 'moderate',
            'description': 'Late summer and autumn allergen causing seasonal allergic rhinitis.',
            'aliases': ['ragweed', 'weed pollen', 'mugwort', 'sagebrush', 'plantain pollen']
        },
        {
            'canonical_name': 'Dust Mites',
            'scientific_name': 'Dermatophagoides pteronyssinus / farinae',
            'severity_default': 'moderate',
            'description': 'Microscopic arachnids found in domestic dust, bedding, and carpets.',
            'aliases': ['dust mite', 'dust mites', 'house dust mites', 'dermatophagoides']
        },
        {
            'canonical_name': 'Animal Dander',
            'scientific_name': 'Fel d 1 (Cat) / Can f 1 (Dog)',
            'severity_default': 'moderate',
            'description': 'Proteins secreted in animal saliva, sebaceous glands, and skin dander.',
            'aliases': ['cat dander', 'dog dander', 'pet dander', 'cat hair', 'dog hair', 'horse dander']
        },
        {
            'canonical_name': 'Molds & Spores',
            'scientific_name': 'Alternaria / Cladosporium / Aspergillus',
            'severity_default': 'moderate',
            'description': 'Indoor and outdoor fungal spores thriving in damp, warm environments.',
            'aliases': ['mold', 'mould', 'mold spores', 'alternaria', 'cladosporium', 'aspergillus', 'penicillium']
        }
    ]
}

# Precautionary statement phrase patterns (PAL - Precautionary Allergen Labeling)
PRECAUTIONARY_PATTERNS = [
    'may contain',
    'may also contain',
    'manufactured on shared equipment',
    'manufactured in a facility',
    'made in a facility',
    'processed in a facility',
    'packaged in a facility',
    'produced in a facility',
    'handled in a facility',
    'traces of',
    'contains traces of',
    'not suitable for allergy sufferers',
    'shared equipment with'
]

def seed_default_knowledge_base(db_session):
    """
    Seeds database with standard allergy categories, canonical allergens, and aliases.
    Idempotent: skips existing records. Optimized for remote latency.
    """
    # 1. Categories
    existing_cats = {c.code: c for c in db_session.query(AllergyCategory).all()}
    for cat_data in CATEGORIES_DATA:
        if cat_data['code'] not in existing_cats:
            cat = AllergyCategory(
                code=cat_data['code'],
                name=cat_data['name'],
                description=cat_data['description'],
                icon_name=cat_data['icon_name'],
                display_order=cat_data['display_order']
            )
            db_session.add(cat)
            db_session.flush()
            existing_cats[cat.code] = cat

    # 2. Allergens
    existing_allergens = {(a.category_id, a.canonical_name): a for a in db_session.query(Allergen).all()}
    for cat_code, allergens in ALLERGENS_DATA.items():
        cat = existing_cats.get(cat_code)
        if not cat:
            continue

        for alg_data in allergens:
            key = (cat.id, alg_data['canonical_name'])
            if key not in existing_allergens:
                allergen = Allergen(
                    category_id=cat.id,
                    canonical_name=alg_data['canonical_name'],
                    scientific_name=alg_data.get('scientific_name'),
                    severity_default=alg_data.get('severity_default', 'moderate'),
                    description=alg_data.get('description')
                )
                db_session.add(allergen)
                db_session.flush()
                existing_allergens[key] = allergen

    # 3. Aliases
    existing_aliases = set(
        db_session.query(AllergenAlias.allergen_id, AllergenAlias.alias_name).all()
    )
    for cat_code, allergens in ALLERGENS_DATA.items():
        cat = existing_cats.get(cat_code)
        if not cat:
            continue

        for alg_data in allergens:
            allergen = existing_allergens.get((cat.id, alg_data['canonical_name']))
            if not allergen:
                continue

            for alias_text in alg_data.get('aliases', []):
                norm_alias = alias_text.strip().lower()
                if (allergen.id, norm_alias) not in existing_aliases:
                    alias = AllergenAlias(
                        allergen_id=allergen.id,
                        alias_name=norm_alias,
                        match_type='exact'
                    )
                    db_session.add(alias)
                    existing_aliases.add((allergen.id, norm_alias))

    db_session.commit()
