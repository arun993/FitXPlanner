# FitPlanner Database Design

PostgreSQL 16 is the target. The schema is defined by the SQLAlchemy models in `backend/app/models/`, and Alembic migrations in `backend/alembic/versions/` change it over time. The 25 tables are the 16 required by the specification, 8 that keep it normalised (marked ➕) and `rate_limit_events` for hosting.

## 1. Entity-relationship diagram

```mermaid
erDiagram
    users ||--o| user_profiles : "has"
    users ||--o{ user_allergies : "declares"
    users ||--o{ user_food_preferences : "likes / dislikes"
    users ||--o{ user_food_prices : "overrides price"
    users ||--o{ food_items : "owns custom"
    users ||--o{ diet_plans : "owns"
    users ||--o{ food_diary : "logs"
    users ||--o{ workout_plans : "owns"
    users ||--o{ workout_sessions : "completes"
    users ||--o{ progress_records : "records"
    users ||--o{ grocery_lists : "owns"
    users ||--o{ chat_history : "chats"

    food_categories ||--o{ food_items : "groups"
    food_items ||--o{ food_allergens : "contains"
    food_items ||--o{ user_food_preferences : "rated in"
    food_items ||--o{ user_food_prices : "priced in"
    food_items ||--o| recipes : "is defined by"
    recipes ||--|{ recipe_ingredients : "lists"
    food_items ||--o{ recipe_ingredients : "is ingredient in"

    diet_plans ||--|{ diet_meals : "contains"
    diet_meals ||--|{ diet_meal_items : "contains"
    food_items ||--o{ diet_meal_items : "portioned as"
    food_items ||--o{ food_diary : "logged as"

    workout_plans ||--|{ workout_plan_days : "schedules"
    workout_plan_days ||--|{ workout_plan_exercises : "prescribes"
    exercises ||--o{ workout_plan_exercises : "used in"
    exercises ||--o{ exercise_equipment : "needs"
    workout_plans |o--o{ workout_sessions : "tracked by"
    workout_plan_days |o--o{ workout_sessions : "completed as"

    diet_plans |o--o{ grocery_lists : "generates"
    grocery_lists ||--|{ grocery_items : "contains"
    food_items |o--o{ grocery_items : "bought as"
    food_categories |o--o{ grocery_items : "categorises"

    users {
        int id PK
        string email UK "lower-case; NULL for guests"
        string password_hash "Argon2id; NULL for guests"
        bool is_guest
        int token_version "JWT revocation"
    }
    user_profiles {
        int user_id PK, FK
        int age "13-100"
        string gender
        decimal height_cm
        decimal current_weight_kg
        decimal target_weight_kg
        string fitness_goal
        string diet_preference
        decimal daily_budget_inr
        int meals_per_day "3-5"
    }
    food_items {
        int id PK
        string slug UK
        string name
        int category_id FK
        int owner_id FK "NULL = system food"
        string kind "base | custom | recipe"
        string diet_class
        string meal_role
        decimal kcal_per_100g
        decimal protein_per_100g
        decimal price_inr "estimate"
        string source
        string source_ref "IFCT code or USDA NDB"
        bool is_common
        bool is_active
    }
    recipes {
        int id PK
        int food_item_id FK, UK
        decimal total_yield_g
    }
    diet_plans {
        int id PK
        int user_id FK
        string status "draft | saved"
        bool is_active "max 1 per user"
        decimal target_kcal
        decimal target_fibre_g
        decimal daily_budget_inr
        int generation_seed
    }
    food_diary {
        int id PK
        int user_id FK
        date entry_date
        string meal_type
        int food_item_id FK
        decimal quantity_g
        decimal kcal "snapshot"
    }
    workout_plans {
        int id PK
        int user_id FK
        string split_type
        bool is_active "max 1 per user"
    }
    exercises {
        int id PK
        string name UK
        string primary_muscle
        string equipment
    }
    progress_records {
        int id PK
        int user_id FK
        date recorded_on "UK with user_id"
        decimal weight_kg
    }
    grocery_lists {
        int id PK
        int user_id FK
        int diet_plan_id FK
        date week_start
    }
    chat_history {
        int id PK
        int user_id FK
        string role
        text content
    }
```

## 2. Relationship summary

| Relationship | Cardinality | On delete |
|---|---|---|
| users → user_profiles | 1 : 0..1 (shared primary key) | CASCADE |
| users → every user-owned table | 1 : N | CASCADE |
| food_categories → food_items | 1 : N | NO ACTION (a category in use cannot be deleted) |
| food_items → food_allergens | 1 : N | CASCADE |
| food_items → recipes | 1 : 0..1 (a recipe defines one food item) | CASCADE |
| recipes → recipe_ingredients → food_items | M : N through recipe_ingredients | CASCADE / NO ACTION |
| diet_plans → diet_meals → diet_meal_items → food_items | 1 : N : N, then N : 1 | CASCADE / NO ACTION |
| workout_plans → workout_plan_days → workout_plan_exercises → exercises | 1 : N : N, then N : 1 | CASCADE / NO ACTION |
| workout_plans / workout_plan_days → workout_sessions | 1 : N, optional | SET NULL (history survives plan deletion) |
| diet_plans → grocery_lists | 1 : N, optional | SET NULL |
| grocery_lists → grocery_items | 1 : N | CASCADE |
| food_items / food_categories → grocery_items | 1 : N, optional | SET NULL |

