# FitPlanner: Project Requirements

This is the original project brief, kept verbatim as the source of truth for scope. Design decisions that refine it are recorded in [ROADMAP.md](ROADMAP.md) (decision log), [ARCHITECTURE.md](ARCHITECTURE.md) and [DATABASE.md](DATABASE.md).

---

# PROJECT: FITPLANNER
## AI-Powered Personal Fitness, Nutrition & Budget Planning Platform

Act as a senior full-stack software engineer, software architect, UI/UX designer, database engineer and AI integration specialist.

Your task is to design and develop a complete, modern, responsive and functional web application called **FitPlanner**.

This is an MCA-level software development project. It should demonstrate proper software engineering, database management, backend development, API integration, data processing and intelligent features.

Do not create just a static landing page or frontend prototype. Build a real, working full-stack application with functional features.

---

# 1. PROJECT OVERVIEW

FitPlanner is an AI-powered personal fitness and nutrition planning platform.

Its purpose is to help users achieve their fitness goals through personalized diet plans, calorie tracking, nutritional analysis, budget-based food recommendations, workout planning and progress monitoring.

The application should collect a user's physical parameters, fitness goals, food preferences, dietary restrictions and daily food budget.

Based on this information, it should generate a personalized and affordable nutrition plan.

The application should also include an independent food calorie calculator that allows users to search for foods, enter quantities and calculate their nutritional values.

Primary target audience:
- Students
- Gym beginners
- People trying to gain weight
- People trying to lose weight
- People trying to maintain their weight
- Budget-conscious fitness enthusiasts

The application should initially focus on Indian food habits and Indian Rupees (₹).

# 2. TECHNOLOGY STACK

Use the following technology stack:

Frontend:
- React.js
- TypeScript
- Tailwind CSS
- React Router
- Recharts for charts
- Lucide React for icons

Backend:
- Python
- FastAPI
- Pydantic
- SQLAlchemy

Database:
- PostgreSQL

Authentication:
- JWT-based authentication
- Secure password hashing
- Protected routes

AI integration:
- OpenAI-compatible API
- Environment-based API configuration
- Support configurable model names and API base URLs

Additional:
- REST APIs
- Git
- Docker where appropriate

Keep the frontend, backend and database architecture modular and maintainable.

# 3. UI/UX DESIGN REQUIREMENTS

Create a premium-quality fitness SaaS dashboard.

Design direction:
- Modern, minimal and professional.
- Dark and light themes.
- Green as the primary accent colour.
- Clean typography.
- Rounded cards.
- Subtle shadows and transitions.
- Responsive layout for desktop, tablet and mobile.
- Consistent spacing and visual hierarchy.

The interface should feel like a polished commercial fitness application, not a typical college project.

Create a sidebar navigation containing:

1. Dashboard
2. My Profile
3. Diet Planner
4. Calorie Calculator
5. Food Diary
6. Workout Planner
7. Progress Tracker
8. Grocery Planner
9. AI Fitness Assistant
10. Settings

Create reusable components instead of repeating UI code.

# 4. USER AUTHENTICATION AND PROFILE

Implement:

- User registration
- Login
- Logout
- Password hashing
- JWT authentication
- User profile management

During onboarding, collect:

Physical information:
- Age
- Gender
- Height (cm)
- Current weight (kg)
- Target weight (kg)
- Optional body-fat percentage

Lifestyle:
- Activity level
- Daily activity
- Workout frequency
- Workout experience

Fitness goal:
- Weight gain
- Weight loss
- Muscle building
- Weight maintenance
- General fitness

Dietary preferences:
- Vegetarian
- Eggetarian
- Non-vegetarian
- Vegan

Additional preferences:
- Daily food budget (₹)
- Number of meals per day
- Food allergies
- Foods the user dislikes
- Preferred Indian food options

Allow users to update their profile later.

# 5. BODY ANALYSIS AND CALCULATOR ENGINE

Develop a proper calculation engine.

Calculate:

A. BMI:
BMI = Weight (kg) / Height (m)²

B. BMR:
Use an established equation such as Mifflin-St Jeor, with the appropriate sex-specific equation.

C. TDEE:
TDEE = BMR × Activity Factor

D. Daily calorie target:
Adjust the estimated maintenance calories based on the selected fitness goal.

E. Macronutrient distribution:
Calculate daily targets for:
- Protein
- Carbohydrates
- Fats

Display all calculations with explanations.

Important:
- Do not use arbitrary calorie targets.
- Clearly identify estimates.
- Avoid aggressive weight changes.
- Include appropriate warnings for minors, pregnancy, medical conditions and users with special dietary needs.
- Do not present BMI as a complete assessment of health.

