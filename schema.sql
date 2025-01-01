CREATE TABLE User (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    password VARCHAR(255) NOT NULL,
    first_name VARCHAR(100) NOT NULL,
    surname VARCHAR(100) NOT NULL,
    phone VARCHAR(20) NOT NULL,
    email VARCHAR(100) NOT NULL UNIQUE,
    date_of_birth DATE,
    medical_conditions TEXT,
    blood_type VARCHAR(3)
);
CREATE TABLE Admin (
    user_id INT PRIMARY KEY,
    admin_password VARCHAR(255) NOT NULL,
    FOREIGN KEY (user_id) REFERENCES User(user_id) ON DELETE CASCADE
);
CREATE TABLE Pool (
    pool_id INT AUTO_INCREMENT PRIMARY KEY,
    pool_type VARCHAR(50),
    depth DECIMAL(5,2),
    length DECIMAL(5,2),
    width DECIMAL(5,2),
    capacity INT
);
CREATE TABLE Lane (
    lane_id INT,
    pool_id INT,
    PRIMARY KEY (lane_id, pool_id),
    FOREIGN KEY (pool_id) REFERENCES Pool(pool_id) ON DELETE CASCADE
);
CREATE TABLE Swimmer (
    user_id INT PRIMARY KEY,
    role VARCHAR(50),
    access_level VARCHAR(50),
    proficiency VARCHAR(50),
    membership_type VARCHAR(50),
    FOREIGN KEY (user_id) REFERENCES User(user_id) ON DELETE CASCADE
);
CREATE TABLE Pool_Staff (
    user_id INT PRIMARY KEY,
    experience_year INT,
    shift_schedule VARCHAR(255),
    address VARCHAR(255),
    FOREIGN KEY (user_id) REFERENCES User(user_id) ON DELETE CASCADE
);
CREATE TABLE Coach (
    user_id INT PRIMARY KEY,
    specialization VARCHAR(255),
    FOREIGN KEY (user_id) REFERENCES Pool_Staff(user_id) ON DELETE CASCADE
);
CREATE TABLE Lifeguard (
    user_id INT PRIMARY KEY,
    certification_level VARCHAR(50),
    FOREIGN KEY (user_id) REFERENCES Pool_Staff(user_id) ON DELETE CASCADE
);
-- LİFEHUARD ANS POOL HAVE M-M RELATIONSHIP
CREATE TABLE Guards (
    pool_id INT,
    lifeguard_id INT,
    PRIMARY KEY (pool_id, lifeguard_id),
    FOREIGN KEY (pool_id) REFERENCES Pool(pool_id) ON DELETE CASCADE,
    FOREIGN KEY (lifeguard_id) REFERENCES Lifeguard(user_id) ON DELETE CASCADE
);

CREATE TABLE Balance (
    balance_id INT AUTO_INCREMENT PRIMARY KEY,
    swimmer_id INT UNIQUE NOT NULL,
    current_balance DECIMAL(10,2) DEFAULT 0.00 NOT NULL,
    last_payment_date DATE,
    grace_period_end DATE,
    membership_start_date DATE,
    monthly_fee DECIMAL(10,2) DEFAULT 100.00 NOT NULL,
    is_active BOOLEAN DEFAULT TRUE NOT NULL,
    FOREIGN KEY (swimmer_id) REFERENCES Swimmer(user_id) ON DELETE CASCADE
);

CREATE TABLE Transaction (
    transaction_id INT AUTO_INCREMENT PRIMARY KEY,
    swimmer_id INT NOT NULL,
    amount DECIMAL(10,2) NOT NULL,
    transaction_type ENUM('Add Balance', 'Membership Payment') NOT NULL,
    transaction_date DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (swimmer_id) REFERENCES Swimmer(user_id) ON DELETE CASCADE
);

-- Trigger to automatically add a balance entry for new swimmers
DELIMITER //
CREATE TRIGGER after_swimmer_insert
AFTER INSERT ON Swimmer
FOR EACH ROW
BEGIN
    INSERT INTO Balance (swimmer_id, current_balance, membership_start_date, grace_period_end, monthly_fee, is_active)
    VALUES (NEW.user_id, 0.00, CURDATE(), DATE_ADD(CURDATE(), INTERVAL 1 MONTH), 100.00, TRUE);
END;
//
DELIMITER ;

CREATE TABLE Notification (
    notification_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    message TEXT NOT NULL,
    notification_date DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    is_read BOOLEAN DEFAULT FALSE,
    FOREIGN KEY (user_id) REFERENCES User(user_id) ON DELETE CASCADE
);



CREATE TABLE Member (
    user_id INT PRIMARY KEY,
    start_date DATE,
    end_date DATE,
    FOREIGN KEY (user_id) REFERENCES Swimmer(user_id) ON DELETE CASCADE
);
CREATE TABLE NonMember (
    user_id INT PRIMARY KEY,
    visit_count INT,
    FOREIGN KEY (user_id) REFERENCES Swimmer(user_id) ON DELETE CASCADE
);


