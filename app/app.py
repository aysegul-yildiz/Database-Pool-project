
import re  
from flask import Flask, jsonify, render_template, request, redirect, url_for, flash,  session
from flask_mysqldb import MySQL
from datetime import datetime
from models import db, User, Session, EducationalSession, Book
app = Flask(__name__)
app.config.from_object('config.Config')
db.init_app(app)
mysql = MySQL(app)  

@app.route('/')
def index():
    if 'loggedin' not in session:
        return redirect(url_for('login'))
    return render_template('index.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')

        # Query the User table
        user = User.query.filter_by(email=email).first()

        if user and user.password == password:
            session['loggedin'] = True
            session['userid'] = user.user_id
            session['first_name'] = user.first_name
            session['email'] = user.email
            flash('Logged in successfully!', 'success')
            return redirect(url_for('index'))
        else:
            flash('Invalid credentials!', 'danger')
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        first_name = request.form.get('first_name')
        surname = request.form.get('surname')
        phone = request.form.get('phone')
        # checks the phone format 
        if not re.match(r'^\+90\(\d{3}\)\d{3} \d{2} \d{2}$', phone):
            flash('Phone number must be in the format +90(xxx)xxx xx xx', 'danger')
            return render_template('register.html')
        date_of_birth = request.form.get('date_of_birth')
        medical_conditions = request.form.get('medical_conditions')
        blood_type = request.form.get('blood_type')
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')

        # checks whether all data fields are filled
        if not all([first_name, surname, phone, username, email, password]):
            return jsonify({"error": "All fields are required"}), 400
        # check if email already exists
        if User.query.filter_by(email=email).first():
            flash('Email is already registered!', 'danger')
        else:
            # Create a new user
            new_user = User(
                first_name=first_name,
                surname=surname,
                phone=phone,
                date_of_birth=date_of_birth,
                medical_conditions=medical_conditions,
                blood_type=blood_type,
                #username=username,
                email=email,
                password=password  ### NOTE: Security is overlooked for now
            )

            try:
                db.session.add(new_user)
                db.session.commit()

                flash('Registration successful! You can now log in.', 'success')
                return redirect(url_for('login'))
            except Exception as e:
                db.session.rollback()
                flash('An error occurred during registration. Please try again.', 'danger')
                return render_template('register.html')
        
    return render_template('register.html')


@app.route('/book_session', methods=['GET', 'POST'])
def book_session():
    if request.method == 'POST':
        swimmer_id = request.form.get('swimmer_id')
        session_id = request.form.get('session_id')
        booking_date = datetime.today().date()

        # Check for existing booking
        existing_booking = Book.query.filter_by(member_id=swimmer_id, session_id=session_id).first()
        if existing_booking:
            flash("You already have a booking for this timeslot!", 'danger')
            return redirect(url_for('book_session'))

        # Create a new booking
        new_booking = Book(member_id=swimmer_id, session_id=session_id, booking_date=booking_date)
        db.session.add(new_booking)
        db.session.commit()
        flash("Booking successful!", 'success')
        return redirect(url_for('index'))

    sessions = Session.query.all()
    return render_template('book_session.html', sessions=sessions)


@app.route('/create_class', methods=['GET', 'POST'])
def create_class():
    if request.method == 'POST':
        coach_id = request.form['coach_id']
        start_time = request.form['start_time']
        end_time = request.form['end_time']
        category_level = request.form.get('category_level', None)

        # Create a new session
        new_session = Session(start_time=start_time, end_time=end_time)
        db.session.add(new_session)
        db.session.commit()

        # Create educational session if category_level is provided
        if category_level:
            edu_session = EducationalSession(session_id=new_session.session_id, coach_id=coach_id, category_level=category_level)
            db.session.add(edu_session)
            db.session.commit()

        flash("Class created successfully!", 'success')
        return redirect(url_for('index'))

    return render_template('create_class.html')

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)