# 6. PERSONALIZED DIET PLANNER

This is the core feature of FitPlanner.

Generate a personalized daily diet plan using:

- User's body parameters
- Daily calorie target
- Protein target
- Fitness goal
- Food preference
- Daily budget
- Number of meals
- Food allergies
- Dietary restrictions

Divide the diet into:

1. Breakfast
2. Mid-morning snack
3. Lunch
4. Evening snack
5. Dinner

For each meal display:
- Food name
- Quantity in grams
- Calories
- Protein
- Carbohydrates
- Fat
- Estimated cost in INR

Calculate total daily nutrition and estimated cost.

Provide options to:
- Generate a new diet plan
- Replace an individual meal
- Replace a specific food item
- Adjust meal quantities
- Save a diet plan
- View previous diet plans

# 7. BUDGET-BASED FOOD OPTIMIZATION

This is one of the most important differentiating features.

The application should generate affordable diet plans according to the user's daily budget.

Example:

A user enters:
- Daily budget: ₹150
- Goal: Weight gain
- Preference: Vegetarian
- Protein target: 100g

The system should recommend affordable Indian foods such as:
- Soya chunks
- Milk
- Curd
- Paneer
- Lentils
- Chickpeas
- Peanuts
- Rice
- Roti
- Seasonal fruits

Implement meal replacement suggestions.

Example:

If paneer is expensive, suggest soya chunks or another suitable alternative.

When replacing food:
- Respect dietary restrictions.
- Consider protein and calorie differences.
- Recalculate the meal's nutrition.
- Recalculate the total daily cost.

Allow the user to compare different meal options.

Food prices must be configurable and should be treated as estimates, since prices vary by location and time.

Do not invent live market prices.

# 8. FOOD CALORIE AND NUTRITION CALCULATOR

Build a dedicated calorie calculator.

Users should be able to:

- Search food by name.
- Select a food item.
- Enter quantity in grams.
- Calculate calories.
- View protein.
- View carbohydrates.
- View fats.
- View fibre and other available nutrients.

Support common Indian foods.

Include:
- Raw foods
- Cooked foods
- Packaged foods where data is available
- Common fruits
- Vegetables
- Dairy products
- Grains
- Pulses
- Nuts
- Eggs
- Meat

Use a structured food database.

Each food record should contain:
- Food ID
- Food name
- Category
- Serving unit
- Calories per 100g
- Protein per 100g
- Carbohydrates per 100g
- Fat per 100g
- Fibre per 100g
- Estimated cost per serving or unit
- Data source

Nutrition should be calculated mathematically using the selected food's verified composition data.

Do not ask an LLM to invent nutritional values.

Allow users to create custom food items and recipes.

# 9. DAILY FOOD DIARY

Create a food tracking system.

Users should be able to add foods to:

- Breakfast
- Lunch
- Evening snacks
- Dinner

Display:

- Calories consumed
- Daily calorie target
- Remaining calories
- Protein consumed
- Carbohydrates consumed
- Fat consumed

Show progress bars and nutrition charts.

Allow users to edit and delete food entries.

Maintain historical food diary records by date.

# 10. WORKOUT PLANNER

Generate workout plans based on:

- Fitness goal
- Training experience
- Available equipment
- Training days per week
- Preferred workout duration

Support:
- Push/Pull/Legs
- Upper/Lower
- Full body
- Beginner workout routines

For each exercise display:
- Exercise name
- Target muscle
- Sets
- Repetitions
- Rest duration
- Instructions

Allow users to mark workouts as completed.

Include a basic exercise library.

Avoid presenting the generated workout as medical or rehabilitation advice.

# 11. PROGRESS TRACKER

Build a progress monitoring dashboard.

Allow users to record:

- Body weight
- Waist measurement
- Chest measurement
- Arm measurement
- Hip measurement
- Optional body-fat percentage

Display:
- Weight progress chart
- Measurement history
- Goal completion percentage
- Weekly and monthly summaries

Allow users to compare progress over time.

Use Recharts for visualizations.

# 12. GROCERY PLANNER

Generate a weekly grocery list based on the selected diet plan.

Include:
- Food item
- Required quantity
- Estimated cost
- Category

Calculate:
- Total estimated grocery cost
- Weekly food budget
- Remaining budget

Allow users to:
- Mark items as purchased.
- Edit quantities.
- Add custom grocery items.
- Remove items.

# 13. AI FITNESS ASSISTANT

Integrate an AI-powered assistant.

Example questions users might ask:

- How can I complete my protein target within ₹100?
- Suggest an alternative to paneer.
- Why am I not gaining weight?
- How much protein do I need daily?
- Suggest a vegetarian high-protein breakfast.
- Help me understand my calorie requirements.