CREATE TABLE Session (
    session_id INT AUTO_INCREMENT PRIMARY KEY,
    start_time DATETIME,
    end_time DATETIME,
    medical_restriction TEXT,
    lane_id INT,
    pool_id INT,
    FOREIGN KEY (lane_id, pool_id) REFERENCES Lane(lane_id, pool_id)  ON DELETE CASCADE
);

CREATE TABLE Educational_Session (
    session_id INT PRIMARY KEY,
    coach_id INT,
    category_level VARCHAR(50),
    focus_area VARCHAR(255),
    FOREIGN KEY (session_id) REFERENCES Session(session_id)  ON DELETE CASCADE,
    FOREIGN KEY (coach_id) REFERENCES Coach(user_id)  ON DELETE CASCADE
);
CREATE TABLE Group_Session (
    session_id INT PRIMARY KEY,
    capacity INT NOT NULL,
    default_cost DECIMAL(10,2) DEFAULT 0.00 NOT NULL , -- Corrected syntax
    FOREIGN KEY (session_id) REFERENCES Educational_Session(session_id) ON DELETE CASCADE
);

CREATE TABLE Group_Session_Lane (
    session_id INT,
    lane_id INT,
    pool_id INT,
    PRIMARY KEY (session_id, lane_id, pool_id),
    FOREIGN KEY (session_id) REFERENCES Group_Session(session_id)  ON DELETE CASCADE,
    FOREIGN KEY (lane_id, pool_id) REFERENCES Lane(lane_id, pool_id)  ON DELETE CASCADE
);
-- Since a Group_Session can have multiple lanes, 
-- we'll need a junction table to associate each group session with multiple lanes.
CREATE TABLE Private_Session (
    session_id INT PRIMARY KEY,
    lane_id INT,
    pool_id INT,
    FOREIGN KEY (session_id) REFERENCES Educational_Session(session_id)  ON DELETE CASCADE,
    FOREIGN KEY (lane_id, pool_id) REFERENCES Lane(lane_id, pool_id)  ON DELETE CASCADE
);

CREATE TABLE Practice_Session (
    session_id INT PRIMARY KEY,
    practice_type VARCHAR(50),
    FOREIGN KEY (session_id) REFERENCES Session(session_id)  ON DELETE CASCADE
);
CREATE TABLE Booking_Member (
    booking_id INT AUTO_INCREMENT PRIMARY KEY,
    session_id INT NOT NULL,
    member_id INT NOT NULL,
    booking_date DATE NOT NULL,
    FOREIGN KEY (session_id) REFERENCES Session(session_id)  ON DELETE CASCADE,
    FOREIGN KEY (member_id) REFERENCES Member(user_id)  ON DELETE CASCADE
);

CREATE TABLE Booking_NonMember (
    booking_id INT AUTO_INCREMENT PRIMARY KEY,
    session_id INT NOT NULL,
    name VARCHAR(100) NOT NULL,
    phone VARCHAR(20) NOT NULL,
    booking_date DATE NOT NULL,
    FOREIGN KEY (session_id) REFERENCES Educational_Session(session_id) ON DELETE CASCADE,
    UNIQUE (session_id, phone) -- Enforce uniqueness for phone per session
);


CREATE TABLE Report (
    report_id INT AUTO_INCREMENT PRIMARY KEY,
    admin_id INT,
    name VARCHAR(100),
    maxhour_instructor_name VARCHAR(255), -- Store instructor name
    minhour_instructor_name VARCHAR(255), 
    rush_hours INT,             -- New column
    maxhour_swimmer_name VARCHAR(255), 
    new_members INT,            -- New column
    FOREIGN KEY (admin_id) REFERENCES Admin(user_id) ON DELETE CASCADE
);

CREATE TABLE Personal_Report (
    personal_report_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT,
    end_date DATE,
    avg_pool_time DECIMAL(5,2),
    sessions_attended INT,
    weekly_attendance INT,
    FOREIGN KEY (user_id) REFERENCES Member(user_id)  ON DELETE CASCADE
);
CREATE TABLE Booked_Session (
    user_id INT,
    session_id INT,
    PRIMARY KEY (user_id, session_id),
    FOREIGN KEY (user_id) REFERENCES Swimmer(user_id)  ON DELETE CASCADE,
    FOREIGN KEY (session_id) REFERENCES Session(session_id)  ON DELETE CASCADE
);
CREATE TABLE Comment (
    rating_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT,
    session_id INT,
    rating INT,
    comment TEXT,
    rating_date DATE,
    FOREIGN KEY (user_id) REFERENCES Swimmer(user_id)  ON DELETE CASCADE,
    FOREIGN KEY (session_id) REFERENCES Session(session_id)  ON DELETE CASCADE
);



-- Insert into the User table
INSERT INTO User (password, first_name, surname, phone, email, date_of_birth, medical_conditions, blood_type)
VALUES ('securePass123', 'John', 'Doe', '1234567890', 'john.doe@example.com', '1990-05-15', 'None', 'O+');

