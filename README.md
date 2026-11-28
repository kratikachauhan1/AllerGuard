# AllerGuard
### Personalized Allergy Awareness & Screening Platform

> **Tagline:** Know your triggers. Make informed choices.

AllerGuard is a production-oriented, personalized allergy awareness and multi-category ingredient screening platform. It empowers individuals and families to maintain a centralized personal allergy profile and screen product ingredient formulations across **Food**, **Cosmetics & Skincare**, **Pharmaceuticals**, and **Environmental triggers**.

---

## 1. Architectural Foundations

AllerGuard is architected with clear boundaries separating presentation, business logic, screening rules engines, and persistence layers:

```
                          ┌────────────────────────────┐
                          │    User Interface (Web)    │
                          │ Jinja2, Lucide Icons, CSS3 │
                          └─────────────┬──────────────┘
                                        │
                         HTTP / REST API / CSRF-Protected
                                        │
                          ┌─────────────▼──────────────┐
                          │  Flask Application Layer   │
                          │   Blueprints & Security    │
                          └──────┬──────────────┬──────┘
                                 │              │
                   ┌─────────────▼────┐    ┌────▼─────────────┐
                   │ Screening Engine │    │  Auth & Profile  │
                   │ OCR / Normalizer │    │   Service Layer  │
                   └─────────────┬────┘    └────┬─────────────┘
                                 │              │
                          ┌──────▼──────────────▼──────┐
                          │    SQLAlchemy ORM Layer    │
                          │   Models, Foreign Keys,    │
                          │   Indexes & Transactions   │
                          └─────────────┬──────────────┘
                                        │
                          ┌─────────────▼──────────────┐
                          │   Database Storage Engine  │
                          │ SQLite (Dev) / Postgres(Prd│
                          └────────────────────────────┘
```

---

## 2. Completed Features

### A. Public Guest Access (No Forced Registration)
- **Universal Availability:** Visitors can immediately access Food, Cosmetic, and Medication screening tools directly from the landing page.
- **Session-Based Personalization:** Guest users can enter custom session triggers (e.g. `peanut, dairy, linalool`) to evaluate products on-the-fly without an account.
- **Privacy by Design:** Guest scans are evaluated in memory and kept in temporary sessions. No ghost accounts or database pollution are created.

### B. Robust Authentication & Account Security
- **Secure Registration:** Server-side validation of email format, uniqueness constraint enforcement, and password length checks (&ge; 8 characters).
- **Cryptographic Hashing:** Uses Werkzeug's secure password hashing algorithms (never plaintext).
- **Session Management:** Secure HTTP-only cookies, `SameSite=Lax`, CSRF tokens across all form mutations, and open-redirect attack mitigation.
- **Account Actions:** Profile updates, password modification, emergency contact records, CSV data export, and full cascade account deletion.

### C. Multi-Category Allergy Profile
- **Unified Taxonomy:** 5 distinct categories:
  1. **Food Allergens:** FDA Big 9 (Peanuts, Tree nuts, Dairy, Egg, Wheat/Gluten, Soy, Fish, Shellfish, Sesame) + Mustard, Celery, Molluscs, Sulfites.
  2. **Skin & Contact Allergens:** Fragrance compounds (Linalool, Limonene), Preservatives (Methylisothiazolinone, Formaldehyde releasers, Parabens), Sulfates, Nickel/Heavy metals, Latex.
  3. **Medication Allergens:** Penicillins/Beta-lactams, Cephalosporins, Sulfonamides (Sulfa drugs), NSAIDs/Aspirin, Opioids.
  4. **Environmental Factors:** Tree pollen, grass pollen, ragweed, dust mites, mold spores, animal dander.
  5. **Custom Allergens:** User-defined sensitivities, intolerances, and rare triggers.
- **Medical Details:** Severity levels (`mild`, `moderate`, `severe`, `anaphylactic`), clinical diagnosis status, and reaction history notes.

