from flask import Flask, render_template, request, redirect, url_for, jsonify, session
import qrcode
import os
import uuid
from datetime import datetime

app = Flask(__name__)
app.secret_key = "medscript_secret_key_2025"

prescriptions = {}
orders = []

# ── DUMMY LOGIN CREDENTIALS ──
DOCTOR_USERNAME = "doctor"
DOCTOR_PASSWORD = "doctor123"
PATIENT_USERNAME = "patient"
PATIENT_PASSWORD = "patient123"

# ── AI MEDICINE SUGGESTIONS DATABASE ──
MEDICINE_SUGGESTIONS = {
    "viral fever": {
        "medicines": ["Paracetamol 500mg", "Cetirizine 10mg", "ORS Powder", "Vitamin C 500mg"],
        "instructions": "Paracetamol - 1 tab twice daily after food.\nCetirizine - 1 tab at night.\nORS - 1 glass twice daily.\nDrink plenty of water and take rest."
    },
    "common cold": {
        "medicines": ["Cetirizine 10mg", "Phenylephrine 10mg", "Paracetamol 500mg", "Steam Inhalation"],
        "instructions": "Cetirizine - 1 tab at night.\nPhenylephrine - 1 tab twice daily.\nParacetamol - 1 tab if fever occurs.\nTake steam inhalation twice daily."
    },
    "cough": {
        "medicines": ["Dextromethorphan Syrup", "Guaifenesin 200mg", "Honey Lemon Drops", "Steam Inhalation"],
        "instructions": "Dextromethorphan - 2 tsp three times daily.\nGuaifenesin - 1 tab twice daily after food.\nAvoid cold drinks and ice cream."
    },
    "hypertension": {
        "medicines": ["Amlodipine 5mg", "Telmisartan 40mg", "Aspirin 75mg", "Atenolol 50mg"],
        "instructions": "Amlodipine - 1 tab daily morning.\nTelmisartan - 1 tab daily morning.\nAspirin - 1 tab daily after food.\nMonitor BP daily. Avoid salt."
    },
    "diabetes": {
        "medicines": ["Metformin 500mg", "Glimepiride 1mg", "Vitamin B12", "Aspirin 75mg"],
        "instructions": "Metformin - 1 tab twice daily after food.\nGlimepiride - 1 tab before breakfast.\nVitamin B12 - 1 tab daily.\nMonitor blood sugar daily."
    },
    "headache": {
        "medicines": ["Paracetamol 500mg", "Ibuprofen 400mg", "Domperidone 10mg"],
        "instructions": "Paracetamol - 1 tab twice daily.\nIbuprofen - 1 tab after food if pain persists.\nTake rest in dark quiet room."
    },
    "stomach pain": {
        "medicines": ["Pantoprazole 40mg", "Domperidone 10mg", "Dicyclomine 10mg", "ORS Powder"],
        "instructions": "Pantoprazole - 1 tab before breakfast.\nDomperidone - 1 tab before meals.\nDicyclomine - 1 tab three times daily.\nAvoid spicy food."
    },
    "diarrhea": {
        "medicines": ["ORS Powder", "Loperamide 2mg", "Metronidazole 400mg", "Zinc 20mg"],
        "instructions": "ORS - 1 glass after every loose motion.\nLoperamide - 1 tab after loose motion.\nMetronidazole - 1 tab three times daily after food.\nDrink boiled water only."
    },
    "skin allergy": {
        "medicines": ["Cetirizine 10mg", "Hydrocortisone Cream", "Calamine Lotion", "Vitamin E Capsule"],
        "instructions": "Cetirizine - 1 tab at night.\nApply Hydrocortisone cream on affected area twice daily.\nApply Calamine lotion for itching.\nAvoid soap on affected area."
    },
    "back pain": {
        "medicines": ["Ibuprofen 400mg", "Thiocolchicoside 4mg", "Diclofenac Gel", "Calcium 500mg"],
        "instructions": "Ibuprofen - 1 tab twice daily after food.\nThiocolchicoside - 1 tab twice daily.\nApply Diclofenac gel on affected area.\nAvoid heavy lifting."
    },
    "eye infection": {
        "medicines": ["Moxifloxacin Eye Drops", "Sodium Hyaluronate Eye Drops", "Paracetamol 500mg"],
        "instructions": "Moxifloxacin - 1 drop 4 times daily.\nSodium Hyaluronate - 1 drop twice daily.\nDo not touch eyes with hands.\nWear sunglasses outdoors."
    },
    "cold and cough": {
        "medicines": ["Cetirizine 10mg", "Dextromethorphan Syrup", "Paracetamol 500mg", "Vitamin C 500mg"],
        "instructions": "Cetirizine - 1 tab at night.\nDextromethorphan - 2 tsp three times daily.\nParacetamol - 1 tab twice daily.\nDrink warm water with honey."
    }
}


