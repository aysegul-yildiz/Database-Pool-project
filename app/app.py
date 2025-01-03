
import re  
from flask import Flask, jsonify, render_template, request, redirect, url_for, flash, session
from flask_mysqldb import MySQL
from MySQLdb.cursors import DictCursor
from datetime import datetime, timedelta
from apscheduler.schedulers.background import BackgroundScheduler
import atexit
import MySQLdb

app = Flask(__name__)
app.config.from_object('config.Config')
mysql = MySQL(app)  

app.secret_key = "your_secret_key"  # Replace this with a strong secret key
app.permanent_session_lifetime = timedelta(minutes=5)  # Session timeout set to 30 minutes


@app.before_request
def session_management():
    session.permanent = True  # Ensures session timeout works
    if 'loggedin' in session:
        session.modified = True  # Update session's last activity timestamp
    else:
        # Redirect to login if user tries to access a restricted page
        if request.endpoint not in ['login', 'register', 'index', 'static','nonmember_dashboard']:
            return redirect(url_for('login'))

@app.route('/')
def index():
    if 'loggedin' not in session:
        return redirect(url_for('login'))

    user_type = session.get('user_type')
    if user_type == 'Swimmer':
        return redirect(url_for('swimmer_dashboard'))
    elif user_type == 'Coach':
        return redirect(url_for('coach_dashboard'))
    elif user_type == 'Admin':
        return redirect(url_for('admin_dashboard'))
    else:
        flash("Unknown user type. Please log in again.", "danger")
        return redirect(url_for('login'))


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        user_type = request.form.get('user_type')

        cur = mysql.connection.cursor()
        cur.execute("SELECT user_id, first_name, email, password FROM User WHERE email = %s", (email,))
        user = cur.fetchone()

        if user and user[3] == password:  # Verify password
            user_id = user[0]

            # Check user type in corresponding table
            type_query = None
            if user_type == "Admin":
                type_query = "SELECT user_id FROM Admin WHERE user_id = %s"
            elif user_type == "Swimmer":
                type_query = "SELECT user_id FROM Swimmer WHERE user_id = %s"
            elif user_type == "Lifeguard":
                type_query = "SELECT user_id FROM Lifeguard WHERE user_id = %s"
            elif user_type == "Coach":
                type_query = "SELECT user_id FROM Coach WHERE user_id = %s"

            if type_query:
                cur.execute(type_query, (user_id,))
                type_check = cur.fetchone()

                if type_check:  # If the user_id exists in the correct table
                    session['loggedin'] = True
                    session['userid'] = user_id
                    session['first_name'] = user[1]
                    session['email'] = user[2]
                    session['user_type'] = user_type
                    flash(f'Logged in as {user_type} successfully!', 'success')

                    # Redirect to respective dashboard
                    if user_type == "Admin":
                        return redirect(url_for('admin_dashboard'))
                    elif user_type == "Swimmer":
                        return redirect(url_for('swimmer_dashboard'))
                    elif user_type == "Coach":
                        return redirect(url_for('coach_dashboard'))
                    elif user_type == "Lifeguard":
                        return redirect(url_for('lifeguard_dashboard'))

            flash("Invalid user type selected for this account!", "danger")
        else:
            flash("Invalid email or password!", "danger")

        cur.close()

    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    cur = None  # Initialize `cur` to ensure it is always defined
    if request.method == 'POST':
        try:
            # Common Fields for Swimmer Registration
            first_name = request.form.get('first_name')
            surname = request.form.get('surname')
            phone = request.form.get('phone')
            email = request.form.get('email')
            password = request.form.get('password')
            date_of_birth = request.form.get('date_of_birth')
            medical_conditions = request.form.getlist('medical_conditions')  # Returns a list
            medical_conditions_str = ", ".join(medical_conditions)
            blood_type = request.form.get('blood_type')

            # Swimmer-Specific Fields
            proficiency = request.form.get('proficiency') or "Beginner"
            membership_type = "Standard"
            access_level = "Basic"  # Default access level
            start_date = datetime.today().date()

            # Validate Required Fields
            if not all([first_name, surname, phone, email, password]):
                flash("Please fill in all required fields!", "danger")
                return render_template('register.html')

            cur = mysql.connection.cursor()

            # Check for duplicate email
            cur.execute("SELECT email FROM User WHERE email = %s", (email,))
            if cur.fetchone():
                flash("An account with this email already exists!", "danger")
                return render_template('register.html')

            # Insert into User table
            cur.execute("""
                INSERT INTO User (password, first_name, surname, phone, email, date_of_birth, medical_conditions, blood_type)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """, (password, first_name, surname, phone, email, date_of_birth, medical_conditions_str, blood_type))
            user_id = cur.lastrowid
            mysql.connection.commit()  # Commit after User insertion

            # Insert into Swimmer table
            cur.execute("""
                INSERT INTO Swimmer (user_id, role, access_level, proficiency, membership_type)
                VALUES (%s, %s, %s, %s, %s)
            """, (user_id, "Swimmer", access_level, proficiency, membership_type))

            # Insert into Member table
            cur.execute("""
                INSERT INTO Member (user_id, start_date, end_date)
                VALUES (%s, %s, NULL)
            """, (user_id, start_date))

            mysql.connection.commit()

            # Set session variables and redirect to dashboard
            session['loggedin'] = True
            session['userid'] = user_id
            session['first_name'] = first_name
            session['email'] = email
            session['user_type'] = "Swimmer"

            flash("Registration successful!", "success")
            return redirect(url_for('swimmer_dashboard'))

        except Exception as e:
            mysql.connection.rollback()  # Rollback all changes on error
            print(f"Error during registration: {str(e)}", flush=True)
            flash(f"Registration failed: {str(e)}", "danger")

        finally:
            if cur:
                cur.close()

    return render_template('register.html')


@app.route('/nonmember_dashboard', methods=['GET', 'POST'])
def nonmember_dashboard():
    cur = mysql.connection.cursor()

    if request.method == 'POST':
        # Capture the session ID, name, and phone number from the form
        session_id = request.form.get('session_id')
        name = request.form.get('name')
        phone = request.form.get('phone')
        booking_date = datetime.today().date()

        # Check if the phone number has already booked this session
        cur.execute("""
            SELECT * FROM Booking_NonMember 
            WHERE session_id = %s AND phone = %s
        """, (session_id, phone))
        existing_booking = cur.fetchone()

        if existing_booking:
            flash("You have already booked this session!", "danger")
        else:
            try:
                # Insert booking into Booking_NonMember
                cur.execute("""
                    INSERT INTO Booking_NonMember (session_id, name, phone, booking_date) 
                    VALUES (%s, %s, %s, %s)
                """, (session_id, name, phone, booking_date))
                mysql.connection.commit()
                flash("Session booked successfully!", "success")
            except Exception as e:
                mysql.connection.rollback()
                flash(f"Could not book the session: {e}", "danger")

        return redirect(url_for('nonmember_dashboard'))

    # Fetch all group educational sessions
    cur.execute("""
        SELECT gs.session_id, es.category_level, s.start_time, s.end_time, 
               u.first_name AS coach_name, p.pool_type, l.lane_id, gs.capacity, 
               (SELECT COUNT(*) FROM Booking_NonMember bn WHERE bn.session_id = gs.session_id) AS booked_count
        FROM Group_Session gs
        JOIN Educational_Session es ON gs.session_id = es.session_id
        JOIN Session s ON es.session_id = s.session_id
        JOIN Coach c ON es.coach_id = c.user_id
        JOIN User u ON c.user_id = u.user_id
        JOIN Lane l ON s.lane_id = l.lane_id AND s.pool_id = l.pool_id
        JOIN Pool p ON l.pool_id = p.pool_id;
    """)
    group_sessions = cur.fetchall()
    cur.close()

    return render_template('nonmember_dashboard.html', group_sessions=group_sessions)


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

