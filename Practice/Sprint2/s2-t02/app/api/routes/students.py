
from flask import Blueprint, request, jsonify

students_bp = Blueprint("students", __name__)

students = [
    {"id": 1, "name": "Rahul", "age": 22},
    {"id": 2, "name": "Arun", "age": 23}
]


# READ - Get all students
@students_bp.route("/", methods=["GET"])
def get_students():
    return jsonify(students), 200


# READ - Get one student
@students_bp.route("/<int:student_id>", methods=["GET"])
def get_student(student_id):

    student = next(
        (s for s in students if s["id"] == student_id),
        None
    )

    if student is None:
        return jsonify({"error": "Student not found"}), 404

    return jsonify(student), 200


# CREATE - Add a student
@students_bp.route("/", methods=["POST"])
def add_student():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "JSON object required"}), 400

    if "name" not in data or "age" not in data:
        return jsonify({"error": "Name and age are required"}), 400

    if not isinstance(data["name"], str) or not data["name"].strip():
        return jsonify({"error": "Invalid name"}), 400

    if type(data["age"]) is not int or data["age"] <= 0:
        return jsonify({"error": "Age must be a positive integer"}), 400

    new_id = max((s["id"] for s in students), default=0) + 1

    student = {
        "id": new_id,
        "name": data["name"].strip(),
        "age": data["age"]
    }

    students.append(student)

    return jsonify(student), 201


# UPDATE - Update a student
@students_bp.route("/<int:student_id>", methods=["PUT"])
def update_student(student_id):

    student = next(
        (s for s in students if s["id"] == student_id),
        None
    )

    if student is None:
        return jsonify({"error": "Student not found"}), 404

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "JSON object required"}), 400

    if "name" not in data or "age" not in data:
        return jsonify({"error": "Name and age are required"}), 400

    if not isinstance(data["name"], str) or not data["name"].strip():
        return jsonify({"error": "Invalid name"}), 400

    if type(data["age"]) is not int or data["age"] <= 0:
        return jsonify({"error": "Age must be a positive integer"}), 400

    student["name"] = data["name"].strip()
    student["age"] = data["age"]

    return jsonify(student), 200


# DELETE - Delete a student
@students_bp.route("/<int:student_id>", methods=["DELETE"])
def delete_student(student_id):

    student = next(
        (s for s in students if s["id"] == student_id),
        None
    )

    if student is None:
        return jsonify({"error": "Student not found"}), 404

    students.remove(student)

    return jsonify({"message": "Student deleted successfully"}), 200