# ── AI SUGGESTION ROUTE ──
@app.route("/get_suggestions", methods=["POST"])
def get_suggestions():
    data = request.json
    diagnosis = data.get("diagnosis", "").lower().strip()
    result = MEDICINE_SUGGESTIONS.get(diagnosis, None)
    if result:
        return jsonify({"found": True, "medicines": result["medicines"], "instructions": result["instructions"]})
    for key in MEDICINE_SUGGESTIONS:
        if key in diagnosis or diagnosis in key:
            result = MEDICINE_SUGGESTIONS[key]
            return jsonify({"found": True, "medicines": result["medicines"], "instructions": result["instructions"]})
    return jsonify({"found": False})


# ── HOME PAGE ──
@app.route("/")
def home():
    return render_template("index.html")


# ── DOCTOR LOGIN PAGE ──
@app.route("/doctor_login", methods=["GET", "POST"])
def doctor_login():
    error = None
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        if username == DOCTOR_USERNAME and password == DOCTOR_PASSWORD:
            session["doctor_logged_in"] = True
            return redirect(url_for("doctor"))
        else:
            error = "Invalid username or password. Please try again."
    return render_template("doctor_login.html", error=error)


# ── DOCTOR LOGOUT ──
@app.route("/doctor_logout")
def doctor_logout():
    session.pop("doctor_logged_in", None)
    return redirect(url_for("doctor_login"))


# ── DOCTOR PAGE (protected) ──
@app.route("/doctor")
def doctor():
    if not session.get("doctor_logged_in"):
        return redirect(url_for("doctor_login"))
    return render_template("doctor.html")


# ── PATIENT LOGIN PAGE ──
@app.route("/patient_login", methods=["GET", "POST"])
def patient_login():
    error = None
    pid = request.args.get("pid", "")
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        pid = request.form.get("pid", "")
        if username == PATIENT_USERNAME and password == PATIENT_PASSWORD:
            session["patient_logged_in"] = True
            if pid:
                return redirect(url_for("view_prescription", pid=pid))
            return redirect(url_for("home"))
        else:
            error = "Invalid username or password. Please try again."
    return render_template("patient_login.html", error=error, pid=pid)


# ── PATIENT LOGOUT ──
@app.route("/patient_logout")
def patient_logout():
    session.pop("patient_logged_in", None)
    return redirect(url_for("patient_login"))


# ── CREATE PRESCRIPTION ──
@app.route("/create_prescription", methods=["POST"])
def create_prescription():
    if not session.get("doctor_logged_in"):
        return redirect(url_for("doctor_login"))

    patient_name  = request.form.get("patient_name")
    patient_age   = request.form.get("patient_age")
    diagnosis     = request.form.get("diagnosis")
    medicines_raw = request.form.get("medicines")
    instructions  = request.form.get("instructions")
    doctor_name   = request.form.get("doctor_name")

    medicines = [m.strip() for m in medicines_raw.split(",") if m.strip()]
    prescription_id = str(uuid.uuid4())[:8]
    date_created = datetime.now().strftime("%d %B %Y, %I:%M %p")

    prescriptions[prescription_id] = {
        "id": prescription_id,
        "patient_name": patient_name,
        "patient_age": patient_age,
        "diagnosis": diagnosis,
        "medicines": medicines,
        "instructions": instructions,
        "doctor_name": doctor_name,
        "date": date_created
    }

    prescription_url = url_for("view_prescription", pid=prescription_id, _external=True)

    qr = qrcode.QRCode(version=1, box_size=10, border=4)
    qr.add_data(prescription_url)
    qr.make(fit=True)
    qr_image = qr.make_image(fill_color="black", back_color="white")

    qr_filename = f"qr_{prescription_id}.png"
    qr_filepath = os.path.join("static", "qrcodes", qr_filename)
    qr_image.save(qr_filepath)

    return render_template(
        "success.html",
        prescription_id=prescription_id,
        patient_name=patient_name,
        qr_filename=qr_filename,
        prescription_url=prescription_url
    )