@app.route('/get_lanes/<int:pool_id>', methods=['GET'])
def get_lanes(pool_id):
    cur = mysql.connection.cursor()
    try:
        # Use a raw SQL query to fetch lanes based on the pool_id
        query = f"SELECT lane_id, pool_id FROM Lane WHERE pool_id = {pool_id}"
        cur.execute(query)
        lanes = cur.fetchall()
        
        # Convert the result into a list of dictionaries for easier JSON serialization
        lane_list = [{'lane_id': lane[0], 'pool_id': lane[1]} for lane in lanes]
        return jsonify(lane_list)
    except Exception as e:
        return jsonify({'error': str(e)})
    finally:
        cur.close()

@app.route('/create_class', methods=['GET', 'POST'])
def create_class():
    if request.method == 'POST':
        try:
            # grab fields from form:
            session_type = request.form.get('session_type', None)  # 'group' or 'private'
            coach_id = request.form['coach_id']
            start_time = request.form['start_time']
            end_time = request.form['end_time']
            pool_id = request.form['pool_id']

            single_lane_id = request.form.get('single_lane_id', None)
            multiple_lanes = request.form.getlist('lane_ids')  # format looks like this: ["1-1","2-1"]
            
            session_fee = request.form.get('price')    # <-- Not in schema, you may need to store it Habibe pushed changes on that check it
            capacity = request.form.get('capacity')  # only for session_type: group            
            category_level = request.form.get('category_level', None)
            focus_area = request.form.get('focus_area', None)  
            min_age = request.form.get('min_age', None)
            max_age = request.form.get('max_age', None)
            gender_restriction = request.form.get('gender_restriction', None)
            
            cur = mysql.connection.cursor(DictCursor)

            #Validate times and check coach
            start_time_parsed = start_time.replace("T"," ")  # "2024-01-01 08:00"
            end_time_parsed = end_time.replace("T"," ")

            start_time_obj = datetime.strptime(start_time_parsed, "%Y-%m-%d %H:%M")
            end_time_obj = datetime.strptime(end_time_parsed, "%Y-%m-%d %H:%M")

            if start_time_obj >= end_time_obj:
                flash("End time must be after start time!", "danger")
                return render_template('create_class.html')

            # Validate coach_id
            cur.execute("SELECT * FROM Coach WHERE user_id = %s", (coach_id,))
            coach = cur.fetchone()
            if not coach:
                flash("Invalid coach ID!", "danger")
                cur.close()
                return render_template('create_class.html')

            lane_id = single_lane_id
            # Check if there is time overlap in the same pool/lane
            if session_type == 'private':
                cur.execute("""
                    SELECT COUNT(*) AS overlap_count 
                    FROM Session
                    WHERE pool_id = %s AND lane_id = %s
                    AND (
                            (%s BETWEEN start_time AND end_time)
                            OR (%s BETWEEN start_time AND end_time)
                            OR (start_time BETWEEN %s AND %s)
                        )
                """, (pool_id, lane_id, start_time_parsed, end_time_parsed,
                    start_time_parsed, end_time_parsed))
            elif session_type == 'group':
                lanes_to_check = [int(item.split('-')[0]) for item in multiple_lanes]

                if not lanes_to_check:
                    flash("No lanes selected for group session!", "danger")
                    return render_template('create_class.html', pools=[], lanes=[])
                
                lanePlaceholders = ', '.join(['%s'] * len(lanes_to_check))
                query = f"""
                    SELECT COUNT(*) AS overlap_count
                    FROM Session s
                    LEFT JOIN Group_Session_Lane gsl ON s.session_id = gsl.session_id
                    WHERE s.pool_id = %s
                      AND gsl.lane_id IN ({lanePlaceholders})
                      AND (
                            (%s BETWEEN s.start_time AND s.end_time)
                            OR (%s BETWEEN s.start_time AND s.end_time)
                            OR (s.start_time BETWEEN %s AND %s)
                         )
                """
                cur.execute(query, (pool_id, *lanes_to_check, start_time_parsed, end_time_parsed, start_time_parsed, end_time_parsed))

                overlap = cur.fetchone()
                if overlap['overlap_count'] > 0:
                    flash("The session overlaps with an existing one!", "danger")
                    return render_template('create_class.html')

            # perform necessary insertions:
            # may possibly need  "price"/ "fee", add that column if needed.
            # insert into Session
            lane_id_for_session = None if session_type == 'group' else single_lane_id # Sets session lane_id to null if it is a group session
            cur.execute("""
                INSERT INTO Session (start_time, end_time, lane_id, pool_id, session_fee)
                VALUES (%s, %s, %s, %s, %s)
            """, (start_time_parsed, end_time_parsed, lane_id, pool_id, session_fee))
            session_id = cur.lastrowid

            # insert into Educational_Session
            cur.execute("""
                INSERT INTO Educational_Session (session_id, coach_id, category_level, focus_area)
                VALUES (%s, %s, %s, %s)
            """, (session_id, coach_id, category_level, focus_area))

            # Insert either into Group_Session or Private_Session
            if session_type == 'group':
                # For a Group Session, insert capacity
                cur.execute("""
                    INSERT INTO Group_Session (session_id, capacity)
                    VALUES (%s, %s)
                """, (session_id, capacity))

                for item in multiple_lanes:
                    lane_id, pool_id = map(int, item.split('-'))
                    cur.execute(
                        """
                        INSERT INTO Group_Session_Lane (session_id, lane_id, pool_id)
                        VALUES (%s, %s, %s)
                        """,
                        (session_id, lane_id, pool_id)
                    )

            elif session_type == 'private':
                if not single_lane_id:
                    flash("Must pick a lane for a Private Session!", "danger")
                    cur.close()
                    return render_template('create_class.html', pools=[], lanes=[])

                # For a Private Session, store the single lane/pool in Private_Session
                cur.execute("""
                    INSERT INTO Private_Session (session_id, lane_id, pool_id)
                    VALUES (%s, %s, %s)
                """, (session_id, lane_id, pool_id))

            else:
                flash("You must choose a valid session type (Group or Private).", "danger")
                return render_template('create_class.html')

            # Commit all
            mysql.connection.commit()
            flash("Class created successfully!", "success")

        except Exception as e:
            mysql.connection.rollback()
            flash("An error occurred: " + str(e), "danger")
        finally:
            if 'cur' in locals():
                cur.close()

        return redirect(url_for('create_class'))

    # On GET, fetch pool/lane data for dropdowns
    cur = mysql.connection.cursor()
    cur.execute("SELECT pool_id, pool_type FROM Pool")
    pools = cur.fetchall()
    cur.execute("SELECT lane_id, pool_id FROM Lane")
    lanes = cur.fetchall()
    cur.close()

    return render_template('create_class.html', pools=pools, lanes=lanes)

#----------------------ADMIN DASHBOARD-----------------
@app.route('/admin')
def admin_dashboard():
    if 'loggedin' not in session or session.get('user_type') != 'Admin':
        flash("You must be logged in as Admin to access this page.", "danger")
        return redirect(url_for('login'))
    return render_template('admin_dashboard.html')

