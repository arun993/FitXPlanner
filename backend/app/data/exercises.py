"""The exercise library, seeded into `exercises` and `exercise_equipment`.

Each exercise lists everything it needs (bodyweight exercises need nothing), the movement
it trains, its main muscle, and how hard it is to learn. Instructions are general
technique cues for healthy adults, not medical or rehabilitation advice.

Changing this file and running `python -m app.database.seed_exercises` updates the
database; exercises removed from here are deactivated, never deleted, because plans and
completed workouts may still refer to them.
"""

from dataclasses import dataclass

from app.core.enums import Equipment, ExperienceLevel, MovementPattern, MuscleGroup

B = ExperienceLevel.BEGINNER
I = ExperienceLevel.INTERMEDIATE  # noqa: E741
A = ExperienceLevel.ADVANCED

P = MovementPattern
M = MuscleGroup
Q = Equipment


@dataclass(frozen=True)
class ExerciseSpec:
    slug: str
    name: str
    primary: MuscleGroup
    secondary: str | None
    pattern: MovementPattern
    difficulty: ExperienceLevel
    needs: frozenset[Equipment]
    steps: tuple[str, ...]
    tip: str | None = None
    compound: bool = False
    timed: bool = False
    # Reps (or seconds) are for each side: one-arm rows, lunges, side planks.
    unilateral: bool = False
    # An easier version for building up to another exercise (knee push-ups, assisted
    # pull-ups). Plans give it to experienced lifters only when nothing else fits.
    regression: bool = False

    @property
    def equipment(self) -> Equipment:
        """The main piece, for grouping the library."""
        for piece in MAIN_EQUIPMENT_ORDER:
            if piece in self.needs:
                return piece
        return Equipment.BODYWEIGHT


# A bench is support; the weight is the main piece.
MAIN_EQUIPMENT_ORDER = (
    Q.BARBELL,
    Q.DUMBBELL,
    Q.KETTLEBELL,
    Q.CABLE,
    Q.MACHINE,
    Q.RESISTANCE_BAND,
    Q.PULL_UP_BAR,
    Q.BENCH,
)


def ex(
    slug: str,
    name: str,
    primary: MuscleGroup,
    secondary: str | None,
    pattern: MovementPattern,
    difficulty: ExperienceLevel,
    needs: tuple[Equipment, ...],
    steps: tuple[str, ...],
    tip: str | None = None,
    **flags: bool,
) -> ExerciseSpec:
    return ExerciseSpec(
        slug, name, primary, secondary, pattern, difficulty, frozenset(needs), steps, tip, **flags
    )