### D. Deterministic Screening Engines & OCR
- **Normalization:** Cleans raw text, handles punctuation, parses comma-separated lists, and strips parenthetical percentages.
- **Synonym & Alias Mapping:** Maps hundreds of technical derivatives to parent allergens (e.g., *sodium caseinate* &rarr; Cow Milk; *arachis oil* &rarr; Peanut; *tahini* &rarr; Sesame; *amoxicillin* &rarr; Penicillin).
- **Precautionary Allergen Labeling (PAL):** Isolates clauses such as *"may contain"*, *"manufactured on shared equipment with"*, and *"traces of"*.
- **OCR Pipeline:** Validates file size (<10MB), checks image MIME types via Pillow, preprocesses images (grayscale, contrast enhancement, denoising), extracts characters via Tesseract, and computes confidence scores.
- **Explainability:** Returns exact trigger terms, match types, confidence ratings, and clear medical disclaimers.

### E. Health Logging & Tracking
- **Symptom Journal:** Records dates, trigger categories, suspected foods/products, observed symptoms, severity, and resolution actions.
- **Environmental Tracker:** Logs exposure intensity to seasonal pollens, dust, mold, and pet dander.
- **Persistent Screening History:** Search by product name or ingredients, filter by category or risk level, paginated browsing, and single-click CSV export.

---

## 3. Technology Stack

| Layer | Technologies |
|---|---|
| **Backend** | Python 3.11+, Flask 3.1.3, Flask Blueprints |
| **ORM & Migrations** | SQLAlchemy 2.1.9, Flask-SQLAlchemy 3.1.1, Alembic, Flask-Migrate 4.1.0 |
| **Authentication** | Flask-Login 0.6.3, Werkzeug password hashing |
| **Security & Forms** | Flask-WTF 1.3.0, WTForms 3.2.2, email-validator 2.4.0 |
| **OCR & Image Processing** | Pillow 12.3.0, OpenCV, pytesseract 0.3.13 |
| **Frontend** | HTML5, Jinja2, Modern Responsive CSS3, Lucide Icons |
| **Database** | SQLite (Development/Testing), PostgreSQL (Production) |
| **Testing** | pytest 9.1.1, Flask test client |
| **Containerization** | Docker multi-stage build, docker-compose |

---

## 4. Database Architecture & Migrations

The relational schema consists of 10 normalized tables with foreign keys, indexes, and cascade constraints:

1. `users` (Account credentials, timestamps, active flag)
2. `user_profiles` (Emergency contacts, bio, first-responder notes)
3. `allergy_categories` (Food, skin, medication, environmental, custom)
4. `allergens` (Canonical allergen names, scientific names, default severity)
5. `allergen_aliases` (Synonyms, INCI names, chemical derivatives)
6. `user_allergies` (User-specific monitored triggers, severity, diagnosis status)
7. `screenings` (Historical scans, raw text, image paths, risk levels, OCR confidence)
8. `screening_matches` (Individual flagged terms, match types, scientific explanations)
9. `journal_entries` (Symptom logs, suspected triggers, reaction severity)
10. `environmental_logs` (Environmental factors, exposure intensity, notes)

### Running Database Setup & Migrations
```bash
# Initialize development database and seed standard allergen taxonomy
python scripts/init_db.py

# Apply database migrations
python -m flask db upgrade -d migrations
```

---

## 5. Quickstart Guide (Local Development)

### 1. Prerequisites
- Python 3.11+
- Git
- (Optional) Tesseract OCR binary for native image character extraction

### 2. Environment Configuration
Copy `.env.example` to `.env`:
```bash
cp .env.example .env
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Initialize Database
```bash
python scripts/init_db.py
```

### 5. Launch Application
```bash
python run.py
```
Open your browser at `http://127.0.0.1:5000`.

---

## 6. Automated Test Suite & Real Execution Results

AllerGuard includes an automated test suite executed with `pytest` covering authentication, authorization, ownership isolation, screening algorithms, guest access, database persistence, and security controls.

### Execute Test Suite
```bash
python -m pytest tests -v
```

