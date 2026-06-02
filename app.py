from flask import Flask, request, jsonify, send_from_directory
from database import *
from database import update_workload_and_schedule
from timetable_logic import generate_timetable
import os
import json

app = Flask(__name__, static_folder=".")

# =====================================================
# HOME
# =====================================================

@app.route("/")
def index():
    return send_from_directory(".", "index.html")


# =====================================================
# FACULTY APIs
# =====================================================

@app.route("/api/faculty", methods=["GET"])
def get_faculty():
    return jsonify(get_all_faculty())


@app.route("/api/faculty/<int:fid>", methods=["GET"])
def get_one_faculty(fid):

    faculty = get_all_faculty()

    for f in faculty:

        if f["id"] == fid:
            return jsonify(f)

    return jsonify({"error": "Faculty not found"}), 404


@app.route("/api/faculty", methods=["POST"])
def add_fac():

    data = request.get_json()

    if not data or not data.get("name"):
        return jsonify({"error": "Name required"}), 400

    fid = add_faculty(data)

    return jsonify({"id": fid}), 201


@app.route("/api/faculty/<int:fid>", methods=["PUT"])
def update_fac(fid):

    data = request.get_json()

    update_faculty(fid, data)

    return jsonify({"message": "updated"})


@app.route("/api/faculty/<int:fid>", methods=["DELETE"])
def delete_fac(fid):

    delete_faculty(fid)

    return jsonify({"message": "deleted"})


# =====================================================
# GENERATE TIMETABLE
# =====================================================

@app.route("/api/timetable/generate", methods=["POST"])
def generate():

    params = request.get_json()

    faculty = get_all_faculty()

    if not faculty:
        return jsonify({"error": "No faculty added"}), 400

    result = generate_timetable(faculty, params)

    if "error" in result:
        return jsonify(result), 400

    # =====================================================
    # SAVE WORKLOAD + FACULTY SCHEDULE
    # =====================================================

    for fac in faculty:

        fac_name = fac["name"]

        workload = next(
            (
                w for w in result["workloadSummary"]
                if w["name"] == fac_name
            ),
            None
        )

        if not workload:
            continue

        faculty_schedule = {}

        for tt in result["timetables"]:

            sec = tt["section"]
            grid = tt["grid"]

            for day, periods in grid.items():

                if day not in faculty_schedule:
                    faculty_schedule[day] = {}

                for p, value in periods.items():

                    if value and value["facName"] == fac_name:

                        faculty_schedule[day][str(p)] = (
                            f"{value['subject']} | Section {sec}"
                        )

        update_workload_and_schedule(
            fac["id"],
            {
                "totalHours": workload["totalHours"],
                "theoryHours": workload["theoryHours"],
                "labHours": workload["labHours"]
            },
            faculty_schedule
        )

    return jsonify(result)


# =====================================================
# RESET
# =====================================================

@app.route("/api/timetable/reset", methods=["POST"])
def reset():

    reset_all()

    return jsonify({"message": "reset done"})


# =====================================================
# WORKLOAD
# =====================================================

@app.route("/api/faculty/workload", methods=["GET"])
def get_workload():

    from database import get_db

    with get_db() as conn:

        rows = conn.execute(
            "SELECT * FROM faculty"
        ).fetchall()

    result = []

    for r in rows:

        wl = json.loads(r["workload"])

        result.append({
            "id": r["id"],
            "name": r["name"],
            "totalHours": wl.get("totalHours", 0),
            "theoryHours": wl.get("theoryHours", 0),
            "labHours": wl.get("labHours", 0),
            "schedule": json.loads(r["schedule"])
        })

    return jsonify(result)


# =====================================================
# START SERVER
# =====================================================

if __name__ == "__main__":

    init_db()

    port = int(os.environ.get("PORT", 5000))

    print(f"Running on http://localhost:{port}")

    app.run(debug=True)