The assistant should use the user's profile and available food database as context when appropriate.

Use an OpenAI-compatible API.

Requirements:
- Keep API keys exclusively on the backend.
- Use environment variables.
- Never expose API keys in frontend code.
- Handle API failures gracefully.
- Add request limits and appropriate error handling.

The AI should provide educational fitness and nutrition guidance, not medical diagnosis or treatment.

# 14. DATABASE DESIGN

Design a normalized PostgreSQL database.

Create suitable tables for:

- users
- user_profiles
- food_items
- food_categories
- recipes
- recipe_ingredients
- diet_plans
- diet_meals
- food_diary
- workout_plans
- exercises
- workout_sessions
- progress_records
- grocery_lists
- grocery_items
- chat_history

Define:
- Primary keys
- Foreign keys
- Relationships
- Constraints
- Appropriate indexes

Use database migrations.

Ensure that users can access only their own private records.

# 15. API DEVELOPMENT

Create REST APIs for:

Authentication:
- POST /auth/register
- POST /auth/login
- GET /auth/me

Profile:
- GET /profile
- PUT /profile

Body analysis:
- POST /calculator/body-analysis

Food:
- GET /foods
- GET /foods/{id}
- POST /foods/custom
- POST /calculator/food

Diet:
- POST /diet/generate
- GET /diet/history
- PUT /diet/{id}
- POST /diet/{id}/replace-meal

Food diary:
- GET /diary
- POST /diary
- DELETE /diary/{id}

Workout:
- POST /workouts/generate
- GET /workouts
- POST /workouts/complete

Progress:
- POST /progress
- GET /progress/history

Grocery:
- POST /grocery/generate
- GET /grocery
- PUT /grocery/{id}

AI:
- POST /assistant/chat

Use proper HTTP status codes, validation, error messages and API documentation.

# 16. SECURITY AND RELIABILITY

Implement:
- Secure password hashing
- JWT validation
- Input validation
- SQL injection protection
- Environment-based configuration
- CORS configuration
- Proper exception handling
- User data isolation
- Secure handling of API keys

Do not store sensitive information unnecessarily.

# 17. DEVELOPMENT REQUIREMENTS

Follow these development rules:

1. Build actual working functionality, not placeholder buttons.
2. Do not hardcode user-specific dashboard values.
3. Use a real database.
4. Use reusable React components.
5. Separate business logic from API routes.
6. Keep the code modular and readable.
7. Use TypeScript types.
8. Add loading, success and error states.
9. Validate forms.
10. Ensure responsive design.
11. Add sample seed data for demonstration.
12. Include proper documentation.
13. Add unit tests for important calculations.
14. Include setup instructions and an example environment file.

# 18. PROJECT STRUCTURE

Organize the application into separate frontend and backend directories.

Suggested structure:

```
fitplanner/
  frontend/
    src/
      components/
      pages/
      layouts/
      hooks/
      services/
      types/
      context/
  backend/
    app/
      api/
      models/
      schemas/
      services/
      calculators/
      database/
      core/
      tests/
    alembic/
  docs/
  docker-compose.yml
  README.md
  .gitignore
```

You may improve this structure if necessary.

# 19. IMPLEMENTATION STRATEGY

Do not attempt to generate the entire application in one response.

Work in phases.

Phase 1: Project setup and architecture.
Phase 2: UI design and frontend.
Phase 3: Authentication and user profiles.
Phase 4: Body calculation engine.
Phase 5: Food database and calorie calculator.
Phase 6: Personalized diet generation.
Phase 7: Budget optimizer and meal replacement.
Phase 8: Food diary and progress tracking.
Phase 9: Workout planner and grocery planner.
Phase 10: AI assistant.
Phase 11: Testing, security and deployment.

After each phase:
- Explain what was implemented.
- List the files created or modified.
- Run relevant tests.
- Fix errors before moving forward.
- Maintain a record of completed and pending features.

# 20. FIRST TASK: START THE PROJECT

Before writing large amounts of code:

1. Analyse the complete requirements.
2. Propose the application architecture.
3. Explain the database relationships.
4. Identify dependencies.
5. Create a development roadmap.
6. Identify potential technical challenges.

Then start implementing Phase 1.

If you have access to a terminal and filesystem, create the actual project files and verify that the application runs.

Do not stop after providing explanations or code snippets.

Ask me questions only when a decision genuinely blocks implementation. Otherwise, make sensible engineering decisions and continue.

The final result must be a polished, functional and demonstrable MCA-level project.

**Project name: FitPlanner**
**Tagline: Smart Fitness. Smarter Nutrition. Affordable Living.**