@app.route('/admin/register_lifeguard', methods=['GET', 'POST'])
def register_lifeguard():
    if 'loggedin' not in session or session.get('user_type') != 'Admin':
        flash("Unauthorized access!", "danger")
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        try:
            first_name = request.form.get('first_name')
            surname = request.form.get('surname')
            phone = request.form.get('phone')
            email = request.form.get('email')
            password = request.form.get('password')
            certification_level = request.form.get('certification_level')
            date_of_birth = request.form.get('date_of_birth')
            address = request.form.get('address') or "Unknown"
            #shift_schedule = request.form.get('shift_schedule') or "Unassigned"

            if not all([first_name, surname, phone, email, password, certification_level]):
                flash("All fields are required!", "danger")
                return render_template('register_lifeguard.html')

            cur = mysql.connection.cursor()
            # Insert into User table
            cur.execute("""
                INSERT INTO User (password, first_name, surname, phone, email, date_of_birth, medical_conditions, blood_type)
                VALUES (%s, %s, %s, %s, %s, %s, NULL, NULL)
            """, (password, first_name, surname, phone, email, date_of_birth))
            user_id = cur.lastrowid

            # Insert into Pool_Staff table
            cur.execute("""
                INSERT INTO Pool_Staff (user_id, experience_year, address)
                VALUES (%s, %s, %s)
            """, (user_id, 0, address))

            # Insert into Lifeguard table
            cur.execute("""
                INSERT INTO Lifeguard (user_id, certification_level)
                VALUES (%s, %s)
            """, (user_id, certification_level))

            mysql.connection.commit()
            flash("Lifeguard registered successfully!", "success")
            return redirect(url_for('admin_dashboard'))
        except Exception as e:
            mysql.connection.rollback()
            flash(f"Error: {e}", "danger")
        finally:
            cur.close()
    
    return render_template('register_lifeguard.html')

@app.route('/admin/assign_shift', methods=['GET', 'POST'])
def assign_shift():
    if 'loggedin' not in session or session.get('user_type') != 'Admin':
        flash("Unauthorized access!", "danger")
        return redirect(url_for('login'))

    #POST:
    if request.method == 'POST':
        pool_id = request.form.get('pool_id')
        user_id = request.form.get('user_id')  # Lifeguard ID
        shift_id = request.form.get('shift_id')
        assignment_date = request.form.get('assignment_date')

        if not all([pool_id, user_id, shift_id, assignment_date]):
            flash("All fields are required!", "danger")
            return redirect(url_for('assign_shift'))

        try:
            cur = mysql.connection.cursor()
            cur.execute("""
                INSERT INTO Guards (pool_id, user_id, shift_id, assignment_date)
                VALUES (%s, %s, %s, %s)
            """, (pool_id, user_id, shift_id, assignment_date))
            mysql.connection.commit()
            flash("Shift assigned successfully!", "success")
        except MySQLdb.Error as e:
            mysql.connection.rollback()
            flash(f"Error assigning shift: {e}", "danger")
        finally:
            cur.close()
        return redirect(url_for('view_assignments'))

    # GET: 
    cur = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    cur.execute("SELECT pool_id, pool_type FROM Pool")
    pools = cur.fetchall()
    cur.execute("""SELECT L.user_id, U.first_name, U.surname
            FROM Lifeguard L
            JOIN User U ON L.user_id = U.user_id
            ORDER BY U.first_name, U.surname""")
    lifeguards = cur.fetchall()
    cur.execute("SELECT shift_id, shift_type, start_time, end_time FROM Shift")
    shifts = cur.fetchall()

    app.logger.debug(f"Pools: {pools}")
    app.logger.debug(f"Lifeguards: {lifeguards}")
    app.logger.debug(f"Shifts: {shifts}")

    cur.close()

    return render_template('assign_shift.html', pools=pools, lifeguards=lifeguards, shifts=shifts)

@app.route('/admin/register_coach', methods=['GET', 'POST'])
def register_coach():
    if 'loggedin' not in session or session.get('user_type') != 'Admin':
        flash("Unauthorized access!", "danger")
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        try:
            first_name = request.form.get('first_name')
            surname = request.form.get('surname')
            phone = request.form.get('phone')
            email = request.form.get('email')
            password = request.form.get('password')
            specialization = request.form.get('specialization')
            date_of_birth = request.form.get('date_of_birth')
            address = request.form.get('address') or "Unknown"
            #shift_schedule = request.form.get('shift_schedule') or "Unassigned"

            if not all([first_name, surname, phone, email, password, specialization]):
                flash("All fields are required!", "danger")
                return render_template('register_coach.html')

            cur = mysql.connection.cursor()
            # Insert into User table
            cur.execute("""
                INSERT INTO User (password, first_name, surname, phone, email, date_of_birth, medical_conditions, blood_type)
                VALUES (%s, %s, %s, %s, %s, %s, NULL, NULL)
            """, (password, first_name, surname, phone, email, date_of_birth))
            user_id = cur.lastrowid

            # Insert into Pool_Staff table
            cur.execute("""
                INSERT INTO Pool_Staff (user_id, experience_year, address)
                VALUES (%s, %s, %s)
            """, (user_id, 0, address))

            # Insert into Coach table
            cur.execute("""
                INSERT INTO Coach (user_id, specialization)
                VALUES (%s, %s)
            """, (user_id, specialization))
            mysql.connection.commit()
            flash("Coach registered successfully!", "success")
            return redirect(url_for('admin_dashboard'))
        except Exception as e:
            mysql.connection.rollback()
            flash(f"Error: {e}", "danger")
        finally:
            cur.close()

    return render_template('register_coach.html')


@app.route('/admin/view_assignments')
def view_assignments():
    """
    Display all lifeguard assignments.
    """
    # Check if the user is logged in and is an admin
    if 'loggedin' not in session or session.get('user_type') != 'Admin':
        flash("Unauthorized access!", "danger")
        return redirect(url_for('login'))
    
    try:
        cur = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        # SQL query to fetch assignments with necessary joins
        query = """
            SELECT 
                G.pool_id,
                G.user_id,
                G.shift_id,
                U.first_name,
                U.surname,
                P.pool_type,
                S.shift_type,
                S.start_time,
                S.end_time,
                G.assignment_date
            FROM Guards G
            JOIN Lifeguard L ON G.user_id = L.user_id
            JOIN User U ON L.user_id = U.user_id
            JOIN Pool P ON G.pool_id = P.pool_id
            JOIN Shift S ON G.shift_id = S.shift_id
            ORDER BY G.assignment_date DESC, P.pool_type ASC, S.start_time ASC
        """
        cur.execute(query)
        assignments = cur.fetchall()
        return render_template('view_assignments.html', assignments=assignments)
    except MySQLdb.Error as e:
        flash(f"Error fetching assignments: {e}", "danger")
        return redirect(url_for('admin_dashboard'))
    finally:
        cur.close()
@app.route('/admin/delete_assignment/<int:pool_id>/<int:user_id>/<int:shift_id>/<string:assignment_date>', methods=['POST'])
def delete_assignment(pool_id, user_id, shift_id, assignment_date):
    # authenticate admin
    if 'loggedin' not in session or session.get('user_type') != 'Admin':
        flash("Unauthorized access!", "danger")
        return redirect(url_for('login'))
    
    cur = mysql.connection.cursor()
    
    try:
        # Delete the assigned shift
        delete_query = """DELETE FROM Guards 
                        WHERE pool_id = %s AND user_id = %s AND shift_id = %s AND assignment_date = %s"""
        cur.execute(delete_query, (pool_id, user_id, shift_id, assignment_date))
        mysql.connection.commit()
        
        if cur.rowcount == 0:
            flash("Assignment not found or already deleted.", "warning")
        else:
            flash("Assignment deleted successfully!", "success")
        
        return redirect(url_for('view_assignments'))
    except MySQLdb.Error as e:
        mysql.connection.rollback()
        flash(f"Error deleting assignment: {e}", "danger")
        return redirect(url_for('view_assignments'))
    finally:
        cur.close()

