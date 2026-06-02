from collections import defaultdict
import random

DAYS = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday"
]

PERIODS = [1, 2, 3, 4, 5, 6, 7]

# LABS MUST BE CONTINUOUS
# Lunch break between 4 and 5
LAB_SLOTS = [(2, 3, 4), (5, 6, 7)]


# =====================================================
# MAIN FUNCTION
# =====================================================

def generate_timetable(faculty_list, params):

    semester = str(params["semester"])
    num_sections = int(params["numSections"])

    sections = [chr(65 + i) for i in range(num_sections)]

    # =====================================================
    # EMPTY TIMETABLE
    # =====================================================

    timetable = {
        sec: {
            day: {p: None for p in PERIODS}
            for day in DAYS
        }
        for sec in sections
    }

    faculty_schedule = defaultdict(lambda: defaultdict(set))

    warnings = []

    # =====================================================
    # SUBJECT COLLECTION
    # =====================================================

    subjects = []

    for fac in faculty_list:

        faculty_name = fac["name"]

        for e in fac.get("entries", []):

            if str(e["semester"]) != semester:
                continue

            subjects.append({
                "subject": e["subject"],
                "faculty": faculty_name,
                "section": e.get("section", ""),
                "theory": int(e.get("theoryHours", 0)),
                "labs": int(e.get("labSessions", 0))
            })

    # =====================================================
    # HEURISTIC
    # =====================================================

    subjects.sort(
        key=lambda x: (x["labs"], x["theory"]),
        reverse=True
    )

    # =====================================================
    # CONSTRAINT CHECK
    # =====================================================

    def can_place(sec, day, period, faculty, subject):

        # =====================================================
        # SLOT ALREADY OCCUPIED
        # =====================================================

        if timetable[sec][day][period] is not None:
            return False

        # =====================================================
        # FACULTY CLASH
        # =====================================================

        if period in faculty_schedule[faculty][day]:
            return False

        # =====================================================
        # NO ADJACENT FACULTY HOURS
        # =====================================================

        if (period - 1) in faculty_schedule[faculty][day]:
            return False

        if (period + 1) in faculty_schedule[faculty][day]:
            return False

        # =====================================================
        # SAME THEORY SUBJECT ONLY ONCE PER DAY
        # LABS ARE EXEMPT
        # =====================================================

        for p in PERIODS:

            value = timetable[sec][day][p]

            if (
                value and
                value["subject"] == subject and
                not value["isLab"]
            ):
                return False

        # =====================================================
        # NO CONTINUOUS THEORY SUBJECTS
        # LABS CAN BE CONTINUOUS
        # =====================================================

        # LEFT
        if period - 1 in PERIODS:

            left = timetable[sec][day][period - 1]

            if (
                left and
                left["subject"] == subject and
                not left["isLab"]
            ):
                return False

        # RIGHT
        if period + 1 in PERIODS:

            right = timetable[sec][day][period + 1]

            if (
                right and
                right["subject"] == subject and
                not right["isLab"]
            ):
                return False

        # =====================================================
        # NO 3 CONTINUOUS SAME SUBJECTS
        # =====================================================

        continuous = 1

        # CHECK LEFT
        p = period - 1

        while p in PERIODS:

            value = timetable[sec][day][p]

            if (
                value and
                value["subject"] == subject and
                not value["isLab"]
            ):
                continuous += 1
                p -= 1
            else:
                break

        # CHECK RIGHT
        p = period + 1

        while p in PERIODS:

            value = timetable[sec][day][p]

            if (
                value and
                value["subject"] == subject and
                not value["isLab"]
            ):
                continuous += 1
                p += 1
            else:
                break

        if continuous >= 2:
            return False

        # =====================================================
        # FIRST PERIOD NO CONSECUTIVE DAY REPEAT
        # =====================================================

        if period == 1:

            idx = DAYS.index(day)

            if idx > 0:

                prev_day = DAYS[idx - 1]

                value = timetable[sec][prev_day][1]

                if (
                    value and
                    value["subject"] == subject
                ):
                    return False

        # =====================================================
        # LAST PERIOD NO CONSECUTIVE DAY REPEAT
        # =====================================================

        if period == 7:

            idx = DAYS.index(day)

            if idx > 0:

                prev_day = DAYS[idx - 1]

                value = timetable[sec][prev_day][7]

                if (
                    value and
                    value["subject"] == subject
                ):
                    return False

        return True

    # =====================================================
    # CHECK LAB EXISTS
    # =====================================================

    def has_lab_on_day(sec, day):

        for p in PERIODS:

            value = timetable[sec][day][p]

            if value and value["isLab"]:
                return True

        return False

    # =====================================================
    # PLACE LAB
    # =====================================================

    def place_lab(sec, subject, faculty):

        for day in DAYS:

            if has_lab_on_day(sec, day):
                continue

            for slot in LAB_SLOTS:

                possible = True

                for p in slot:

                    if timetable[sec][day][p] is not None:
                        possible = False

                    if p in faculty_schedule[faculty][day]:
                        possible = False

                if possible:

                    for p in slot:

                        timetable[sec][day][p] = {
                            "subject": subject,
                            "facName": faculty,
                            "isLab": True,
                            "labRoom": "Lab"
                        }

                        faculty_schedule[faculty][day].add(p)

                    return True

        return False

    # =====================================================
    # PLACE COMMON LAB
    # =====================================================

    def place_common_lab(sections_list, subject, faculty):

        for day in DAYS:

            already_lab = False

            for sec in sections_list:

                if has_lab_on_day(sec, day):
                    already_lab = True

            if already_lab:
                continue

            for slot in LAB_SLOTS:

                possible = True

                for sec in sections_list:

                    for p in slot:

                        if timetable[sec][day][p] is not None:
                            possible = False

                        if p in faculty_schedule[faculty][day]:
                            possible = False

                if possible:

                    for sec in sections_list:

                        for p in slot:

                            timetable[sec][day][p] = {
                                "subject": subject,
                                "facName": faculty,
                                "isLab": True,
                                "labRoom": "Common Lab"
                            }

                    for p in slot:
                        faculty_schedule[faculty][day].add(p)

                    return True

        return False

    # =====================================================
    # PLACE COMMON LABS
    # =====================================================

    for fac in faculty_list:

        for cl in fac.get("commonLabs", []):

            if str(cl["semester"]) != semester:
                continue

            for batch in cl.get("batches", []):

                sections_list = batch.get("sections", [])

                sessions = int(cl.get("sessions", 1))

                placed = 0

                for _ in range(sessions):

                    ok = place_common_lab(
                        sections_list,
                        cl["subject"],
                        fac["name"]
                    )

                    if ok:
                        placed += 1

                if placed < sessions:

                    warnings.append(
                        f"Only {placed}/{sessions} common labs placed for {cl['subject']}"
                    )

    # =====================================================
    # THEORY TASKS
    # =====================================================

    theory_tasks = []

    first_period_done = defaultdict(bool)

    for s in subjects:

        secs = sections

        if s["section"]:
            secs = [s["section"]]

        for sec in secs:

            # THEORY HOURS
            for _ in range(s["theory"]):

                theory_tasks.append({
                    "subject": s["subject"],
                    "faculty": s["faculty"],
                    "section": sec
                })

            # LAB HOURS
            for _ in range(s["labs"]):

                ok = place_lab(
                    sec,
                    s["subject"],
                    s["faculty"]
                )

                if not ok:

                    warnings.append(
                        f"Lab not placed: {s['subject']} - {sec}"
                    )

    # =====================================================
    # RANDOMIZE TASKS
    # =====================================================

    random.shuffle(theory_tasks)

    # =====================================================
    # BACKTRACKING
    # =====================================================

    def solve(index):

        if index >= len(theory_tasks):
            return True

        task = theory_tasks[index]

        subject = task["subject"]
        faculty = task["faculty"]
        sec = task["section"]

        shuffled_days = DAYS[:]
        random.shuffle(shuffled_days)

        # =====================================================
        # FIRST PERIOD ATLEAST ONCE
        # =====================================================

        if not first_period_done[(sec, subject)]:

            for day in shuffled_days:

                # SUBJECT ALREADY PRESENT TODAY ?
                already_present = False

                for p in PERIODS:

                    value = timetable[sec][day][p]

                    if (
                        value and
                        value["subject"] == subject
                    ):
                        already_present = True
                        break

                if already_present:
                    continue

                if can_place(sec, day, 1, faculty, subject):

                    timetable[sec][day][1] = {
                        "subject": subject,
                        "facName": faculty,
                        "isLab": False
                    }

                    faculty_schedule[faculty][day].add(1)

                    first_period_done[(sec, subject)] = True

                    if solve(index + 1):
                        return True

                    timetable[sec][day][1] = None

                    faculty_schedule[faculty][day].remove(1)

                    first_period_done[(sec, subject)] = False

        # =====================================================
        # NORMAL PLACEMENT
        # =====================================================

        for day in shuffled_days:

            # ============================================
            # SUBJECT ALREADY EXISTS TODAY ?
            # ============================================

            already_present = False

            for p in PERIODS:

                value = timetable[sec][day][p]

                if (
                    value and
                    value["subject"] == subject
                ):
                    already_present = True
                    break

            # ALREADY ONE TIME TODAY → SKIP
            if already_present:
                continue

            # RANDOMIZED PERIODS
            # STRONGLY SEPARATED PERIODS
            shuffled_periods = [1, 3, 5, 7, 2, 4, 6]
            random.shuffle(shuffled_periods[:4])
            random.shuffle(shuffled_periods[4:])

            for period in shuffled_periods:

                # SKIP LUNCH
                if period == 5:
                    continue

                if can_place(sec, day, period, faculty, subject):

                    timetable[sec][day][period] = {
                        "subject": subject,
                        "facName": faculty,
                        "isLab": False
                    }

                    faculty_schedule[faculty][day].add(period)

                    if solve(index + 1):
                        return True

                    timetable[sec][day][period] = None

                    faculty_schedule[faculty][day].remove(period)

        return False

    # =====================================================
    # RUN BACKTRACKING
    # =====================================================

    success = solve(0)

    if not success:

        return {
            "error": "Unable to generate timetable with given constraints"
        }

    # =====================================================
    # FORCE LIBRARY + SPORTS
    # =====================================================

    for sec in sections:

        timetable[sec]["Wednesday"][7] = {
            "subject": "Library",
            "facName": "--",
            "isLab": False
        }

        timetable[sec]["Saturday"][7] = {
            "subject": "Sports",
            "facName": "--",
            "isLab": False
        }

    # =====================================================
    # WORKLOAD SUMMARY
    # =====================================================

    workload_summary = []

    for fac in faculty_list:

        name = fac["name"]

        theory = 0
        labs = 0

        for sec in sections:

            for day in DAYS:

                for p in PERIODS:

                    value = timetable[sec][day][p]

                    if value and value["facName"] == name:

                        if value["isLab"]:
                            labs += 1
                        else:
                            theory += 1

        workload_summary.append({
            "name": name,
            "theoryHours": theory,
            "labHours": labs,
            "totalHours": theory + labs
        })

    # =====================================================
    # OUTPUT
    # =====================================================

    return {
        "sections": sections,
        "semester": semester,
        "year": params.get("year", ""),
        "timetables": [
            {
                "section": sec,
                "grid": timetable[sec]
            }
            for sec in sections
        ],
        "workloadSummary": workload_summary,
        "warnings": warnings
    }