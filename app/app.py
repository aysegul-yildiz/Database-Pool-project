
import re  
from flask import Flask, jsonify, render_template, request, redirect, url_for, flash,  session
from flask_mysqldb import MySQL
from datetime import datetime
app = Flask(__name__)
app.config.from_object('config.Config')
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

        cur = mysql.connection.cursor()
        cur.execute("SELECT user_id, first_name, email, password FROM User WHERE email = %s", (email,))
        user = cur.fetchone()
        cur.close()

        if user and user[3] == password:  # Assuming password is the 4th column (index 3)
            session['loggedin'] = True
            session['userid'] = user[0]
            session['first_name'] = user[1]
            session['email'] = user[2]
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
        date_of_birth = request.form.get('date_of_birth')
        medical_conditions = request.form.get('medical_conditions')
        blood_type = request.form.get('blood_type')
        email = request.form.get('email')
        password = request.form.get('password')

        if not all([first_name, surname, phone, email, password]):
            flash("All fields are required!", "danger")
            return render_template('register.html')

        # Check for email existence
        cur = mysql.connection.cursor()
        cur.execute("SELECT * FROM User WHERE email = %s", (email,))
        existing_user = cur.fetchone()

        if existing_user:
            flash("Email is already registered!", "danger")
        else:
            try:
                cur.execute("""
                    INSERT INTO users (first_name, surname, phone, date_of_birth, 
                                       medical_conditions, blood_type, email, password) 
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """, (first_name, surname, phone, date_of_birth, medical_conditions, 
                      blood_type, email, password))
                mysql.connection.commit()
                flash("Registration successful!", "success")
            except Exception as e:
                flash("An error occurred during registration. Please try again.", "danger")
            finally:
                cur.close()
                return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/book_session', methods=['GET', 'POST'])
def book_session():
    if request.method == 'POST':
        swimmer_id = request.form.get('swimmer_id')
        session_id = request.form.get('session_id')
        booking_date = datetime.today().date()

        cur = mysql.connection.cursor()
        # Check for existing booking
        cur.execute("SELECT * FROM Book WHERE member_id = %s AND session_id = %s", 
                    (swimmer_id, session_id))
        existing_booking = cur.fetchone()

        if existing_booking:
            flash("You already have a booking for this timeslot!", "danger")
        else:
            cur.execute("""
                INSERT INTO bookings (member_id, session_id, booking_date) 
                VALUES (%s, %s, %s)
            """, (swimmer_id, session_id, booking_date))
            mysql.connection.commit()
            flash("Booking successful!", "success")
        cur.close()
        return redirect(url_for('index'))

    # Fetch all sessions
    cur = mysql.connection.cursor()
    cur.execute("SELECT session_id, start_time, end_time FROM Session")
    Session = cur.fetchall()
    cur.close()

    return render_template('book_session.html', Session=Session)

@app.route('/create_class', methods=['GET', 'POST'])
def create_class():
    if request.method == 'POST':
        coach_id = request.form['coach_id']
        start_time = request.form['start_time']
        end_time = request.form['end_time']
        category_level = request.form.get('category_level', None)

        cur = mysql.connection.cursor()
        
        # Validate coach_id
        cur.execute("SELECT * FROM Coach WHERE user_id = %s", (coach_id,))
        coach = cur.fetchone()
        if not coach:
            flash("Invalid coach ID!", "danger")
            cur.close()
            return render_template('create_class.html')

        # Insert session
        try:
            cur.execute("""
                INSERT INTO Session (start_time, end_time) 
                VALUES (%s, %s)
            """, (start_time, end_time))
            session_id = cur.lastrowid

            # Insert educational session if needed
            if category_level:
                cur.execute("""
                    INSERT INTO Educational_Session (session_id, coach_id, category_level)
                    VALUES (%s, %s, %s)
                """, (session_id, coach_id, category_level))
            mysql.connection.commit()
            flash("Class created successfully!", "success")
        except Exception as e:
            mysql.connection.rollback()
            flash("An error occurred: " + str(e), "danger")
        finally:
            cur.close()

        return redirect(url_for('index'))

    return render_template('create_class.html')


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)

