
import json
from pathlib import Path

from rag import ask_question

BASE_DIR = Path(__file__).resolve().parent

PATIENT_FILE = BASE_DIR / "patients.json"
APPOINTMENT_FILE = BASE_DIR / "appointments.json"

doctors = [
    {"name": "Dr. Arun", "department": "Cardiology"},
    {"name": "Dr. Priya", "department": "Neurology"},
    {"name": "Dr. Kumar", "department": "Orthopedics"},
    {"name": "Dr. Meena", "department": "Pediatrics"},
    {"name": "Dr. Ravi", "department": "Dermatology"}
]


def load_data(file):
    if file.exists():
        try:
            return json.loads(file.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return []

    return []


def save_data(file, data):
    file.write_text(
        json.dumps(data, indent=4),
        encoding="utf-8"
    )


def add_patient():
    patients = load_data(PATIENT_FILE)

    name = input("Enter patient name: ").strip()
    age = input("Enter patient age: ").strip()
    gender = input("Enter gender: ").strip()
    disease = input("Enter disease: ").strip()

    patient = {
        "id": len(patients) + 1,
        "name": name,
        "age": age,
        "gender": gender,
        "disease": disease
    }

    patients.append(patient)
    save_data(PATIENT_FILE, patients)

    print("Patient added successfully!")


def view_patients():
    patients = load_data(PATIENT_FILE)

    if not patients:
        print("No patients found.")
        return

    for patient in patients:
        print(patient)


def view_doctors():
    print("\nDOCTOR DETAILS")

    for doctor in doctors:
        print(doctor["name"], "-", doctor["department"])


def book_appointment():
    appointments = load_data(APPOINTMENT_FILE)
    patients = load_data(PATIENT_FILE)

    if not patients:
        print("Please add a patient first.")
        return

    patient_name = input("Enter patient name: ").strip()

    patient_exists = any(
        p.get("name", "").lower() == patient_name.lower()
        for p in patients
    )

    if not patient_exists:
        print("Patient not found. Please check the name.")
        return

    view_doctors()
    doctor_name = input("Enter doctor name: ").strip()

    doctor_exists = any(
        d["name"].lower() == doctor_name.lower()
        for d in doctors
    )

    if not doctor_exists:
        print("Doctor not found.")
        return

    date = input("Enter appointment date: ").strip()
    time = input("Enter appointment time: ").strip()

    appointment = {
        "id": len(appointments) + 1,
        "patient": patient_name,
        "doctor": doctor_name,
        "date": date,
        "time": time
    }

    appointments.append(appointment)
    save_data(APPOINTMENT_FILE, appointments)

    print("Appointment booked successfully!")


def view_appointments():
    appointments = load_data(APPOINTMENT_FILE)

    if not appointments:
        print("No appointments found.")
        return

    for appointment in appointments:
        print(appointment)


while True:
    print("\n" + "=" * 40)
    print(" AI HOSPITAL MANAGEMENT ASSISTANT")
    print("=" * 40)

    print("1. Ask Hospital AI Chatbot")
    print("2. Add Patient")
    print("3. View Patients")
    print("4. View Doctors")
    print("5. Book Appointment")
    print("6. View Appointments")
    print("7. Exit")

    choice = input("\nEnter your choice: ").strip()

    if choice == "1":
        question = input("\nAsk your question: ")
        answer = ask_question(question)
        print("\nAI:", answer)

    elif choice == "2":
        add_patient()

    elif choice == "3":
        view_patients()

    elif choice == "4":
        view_doctors()

    elif choice == "5":
        book_appointment()

    elif choice == "6":
        view_appointments()

    elif choice == "7":
        print("Thank you for using our system!")
        break

    else:
        print("Invalid choice. Try again.")