References to `food_items` from plans, recipes and the diary use **NO ACTION** rather than RESTRICT. PostgreSQL checks NO ACTION at the end of the statement, so deleting a user (which cascades to their custom foods *and* to the diary entries that use them) succeeds in one statement. A food that another row still uses cannot be deleted; custom foods are therefore soft-deleted with `is_active = false`.

## 3. Tables

Every table has an integer primary key unless noted. Every `user_id` column is `NOT NULL REFERENCES users(id) ON DELETE CASCADE`. `created_at` / `updated_at` are `timestamptz` with database defaults.

### Identity and profile

| Table | Purpose | Keys and constraints |
|---|---|---|
| **users** | Accounts, registered or guest | `email` unique index (guests' NULL emails do not collide); CHECK `email = lower(email)`; CHECK `guest_credentials`: a guest has neither email nor password hash, a registered account has both; `token_version` default 0. Guest rows, and through `ON DELETE CASCADE` all their data, are deleted after `GUEST_ACCOUNT_DAYS` |
| **user_profiles** | Onboarding data (1:1) | PK = FK `user_id`; CHECKs: age 13–100, height 100–250 cm, weights 25–300 kg, body fat 3–70 % or NULL, workout days 0–7, budget > 0, meals 3–5; enum CHECKs on gender, activity, goal and diet |
| ➕ **user_allergies** | Allergens to avoid | PK (`user_id`, `allergen`); allergen CHECK against a fixed list |
| ➕ **user_food_preferences** | Preferred and disliked foods | PK (`user_id`, `food_item_id`); index on `food_item_id`; `preference` ∈ {preferred, disliked} |

### Food

| Table | Purpose | Keys and constraints |
|---|---|---|
| **food_categories** | Grains, pulses, dairy, … | `name` and `slug` unique |
| **food_items** | Composition per 100 g, serving size, price estimate, portion limits, `source` and `source_ref`, a `notes` caveat shown with the food, `is_common` (everyday foods listed first) | `slug` unique; partial unique index `uq_food_items_owner_name_active` on (`owner_id`, `lower(name)`) where `is_active`, so a user cannot have two active foods with the same name in any letter case and a deleted food frees its name; indexes on `name`, `category_id`, `owner_id`; CHECKs: kcal 0–900, macros ≥ 0, protein + carbs + fat ≤ 101 g, serving > 0, price and quantity both set or both NULL, portion min ≤ max, `base` ⇒ no owner, `custom` ⇒ owner |
| ➕ **food_allergens** | Allergens in a food | PK (`food_item_id`, `allergen`); index on `allergen` |
| ➕ **user_food_prices** | A user's own price for a system food, used instead of the estimate in every cost they see (dishes are priced by their ingredients) | PK (`user_id`, `food_item_id`); price ≥ 0, quantity > 0 |
| **recipes** | Yield and instructions of a dish | `food_item_id` unique (1:1 with its food item); yield > 0; servings ≥ 1 |
| **recipe_ingredients** | Ingredient lines | UNIQUE (`recipe_id`, `food_item_id`); quantity > 0 |

### Diet and diary

| Table | Purpose | Keys and constraints |
|---|---|---|
| **diet_plans** | One generated day plan with a snapshot of its targets (calories, macros, fibre, budget, diet, goal) and the generator's seed; `status` draft or saved | Index (`user_id`, `created_at`); **partial unique index** on `user_id` WHERE `is_active`; target and budget CHECKs |
| **diet_meals** | One meal per slot, with its share of the calories and the meal template it came from (`template_key`) | UNIQUE (`diet_plan_id`, `meal_type`) |
| ➕ **diet_meal_items** | Food + grams in a meal | Index on `diet_meal_id`, `food_item_id`; 0 < quantity ≤ 2,000 g |
| **food_diary** | Logged food with a nutrient snapshot | Index (`user_id`, `entry_date`); 0 < quantity ≤ 5,000 g; nutrients ≥ 0. `entry_date` is the user's local date. The API keeps 100 entries a day and 20,000 per user |

### Training and progress

| Table | Purpose | Keys and constraints |
|---|---|---|
| **exercises** | Exercise library (96 exercises, seeded) | `slug` and `name` unique; index on `primary_muscle`; `equipment` is the main piece for grouping; `is_timed`, `is_unilateral` (reps for each side), `is_regression` (an easier version, such as knee push-ups) |
| ➕ **exercise_equipment** | Everything an exercise needs (dumbbells and a bench for a dumbbell bench press) | PK (`exercise_id`, `equipment`); none for bodyweight exercises. The generator keeps exercises whose needs are all in the user's equipment |
| **workout_plans** | Generated programme | **Partial unique index** on `user_id` WHERE `is_active`; days 1–7; duration 15–180 min; `equipment` and `notes` (what the generator left out, and why) JSON snapshots. A new plan replaces the old one (D86) |
| ➕ **workout_plan_days** | Day N of a plan | UNIQUE (`workout_plan_id`, `day_number`); day 1–7 |
| ➕ **workout_plan_exercises** | Sets, reps and rest for an exercise on a day | sets 1–10; 1 ≤ reps_min ≤ reps_max ≤ 300; rest 0–600 s |
| **workout_sessions** | Completed workouts | Index (`user_id`, `session_date`); UNIQUE (`user_id`, `plan_day_id`, `session_date`) prevents double completion |
| **progress_records** | Weight and measurements | UNIQUE (`user_id`, `recorded_on`): one check-in per day; range CHECKs on every measurement. The newest record's weight is copied to `user_profiles.current_weight_kg` (D77) |

### Grocery and assistant

| Table | Purpose | Keys and constraints |
|---|---|---|
| **grocery_lists** | Weekly list | Index (`user_id`, `week_start`); budget ≥ 0 (the daily budget × 7 when made). One list per week; the 12 latest weeks are kept (D96) |
| **grocery_items** | Line items, generated or custom | Index on `grocery_list_id`, `food_item_id`; quantity > 0; cost ≥ 0 or NULL. `estimated_cost_inr` is the user's own cost for items they added; foods are priced when the list is read (D95) |
| **rate_limit_events** | Counted actions (sign-ins, new guests, plans generated) when limits are shared by many copies of the API (Vercel) | Index (`key`, `created_at`) and on `created_at`; rows older than a day are deleted by the daily clean-up (D109) |
| **chat_history** | Assistant messages; also used to count requests for rate limits | Index (`user_id`, `created_at`). A question and its answer are saved together; deleting the conversation empties their text, and the empty questions stay a day so they still count (D103); 200 messages are kept per user |

## 4. Design decisions

**Normalisation.** The schema is in third normal form, with two deliberate exceptions, both documented in the models:

1. `food_diary` stores a nutrient snapshot. It records what was eaten on that date, which must not change if a custom food is edited later.
2. `workout_plans.equipment` is a JSON snapshot of the generator's input. It is never filtered or joined on.

Multi-valued attributes that *are* queried (allergies, food likes and dislikes) use association tables.

**Enumerations** are `VARCHAR(32)` with a named CHECK constraint, not native PostgreSQL enums, so adding a value is an ordinary migration.

**Naming convention.** Indexes and constraints get deterministic names (`ix_…`, `uq_…`, `ck_<table>_<rule>`, `fk_…`, `pk_…`), so later migrations can refer to them.

**Numbers.** Measurements and money are `NUMERIC` (exact storage and rounding) and are read into Python as floats for calculation. Nutrients are always per 100 g; quantities are always grams.

**Diet class.** Each food stores the most restrictive diet that permits it. With the order vegan (0) < vegetarian (1) < eggetarian (2) < non-vegetarian (3), a food is allowed when its rank is less than or equal to the user's.

**Food catalog.** System foods are loaded by `python -m app.database.seed_foods` from CSV extracts of IFCT 2017 and USDA SR28 committed in `backend/app/data/foods/` (`SOURCES.md` there gives the citations, licences, conversion rules and exclusions). The seed matches rows by `slug`, so it can run on every start: it applies changes, deactivates system foods that leave the catalog (they stay for history) and recomputes users' recipes that use a changed food. A recipe is a `food_items` row with `kind = 'recipe'` whose per-100 g values are computed from its ingredients and stored, so search and the calculator read one row.

**Exercise library.** Exercises are loaded by `python -m app.database.seed_exercises` from `backend/app/data/exercises.py`, also on every container start. It matches rows by `slug`, applies changes and deactivates exercises that leave the library, because plans may still refer to them.

## 5. Data isolation

- Every user-owned row carries `user_id`, or belongs to a parent that does (for example, `diet_meal_items` → `diet_meals` → `diet_plans.user_id`).
- Services always filter by the authenticated user's id, and a record owned by someone else returns 404.
- System foods (`owner_id IS NULL`) are readable by everyone. Custom foods and recipes are visible only to their owner.
- Deleting an account removes all of the user's private data in one statement through `ON DELETE CASCADE`. A schema test covers this.

## 6. Migrations

```bash
cd backend
alembic revision --autogenerate -m "describe the change"   # always review the generated file
alembic upgrade head
alembic downgrade -1
alembic check        # fails if the models and the database have drifted apart
```