@app.route('/admin/edit_assignment/<int:pool_id>/<int:user_id>/<int:shift_id>/<string:assignment_date>', methods=['GET', 'POST'])
def edit_assignment(pool_id, user_id, shift_id, assignment_date):
    # Check if admin
    if 'loggedin' not in session or session.get('user_type') != 'Admin':
        flash("Unauthorized access!", "danger")
        return redirect(url_for('login'))
    
    cur = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    
    if request.method == 'POST':
        # form data
        edited_pool_id = request.form.get('pool_id')
        edited_shift_id = request.form.get('shift_id')
        edited_assignment_date = request.form.get('assignment_date')
        
        if not all([edited_pool_id, edited_shift_id, edited_assignment_date]):
            flash("All fields are required!", "danger")
            return redirect(url_for('edit_assignment',pool_id=pool_id, user_id=user_id, shift_id=shift_id, assignment_date=assignment_date))
        
        try:
            check_query = """
                SELECT 1
                FROM Guards
                WHERE pool_id = %s AND user_id = %s AND shift_id = %s AND assignment_date = %s
            """
            cur.execute(check_query, (edited_pool_id, user_id, edited_shift_id, edited_assignment_date))
            duplicate = cur.fetchone()

            if duplicate:
                flash("The updated assignment conflicts with an existing one. Please choose a different combination.", "danger")
                return redirect(url_for('edit_assignment', pool_id=pool_id, user_id=user_id, shift_id=shift_id, assignment_date=assignment_date))

            update_query = """
                UPDATE Guards
                SET pool_id = %s,
                    shift_id = %s,
                    assignment_date = %s
                WHERE pool_id = %s AND user_id = %s AND shift_id = %s AND assignment_date = %s
            """
            cur.execute(update_query, (edited_pool_id, edited_shift_id, edited_assignment_date, pool_id, user_id, shift_id, assignment_date))
            mysql.connection.commit()
            flash("Assignment updated successfully!", "success")
            return redirect(url_for('view_assignments'))
        except MySQLdb.Error as e:
            mysql.connection.rollback()
            flash(f"Error updating assignment: {e}", "danger")
            return redirect(url_for('edit_assignment',  pool_id=pool_id, user_id=user_id, shift_id=shift_id, assignment_date=assignment_date))
        finally:
            cur.close()
    else:
        # GET yo pre-fill
        try:
            fetch_query = """
                SELECT 
                    G.pool_id,
                    G.user_id,
                    G.shift_id,
                    U.first_name,
                    U.surname,
                    G.pool_id,
                    G.shift_id,
                    G.assignment_date
                FROM Guards G
                JOIN Lifeguard L ON G.user_id = L.user_id
                JOIN User U ON L.user_id = U.user_id
                WHERE G.pool_id = %s AND G.user_id = %s AND G.shift_id = %s AND G.assignment_date = %s
            """
            cur.execute(fetch_query, (pool_id, user_id, shift_id, assignment_date))
            assignment = cur.fetchone()
            
            if not assignment:
                flash("Assignment not found.", "danger")
                return redirect(url_for('view_assignments'))
            
            # Fetch all pools for the dropdown
            cur.execute("SELECT pool_id, pool_type FROM Pool")
            pools = cur.fetchall()
            
            # Fetch all shifts for the dropdown
            cur.execute("SELECT shift_id, shift_type, start_time, end_time FROM Shift")
            shifts = cur.fetchall()
            
            return render_template('edit_assignment.html', assignment=assignment, pools=pools, shifts=shifts)
        except MySQLdb.Error as e:
            flash(f"Error fetching assignment details: {e}", "danger")
            return redirect(url_for('view_assignments'))
        finally:
            cur.close()

 # ---------------------ADMIN CREATE REPORT----------------