# fmt: off
EXERCISES: tuple[ExerciseSpec, ...] = (
    # --- Horizontal push: chest ------------------------------------------------------------
    ex(
        "incline-push-up", "Incline push-up", M.CHEST, "triceps, front shoulders",
        P.HORIZONTAL_PUSH, B, (),
        (
            "Place your hands on a sturdy raised surface such as a step, bench or worktop.",
            "Step your feet back until your body is straight from head to heels.",
            "Lower your chest to the edge, then push back up.",
        ),
        "The higher the surface, the easier the push-up. Lower it as you get stronger.",
        compound=True,
        regression=True,
    ),
    ex(
        "knee-push-up", "Knee push-up", M.CHEST, "triceps, front shoulders",
        P.HORIZONTAL_PUSH, B, (),
        (
            "Kneel and place your hands on the floor a little wider than your shoulders.",
            "Walk your knees back until your body is straight from knees to head.",
            "Bend your elbows to lower your chest towards the floor, elbows angled back.",
            "Push the floor away until your arms are straight.",
        ),
        "Keep your hips in line with your back; do not let them sag.",
        compound=True,
        regression=True,
    ),
    ex(
        "push-up", "Push-up", M.CHEST, "triceps, front shoulders, core",
        P.HORIZONTAL_PUSH, B, (),
        (
            "Start in a high plank: hands under your shoulders, body straight, feet together.",
            "Bend your elbows to lower your chest to just above the floor.",
            "Push the floor away until your arms are straight.",
        ),
        "Squeeze your glutes and brace your stomach so your body moves as one piece.",
        compound=True,
    ),
    ex(
        "decline-push-up", "Decline push-up", M.CHEST, "front shoulders, triceps",
        P.HORIZONTAL_PUSH, I, (),
        (
            "Put your feet on a sturdy step or bench and your hands on the floor.",
            "Keep your body straight from head to heels.",
            "Lower your chest towards the floor, then push back up.",
        ),
        "Raising your feet moves more of the work to the upper chest and shoulders.",
        compound=True,
    ),
    ex(
        "close-grip-push-up", "Close-grip push-up", M.TRICEPS, "chest, front shoulders",
        P.HORIZONTAL_PUSH, I, (),
        (
            "Start in a high plank with your hands under your shoulders or slightly closer.",
            "Lower your chest, keeping your elbows close to your sides.",
            "Push back up until your arms are straight.",
        ),
        "Do them from your knees until full ones feel steady.",
        compound=True,
    ),
    ex(
        "dumbbell-floor-press", "Dumbbell floor press", M.CHEST, "triceps, front shoulders",
        P.HORIZONTAL_PUSH, B, (Q.DUMBBELL,),
        (
            "Lie on your back with knees bent, a dumbbell in each hand above your chest.",
            "Lower the dumbbells until your upper arms touch the floor.",
            "Press them back up until your arms are straight.",
        ),
        "The floor stops your elbows, which makes this a safe press without a bench.",
        compound=True,
    ),
    ex(
        "dumbbell-bench-press", "Dumbbell bench press", M.CHEST, "triceps, front shoulders",
        P.HORIZONTAL_PUSH, B, (Q.DUMBBELL, Q.BENCH),
        (
            "Lie on a flat bench, feet on the floor, a dumbbell in each hand at chest level.",
            "Press the dumbbells up until your arms are straight above your chest.",
            "Lower them slowly to the sides of your chest.",
        ),
        "Keep your shoulder blades pulled back and down against the bench.",
        compound=True,
    ),
    ex(
        "incline-dumbbell-press", "Incline dumbbell press", M.CHEST, "front shoulders, triceps",
        P.HORIZONTAL_PUSH, I, (Q.DUMBBELL, Q.BENCH),
        (
            "Set a bench to a low incline (about 30°) and sit back with a dumbbell in each hand.",
            "Press the dumbbells up over your upper chest.",
            "Lower them slowly to the sides of your upper chest.",
        ),
        compound=True,
    ),
    ex(
        "barbell-bench-press", "Barbell bench press", M.CHEST, "triceps, front shoulders",
        P.HORIZONTAL_PUSH, I, (Q.BARBELL, Q.BENCH),
        (
            "Lie on the bench with your eyes under the bar and your feet flat on the floor.",
            "Grip the bar a little wider than your shoulders and lift it off the rack.",
            "Lower it to your lower chest, then press it back up over your shoulders.",
        ),
        "Use a spotter or safety bars whenever the weight is heavy.",
        compound=True,
    ),
    ex(
        "machine-chest-press", "Machine chest press", M.CHEST, "triceps, front shoulders",
        P.HORIZONTAL_PUSH, B, (Q.MACHINE,),
        (
            "Set the seat so the handles are level with the middle of your chest.",
            "Press the handles forward until your arms are almost straight.",
            "Let them come back slowly until you feel a light stretch in your chest.",
        ),
        compound=True,
    ),
    ex(
        "band-chest-press", "Resistance band chest press", M.CHEST, "triceps, front shoulders",
        P.HORIZONTAL_PUSH, B, (Q.RESISTANCE_BAND,),
        (
            "Anchor the band behind you at chest height and hold one end in each hand.",
            "Step forward until the band is tight, elbows bent at your sides.",
            "Press your hands forward until your arms are straight, then return slowly.",
        ),
        compound=True,
    ),
    # --- Vertical push: shoulders ----------------------------------------------------------
    ex(
        "pike-push-up", "Pike push-up", M.SHOULDERS, "triceps, upper chest",
        P.VERTICAL_PUSH, I, (),
        (
            "Start in a push-up position, then walk your feet in and lift your hips high.",
            "Bend your elbows to lower the top of your head towards the floor.",
            "Push back up until your arms are straight.",
        ),
        "The higher your hips, the more the shoulders work.",
        compound=True,
    ),
    ex(
        "dumbbell-shoulder-press", "Dumbbell shoulder press", M.SHOULDERS, "triceps",
        P.VERTICAL_PUSH, B, (Q.DUMBBELL,),
        (
            "Sit or stand tall with a dumbbell in each hand at shoulder height.",
            "Press the dumbbells overhead until your arms are straight.",
            "Lower them slowly back to your shoulders.",
        ),
        "Brace your stomach so your lower back does not arch.",
        compound=True,
    ),
    ex(
        "barbell-overhead-press", "Barbell overhead press", M.SHOULDERS, "triceps, upper back",
        P.VERTICAL_PUSH, I, (Q.BARBELL,),
        (
            "Stand with the bar on your front shoulders, hands just wider than shoulder width.",
            "Press the bar straight up, moving your head back slightly to let it pass.",
            "Finish with the bar over the middle of your feet, then lower it to your shoulders.",
        ),
        "Squeeze your glutes to keep your lower back from arching.",
        compound=True,
    ),
    ex(
        "machine-shoulder-press", "Machine shoulder press", M.SHOULDERS, "triceps",
        P.VERTICAL_PUSH, B, (Q.MACHINE,),
        (
            "Set the seat so the handles start at shoulder height.",
            "Press the handles up until your arms are almost straight.",
            "Lower them slowly back to shoulder height.",
        ),
        compound=True,
    ),
    ex(
        "band-overhead-press", "Resistance band overhead press", M.SHOULDERS, "triceps",
        P.VERTICAL_PUSH, B, (Q.RESISTANCE_BAND,),
        (
            "Stand on the middle of the band and hold the ends at shoulder height.",
            "Press your hands overhead until your arms are straight.",
            "Lower them slowly back to your shoulders.",
        ),
        compound=True,
    ),
    ex(
        "kettlebell-overhead-press", "Kettlebell overhead press", M.SHOULDERS, "triceps, core",
        P.VERTICAL_PUSH, I, (Q.KETTLEBELL,),
        (
            "Hold the kettlebell at your shoulder, the bell resting on your forearm.",
            "Press it straight overhead until your arm is straight.",
            "Lower it slowly back to your shoulder.",
        ),
        "Reps are for each arm.",
        compound=True,
        unilateral=True,
    ),
    # --- Horizontal pull: back -------------------------------------------------------------
    ex(
        "prone-y-t-raise", "Prone Y-T raise", M.BACK, "rear shoulders",
        P.HORIZONTAL_PULL, B, (),
        (
            "Lie face down with your arms overhead in a Y shape, thumbs pointing up.",
            "Lift your arms a few centimetres off the floor and hold for a second.",
            "Lower them, move them out to a T shape, and lift again. That is one rep.",
        ),
        "Keep your neck long and look at the floor.",
    ),
    ex(
        "one-arm-dumbbell-row", "One-arm dumbbell row", M.BACK, "biceps, rear shoulders",
        P.HORIZONTAL_PULL, B, (Q.DUMBBELL,),
        (
            "Put one hand and knee on a bench or chair, or lean forward, a hand on your knee.",
            "Hold a dumbbell in the other hand with your arm straight down.",
            "Pull the dumbbell to your hip, then lower it slowly.",
        ),
        "Reps are for each arm. Keep your back flat throughout.",
        compound=True,
        unilateral=True,
    ),
    ex(
        "chest-supported-dumbbell-row", "Chest-supported dumbbell row", M.BACK,
        "biceps, rear shoulders", P.HORIZONTAL_PULL, B, (Q.DUMBBELL, Q.BENCH),
        (
            "Lie face down on a bench set to a low incline, a dumbbell in each hand.",
            "Pull the dumbbells up towards your lower ribs, squeezing your shoulder blades.",
            "Lower them slowly until your arms are straight.",
        ),
        "The bench supports your back, so you can focus on the pull.",
        compound=True,
    ),
    ex(
        "barbell-bent-over-row", "Barbell bent-over row", M.BACK, "biceps, rear shoulders",
        P.HORIZONTAL_PULL, I, (Q.BARBELL,),
        (
            "Hold the bar with hands shoulder-width apart and hinge forward with a flat back.",
            "Pull the bar to your lower ribs.",
            "Lower it slowly until your arms are straight.",
        ),
        "If your lower back rounds, use a lighter weight or a supported row instead.",
        compound=True,
    ),
    ex(
        "seated-cable-row", "Seated cable row", M.BACK, "biceps, rear shoulders",
        P.HORIZONTAL_PULL, B, (Q.CABLE,),
        (
            "Sit with your feet on the platform, knees slightly bent, holding the handle.",
            "Sit tall and pull the handle to your stomach.",
            "Let your arms straighten slowly without rounding forward.",
        ),
        compound=True,
    ),
    ex(
        "machine-row", "Machine row", M.BACK, "biceps, rear shoulders",
        P.HORIZONTAL_PULL, B, (Q.MACHINE,),
        (
            "Set the seat so the handles are at chest height and rest your chest on the pad.",
            "Pull the handles towards you, squeezing your shoulder blades together.",
            "Return slowly until your arms are straight.",
        ),
        compound=True,
    ),
    ex(
        "band-row", "Resistance band row", M.BACK, "biceps, rear shoulders",
        P.HORIZONTAL_PULL, B, (Q.RESISTANCE_BAND,),
        (
            "Anchor the band at chest height in front of you, or loop it around your feet.",
            "Hold the ends with straight arms and the band tight.",
            "Pull your hands to your ribs, then let them return slowly.",
        ),
        compound=True,
    ),
    ex(
        "kettlebell-row", "Kettlebell row", M.BACK, "biceps, rear shoulders",
        P.HORIZONTAL_PULL, B, (Q.KETTLEBELL,),
        (
            "Stagger your feet and lean forward with one hand on your front knee or a bench.",
            "Hold the kettlebell in the other hand, arm straight.",
            "Pull it to your hip, then lower it slowly.",
        ),
        "Reps are for each arm.",
        compound=True,
        unilateral=True,
    ),
    ex(
        "doorway-row", "Doorway row", M.BACK, "biceps, rear shoulders",
        P.HORIZONTAL_PULL, B, (),
        (
            "Stand in a solid doorway and hold both sides of the frame at chest height.",
            "Walk your feet forward and lean back until your arms are straight.",
            "Pull your chest towards the doorway, then lower yourself slowly.",
        ),
        "Walk your feet further forward to make it harder. Use a frame you trust.",
        compound=True,
    ),
    # --- Horizontal pull: rear shoulders ---------------------------------------------------
    ex(
        "reverse-snow-angel", "Reverse snow angel", M.SHOULDERS, "upper back",
        P.HORIZONTAL_PULL, B, (),
        (
            "Lie face down with your arms by your sides, palms down, a little off the floor.",
            "Sweep your arms out and overhead in a wide arc, keeping them off the floor.",
            "Sweep them back to your sides.",
        ),
        "Keep your forehead resting on a folded towel.",
    ),
    ex(
        "face-pull", "Face pull", M.SHOULDERS, "upper back",
        P.HORIZONTAL_PULL, B, (Q.CABLE,),
        (
            "Set a rope at head height and hold the ends with your thumbs pointing back.",
            "Pull the rope towards your face, spreading your hands apart.",
            "Pause, then let your arms straighten slowly.",
        ),
    ),
    ex(
        "band-pull-apart", "Band pull-apart", M.SHOULDERS, "upper back",
        P.HORIZONTAL_PULL, B, (Q.RESISTANCE_BAND,),
        (
            "Hold a band in front of your chest with straight arms, hands shoulder-width apart.",
            "Pull the band apart until it touches your chest.",
            "Return slowly, keeping some tension in the band.",
        ),
    ),
    ex(
        "reverse-dumbbell-fly", "Reverse dumbbell fly", M.SHOULDERS, "upper back",
        P.HORIZONTAL_PULL, B, (Q.DUMBBELL,),
        (
            "Hinge forward with a flat back, light dumbbells hanging under your chest.",
            "With a slight bend in your elbows, raise your arms out to the sides.",
            "Lower them slowly.",
        ),
        "Use light dumbbells; the rear shoulders are small muscles.",
    ),
    # --- Vertical pull: back ---------------------------------------------------------------
    ex(
        "negative-pull-up", "Negative pull-up", M.BACK, "biceps",
        P.VERTICAL_PULL, B, (Q.PULL_UP_BAR,),
        (
            "Step up on a chair or jump so your chin is above the bar.",
            "Lower yourself as slowly as you can, taking 3 to 5 seconds.",
            "Step down and repeat.",
        ),
        "This builds the strength for full pull-ups.",
        compound=True,
        regression=True,
    ),
    ex(
        "band-assisted-pull-up", "Band-assisted pull-up", M.BACK, "biceps",
        P.VERTICAL_PULL, B, (Q.PULL_UP_BAR, Q.RESISTANCE_BAND),
        (
            "Loop a band over the bar and put one foot or knee in it.",
            "Hold the bar with hands just wider than your shoulders.",
            "Pull up until your chin is over the bar, then lower slowly.",
        ),
        "Use a lighter band as you get stronger.",
        compound=True,
        regression=True,
    ),
    ex(
        "pull-up", "Pull-up", M.BACK, "biceps, rear shoulders",
        P.VERTICAL_PULL, I, (Q.PULL_UP_BAR,),
        (
            "Hang from the bar, palms facing away, hands just wider than your shoulders.",
            "Pull your chest towards the bar until your chin is over it.",
            "Lower yourself slowly until your arms are straight.",
        ),
        "Start each rep by pulling your shoulder blades down.",
        compound=True,
    ),
    ex(
        "chin-up", "Chin-up", M.BACK, "biceps",
        P.VERTICAL_PULL, I, (Q.PULL_UP_BAR,),
        (
            "Hang from the bar with your palms facing you, hands shoulder-width apart.",
            "Pull up until your chin is over the bar.",
            "Lower yourself slowly until your arms are straight.",
        ),
        compound=True,
    ),
    ex(
        "lat-pulldown", "Lat pulldown", M.BACK, "biceps",
        P.VERTICAL_PULL, B, (Q.CABLE,),
        (
            "Sit with your thighs under the pad, hands a little wider than your shoulders.",
            "Pull the bar down to your upper chest, leaning back slightly.",
            "Let it rise slowly until your arms are straight.",
        ),
        compound=True,
    ),
    ex(
        "assisted-pull-up-machine", "Assisted pull-up machine", M.BACK, "biceps",
        P.VERTICAL_PULL, B, (Q.MACHINE,),
        (
            "Choose the assistance weight and kneel or stand on the platform.",
            "Hold the handles and pull up until your chin is over them.",
            "Lower yourself slowly.",
        ),
        "More assistance weight makes it easier.",
        compound=True,
        regression=True,
    ),
    ex(
        "band-lat-pulldown", "Resistance band lat pulldown", M.BACK, "biceps",
        P.VERTICAL_PULL, B, (Q.RESISTANCE_BAND,),
        (
            "Anchor the band high, for example over a door with a door anchor.",
            "Kneel facing it, holding the ends with your arms up and the band tight.",
            "Pull your elbows down to your sides, then let your arms rise slowly.",
        ),
        compound=True,
    ),
    # --- Squat: quadriceps -----------------------------------------------------------------
    ex(
        "bodyweight-squat", "Bodyweight squat", M.QUADRICEPS, "glutes, hamstrings",
        P.SQUAT, B, (),
        (
            "Stand with your feet shoulder-width apart, toes turned out slightly.",
            "Bend your knees and hips to sit down as low as is comfortable.",
            "Stand up, pushing through your whole foot.",
        ),
        "Keep your knees in line with your toes and your chest up.",
        compound=True,
    ),
    ex(
        "chair-squat", "Chair squat", M.QUADRICEPS, "glutes",
        P.SQUAT, B, (),
        (
            "Stand in front of a sturdy chair, feet shoulder-width apart.",
            "Sit back and down until you lightly touch the seat.",
            "Stand up by pushing through your whole foot.",
        ),
        "The chair shows you how deep to go. Use a lower seat as you get stronger.",
        compound=True,
        regression=True,
    ),
    ex(
        "goblet-squat", "Goblet squat", M.QUADRICEPS, "glutes, core",
        P.SQUAT, B, (Q.DUMBBELL,),
        (
            "Hold one dumbbell upright against your chest with both hands.",
            "Squat down between your knees, keeping your chest up.",
            "Stand up, pushing through your whole foot.",
        ),
        compound=True,
    ),
    ex(
        "kettlebell-goblet-squat", "Kettlebell goblet squat", M.QUADRICEPS, "glutes, core",
        P.SQUAT, B, (Q.KETTLEBELL,),
        (
            "Hold the kettlebell by its horns against your chest.",
            "Squat down between your knees, keeping your chest up.",
            "Stand up, pushing through your whole foot.",
        ),
        compound=True,
    ),
    ex(
        "leg-press", "Leg press", M.QUADRICEPS, "glutes, hamstrings",
        P.SQUAT, B, (Q.MACHINE,),
        (
            "Sit with your back flat on the pad and your feet shoulder-width on the platform.",
            "Release the safety handles and lower the platform until your knees are bent.",
            "Push it back up without locking your knees.",
        ),
        "Do not let your lower back lift off the pad at the bottom.",
        compound=True,
    ),
    ex(
        "barbell-back-squat", "Barbell back squat", M.QUADRICEPS, "glutes, hamstrings, back",
        P.SQUAT, I, (Q.BARBELL,),
        (
            "Rest the bar across your upper back, not your neck, and step out of the rack.",
            "Squat down until your thighs are about level with the floor.",
            "Stand back up, keeping your chest up and knees in line with your toes.",
        ),
        "Squat inside a rack with the safety bars set just below your lowest point.",
        compound=True,
    ),
    ex(
        "barbell-front-squat", "Barbell front squat", M.QUADRICEPS, "glutes, core, upper back",
        P.SQUAT, A, (Q.BARBELL,),
        (
            "Rest the bar on the front of your shoulders with your elbows high.",
            "Squat down, keeping your torso upright.",
            "Stand back up, leading with your elbows.",
        ),
        "Use safety bars; if your elbows drop, the bar can roll forward.",
        compound=True,
    ),
    ex(
        "wall-sit", "Wall sit", M.QUADRICEPS, "glutes",
        P.SQUAT, B, (),
        (
            "Lean your back against a wall and walk your feet forward.",
            "Slide down until your knees are bent to about 90°.",
            "Hold the position for the time given.",
        ),
        "Go less deep if your knees complain.",
        timed=True,
    ),
    # --- Hinge: hamstrings and glutes ------------------------------------------------------
    ex(
        "glute-bridge", "Glute bridge", M.GLUTES, "hamstrings",
        P.HINGE, B, (),
        (
            "Lie on your back, knees bent, feet flat and hip-width apart.",
            "Push through your heels to lift your hips until knees, hips and shoulders line up.",
            "Squeeze your glutes at the top, then lower slowly.",
        ),
        compound=True,
    ),
    ex(
        "single-leg-glute-bridge", "Single-leg glute bridge", M.GLUTES, "hamstrings, core",
        P.HINGE, I, (),
        (
            "Lie on your back with one foot flat and the other leg straight in the air.",
            "Push through the planted heel to lift your hips.",
            "Lower slowly.",
        ),
        "Reps are for each leg.",
        compound=True,
        unilateral=True,
    ),
    ex(
        "dumbbell-romanian-deadlift", "Dumbbell Romanian deadlift", M.HAMSTRINGS,
        "glutes, lower back", P.HINGE, B, (Q.DUMBBELL,),
        (
            "Stand with a dumbbell in each hand in front of your thighs, knees slightly bent.",
            "Push your hips back and lower the dumbbells along your legs, back flat.",
            "Stop at a stretch in your hamstrings, then drive your hips forward to stand.",
        ),
        "Keep the dumbbells close to your legs the whole time.",
        compound=True,
    ),
    ex(
        "barbell-romanian-deadlift", "Barbell Romanian deadlift", M.HAMSTRINGS,
        "glutes, lower back", P.HINGE, I, (Q.BARBELL,),
        (
            "Stand holding the bar at your thighs, hands shoulder-width apart, knees soft.",
            "Push your hips back and slide the bar down your thighs with a flat back.",
            "Stop below your knees or when your back would round, then stand up.",
        ),
        compound=True,
    ),
    ex(
        "barbell-deadlift", "Barbell deadlift", M.GLUTES, "hamstrings, back, forearms",
        P.HINGE, A, (Q.BARBELL,),
        (
            "Stand with the bar over the middle of your feet; grip it just outside your knees.",
            "Bend your knees until your shins touch the bar, chest up and back flat.",
            "Stand up by pushing the floor away, keeping the bar close to your legs.",
            "Lower it the same way, hips back first.",
        ),
        "Learn it with light weights; your back must stay flat on every rep.",
        compound=True,
    ),
    ex(
        "kettlebell-swing", "Kettlebell swing", M.GLUTES, "hamstrings, core, shoulders",
        P.HINGE, I, (Q.KETTLEBELL,),
        (
            "Stand with your feet wider than your hips, the kettlebell on the floor in front.",
            "Hike it back between your legs, hinging at your hips with a flat back.",
            "Snap your hips forward to swing it to chest height; let it swing back and repeat.",
        ),
        "The power comes from your hips, not your arms.",
        compound=True,
    ),
    ex(
        "barbell-hip-thrust", "Barbell hip thrust", M.GLUTES, "hamstrings",
        P.HINGE, I, (Q.BARBELL, Q.BENCH),
        (
            "Sit with your upper back against a bench, a padded bar over your hips.",
            "Plant your feet and push through your heels to lift your hips level with your knees.",
            "Squeeze your glutes at the top, then lower slowly.",
        ),
        compound=True,
    ),
    # --- Lunge -----------------------------------------------------------------------------
    ex(
        "split-squat", "Split squat", M.QUADRICEPS, "glutes",
        P.LUNGE, B, (),
        (
            "Stand in a long stride, back heel lifted.",
            "Bend both knees to lower your back knee towards the floor.",
            "Push through your front foot to rise.",
        ),
        "Reps are for each leg. Hold a wall or chair for balance if you need to.",
        compound=True,
        unilateral=True,
    ),
    ex(
        "reverse-lunge", "Reverse lunge", M.QUADRICEPS, "glutes, hamstrings",
        P.LUNGE, B, (),
        (
            "Stand tall, then take a long step back with one foot.",
            "Lower your back knee towards the floor, front knee over your ankle.",
            "Push through your front foot to step back up.",
        ),
        "Reps are for each leg.",
        compound=True,
        unilateral=True,
    ),
    ex(
        "step-up", "Step-up", M.QUADRICEPS, "glutes",
        P.LUNGE, B, (),
        (
            "Stand facing a sturdy step or stair about knee height or lower.",
            "Place one whole foot on it and push through that foot to stand up on the step.",
            "Step down slowly with the other foot.",
        ),
        "Reps are for each leg.",
        compound=True,
        unilateral=True,
    ),
    ex(
        "dumbbell-step-up", "Dumbbell step-up", M.QUADRICEPS, "glutes",
        P.LUNGE, B, (Q.DUMBBELL,),
        (
            "Hold a dumbbell in each hand facing a sturdy step or bench.",
            "Place one foot on it and stand up on that leg.",
            "Step down slowly.",
        ),
        "Reps are for each leg.",
        compound=True,
        unilateral=True,
    ),
    ex(
        "dumbbell-walking-lunge", "Dumbbell walking lunge", M.QUADRICEPS, "glutes, hamstrings",
        P.LUNGE, I, (Q.DUMBBELL,),
        (
            "Hold a dumbbell in each hand at your sides.",
            "Step forward into a lunge, lowering your back knee towards the floor.",
            "Push off and bring the back foot forward into the next lunge.",
        ),
        "Reps are for each leg.",
        compound=True,
        unilateral=True,
    ),
    ex(
        "bulgarian-split-squat", "Bulgarian split squat", M.QUADRICEPS, "glutes",
        P.LUNGE, I, (Q.BENCH,),
        (
            "Stand a stride in front of a bench and rest the top of one foot on it behind you.",
            "Lower your back knee towards the floor.",
            "Push through your front foot to rise.",
        ),
        "Reps are for each leg. Hold dumbbells to make it harder.",
        compound=True,
        unilateral=True,
    ),
    # --- Isolation: chest ------------------------------------------------------------------
    ex(
        "dumbbell-fly", "Dumbbell fly", M.CHEST, "front shoulders",
        P.ISOLATION, I, (Q.DUMBBELL, Q.BENCH),
        (
            "Lie on a bench with dumbbells above your chest, palms facing each other.",
            "With a slight bend in your elbows, open your arms out to the sides.",
            "Stop at chest level and bring the dumbbells back together.",
        ),
        "Use light dumbbells and do not lower them below your chest.",
    ),
    ex(
        "machine-fly", "Machine chest fly", M.CHEST, "front shoulders",
        P.ISOLATION, B, (Q.MACHINE,),
        (
            "Sit with the handles at chest height and your back against the pad.",
            "Bring the handles together in front of your chest in a wide arc.",
            "Let them open slowly.",
        ),
    ),
    ex(
        "cable-fly", "Cable fly", M.CHEST, "front shoulders",
        P.ISOLATION, I, (Q.CABLE,),
        (
            "Stand between two cables set at shoulder height, a handle in each hand.",
            "Step forward and bring your hands together in front of your chest in a wide arc.",
            "Let your arms open slowly.",
        ),
    ),
    ex(
        "band-chest-fly", "Resistance band chest fly", M.CHEST, "front shoulders",
        P.ISOLATION, B, (Q.RESISTANCE_BAND,),
        (
            "Anchor the band behind you at chest height and hold an end in each hand.",
            "With arms nearly straight, bring your hands together in front of your chest.",
            "Let them open slowly.",
        ),
    ),
    # --- Isolation: side shoulders ---------------------------------------------------------
    ex(
        "dumbbell-lateral-raise", "Dumbbell lateral raise", M.SHOULDERS, None,
        P.ISOLATION, B, (Q.DUMBBELL,),
        (
            "Stand with light dumbbells at your sides.",
            "Raise your arms out to the sides to shoulder height, elbows slightly bent.",
            "Lower them slowly.",
        ),
        "Lead with your elbows and stop at shoulder height.",
    ),
    ex(
        "cable-lateral-raise", "Cable lateral raise", M.SHOULDERS, None,
        P.ISOLATION, I, (Q.CABLE,),
        (
            "Stand side-on to a low cable and hold the handle in the far hand.",
            "Raise your arm out to the side to shoulder height.",
            "Lower it slowly.",
        ),
        "Reps are for each arm.",
        unilateral=True,
    ),
    ex(
        "band-lateral-raise", "Resistance band lateral raise", M.SHOULDERS, None,
        P.ISOLATION, B, (Q.RESISTANCE_BAND,),
        (
            "Stand on the band and hold an end in each hand at your sides.",
            "Raise your arms out to the sides to shoulder height.",
            "Lower them slowly.",
        ),
    ),
    # --- Isolation: biceps -----------------------------------------------------------------
    ex(
        "dumbbell-curl", "Dumbbell biceps curl", M.BICEPS, "forearms",
        P.ISOLATION, B, (Q.DUMBBELL,),
        (
            "Stand with a dumbbell in each hand, palms facing forward.",
            "Bend your elbows to curl the dumbbells to your shoulders.",
            "Lower them slowly until your arms are straight.",
        ),
        "Keep your elbows at your sides and do not swing.",
    ),
    ex(
        "hammer-curl", "Hammer curl", M.BICEPS, "forearms",
        P.ISOLATION, B, (Q.DUMBBELL,),
        (
            "Stand with a dumbbell in each hand, palms facing your body.",
            "Curl the dumbbells up, keeping your palms facing in.",
            "Lower them slowly.",
        ),
    ),
    ex(
        "barbell-curl", "Barbell curl", M.BICEPS, "forearms",
        P.ISOLATION, B, (Q.BARBELL,),
        (
            "Hold the bar with palms facing forward, hands shoulder-width apart.",
            "Curl the bar to your shoulders, elbows at your sides.",
            "Lower it slowly.",
        ),
    ),
    ex(
        "cable-curl", "Cable curl", M.BICEPS, "forearms",
        P.ISOLATION, B, (Q.CABLE,),
        (
            "Face a low cable and hold the bar or rope with palms up.",
            "Curl it towards your shoulders, elbows at your sides.",
            "Lower it slowly.",
        ),
    ),
    ex(
        "band-curl", "Resistance band curl", M.BICEPS, "forearms",
        P.ISOLATION, B, (Q.RESISTANCE_BAND,),
        (
            "Stand on the band and hold the ends with palms facing forward.",
            "Curl your hands to your shoulders, elbows at your sides.",
            "Lower them slowly.",
        ),
    ),
    # --- Isolation: triceps ----------------------------------------------------------------
    ex(
        "bench-dip", "Bench dip", M.TRICEPS, "chest, front shoulders",
        P.ISOLATION, B, (),
        (
            "Sit on the edge of a sturdy bench or chair and grip the edge beside your hips.",
            "Slide your hips forward off the edge, feet on the floor.",
            "Bend your elbows to lower yourself a little, then push back up.",
        ),
        "Go only as low as is comfortable; stop if the front of your shoulder hurts.",
    ),
    ex(
        "overhead-dumbbell-triceps-extension", "Overhead dumbbell triceps extension",
        M.TRICEPS, None, P.ISOLATION, B, (Q.DUMBBELL,),
        (
            "Hold one dumbbell with both hands above your head.",
            "Bend your elbows to lower it behind your head.",
            "Straighten your arms to lift it back up.",
        ),
        "Keep your elbows pointing forward.",
    ),
    ex(
        "cable-triceps-pushdown", "Cable triceps pushdown", M.TRICEPS, None,
        P.ISOLATION, B, (Q.CABLE,),
        (
            "Face a high cable and hold the bar or rope with your elbows at your sides.",
            "Push it down until your arms are straight.",
            "Let it rise slowly to about chest height.",
        ),
    ),
    ex(
        "band-triceps-pushdown", "Resistance band triceps pushdown", M.TRICEPS, None,
        P.ISOLATION, B, (Q.RESISTANCE_BAND,),
        (
            "Anchor the band high and hold the ends with your elbows at your sides.",
            "Push your hands down until your arms are straight.",
            "Let them rise slowly.",
        ),
    ),
    # --- Isolation: legs -------------------------------------------------------------------
    ex(
        "leg-extension", "Leg extension", M.QUADRICEPS, None,
        P.ISOLATION, B, (Q.MACHINE,),
        (
            "Sit with the pad on your lower shins and your knees at the edge of the seat.",
            "Straighten your legs to lift the pad.",
            "Lower it slowly.",
        ),
    ),
    ex(
        "lying-leg-curl", "Lying leg curl", M.HAMSTRINGS, "calves",
        P.ISOLATION, B, (Q.MACHINE,),
        (
            "Lie face down with the pad just above your heels.",
            "Curl your heels towards your glutes.",
            "Lower the pad slowly.",
        ),
    ),
    ex(
        "sliding-leg-curl", "Sliding leg curl", M.HAMSTRINGS, "glutes",
        P.ISOLATION, I, (),
        (
            "Lie on your back on a smooth floor with your heels on a towel or sliders.",
            "Lift your hips into a bridge.",
            "Slide your heels out until your legs are nearly straight, then pull them back in.",
        ),
    ),
    ex(
        "standing-calf-raise", "Standing calf raise", M.CALVES, None,
        P.ISOLATION, B, (),
        (
            "Stand on the edge of a step with your heels hanging off, holding a wall for balance.",
            "Rise up onto your toes as high as you can.",
            "Lower your heels slowly below the step.",
        ),
    ),
    ex(
        "dumbbell-calf-raise", "Dumbbell calf raise", M.CALVES, None,
        P.ISOLATION, B, (Q.DUMBBELL,),
        (
            "Stand on the edge of a step, a dumbbell in one hand and the other on a wall.",
            "Rise onto your toes as high as you can.",
            "Lower your heels slowly.",
        ),
    ),
    ex(
        "machine-calf-raise", "Machine calf raise", M.CALVES, None,
        P.ISOLATION, B, (Q.MACHINE,),
        (
            "Stand or sit in the machine with the balls of your feet on the platform.",
            "Rise onto your toes as high as you can.",
            "Lower your heels slowly for a full stretch.",
        ),
    ),
    ex(
        "side-lying-leg-raise", "Side-lying leg raise", M.GLUTES, None,
        P.ISOLATION, B, (),
        (
            "Lie on your side with your legs straight and stacked.",
            "Lift your top leg to about 45°, toes pointing forward.",
            "Lower it slowly.",
        ),
        "Reps are for each leg.",
        unilateral=True,
    ),
    ex(
        "band-clamshell", "Resistance band clamshell", M.GLUTES, None,
        P.ISOLATION, B, (Q.RESISTANCE_BAND,),
        (
            "Lie on your side with a band around your thighs, knees bent and stacked.",
            "Keeping your feet together, open your top knee.",
            "Close it slowly.",
        ),
        "Reps are for each leg.",
        unilateral=True,
    ),
    # --- Core ------------------------------------------------------------------------------
    ex(
        "plank", "Plank", M.CORE, "shoulders, glutes",
        P.CORE, B, (),
        (
            "Rest on your forearms and toes, elbows under your shoulders.",
            "Keep your body straight from head to heels.",
            "Hold for the time given, breathing steadily.",
        ),
        "Drop to your knees if your hips sag.",
        timed=True,
    ),
    ex(
        "side-plank", "Side plank", M.CORE, "shoulders, glutes",
        P.CORE, B, (),
        (
            "Lie on your side and rest on your forearm, elbow under your shoulder.",
            "Lift your hips so your body is straight.",
            "Hold for the time given, then switch sides.",
        ),
        "The time is for each side. Bend your knees to make it easier.",
        timed=True,
        unilateral=True,
    ),
    ex(
        "dead-bug", "Dead bug", M.CORE, None,
        P.CORE, B, (),
        (
            "Lie on your back with arms pointing up and knees bent over your hips.",
            "Press your lower back into the floor.",
            "Slowly lower one arm and the opposite leg, then return and switch sides.",
        ),
        "Reps are for each side. Move slowly; your back must stay on the floor.",
        unilateral=True,
    ),
    ex(
        "bird-dog", "Bird dog", M.CORE, "glutes, lower back",
        P.CORE, B, (),
        (
            "Kneel on all fours, hands under shoulders and knees under hips.",
            "Reach one arm forward and the opposite leg back, both level with your back.",
            "Pause, return, and switch sides.",
        ),
        "Reps are for each side. Keep your hips level.",
        unilateral=True,
    ),
    ex(
        "reverse-crunch", "Reverse crunch", M.CORE, None,
        P.CORE, B, (),
        (
            "Lie on your back with your knees bent and lifted over your hips.",
            "Curl your hips off the floor, bringing your knees towards your chest.",
            "Lower your hips slowly.",
        ),
    ),
    ex(
        "bicycle-crunch", "Bicycle crunch", M.CORE, None,
        P.CORE, B, (),
        (
            "Lie on your back, hands lightly behind your head, legs lifted.",
            "Bring one knee in as you turn the opposite shoulder towards it.",
            "Switch sides in a slow pedalling motion.",
        ),
        "Reps are for each side. Do not pull on your neck.",
        unilateral=True,
    ),
    ex(
        "hollow-hold", "Hollow hold", M.CORE, None,
        P.CORE, I, (),
        (
            "Lie on your back and press your lower back into the floor.",
            "Lift your shoulders and straight legs a little off the floor, arms by your ears.",
            "Hold for the time given.",
        ),
        "Bend your knees or bring your arms to your sides to make it easier.",
        timed=True,
    ),
    ex(
        "hanging-knee-raise", "Hanging knee raise", M.CORE, "forearms",
        P.CORE, I, (Q.PULL_UP_BAR,),
        (
            "Hang from the bar with straight arms.",
            "Raise your knees towards your chest without swinging.",
            "Lower them slowly.",
        ),
    ),
    ex(
        "pallof-press", "Pallof press", M.CORE, None,
        P.CORE, B, (Q.CABLE,),
        (
            "Stand side-on to a cable at chest height, holding the handle at your chest.",
            "Press it straight out in front of you without letting it turn you.",
            "Bring it back to your chest.",
        ),
        "Reps are for each side.",
        unilateral=True,
    ),
    ex(
        "band-pallof-press", "Resistance band Pallof press", M.CORE, None,
        P.CORE, B, (Q.RESISTANCE_BAND,),
        (
            "Anchor the band at chest height; stand side-on to it, holding it at your chest.",
            "Press your hands straight out without letting the band turn you.",
            "Bring them back to your chest.",
        ),
        "Reps are for each side.",
        unilateral=True,
    ),
    # --- Conditioning ----------------------------------------------------------------------
    ex(
        "marching-in-place", "Fast march in place", M.FULL_BODY, None,
        P.CARDIO, B, (),
        (
            "March in place, lifting your knees towards hip height.",
            "Swing your arms as you go.",
            "Keep a pace that makes you breathe harder but still lets you talk.",
        ),
        "A low-impact choice, kind to knees and neighbours.",
        timed=True,
    ),
    ex(
        "jumping-jack", "Jumping jack", M.FULL_BODY, None,
        P.CARDIO, B, (),
        (
            "Stand with your feet together and arms at your sides.",
            "Jump your feet out while raising your arms overhead.",
            "Jump back to the start and repeat at a steady pace.",
        ),
        "Step one foot out at a time for a no-jump version.",
        timed=True,
    ),
    ex(
        "mountain-climber", "Mountain climber", M.FULL_BODY, "core, shoulders",
        P.CARDIO, I, (),
        (
            "Start in a high plank with your hands under your shoulders.",
            "Drive one knee towards your chest, then switch legs quickly.",
            "Keep your hips low and your back flat.",
        ),
        timed=True,
    ),
    ex(
        "burpee", "Burpee", M.FULL_BODY, "chest, legs, core",
        P.CARDIO, I, (),
        (
            "Squat down and place your hands on the floor.",
            "Jump or step your feet back into a plank.",
            "Jump or step your feet back in, then stand or jump up.",
        ),
        "Step instead of jumping to make it easier.",
        timed=True,
    ),
)
# fmt: on

EXERCISES_BY_SLUG = {spec.slug: spec for spec in EXERCISES}
