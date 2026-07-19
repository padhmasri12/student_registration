from flask import Flask, render_template, request, jsonify, session, redirect, url_for

app = Flask(__name__)

# Secret key is REQUIRED by Flask to use secure sessions/cookies
app.secret_key = 'super_secret_university_key_change_this_later'

# Temporary in-memory database to hold registered students
students_database = {}

# ----------------- PAGE ROUTING -----------------

@app.route('/')
def home():
    """Renders the main selection landing page (Student vs Admin)."""
    return render_template('index.html')

@app.route('/signup')
def signup_page():
    """Renders the signup page."""
    return render_template('student_signup.html')

@app.route('/login')
def login_page():
    """Renders the login page."""
    return render_template('student_login.html')

@app.route('/dashboard')
def dashboard():
    """Renders the personalized student dashboard if logged in."""
    if 'student_email' not in session:
        return redirect(url_for('login_page'))
    
    email = session['student_email']
    student_data = students_database.get(email)
    
    # Safely get enrolled courses list, default to empty list if none chosen yet
    enrolled = student_data.get('enrolled_courses', []) if student_data else []
    
    return render_template('student_dashboard.html', student=student_data, email=email, enrolled_courses=enrolled)

@app.route('/logout')
def logout():
    """Clears the session and logs the student out."""
    session.pop('student_email', None)
    return redirect(url_for('login_page'))

# 1. Page Route: Renders the course enrollment page
@app.route('/enroll-courses')
def enroll_courses_page():
    if 'student_email' not in session:
        return redirect(url_for('login_page'))
    return render_template('course_enroll.html')

# 1. Page Route: Serves up the payment checkout page (MISTAKE FIXED HERE)
@app.route('/checkout', methods=['GET', 'POST'])
def checkout_page():
    if 'student_email' not in session:
        return redirect(url_for('login_page'))
    
    email = session['student_email']
    student_data = students_database.get(email)
    
    # Capture the submitted form courses before returning the page layout
    if request.method == 'POST':
        selected_subjects = request.form.getlist('subjects')
        if student_data:
            student_data['enrolled_courses'] = selected_subjects
            print(f"\n[COURSES LOCKED VIA FORM] {student_data['name']} enrolled in: {selected_subjects}")

    # Safety Check: Fallback gracefully if student data doesn't exist in memory yet
    student_name = student_data['name'] if student_data else "Student"
    return render_template('student_payment.html', name=student_name)

# 2. API Endpoint: Marks the student's account as paid
@app.route('/api/process-payment', methods=['POST'])
def api_process_payment():
    if 'student_email' not in session:
        return jsonify({"error": "Unauthorized"}), 401
    
    email = session['student_email']
    if email in students_database:
        # Flip their payment status inside our database memory
        students_database[email]['payment_status'] = 'PAID'
        students_database[email]['status'] = 'Approved' # Instantly approve them upon payment!
        print(f"\n[PAYMENT SUCCESS] {students_database[email]['name']} paid $1500.00.")
        return jsonify({"message": "Payment verified!"}), 200
        
    return jsonify({"error": "Record not found"}), 404

@app.route('/registration-receipt')
def registration_receipt():
    """Generates the final printable registration slip for the student."""
    if 'student_email' not in session:
        return redirect(url_for('login_page'))
        
    email = session['student_email']
    student_data = students_database.get(email)
    enrolled = student_data.get('enrolled_courses', []) if student_data else []
    
    return render_template('registration_receipt.html', student=student_data, email=email, enrolled_courses=enrolled)

# 2. API Endpoint: Receives and saves the selected courses
@app.route('/api/enroll', methods=['POST'])
def api_enroll():
    if 'student_email' not in session:
        return jsonify({"error": "Unauthorized access!"}), 401
        
    data = request.get_json()
    selected_subjects = data.get('subjects', [])
    
    email = session['student_email']
    
    # Save chosen subjects directly to the student's record inside our dictionary database
    if email in students_database:
        students_database[email]['enrolled_courses'] = selected_subjects
        print(f"\n[COURSES LOCKED] {students_database[email]['name']} enrolled in: {selected_subjects}")
        return jsonify({"message": "Courses registered successfully!"}), 200
        
    return jsonify({"error": "Student record not found."}), 404

# ----------------- API ENDPOINTS -----------------

@app.route('/api/signup', methods=['POST'])
def api_signup():
    data = request.get_json()
    name = data.get('name')
    roll_no = data.get('roll_no')
    email = data.get('email')
    course = data.get('course')
    password = data.get('password')

    if not all([name, roll_no, email, course, password]):
        return jsonify({"error": "All fields are required!"}), 400

    if email in students_database:
        return jsonify({"error": "A student with this email is already registered!"}), 400

    # Save student profile data with a default 'Pending' status
    students_database[email] = {
        "name": name,
        "roll_no": roll_no,
        "course": course,
        "password": password,
        "status": "Pending Approval"  # Default status for new signups
    }

    print(f"\n[SUCCESS] Registered: {name}")
    return jsonify({"message": "Registration successful!"}), 201


@app.route('/api/login', methods=['POST'])
def api_login():
    data = request.get_json()
    email = data.get('email')
    password = data.get('password')

    if not email or not password:
        return jsonify({"error": "Email and password are required!"}), 400

    student = students_database.get(email)
    if not student or student['password'] != password:
        return jsonify({"error": "Invalid email or password!"}), 401

    # PHASE 1 FIXED: Store the email in Flask Session
    session['student_email'] = email

    print(f"\n[SESSION CREATED] Student Logged In: {student['name']}")
    return jsonify({"message": "Login successful!"}), 200

# ----------------- ADMIN PORTAL MANAGEMENT -----------------

@app.route('/admin/dashboard')
def admin_dashboard():
    """Renders the master management portal displaying all student profiles."""
    # Passes the entire dictionary database directly to the template
    return render_template('admin_dashboard.html', students=students_database)

@app.route('/api/admin/approve', methods=['POST'])
def api_admin_approve():
    """Allows administrators to manually finalize applications."""
    data = request.get_json()
    email = data.get('email')
    
    if email in students_database:
        students_database[email]['status'] = 'Approved'
        print(f"\n[ADMIN ACTION] Application approved manually for: {email}")
        return jsonify({"message": "Application approved!"}), 200
        
    return jsonify({"error": "Student profile not found"}), 404

@app.route('/admin/review/<email>')
def admin_review_profile(email):
    """Renders the detailed appraisal card for an individual student dossier."""
    if email in students_database:
        student_data = students_database[email]
        return render_template('admin_approve.html', student=student_data, email=email)
    return "Profile Record Not Found", 404

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5002)