-- Insert into the Swimmer table (using the user_id from the User table)
INSERT INTO Swimmer (user_id, role, access_level, proficiency, membership_type)
VALUES (1, 'Competitive', 'Member', 'Advanced', 'Gold');

-- Insert into the Member table (using the user_id from the Swimmer table)
INSERT INTO Member (user_id, start_date, end_date)
VALUES (1, '2025-01-01', '2025-02-01');

-- Insert into the Pool table
INSERT INTO Pool (pool_type, depth, length, width, capacity)
VALUES ('Olympic', 2.00, 50.00, 25.00, 100),
('Training', 1.50, 30.00, 15.00, 60),
('Kids', 0.90, 20.00, 10.00, 40),
('Diving', 5.00, 20.00, 15.00, 20),
('Therapy', 1.00, 15.00, 10.00, 15);

-- Insert into the Lane table
INSERT INTO Lane (lane_id, pool_id)
VALUES 
(1, 1),
(2, 1),
(3, 1),
(4, 1),
(5, 1),
(6, 1),
(7, 1),
(8, 1),
(9, 1),
(10, 1),
(2, 2),
(3, 2),
(4, 3),
(5, 3),
(6, 4),
(7, 4),
(8, 5),
(9, 5)
;

-- Step 1: Insert into the User table
INSERT INTO User (password, first_name, surname, phone, email, date_of_birth, medical_conditions, blood_type)
VALUES ('coachPass123', 'Alice', 'Smith', '0987654321', 'alice.smith@example.com', '1985-07-20', 'None', 'A+');

-- Step 2: Insert into the Pool_Staff table (using the user_id from the User table)
INSERT INTO Pool_Staff (user_id, experience_year, shift_schedule, address)
VALUES (2, 10, 'Morning Shift', '123 Coach Street');

-- Step 3: Insert into the Coach table (using the user_id from the Pool_Staff table)
INSERT INTO Coach (user_id, specialization)
VALUES (2, 'Swimming Techniques');


-- Insert into the User table for Admin
INSERT INTO User (password, first_name, surname, phone, email, date_of_birth, medical_conditions, blood_type)
VALUES ('adminPass123', 'Admin', 'User', '1234567890', 'admin@example.com', NULL, NULL, NULL);

INSERT INTO User (password, first_name, surname, phone, email, date_of_birth, medical_conditions, blood_type)
VALUES ('securePass456', 'Jane', 'Doe', '9876543210', 'jane.doe@example.com', '1995-07-20', 'None', 'B+');

INSERT INTO Swimmer (user_id, role, access_level, proficiency, membership_type)
VALUES (4, 'Casual', 'Member', 'Beginner', 'Silver');

INSERT INTO Member (user_id, start_date, end_date)
VALUES (4, '2025-01-01', '2025-02-01');

-- Insert into the Admin table
INSERT INTO Admin (user_id, admin_password)
VALUES (LAST_INSERT_ID(), 'adminPass123');

-- Insert into the Session table
INSERT INTO Session (start_time, end_time, medical_restriction, lane_id, pool_id)
VALUES 
('2024-01-01 08:00:00', '2024-01-01 09:00:00', NULL, 1, 1),
('2024-01-01 10:00:00', '2024-01-01 11:00:00', NULL, 1, 1),
('2024-01-01 14:00:00', '2024-01-01 15:00:00', NULL, 1, 1),
('2025-01-01 18:30:00', '2024-01-01 19:30:00', NULL, 1, 1),
('2025-09-01 14:00:00', '2024-01-01 15:00:00', NULL, 1, 1);

-- Insert into the Educational_Session table
INSERT INTO Educational_Session (session_id, coach_id, category_level, focus_area)
VALUES 
(1, 2, 'Beginner', 'Basic Swimming Techniques'),
(2, 2, 'Intermediate', 'Endurance and Technique'),
(3, 2, 'Advanced', 'Speed and Agility Training'),
(4, 2, 'Intermediate', 'Dive and Glide'),
(5, 2, 'Advanced', 'Sprint Techniques');

-- Insert into the Group_Session table
INSERT INTO Group_Session (session_id, capacity, default_cost)
VALUES 
(1, 10, 400.00),
(2, 8, 500.00),
(3, 12, 300.00);

-- Insert into the Group_Session_Lane table
INSERT INTO Group_Session_Lane (session_id, lane_id, pool_id)
VALUES 
(1, 1, 1),
(2, 1, 1),
(3, 1, 1);

INSERT INTO Booking_Member (session_id, member_id, booking_date)
VALUES
(1, 1, '2024-01-01 08:00:00'), 
(2, 1, '2024-01-01 10:00:00'), 
(3, 1, '2024-01-01 14:00:00'), 
(4, 1, '2025-01-01 18:30:00'),
(5, 1, '2025-09-01 14:00:00');