# ── VIEW PRESCRIPTION ──
@app.route("/prescription/<pid>")
def view_prescription(pid):
    if not session.get("patient_logged_in"):
        return redirect(url_for("patient_login", pid=pid))
    prescription = prescriptions.get(pid)
    if not prescription:
        return render_template("error.html", message="Prescription not found.")
    return render_template("prescription.html", prescription=prescription)


# ── ORDER PAGE ──
@app.route("/order/<pid>")
def order_page(pid):
    if not session.get("patient_logged_in"):
        return redirect(url_for("patient_login", pid=pid))
    prescription = prescriptions.get(pid)
    if not prescription:
        return render_template("error.html", message="Invalid prescription ID.")
    return render_template("order.html", prescription=prescription)


# ── PLACE ORDER ──
@app.route("/place_order", methods=["POST"])
def place_order():
    name    = request.form.get("name")
    address = request.form.get("address")
    phone   = request.form.get("phone")
    pid     = request.form.get("prescription_id")
    payment = request.form.get("payment_method")

    prescription = prescriptions.get(pid, {})
    medicines = prescription.get("medicines", [])

    order_id = str(uuid.uuid4())[:6].upper()
    order = {
        "order_id": order_id,
        "patient_name": name,
        "address": address,
        "phone": phone,
        "medicines": medicines,
        "payment_method": payment,
        "status": "Order Received",
        "prescription_id": pid,
        "time": datetime.now().strftime("%d %B %Y, %I:%M %p")
    }
    orders.append(order)
    return render_template("payment_success.html", order=order)
# ── DOCTOR ANALYTICS DASHBOARD ──
@app.route("/doctor_dashboard")
def doctor_dashboard():
    if not session.get("doctor_logged_in"):
        return redirect(url_for("doctor_login"))

    # Count total prescriptions
    total_prescriptions = len(prescriptions)

    # Count today's prescriptions
    today = datetime.now().strftime("%d %B %Y")
    todays_prescriptions = [
        p for p in prescriptions.values()
        if today in p["date"]
    ]

    # Count total orders
    total_orders = len(orders)

    # Count medicine frequency
    medicine_count = {}
    for p in prescriptions.values():
        for med in p["medicines"]:
            medicine_count[med] = medicine_count.get(med, 0) + 1

    # Sort medicines by frequency
    top_medicines = sorted(
        medicine_count.items(),
        key=lambda x: x[1],
        reverse=True
    )[:5]

    # Get recent patients
    recent_prescriptions = list(prescriptions.values())[-5:]
    recent_prescriptions.reverse()

    # Count diagnosis frequency
    diagnosis_count = {}
    for p in prescriptions.values():
        d = p["diagnosis"]
        diagnosis_count[d] = diagnosis_count.get(d, 0) + 1

    top_diagnoses = sorted(
        diagnosis_count.items(),
        key=lambda x: x[1],
        reverse=True
    )[:5]

    return render_template(
        "doctor_dashboard.html",
        total_prescriptions=total_prescriptions,
        todays_count=len(todays_prescriptions),
        total_orders=total_orders,
        top_medicines=top_medicines,
        recent_prescriptions=recent_prescriptions,
        top_diagnoses=top_diagnoses,
        max_med_count=top_medicines[0][1] if top_medicines else 1
    )
# ── PATIENT MEDICAL HISTORY ──
@app.route("/history/<patient_name>")
def patient_history(patient_name):
    # Find all prescriptions for this patient
    patient_prescriptions = [
        p for p in prescriptions.values()
        if p["patient_name"].lower() == patient_name.lower()
    ]
    # Sort by newest first
    patient_prescriptions.reverse()

    return render_template(
        "history.html",
        patient_name=patient_name,
        patient_prescriptions=patient_prescriptions,
        total=len(patient_prescriptions)
    )

# ── PHARMACY DASHBOARD ──
@app.route("/pharmacy")
def pharmacy():
    return render_template("pharmacy.html", orders=orders)


# ── UPDATE ORDER STATUS ──
@app.route("/update_status", methods=["POST"])
def update_status():
    data = request.json
    order_id = data.get("order_id")
    new_status = data.get("status")
    for order in orders:
        if order["order_id"] == order_id:
            order["status"] = new_status
            return jsonify({"success": True})
    return jsonify({"success": False})


if __name__ == "__main__":
    os.makedirs(os.path.join("static", "qrcodes"), exist_ok=True)
    app.run(debug=True, host="0.0.0.0", port=5000)