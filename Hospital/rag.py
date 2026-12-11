
import json
import os
import re
from pathlib import Path

import numpy as np
from openai import OpenAI
from dotenv import load_dotenv

from retriever import load_documents
from embedding import create_embedding

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
PATIENT_FILE = BASE_DIR / "patients.json"


# 1. COSINE SIMILARITY
def cosine_similarity(a, b):
    a = np.array(a, dtype=float).flatten()
    b = np.array(b, dtype=float).flatten()

    if a.size != b.size:
        return 0.0

    denominator = np.linalg.norm(a) * np.linalg.norm(b)

    if denominator == 0:
        return 0.0

    return float(np.dot(a, b) / denominator)


# 2. LOAD HOSPITAL DOCUMENTS
documents = load_documents()

if not documents:
    print("Warning: No documents found in knowledge folder.")


# 3. CREATE DOCUMENT EMBEDDINGS
document_embeddings = {}

for filename, content in documents.items():
    document_embeddings[filename] = create_embedding(content)


# 4. OPENAI CLIENT
client = OpenAI(
    base_url=os.getenv("BASE_URL"),
    api_key=os.getenv("API_KEY")
)


# 5. LOAD PATIENT RECORDS LOCALLY
def get_patient_data():
    if not PATIENT_FILE.exists():
        return []

    try:
        with open(PATIENT_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)

        return data if isinstance(data, list) else []

    except (json.JSONDecodeError, OSError):
        return []


# 6. NORMALIZE TEXT
def normalize(text):
    return re.sub(
        r"[^a-z0-9\s]",
        "",
        str(text).lower()
    ).strip()


# 7. SEARCH PATIENT RECORDS
def search_patients(question):
    patients = get_patient_data()
    q = normalize(question)

    if not patients:
        return "No patient records found. Please add a patient first."

    # Count patients
    if (
        "how many patient" in q
        or "number of patient" in q
        or "total patient" in q
    ):
        return f"Total patients: {len(patients)}"

    # List patients
    if "list patient" in q or "show patient" in q:
        return "\n".join(
            f"{p.get('name', 'Unknown')} - "
            f"Disease: {p.get('disease', 'Not recorded')}"
            for p in patients
        )

    # Match a recorded disease mentioned in the question
    matches = []

    for patient in patients:
        disease = normalize(patient.get("disease", ""))

        if disease and disease in q:
            matches.append(patient)

    if matches:
        names = [
            f"{p.get('name', 'Unknown')} "
            f"(Disease: {p.get('disease', 'Not recorded')})"
            for p in matches
        ]

        return "Matching patient(s): " + ", ".join(names)

    # Search by patient name
    for patient in patients:
        name = normalize(patient.get("name", ""))

        if name and name in q:
            return (
                f"Patient: {patient.get('name', 'Unknown')}\n"
                f"Age: {patient.get('age', 'Not recorded')}\n"
                f"Gender: {patient.get('gender', 'Not recorded')}\n"
                f"Disease: {patient.get('disease', 'Not recorded')}"
            )

    return "No matching patient record found."


# 8. GET DOCTOR DETAILS
def get_doctor_data():
    doctor_data = ""

    for filename, content in documents.items():
        if "doctor" in Path(filename).name.lower():
            doctor_data += str(content) + "\n"

    return doctor_data


# 9. COUNT DOCTORS
def count_doctors():
    doctor_data = get_doctor_data()

    if not doctor_data.strip():
        return 0

    return sum(
        1 for line in doctor_data.splitlines()
        if line.strip().lower().startswith("name:")
    )


# 10. GENERATE ANSWER FROM HOSPITAL DOCUMENTS
def generate_answer(question, context):
    prompt = f"""
You are a hospital information assistant.

Answer using only the hospital documents below.

Rules:
- Answer clearly and directly.
- Use recorded doctor names and specialties.
- Do not invent information.
- If information is missing, say it is not available.
- Do not diagnose diseases or prescribe medicines.

Hospital documents:
{context}

Question:
{question}

Answer:
"""

    response = client.chat.completions.create(
        model=os.getenv("MODEL"),
        messages=[
            {
                "role": "system",
                "content": "Answer accurately using the supplied hospital documents."
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0.1
    )

    return response.choices[0].message.content


# 11. MAIN QUESTION FUNCTION
def ask_question(user_input):
    if not user_input.strip():
        return "Please enter a question."

    question = user_input.lower().strip()

    # PATIENT QUESTIONS: SEARCH LOCAL JSON
    patient_keywords = [
        "patient",
        "patients",
        "who has",
        "who have",
        "which person has",
        "which person have",
        "patient with",
        "patient named",
        "list patient",
        "show patient"
    ]

    patient_names = [
        normalize(p.get("name", ""))
        for p in get_patient_data()
        if p.get("name")
    ]

    disease_names = [
        normalize(p.get("disease", ""))
        for p in get_patient_data()
        if p.get("disease")
    ]

    is_patient_question = (
        any(word in question for word in patient_keywords)
        or any(name in normalize(question) for name in patient_names)
        or any(disease in normalize(question) for disease in disease_names)
    )

    if is_patient_question:
        return search_patients(user_input)

    # DOCTOR COUNT
    if (
        "how many doctors" in question
        or "number of doctors" in question
        or "doctor count" in question
        or "total doctors" in question
        or "count doctors" in question
    ):
        count = count_doctors()

        if count == 0:
            return (
                "Doctor details not found. Check "
                "knowledge/doctor.txt and its Name: lines."
            )

        return f"There are {count} doctors in the hospital."

    # SPECIALIST QUESTIONS
    specialist_keywords = [
        "specialist", "specialization", "specialisation",
        "cardiologist", "neurologist", "orthopedic",
        "orthopaedic", "pediatrician", "paediatrician",
        "dermatologist", "dentist", "heart doctor",
        "skin doctor", "brain doctor", "bone doctor",
        "which doctor", "who treats", "who handles",
        "who is the doctor", "doctor for"
    ]

    if any(word in question for word in specialist_keywords):
        doctor_data = get_doctor_data()

        if not doctor_data.strip():
            return "Doctor details are missing in knowledge/doctor.txt."

        try:
            return generate_answer(user_input, doctor_data)
        except Exception as e:
            return f"Error generating answer: {e}"

    # GENERAL HOSPITAL QUESTIONS
    try:
        question_embedding = create_embedding(user_input)
        scored_docs = []

        for filename, embedding in document_embeddings.items():
            score = cosine_similarity(question_embedding, embedding)
            scored_docs.append((score, filename))

        scored_docs.sort(key=lambda item: item[0], reverse=True)

        context = ""

        for score, filename in scored_docs:
            context += f"\nDocument: {filename}\n"
            context += str(documents[filename]) + "\n"

        return generate_answer(user_input, context)

    except Exception as e:
        return f"Error generating answer: {e}"