### Actual Execution Report
```
============================= test session starts =============================
platform win32 -- Python 3.14.5, pytest-9.1.1, pluggy-1.6.0
rootdir: E:\allerguard
collected 38 items

tests/test_auth.py::test_registration_success PASSED                     [  2%]
tests/test_auth.py::test_registration_duplicate_email PASSED             [  5%]
tests/test_auth.py::test_registration_password_mismatch PASSED           [  7%]
tests/test_auth.py::test_registration_weak_password PASSED               [ 10%]
tests/test_auth.py::test_login_success PASSED                            [ 13%]
tests/test_auth.py::test_login_invalid_password PASSED                   [ 15%]
tests/test_auth.py::test_logout PASSED                                   [ 18%]
tests/test_auth.py::test_password_change PASSED                          [ 21%]
tests/test_database.py::test_database_user_profile_relationship PASSED   [ 23%]
tests/test_database.py::test_database_allergen_taxonomy PASSED           [ 26%]
tests/test_database.py::test_database_screening_cascade_delete PASSED    [ 28%]
tests/test_guest_access.py::test_guest_can_access_food_screening_get PASSED [ 31%]
tests/test_guest_access.py::test_guest_can_screen_ingredients_post PASSED   [ 34%]
tests/test_guest_access.py::test_guest_cannot_access_protected_pages PASSED [ 36%]
tests/test_history.py::test_history_search_and_filters PASSED            [ 39%]
tests/test_history.py::test_history_csv_export PASSED                    [ 42%]
tests/test_journal_environmental.py::test_journal_workflow PASSED        [ 44%]
tests/test_journal_environmental.py::test_environmental_workflow PASSED  [ 47%]
tests/test_ocr_and_health.py::test_healthz_endpoint PASSED               [ 50%]
tests/test_ocr_and_health.py::test_ocr_validate_image_format PASSED      [ 52%]
tests/test_ocr_and_health.py::test_account_deletion_cleans_cascade_records PASSED [ 55%]
tests/test_profile.py::test_profile_add_standard_allergy PASSED          [ 57%]
tests/test_profile.py::test_profile_add_custom_allergy PASSED            [ 60%]
tests/test_profile.py::test_profile_edit_allergy PASSED                  [ 63%]
tests/test_profile.py::test_profile_delete_allergy PASSED                [ 65%]
tests/test_screening.py::test_normalizer_tokenization PASSED             [ 68%]
tests/test_screening.py::test_normalizer_precautionary_extraction PASSED [ 71%]
tests/test_screening.py::test_food_screener_direct_and_alias_matches PASSED [ 73%]
tests/test_screening.py::test_food_screener_precautionary_warning PASSED [ 76%]
tests/test_screening.py::test_food_screener_personalized_profile_matching PASSED [ 78%]
tests/test_screening.py::test_food_screener_no_monitored_matches PASSED  [ 81%]
tests/test_cosmetic_screener_preservative_and_fragrance PASSED           [ 84%]
tests/test_medication_screener_antibiotic PASSED                      [ 86%]
tests/test_security.py::test_user_a_cannot_access_user_b_screening PASSED [ 89%]
tests/test_security.py::test_user_a_cannot_delete_user_b_screening PASSED [ 92%]
tests/test_security.py::test_user_a_cannot_edit_user_b_allergy PASSED    [ 94%]
tests/test_security.py::test_user_a_cannot_delete_user_b_journal_entry PASSED [ 97%]
tests/test_security.py::test_open_redirect_protection PASSED             [100%]

============================== 38 passed in 13.61s ==============================
```

---

## 7. Production Deployment (Docker & Gunicorn)

### Using Docker Compose (PostgreSQL + App)
```bash
docker-compose up -d --build
```
This launches:
- `allerguard_postgres`: PostgreSQL 15 database container with healthcheck.
- `allerguard_web`: Production container running Gunicorn on port 5000 with 4 workers.

### Production Environment Security Rules
In `production` mode:
- `DATABASE_URL` must be a valid PostgreSQL connection string (`postgresql://...`).
- SQLite silent fallback is strictly prohibited and halts application boot.
- `SESSION_COOKIE_SECURE=True` is enforced for HTTPS transport security.
- Cryptographically strong `SECRET_KEY` is required.

---

## 8. Responsible Health Charter & Limitations

- **Informational Purpose Only:** AllerGuard does not diagnose disease, prescribe therapies, or confirm product safety.
- **No 100% Safety Claims:** The system explicitly warns: *"No monitored allergens were identified in the text available for this screening. This is NOT confirmation that the product is allergy-safe."*
- **Clinical Boundary:** Medication screenings strictly advise patients to verify potential cross-reactions with a pharmacist or licensed physician.
- **Emergency Preparedness:** In cases of severe allergic symptoms or suspected anaphylaxis, administer prescribed epinephrine (EpiPen) and contact emergency medical services immediately.