@app.route('/admin/create_report', methods=['GET', 'POST'])
def create_report():
    if 'loggedin' not in session or session.get('user_type') != 'Admin':
        flash("You must be logged in as Admin to access this page.", "danger")
        return redirect(url_for('login'))

    if request.method == 'POST':
        cur = mysql.connection.cursor()

        try:
            # 1. Calculate rush_hours (time slot with the most bookings)
            cur.execute("""
                SELECT HOUR(start_time) AS hour_of_day, COUNT(*) AS booking_count
                FROM Session S
                JOIN Booking_Member BM ON S.session_id = BM.session_id
                GROUP BY HOUR(start_time)
                ORDER BY booking_count DESC
                LIMIT 1
            """)
            rush = cur.fetchone()
            rush_hours = rush[0] if rush else None

            # 2. maxhour_instructor (coach with the most booked hours, by name)
            cur.execute("""
                SELECT CONCAT(U.first_name, ' ', U.surname) AS coach_name,
                       SUM(TIMESTAMPDIFF(HOUR, S.start_time, S.end_time)) AS total_hours
                FROM Educational_Session E
                JOIN Session S ON E.session_id = S.session_id
                JOIN Booking_Member BM ON S.session_id = BM.session_id
                JOIN User U ON E.coach_id = U.user_id
                GROUP BY E.coach_id
                ORDER BY total_hours DESC
                LIMIT 1
            """)
            max_inst = cur.fetchone()
            maxhour_instructor_name = max_inst[0] if max_inst else None

            # 3. minhour_instructor (coach with the least booked hours, by name)
            cur.execute("""
                SELECT CONCAT(U.first_name, ' ', U.surname) AS coach_name,
                       SUM(TIMESTAMPDIFF(HOUR, S.start_time, S.end_time)) AS total_hours
                FROM Educational_Session E
                JOIN Session S ON E.session_id = S.session_id
                JOIN Booking_Member BM ON S.session_id = BM.session_id
                JOIN User U ON E.coach_id = U.user_id
                GROUP BY E.coach_id
                ORDER BY total_hours ASC
                LIMIT 1
            """)
            min_inst = cur.fetchone()
            minhour_instructor_name = min_inst[0] if min_inst else None

            # 4. maxhour_swimmer (swimmer with the most booked hours, by name)
            cur.execute("""
                SELECT CONCAT(U.first_name, ' ', U.surname) AS swimmer_name,
                       SUM(TIMESTAMPDIFF(HOUR, S.start_time, S.end_time)) AS total_hours
                FROM Booking_Member BM
                JOIN Session S ON BM.session_id = S.session_id
                JOIN User U ON BM.member_id = U.user_id
                GROUP BY BM.member_id
                ORDER BY total_hours DESC
                LIMIT 1
            """)
            max_swim = cur.fetchone()
            maxhour_swimmer_name = max_swim[0] if max_swim else None

            # 5. new_members (number of new members in the last 30 days)
            cur.execute("""
                SELECT COUNT(*) FROM Member
                WHERE start_date >= DATE_SUB(CURDATE(), INTERVAL 30 DAY)
            """)
            new_members = cur.fetchone()[0]

            # Insert into the Report table
            admin_id = session['userid']
            report_name = request.form.get('report_name') or "Monthly Report"

            cur.execute("""
                INSERT INTO Report (admin_id, name, maxhour_instructor_name, minhour_instructor_name, 
                                    rush_hours, maxhour_swimmer_name, new_members)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (admin_id, report_name, maxhour_instructor_name, minhour_instructor_name,
                  rush_hours, maxhour_swimmer_name, new_members))
            
            mysql.connection.commit()

            # Fetch the newly created report for confirmation
            cur.execute("""
                SELECT report_id, name, maxhour_instructor_name, minhour_instructor_name, 
                       rush_hours, maxhour_swimmer_name, new_members
                FROM Report
                ORDER BY report_id DESC
                LIMIT 1
            """)
            created_report = cur.fetchone()

            cur.close()

            # Render the report creation confirmation page with the created report
            return render_template('created_report.html', report=created_report)

        except Exception as e:
            mysql.connection.rollback()
            flash(f"An error occurred: {str(e)}", "danger")
        finally:
            cur.close()

    return render_template('create_report.html')


 # ---------------------ADMIN LIST REPORT----------------
@app.route('/admin/reports')
def list_report():
    if 'loggedin' not in session or session.get('user_type') != 'Admin':
        flash("You must be logged in as Admin to access this page.", "danger")
        return redirect(url_for('login'))

    cur = mysql.connection.cursor()
    cur.execute("SELECT report_id, name, rush_hours, maxhour_instructor_name, minhour_instructor_name, maxhour_swimmer_name, new_members FROM Report")
    reports = cur.fetchall()
    cur.close()

    return render_template('list_report.html', reports=reports)

@app.route('/group_educational_sessions', methods=['GET', 'POST'])
def group_educational_sessions():
    if 'loggedin' not in session or session.get('user_type') != 'Swimmer':
        flash("Unauthorized access!", "danger")
        return redirect(url_for('login'))

    swimmer_id = session.get('userid')
    cur = mysql.connection.cursor()

    if request.method == 'POST':
        session_id = request.form.get('session_id')
        booking_date = datetime.today().date()

        # Get swimmer's proficiency
        cur.execute("SELECT proficiency FROM Swimmer WHERE user_id = %s", (swimmer_id,))
        swimmer_proficiency = cur.fetchone()
        if not swimmer_proficiency:
            flash("Swimmer information not found!", "danger")
            cur.close()
            return redirect(url_for('group_educational_sessions'))
        swimmer_proficiency = swimmer_proficiency[0]

        # Get session category level
        cur.execute("""
            SELECT es.category_level 
            FROM Educational_Session es
            WHERE es.session_id = %s
        """, (session_id,))
        session_category_level = cur.fetchone()
        if not session_category_level:
            flash("Session information not found!", "danger")
            cur.close()
            return redirect(url_for('group_educational_sessions'))
        session_category_level = session_category_level[0]

        # Validate proficiency
        if swimmer_proficiency != session_category_level:
            flash("Your proficiency level does not match the session category!", "danger")
        else:
            # Check if already booked
            cur.execute("""
                SELECT * FROM Booking_Member 
                WHERE member_id = %s AND session_id = %s
            """, (swimmer_id, session_id))
            existing_booking = cur.fetchone()

            if existing_booking:
                flash("You have already booked this session!", "danger")
            else:
                # Insert the booking
                try:
                    cur.execute("""
                        INSERT INTO Booking_Member (session_id, member_id, booking_date) 
                        VALUES (%s, %s, %s)
                    """, (session_id, swimmer_id, booking_date))
                    mysql.connection.commit()
                    flash("Session booked successfully!", "success")
                except Exception as e:
                    mysql.connection.rollback()
                    flash(f"Could not book the session: {e}", "danger")

        cur.close()
        return redirect(url_for('group_educational_sessions'))

    # Fetch group educational sessions
    cur.execute("""
        SELECT gs.session_id, es.category_level, s.start_time, s.end_time, u.first_name AS coach_name, 
               p.pool_type, l.lane_id,
               EXISTS (
                   SELECT 1 FROM Booking_Member bm 
                   WHERE bm.session_id = gs.session_id AND bm.member_id = %s
               ) AS is_booked,
               (SELECT AVG(c.rating) FROM Comment c WHERE c.session_id = gs.session_id) AS avg_rating,
               gs.capacity - (
                   SELECT COUNT(*) FROM Booking_Member bm WHERE bm.session_id = gs.session_id
               ) AS remainder_capacity,
                s.session_fee
        FROM Group_Session gs
        JOIN Educational_Session es ON gs.session_id = es.session_id
        JOIN Session s ON es.session_id = s.session_id
        JOIN Coach c ON es.coach_id = c.user_id
        JOIN User u ON c.user_id = u.user_id
        JOIN Lane l ON s.lane_id = l.lane_id AND s.pool_id = l.pool_id
        JOIN Pool p ON l.pool_id = p.pool_id
    """, (swimmer_id,))
    group_sessions = cur.fetchall()
    cur.close()

    return render_template('group_educational_session.html', group_sessions=group_sessions)

@app.route('/private_educational_sessions', methods=['GET', 'POST'])
def private_educational_sessions():
    if 'loggedin' not in session or session.get('user_type') != 'Swimmer':
        flash("Unauthorized access!", "danger")
        return redirect(url_for('login'))

    swimmer_id = session['userid']
    cur = mysql.connection.cursor()

    if request.method == 'POST':
        session_id = request.form.get('session_id')
        booking_date = datetime.today().date()

        # Get swimmer's proficiency
        cur.execute("SELECT proficiency FROM Swimmer WHERE user_id = %s", (swimmer_id,))
        swimmer_proficiency = cur.fetchone()
        if not swimmer_proficiency:
            flash("Swimmer information not found!", "danger")
            cur.close()
            return redirect(url_for('private_educational_sessions'))
        swimmer_proficiency = swimmer_proficiency[0]

        # Get session category level
        cur.execute("""
            SELECT es.category_level 
            FROM Educational_Session es
            WHERE es.session_id = %s
        """, (session_id,))
        session_category_level = cur.fetchone()
        if not session_category_level:
            flash("Session information not found!", "danger")
            cur.close()
            return redirect(url_for('private_educational_sessions'))
        session_category_level = session_category_level[0]

        # Validate proficiency
        if swimmer_proficiency != session_category_level:
            flash("Your proficiency level does not match the session category!", "danger")
        else:
             # Check if the session is already booked
            cur.execute("""
                SELECT COUNT(*) 
                FROM Booking_Member 
                WHERE session_id = %s AND member_id = %s
            """, (session_id, swimmer_id))
            existing_booking = cur.fetchone()[0]

            if existing_booking > 0:
                flash("This session is already booked!", "danger")
            else:
                # Book the session for the swimmer
                try:
                    cur.execute("""
                        INSERT INTO Booking_Member (session_id, member_id, booking_date) 
                        VALUES (%s, %s, %s)
                    """, (session_id, swimmer_id, booking_date))
                    mysql.connection.commit()
                    flash("Session booked successfully!", "success")
                except Exception as e:
                    mysql.connection.rollback()
                    flash(f"Could not book the session: {e}", "danger")

        return redirect(url_for('private_educational_sessions'))

    # Fetch private sessions with booking status, average ratings, and remainder capacity
    cur.execute("""
    SELECT ps.session_id, es.category_level, s.start_time, s.end_time, 
           u.first_name AS coach_name, p.pool_type, l.lane_id, s.session_fee,
           (
               SELECT COUNT(*) 
               FROM Booking_Member bm 
               WHERE bm.session_id = ps.session_id AND bm.member_id = %s
           ) > 0 AS is_booked,
           (SELECT AVG(c.rating) FROM Comment c WHERE c.session_id = ps.session_id) AS avg_rating,
           1 - (
               SELECT COUNT(*) 
               FROM Booking_Member bm 
               WHERE bm.session_id = ps.session_id
           ) AS remainder_capacity
    FROM Private_Session ps
    JOIN Educational_Session es ON ps.session_id = es.session_id
    JOIN Session s ON es.session_id = s.session_id
    JOIN Coach c ON es.coach_id = c.user_id
    JOIN User u ON c.user_id = u.user_id
    JOIN Lane l ON ps.lane_id = l.lane_id AND ps.pool_id = l.pool_id
    JOIN Pool p ON l.pool_id = p.pool_id
""", (swimmer_id,))

    private_sessions = cur.fetchall()
    cur.close()

    return render_template('private_educational_session.html', private_sessions=private_sessions)


@app.route('/coach_dashboard')
def coach_dashboard():
    if 'loggedin' not in session or session.get('user_type') != 'Coach':
        flash("Unauthorized access!", "danger")
        return redirect(url_for('login'))
    
    coach_id = session['userid']
    cur = mysql.connection.cursor()

    # Fetch average rating
    cur.execute("""
        SELECT AVG(rating) AS average_rating
        FROM Comment c
        JOIN Educational_Session es ON c.session_id = es.session_id
        WHERE es.coach_id = %s
    """, (coach_id,))
    average_rating = cur.fetchone()[0] or 0

    # Fetch comments and ratings
    cur.execute("""
        SELECT c.rating, c.comment
        FROM Comment c
        JOIN Educational_Session es ON c.session_id = es.session_id
        WHERE es.coach_id = %s
    """, (coach_id,))
    comments = cur.fetchall()
    
    cur.close()

    return render_template(
        'coach_dashboard.html', 
        average_rating=average_rating, 
        formatted_average=f"{average_rating:.2f}",
        comments=comments
    )

@app.route('/lifeguard_dashboard')
def lifeguard_dashboard():
    if 'loggedin' not in session or session.get('user_type') != 'Lifeguard':
        flash("Unauthorized access!", "danger")
        return redirect(url_for('login'))
    return render_template('lifeguard_dashboard.html')

@app.route('/logout')
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for('login'))

######### SWIMMER DASHBOARD ROUTE ###########
@app.route('/swimmer_dashboard', methods=['GET', 'POST'])
def swimmer_dashboard():
    if 'loggedin' not in session or session.get('user_type') != 'Swimmer':
        flash("Unauthorized access!", "danger")
        return redirect(url_for('login'))

    swimmer_id = session['userid']
    cur = mysql.connection.cursor()

    # Fetch current balance
    cur.execute("SELECT current_balance FROM Balance WHERE swimmer_id = %s", (swimmer_id,))
    balance = cur.fetchone()
    current_balance = balance[0] if balance else 0

    # Fetch loyalty program metrics
    cur.execute("""
        SELECT paid_private_sessions, free_group_session_credits
        FROM Member WHERE user_id = %s
    """, (swimmer_id,))
    loyalty_data = cur.fetchone()
    paid_private_sessions = loyalty_data[0] if loyalty_data else 0
    free_group_session_credits = loyalty_data[1] if loyalty_data else 0

    # Fetch past sessions with details and comment status
    cur.execute("""
    SELECT bm.session_id, s.start_time, s.end_time, es.category_level, 
           u.first_name AS coach_name, p.pool_type, l.lane_id,
           (SELECT c.rating FROM Comment c WHERE c.user_id = %s AND c.session_id = bm.session_id LIMIT 1) AS rating
    FROM Booking_Member bm
    JOIN Session s ON bm.session_id = s.session_id
    LEFT JOIN Educational_Session es ON s.session_id = es.session_id
    LEFT JOIN Coach c ON es.coach_id = c.user_id
    LEFT JOIN User u ON c.user_id = u.user_id
    LEFT JOIN Pool p ON s.pool_id = p.pool_id
    LEFT JOIN Lane l ON s.lane_id = l.lane_id AND s.pool_id = l.pool_id
    WHERE bm.member_id = %s AND s.start_time < NOW();
    """, (swimmer_id, swimmer_id))
    past_sessions = cur.fetchall()


    # Fetch future sessions
    cur.execute("""
        SELECT bm.session_id, s.start_time, s.end_time, es.category_level, 
               u.first_name AS coach_name, p.pool_type, l.lane_id, s.session_fee
        FROM Booking_Member bm
        JOIN Session s ON bm.session_id = s.session_id
        LEFT JOIN Educational_Session es ON s.session_id = es.session_id
        LEFT JOIN Coach c ON es.coach_id = c.user_id
        LEFT JOIN User u ON c.user_id = u.user_id
        LEFT JOIN Pool p ON s.pool_id = p.pool_id
        LEFT JOIN Lane l ON s.lane_id = l.lane_id AND s.pool_id = l.pool_id
        WHERE bm.member_id = %s AND s.start_time >= NOW();
    """, (swimmer_id,))
    future_sessions = cur.fetchall()

    if request.method == 'POST':
        session_id = request.form.get('session_id')
        rating = request.form.get('rating')
        comment_text = request.form.get('comment')

        if session_id and rating and comment_text:
            cur.execute("""
                INSERT INTO Comment (user_id, session_id, rating, comment, rating_date)
                VALUES (%s, %s, %s, %s, NOW())
            """, (swimmer_id, session_id, rating, comment_text))
            mysql.connection.commit()
            flash("Your comment has been saved!", "success")

        return redirect(url_for('swimmer_dashboard'))
    

    cur.close()
    return render_template('swimmer_dashboard.html', 
                           current_balance=current_balance,
                           paid_private_sessions=paid_private_sessions,
                           free_group_session_credits=free_group_session_credits, 
                           past_sessions=past_sessions, 
                           future_sessions=future_sessions )

# helper that fetches available lanes of pools based on datetime objects
@app.route('/get_available_pools_lanes', methods=['POST'])
def get_available_pools_lanes():
    selected_date = request.json.get('selected_date')
    start_time = request.json.get('start_time')
    end_time = request.json.get('end_time')

    if not selected_date or not start_time:
        return jsonify({'error': 'Invalid input.'}), 400

    try:
        # Construct datetime strings
        start_datetime = f"{selected_date} {start_time}"
        end_datetime = f"{selected_date} {end_time}" if end_time else f"{selected_date} 23:59:59"
        session_start_time = start_time
        session_end_time = end_time if end_time else "23:59:59"
        with mysql.connection.cursor() as cur:
            # Query for available pools without lane-specific entries
            cur.execute("""
                SELECT DISTINCT p.pool_id, p.pool_type
                FROM Pool p
                LEFT JOIN Lane l ON p.pool_id = l.pool_id
                LEFT JOIN Session s ON s.lane_id = l.lane_id 
                    AND s.pool_id = p.pool_id
                    AND (
                        (%s BETWEEN s.start_time AND s.end_time)
                        OR (%s BETWEEN s.start_time AND s.end_time)
                        OR (s.start_time BETWEEN %s AND %s)
                    )
                WHERE s.session_id IS NULL
                AND EXISTS (
                    SELECT 1
                    FROM Guards g
                    JOIN Shift sh ON g.shift_id = sh.shift_id
                    WHERE g.pool_id = p.pool_id
                      AND g.assignment_date = %s
                      AND %s >= sh.start_time
                      AND %s <= sh.end_time
                )
            """, (start_datetime, end_datetime, start_datetime, end_datetime, selected_date, session_start_time, session_end_time))

            available_pools = cur.fetchall()

        # Return pools as JSON
        return jsonify([
            {'pool_id': row[0], 'pool_type': row[1]}
            for row in available_pools
        ])
    except Exception as e:
        return jsonify({'error': str(e)}), 500
@app.route('/get_available_lanes/<int:pool_id>', methods=['GET'])
def get_available_lanes(pool_id):
    selected_date = request.args.get('selected_date')
    start_time = request.args.get('start_time')
    end_time = request.args.get('end_time')

    if not selected_date or not start_time:
        return jsonify({'error': 'Invalid input.'}), 400

    try:
        # Construct datetime strings
        start_datetime = f"{selected_date} {start_time}"
        end_datetime = f"{selected_date} {end_time}" if end_time else f"{selected_date} 23:59:59"

        with mysql.connection.cursor() as cur:
            # Query to fetch lanes for the selected pool that are not booked
            cur.execute("""
                SELECT l.lane_id
                FROM Lane l
                WHERE l.pool_id = %s
                  AND NOT EXISTS (
                    SELECT 1 
                    FROM Session s 
                    WHERE s.pool_id = l.pool_id 
                      AND s.lane_id = l.lane_id 
                      AND (
                            (%s BETWEEN s.start_time AND s.end_time)
                         OR (%s BETWEEN s.start_time AND s.end_time)
                         OR (s.start_time BETWEEN %s AND %s)
                      )
                )
            """, (pool_id, start_datetime, end_datetime, start_datetime, end_datetime))

            available_lanes = cur.fetchall()

        # Return the results
        return jsonify([
            {'lane_id': row[0]} for row in available_lanes
        ])
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/register_practice_session', methods=['GET', 'POST'])
def register_practice_session():
    # Ensures user autharization
    if 'loggedin' not in session or session.get('user_type') != 'Swimmer':
        flash("Unauthorized access!", "danger")
        return redirect(url_for('login'))

    swimmer_id = session['userid']

    with mysql.connection.cursor() as cur:
            # Fetch swimmer's proficiency level
            cur.execute("""
                SELECT proficiency 
                FROM Swimmer 
                WHERE user_id = %s
            """, (swimmer_id,))
            result = cur.fetchone()

            if not result:
                flash("Swimmer not found!", "danger")
                return redirect(url_for('swimmer_dashboard'))

            proficiency = result[0]

            # Check if the swimmer is allowed to register for practice sessions
            if proficiency.lower() == 'beginner':
                flash("Beginner-level swimmers cannot register for unsupervised practice sessions.", "danger")
                return redirect(url_for('swimmer_dashboard'))

            # Check if swimmer has attended at least one educational session
            cur.execute("""
                SELECT COUNT(*) 
                FROM Booking_Member bm
                JOIN Educational_Session es ON bm.session_id = es.session_id
                WHERE bm.member_id = %s
            """, (swimmer_id,))
            if cur.fetchone()[0] == 0:
                flash("You must attend at least one Educational Session before registering for a Practice Session.", "danger")
                return redirect(url_for('swimmer_dashboard'))
            
    if request.method == 'POST':
        selected_date = request.form.get('selected_date')
        session_start_time = request.form.get('start_time')
        session_end_time = request.form.get('end_time')
        lane_id = request.form.get('lane_id')
        pool_id = request.form.get('pool_id')
        practice_type = request.form.get('practice_type')

        try:
            with mysql.connection.cursor() as cur:
                
                # Validate date is in the future
                today = datetime.now().date()
                if datetime.strptime(selected_date, '%Y-%m-%d').date() <= today:
                    flash("Practice session date must be in the future.", "danger")
                    return redirect(url_for('register_practice_session'))
                
                # Check if the pool and lane are already booked for the selected time
                query = """
                            SELECT COUNT(*) AS overlap_count
                            FROM Session s
                            WHERE s.pool_id = %s
                            AND s.lane_id = %s
                            AND (
                                    (%s BETWEEN s.start_time AND s.end_time)
                                    OR (%s BETWEEN s.start_time AND s.end_time)
                                    OR (s.start_time BETWEEN %s AND %s)
                                )
                        """
                cur.execute(query, (
                            pool_id,
                            lane_id,
                            f"{selected_date} {session_start_time}",
                            f"{selected_date} {session_end_time}",
                            f"{selected_date} {session_start_time}",
                            f"{selected_date} {session_end_time}",
                        ))                
                overlap_count = cur.fetchone()[0]

                if overlap_count > 0:
                    flash("The selected pool and lane are already booked for the chosen time. Please choose another time or lane.", "danger")
                    return redirect(url_for('register_practice_session'))

                # Insert into Session table
                cur.execute("""
                    INSERT INTO Session (start_time, end_time, lane_id, pool_id, session_fee)
                    VALUES (%s, %s, %s, %s, 0.00)
                """, (
                    f"{selected_date} {session_start_time}",
                    f"{selected_date} {session_end_time}",
                    lane_id,
                    pool_id
                ))
                session_id = cur.lastrowid  # Get the session_id of the inserted session

                # Insert the new practice session
                cur.execute("""
                    INSERT INTO Practice_Session (session_id, practice_type) 
                    VALUES ( %s, %s )
                """, (session_id, practice_type))

                # Book the session for the swimmer
                cur.execute("""
                    INSERT INTO Booking_Member (session_id, member_id, booking_date) 
                    VALUES (%s, %s, %s)
                """, (session_id, swimmer_id, selected_date))

                mysql.connection.commit()
                flash("Practice session registered successfully!", "success")
                return redirect(url_for('swimmer_dashboard'))
        except Exception as e:
            mysql.connection.rollback()
            flash(f"Error: {e}", "danger")

    # Fetch available pool's lanes'; fetch booked sessions of type practice
    try:
        with mysql.connection.cursor() as cur:
            cur.execute("""
                SELECT p.pool_id, p.pool_type, l.lane_id
                FROM Pool p
                JOIN Lane l ON p.pool_id = l.pool_id
                WHERE NOT EXISTS (
                    SELECT 1 
                    FROM Session s 
                    WHERE s.pool_id = l.pool_id AND s.lane_id = l.lane_id 
                    AND DATE(s.start_time) = CURDATE()
                )
            """)
            available_lanes = cur.fetchall()

            # Fetch session times from the database
            cur.execute("""
                SELECT DISTINCT TIME(start_time) as time
                FROM Session
            """)
            session_times = cur.fetchall()

            # Fetch swimmer's booked practice sessions
            cur.execute("""
                SELECT s.session_id, s.start_time, s.end_time, p.pool_type, l.lane_id
                FROM Booking_Member bm
                JOIN Session s ON bm.session_id = s.session_id
                JOIN Pool p ON s.pool_id = p.pool_id
                JOIN Lane l ON s.lane_id = l.lane_id
                WHERE bm.member_id = %s
                AND DATE(s.start_time) >= CURDATE()
                """, (swimmer_id,))
            booked_sessions = cur.fetchall()

            # On GET, fetch pool/lane data for dropdowns
            cur = mysql.connection.cursor()
            cur.execute("SELECT pool_id, pool_type FROM Pool")
            pools = cur.fetchall()
            cur.execute("SELECT lane_id, pool_id FROM Lane")
            lanes = cur.fetchall()
    
    except Exception as e:
        flash(f"Error: {e}", "danger")
        return redirect(url_for('swimmer_dashboard'))
    return render_template(
        'book_practice_session.html',
        available_lanes=available_lanes,
        session_times=session_times,
        booked_sessions=booked_sessions
    )
######## PAYMENT FUNCTIONALITIES ####################
# ------------------- BALANCE ROUTE ------------------
@app.route('/balance', methods=['GET', 'POST'])
def balance():
    if 'loggedin' not in session or session.get('user_type') != 'Swimmer':
        flash("Unauthorized access!", "danger")
        return redirect(url_for('login'))

    swimmer_id = session['userid']
    cur = mysql.connection.cursor()
    error_message = None

    if request.method == 'POST':
        credit_card_number = request.form.get('credit_card_number')
        expiration_date = request.form.get('expiration_date')
        cvv = request.form.get('cvv')
        amount = request.form.get('amount')

        # Input validation
        if not credit_card_number or not re.match(r'^\d{16}$', credit_card_number):
            error_message = "Invalid credit card number. Must be 16 digits."
        elif not expiration_date or not re.match(r'^(0[1-9]|1[0-2])\/\d{2}$', expiration_date):
            error_message = "Invalid expiration date. Use MM/YY format."
        elif not cvv or not re.match(r'^\d{3}$', cvv):
            error_message = "Invalid CVV. Must be 3 digits."
        elif not amount or float(amount) <= 0:
            error_message = "Invalid amount."
        else:
            try:
                # Update balance
                cur.execute("UPDATE Balance SET current_balance = current_balance + %s WHERE swimmer_id = %s", (amount, swimmer_id))
                cur.execute("""
                    INSERT INTO Transaction (swimmer_id, amount, transaction_type, transaction_date, notes)
                    VALUES (%s, %s, 'Add Balance', NOW(), 'Balance added')
                """, (swimmer_id, amount))
                mysql.connection.commit()
                flash("Payment successful! Balance updated.", "success")
            except Exception as e:
                mysql.connection.rollback()
                error_message = f"Error processing payment: {e}"

    # Fetch current balance and transactions
    cur.execute("SELECT current_balance FROM Balance WHERE swimmer_id = %s", (swimmer_id,))
    balance = cur.fetchone()
    current_balance = balance[0] if balance else 0

    cur.execute("""
        SELECT transaction_date, amount, transaction_type, notes
        FROM Transaction
        WHERE swimmer_id = %s
        ORDER BY transaction_date DESC
    """, (swimmer_id,))
    transactions = cur.fetchall()

    cur.close()
    return render_template('balance.html', current_balance=current_balance, transactions=transactions, error_message=error_message)


@app.route('/pay_for_private_session/<int:session_id>', methods=['POST'])
def pay_for_private_session(session_id):
    if 'loggedin' not in session or session.get('user_type') != 'Swimmer':
        flash("Unauthorized access!", "danger")
        return redirect(url_for('login'))

    swimmer_id = session['userid']
    cur = mysql.connection.cursor()

    try:
        # Fetch swimmer's proficiency
        cur.execute("SELECT proficiency FROM Swimmer WHERE user_id = %s", (swimmer_id,))
        swimmer_proficiency = cur.fetchone()
        if not swimmer_proficiency:
            flash("Swimmer information not found!", "danger")
            return redirect(url_for('swimmer_dashboard'))
        swimmer_proficiency = swimmer_proficiency[0]

        # Fetch session category level
        cur.execute("SELECT es.category_level FROM Educational_Session es WHERE es.session_id = %s", (session_id,))
        session_category_level = cur.fetchone()
        if not session_category_level:
            flash("Session information not found!", "danger")
            return redirect(url_for('swimmer_dashboard'))
        session_category_level = session_category_level[0]

        # Proficiency validation
        category_levels = {"Beginner": 0, "Intermediate": 1, "Advanced": 2}
        if category_levels[swimmer_proficiency] != category_levels[session_category_level]:
            flash("Your proficiency level does not match the session category!", "danger")
            return redirect(url_for('private_educational_sessions'))

        # Fetch session fee
        cur.execute("SELECT session_fee FROM Session WHERE session_id = %s", (session_id,))
        session_data = cur.fetchone()
        if not session_data:
            flash("Session not found.", "danger")
            return redirect(url_for('swimmer_dashboard'))
        session_fee = session_data[0]

        # Check swimmer's balance
        cur.execute("SELECT current_balance FROM Balance WHERE swimmer_id = %s", (swimmer_id,))
        balance_data = cur.fetchone()
        current_balance = balance_data[0] if balance_data else 0

        # Apply discount for every 10th private session
        cur.execute("SELECT paid_private_sessions FROM Member WHERE user_id = %s", (swimmer_id,))
        paid_private_sessions = cur.fetchone()[0]
        if paid_private_sessions % 10 == 0 and paid_private_sessions > 0:
            session_fee *= 0.8  # Apply 20% discount

        if current_balance < session_fee:
            flash("Insufficient balance! Please add funds to continue.", "danger")
        else:
            # Deduct session fee and record payment
            cur.execute("UPDATE Balance SET current_balance = current_balance - %s WHERE swimmer_id = %s", (session_fee, swimmer_id))
            cur.execute("""
                INSERT INTO Transaction (swimmer_id, amount, transaction_type, transaction_date, notes)
                VALUES (%s, %s, 'Session Payment', NOW(), 'Paid for private session')
            """, (swimmer_id, session_fee))

            # Update loyalty metrics
            cur.execute("UPDATE Member SET paid_private_sessions = paid_private_sessions + 1 WHERE user_id = %s", (swimmer_id,))
            if (paid_private_sessions + 1) % 5 == 0:
                cur.execute("UPDATE Member SET free_group_session_credits = free_group_session_credits + 1 WHERE user_id = %s", (swimmer_id,))
                flash("Congratulations! You've earned a free group session.", "success")

            # Add the booking to the Booking_Member table
            cur.execute("""
                INSERT INTO Booking_Member (session_id, member_id, booking_date)
                VALUES (%s, %s, NOW())
            """, (session_id, swimmer_id))

            mysql.connection.commit()
            flash("Private session paid successfully!", "success")
    except Exception as e:
        mysql.connection.rollback()
        flash(f"Error: {e}", "danger")
    finally:
        cur.close()

    return redirect(url_for('swimmer_dashboard'))


@app.route('/pay_for_group_session/<int:session_id>', methods=['POST'])
def pay_for_group_session(session_id):
    if 'loggedin' not in session or session.get('user_type') != 'Swimmer':
        flash("Unauthorized access!", "danger")
        return redirect(url_for('login'))

    swimmer_id = session['userid']
    cur = mysql.connection.cursor()

    try:
        # Check swimmer's proficiency
        cur.execute("SELECT proficiency FROM Swimmer WHERE user_id = %s", (swimmer_id,))
        swimmer_proficiency = cur.fetchone()[0]

        # Get session category level
        cur.execute("""
            SELECT es.category_level 
            FROM Educational_Session es
            WHERE es.session_id = %s
        """, (session_id,))
        session_category_level = cur.fetchone()[0]

        # Define category levels for comparison
        category_levels = {'Beginner': 0, 'Intermediate': 1, 'Advanced': 2}

        if category_levels[swimmer_proficiency] != category_levels[session_category_level]:
            flash("You are not eligible to book this session based on your proficiency level.", "danger")
            cur.close()
            return redirect(url_for('group_educational_sessions'))
        
        # Check if the swimmer has free group session credits
        cur.execute("SELECT free_group_session_credits FROM Member WHERE user_id = %s", (swimmer_id,))
        free_credits = cur.fetchone()[0]

        if free_credits > 0:
            # Deduct one free session credit
            cur.execute("""
                UPDATE Member SET free_group_session_credits = free_group_session_credits - 1 WHERE user_id = %s
            """, (swimmer_id,))

            # Book the session
            cur.execute("""
                INSERT INTO Booking_Member (session_id, member_id, booking_date)
                VALUES (%s, %s, NOW())
            """, (session_id, swimmer_id))

            # Add a transaction record
            cur.execute("""
                INSERT INTO Transaction (swimmer_id, amount, transaction_type, transaction_date, notes)
                VALUES (%s, 0.00, 'Loyalty Reward', NOW(), 'Used free group session credit')
            """, (swimmer_id,))

            mysql.connection.commit()
            flash("Group session booked using loyalty credit!", "success")

        else:
            # Fetch session fee
            cur.execute("SELECT session_fee FROM Session WHERE session_id = %s", (session_id,))
            session_data = cur.fetchone()
            if not session_data:
                flash("Session not found.", "danger")
                cur.close()
                return redirect(url_for('swimmer_dashboard'))
            session_fee = session_data[0]

            # Check swimmer's balance
            cur.execute("SELECT current_balance FROM Balance WHERE swimmer_id = %s", (swimmer_id,))
            balance_data = cur.fetchone()
            current_balance = balance_data[0] if balance_data else 0

            if current_balance < session_fee:
                flash("Insufficient balance! Please add funds to continue.", "danger")
            else:
                # Deduct session fee
                cur.execute("UPDATE Balance SET current_balance = current_balance - %s WHERE swimmer_id = %s", (session_fee, swimmer_id))

                # Book the session
                cur.execute("""
                    INSERT INTO Booking_Member (session_id, member_id, booking_date)
                    VALUES (%s, %s, NOW())
                """, (session_id, swimmer_id))

                # Add a transaction record
                cur.execute("""
                    INSERT INTO Transaction (swimmer_id, amount, transaction_type, transaction_date, notes)
                    VALUES (%s, %s, 'Session Payment', NOW(), 'Paid for group session')
                """, (swimmer_id, session_fee))

                mysql.connection.commit()
                flash("Group session paid successfully!", "success")

    except Exception as e:
        mysql.connection.rollback()
        flash(f"Error: {e}", "danger")
    finally:
        cur.close()

    return redirect(url_for('swimmer_dashboard'))

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001)

