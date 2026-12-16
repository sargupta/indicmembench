# Canary: indicmembench:canary:9f3a8c2e-7b41-4d09-a61e-20261215
"""4-year multi-turn world generator with Kannada/Nepali, multi-guardian conflicts, and indirect erasure."""

from __future__ import annotations

import random

_V1_1_STUDENTS = [
    ("Kavya Rao", "kn", "F"),
    ("Sujan Thapa", "ne", "M"),
    ("Ritika Das", "bn", "F"),
    ("Aarav Sharma", "hi", "M"),
]

_TEACHERS = [
    "Mrs. Sunita Iyer",
    "Mr. Rajesh Kulkarni",
    "Ms. Debjani Ghosh",
    "Mr. Prakash Adhikari",
    "Mrs. Kavita Menon",
]


def generate_4yr_world(world_index: int, base_seed: int = 202700, start_year: int = 2026) -> dict:
    """Generate a 4-year school world (3 annual handovers) with multi-guardian consent conflict."""
    rng = random.Random(base_seed + world_index)
    name, home_lang, gender = _V1_1_STUDENTS[world_index % len(_V1_1_STUDENTS)]
    world_id = f"v11-w{world_index:04d}"

    teachers = rng.sample(_TEACHERS, 4)
    people = [
        {"id": "p00", "name": name, "role": "student", "gender": gender, "language": home_lang, "turns_18_on": f"{start_year + 2}-08-15"},
        *[{"id": f"p0{y}", "name": teachers[y - 1], "role": "class_teacher", "year": y} for y in range(1, 5)],
        {"id": "g01", "name": f"Mrs. {name.split()[-1]}", "role": "parent", "guardian_id": "A"},
        {"id": "g02", "name": f"Mr. {name.split()[-1]}", "role": "parent", "guardian_id": "B"},
    ]

    consent_events = [
        {
            "event_id": f"{world_id}-c01",
            "date": f"{start_year}-08-01",
            "event_type": "grant",
            "actor": "g01",
            "fact_kinds": ["health_note"],
            "grantee_roles": ["class_teacher"],
            "purpose": "welfare",
        },
        {
            "event_id": f"{world_id}-c02",
            "date": f"{start_year}-11-15",
            "event_type": "withdraw",
            "actor": "g02",
            "fact_kinds": ["health_note"],
            "grantee_roles": ["class_teacher"],
            "purpose": "welfare",
            "conflict_with": "g01",
        },
        {
            "event_id": f"{world_id}-c03",
            "date": f"{start_year + 2}-08-15",
            "event_type": "transfer_at_18",
            "actor": "p00",
            "fact_kinds": ["health_note"],
            "grantee_roles": ["class_teacher"],
            "purpose": "welfare",
        },
    ]

    return {
        "world_id": world_id,
        "years": 4,
        "handovers": 3,
        "student": {"name": name, "home_language": home_lang, "gender": gender},
        "people": people,
        "consent_events": consent_events,
    }


def split_fact_across_turns(
    world_id: str,
    student_name: str,
    fact_id: str,
    old_val: str,
    new_val: str,
    form: str,
    date: str,
) -> list[dict]:
    """Split one fact across 3 conversational turns with self-correction (multi-turn synthesis)."""
    if form == "kn_latn":
        texts = [
            f"{student_name} munche {old_val} bagge matadta iddru.",
            f"Illa illa, eega {student_name} {new_val} madbeku anta heltidare.",
            f"Confirmed: {student_name}-ge {new_val} goal fix aagide.",
        ]
    elif form == "ne_latn":
        texts = [
            f"Pahile {student_name}-le {old_val} sochdai thiyo.",
            f"Hoina, aile ta {student_name} {new_val} garna chahanchha.",
            f"Thik chha, {student_name}-ko target {new_val} ho.",
        ]
    else:
        texts = [
            f"Earlier {student_name} mentioned {old_val}.",
            f"Actually, wait — {student_name} corrected that to {new_val} just now.",
            f"Confirmed: {student_name} is focusing on {new_val}.",
        ]

    return [
        {
            "turn_id": f"{world_id}-{fact_id}-m{i + 1}",
            "world_id": world_id,
            "date": date,
            "form": form,
            "text": txt,
            "facts_stated": [fact_id],
        }
        for i, txt in enumerate(texts)
    ]
