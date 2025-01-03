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
    capacity INT,
    CHECK (depth > 0 AND length > 0 AND width > 0 AND capacity > 0)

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
    address VARCHAR(255),
    FOREIGN KEY (user_id) REFERENCES User(user_id) ON DELETE CASCADE
);

CREATE TABLE Shift (
    shift_id INT AUTO_INCREMENT PRIMARY KEY,
    shift_type VARCHAR(30) NOT NULL,
    start_time TIME NOT NULL,
    end_time TIME NOT NULL,
    UNIQUE (shift_type, start_time, end_time),
    CHECK (start_time < end_time)
);

-- Updated Pool_Staff to reference Shift
-- ALTER TABLE Pool_Staff
-- ADD COLUMN shift_id INT,
-- ADD FOREIGN KEY (shift_id) REFERENCES Shift(shift_id) ON DELETE SET NULL;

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
    user_id INT,
    shift_id INT,
    assignment_date DATE,
    PRIMARY KEY (pool_id, user_id),
    FOREIGN KEY (pool_id) REFERENCES Pool(pool_id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES Lifeguard(user_id) ON DELETE CASCADE,
    FOREIGN KEY (shift_id) REFERENCES Shift(shift_id) ON DELETE CASCADE,
    UNIQUE (pool_id, user_id, shift_id, assignment_date)
);

CREATE TABLE Balance (
    balance_id INT AUTO_INCREMENT PRIMARY KEY,
    swimmer_id INT UNIQUE NOT NULL,
    current_balance DECIMAL(10,2) DEFAULT 0.00 NOT NULL,
    FOREIGN KEY (swimmer_id) REFERENCES Swimmer(user_id) ON DELETE CASCADE
);


CREATE TABLE Transaction (
    transaction_id INT AUTO_INCREMENT PRIMARY KEY,
    swimmer_id INT NOT NULL,
    amount DECIMAL(10,2) NOT NULL,
    transaction_type ENUM('Add Balance', 'Session Payment', 'Loyalty Reward') NOT NULL,
    transaction_date DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    notes VARCHAR(255), -- Additional information (e.g., "Earned free group session")
    FOREIGN KEY (swimmer_id) REFERENCES Swimmer(user_id) ON DELETE CASCADE
);


CREATE TABLE Member (
    user_id INT PRIMARY KEY,
    start_date DATE,
    end_date DATE,
    paid_private_sessions INT DEFAULT 0, -- Number of private sessions paid
    paid_group_sessions INT DEFAULT 0, -- Number of group sessions paid
    eligible_discount BOOLEAN DEFAULT FALSE, -- Eligibility for discounts
    free_group_session_credits INT DEFAULT 0, -- Number of free group sessions earned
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
    session_fee DECIMAL(10,2) DEFAULT 0.00 NOT NULL,
    FOREIGN KEY (lane_id, pool_id) REFERENCES Lane(lane_id, pool_id)  ON DELETE CASCADE,
    CONSTRAINT chk_pool_has_lifeguard CHECK ( -- added constraint of having an assigned lifeguard to create a session on that pool
        EXISTS (
            SELECT 1 FROM Guards WHERE Guards.pool_id = pool_id
        )
    )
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
    FOREIGN KEY (session_id) REFERENCES Session(session_id) ON DELETE CASCADE,
    FOREIGN KEY (member_id) REFERENCES Member(user_id) ON DELETE CASCADE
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

-- Add the new column to track if the pool has lifeguards
ALTER TABLE Pool
ADD COLUMN has_lifeguard BOOLEAN NOT NULL DEFAULT FALSE;

-- Change the delimiter to avoid conflict
DELIMITER //

-- Trigger to update has_lifeguard based on Guards table insertion
CREATE TRIGGER update_has_lifeguard 
AFTER INSERT ON Guards
FOR EACH ROW
BEGIN
    UPDATE Pool 
    SET has_lifeguard = TRUE 
    WHERE pool_id = NEW.pool_id;
END;
//

-- Trigger to remove has_lifeguard when Guards table rows are deleted
CREATE TRIGGER remove_has_lifeguard 
AFTER DELETE ON Guards
FOR EACH ROW
BEGIN
    DECLARE remaining_assignments INT;

    SELECT COUNT(*) INTO remaining_assignments
    FROM Guards
    WHERE pool_id = OLD.pool_id;

    IF remaining_assignments = 0 THEN
        UPDATE Pool
        SET has_lifeguard = FALSE
        WHERE pool_id = OLD.pool_id;
    END IF;
END;
//

-- Revert the delimiter back to the default
DELIMITER ;

-- Insert into the User table
INSERT INTO User (password, first_name, surname, phone, email, date_of_birth, medical_conditions, blood_type)
VALUES ('securePass123', 'John', 'Doe', '1234567890', 'john.doe@example.com', '1990-05-15', 'None', 'O+');

-- Insert into the Swimmer table (using the user_id from the User table)
INSERT INTO Swimmer (user_id, role, access_level, proficiency, membership_type)
VALUES (1, 'Competitive', 'Member', 'Advanced', 'Gold');

-- Insert into the Member table (using the user_id from the Swimmer table)
INSERT INTO Member (user_id, start_date, end_date, paid_private_sessions, paid_group_sessions, free_group_session_credits, eligible_discount)
VALUES (1, '2025-01-01', '2025-12-31', 0, 0, 0, FALSE);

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
(1, 2),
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
INSERT INTO Pool_Staff (user_id, experience_year, address)
VALUES (2, 10, '123 Coach Street');

-- Step 3: Insert into the Coach table (using the user_id from the Pool_Staff table)
INSERT INTO Coach (user_id, specialization)
VALUES (2, 'Swimming Techniques');

INSERT INTO User (password, first_name, surname, phone, email, date_of_birth, medical_conditions, blood_type)
VALUES ('securePass456', 'Jane', 'Doe', '9876543210', 'jane.doe@example.com', '1995-07-20', 'None', 'B+');

INSERT INTO Swimmer (user_id, role, access_level, proficiency, membership_type)
VALUES (3, 'Casual', 'Member', 'Beginner', 'Silver');

INSERT INTO Member (user_id, start_date, end_date, paid_private_sessions, paid_group_sessions, free_group_session_credits, eligible_discount)
VALUES (3, '2025-01-01', '2025-12-31', 0, 0, 0, FALSE);

-- Insert into the User table for Admin
INSERT INTO User (password, first_name, surname, phone, email, date_of_birth, medical_conditions, blood_type)
VALUES ('adminPass123', 'Admin', 'User', '1234567890', 'admin@example.com', NULL, NULL, NULL);


-- Insert into the Admin table
INSERT INTO Admin (user_id, admin_password)
VALUES (LAST_INSERT_ID(), 'adminPass123');

INSERT INTO Balance (swimmer_id, current_balance)
VALUES 
(1, 500.00),  -- John Doe's initial balance
(3, 100.00);  -- Jane Doe's initial balance

INSERT INTO Transaction (swimmer_id, amount, transaction_type, transaction_date,notes)
VALUES 
(1, 500.00, 'Add Balance', '2025-01-01 08:00:00', ''),  -- John Doe adds balance
(3, 100.00, 'Add Balance', '2025-01-02 10:00:00', '');  -- Jane Doe adds balance


-- Insert into the Session table
INSERT INTO Session (start_time, end_time, medical_restriction, lane_id, pool_id, session_fee)
VALUES 
('2025-01-01 08:00:00', '2025-01-01 09:00:00', NULL, 1, 1, 100.00),
('2025-01-02 10:00:00', '2025-01-02 11:00:00', NULL, 1, 1, 120.00),
('2025-01-03 14:00:00', '2025-01-03 15:00:00', NULL, 1, 1, 150.00),
('2025-01-04 18:30:00', '2025-01-04 19:30:00', NULL, 1, 1, 200.00),
('2025-02-01 14:00:00', '2025-02-01 15:00:00', NULL, 1, 1, 180.00),
('2025-02-01 08:00:00', '2025-02-01 09:00:00', NULL, 1, 2, 200.00),
('2025-02-02 10:00:00', '2025-02-02 11:00:00', NULL, 1, 2, 320.00),
('2025-02-01 14:00:00', '2025-02-01 15:00:00', NULL, 1, 2, 350.00),
('2025-03-01 18:30:00', '2025-03-01 19:30:00', NULL, 1, 2, 400.00),
('2025-09-01 14:00:00', '2025-09-01 15:00:00', NULL, 1, 2, 280.00),
('2025-05-01 08:00:00', '2025-05-01 09:00:00', NULL, 1, 1, 100.00),
('2025-06-02 10:00:00', '2025-06-02 11:00:00', NULL, 1, 1, 120.00),
('2025-06-03 14:00:00', '2025-06-03 15:00:00', NULL, 1, 1, 150.00),
('2025-07-04 18:30:00', '2025-07-04 19:30:00', NULL, 1, 1, 200.00),
('2025-08-01 14:00:00', '2025-08-01 15:00:00', NULL, 1, 1, 380.00),
('2025-08-01 08:00:00', '2025-08-01 09:00:00', NULL, 1, 2, 500.00),
('2025-02-10 10:00:00', '2025-02-10 11:00:00', NULL, 1, 2, 420.00),
('2025-02-11 14:00:00', '2025-02-11 15:00:00', NULL, 1, 2, 350.00),
('2025-03-12 18:30:00', '2025-01-12 19:30:00', NULL, 1, 2, 400.00),
('2025-09-02 14:00:00', '2025-09-02 15:00:00', NULL, 1, 2, 480.00);


-- Insert into the Educational_Session table
INSERT INTO Educational_Session (session_id, coach_id, category_level, focus_area)
VALUES 
(1, 2, 'Beginner', 'Basic Swimming Techniques'),
(2, 2, 'Intermediate', 'Endurance and Technique'),
(3, 2, 'Advanced', 'Speed and Agility Training'),
(4, 2, 'Intermediate', 'Dive and Glide'),
(5, 2, 'Advanced', 'Sprint Techniques'),
(6, 2, 'Beginner', 'Basic Swimming Techniques'),
(7, 2, 'Beginner', 'Endurance and Technique'),
(8, 2, 'Advanced', 'Speed and Agility Training'),
(9, 2, 'Advanced', 'Dive and Glide'),
(10, 2, 'Advanced', 'Sprint Techniques'),
(11, 2, 'Beginner', 'Basic Swimming Techniques'),
(12, 2, 'Beginner', 'Endurance and Technique'),
(13, 2, 'Advanced', 'Speed and Agility Training'),
(14, 2, 'Beginner', 'Dive and Glide'),
(15, 2, 'Advanced', 'Sprint Techniques'),
(16, 2, 'Beginner', 'Basic Swimming Techniques'),
(17, 2, 'Beginner', 'Endurance and Technique'),
(18, 2, 'Advanced', 'Speed and Agility Training'),
(19, 2, 'Advanced', 'Dive and Glide'),
(20, 2, 'Advanced', 'Sprint Techniques');



-- Insert into the Group_Session table
INSERT INTO Group_Session (session_id, capacity, default_cost)
VALUES 
(1, 10, 400.00),
(2, 8, 500.00),
(3, 12, 300.00),
(4, 10, 400.00),
(6, 8, 500.00),
(7, 12, 300.00);


-- Insert into the Group_Session_Lane table
INSERT INTO Group_Session_Lane (session_id, lane_id, pool_id)
VALUES 
(1, 1, 1),
(2, 1, 1),
(3, 1, 1),
(4, 1, 1),
(6, 1, 2),
(7, 1, 2);

-- Insert remaining sessions into Private_Session
INSERT INTO Private_Session (session_id, lane_id, pool_id)
VALUES
(5, 1, 1),
(8, 1, 2),
(9, 1, 2),
(10, 1, 2),
(11, 1, 1),
(12, 1, 1),
(13, 1, 1),
(14, 1, 1),
(15, 1, 1),
(16, 1, 2),
(17, 1, 2),
(18, 1, 2),
(19, 1, 2),
(20, 1, 2);

-- Inserting intermediate level past educational sessions
INSERT INTO Session (start_time, end_time, medical_restriction, lane_id, pool_id, session_fee)
VALUES 
('2024-12-25 10:00:00', '2024-12-25 11:00:00', NULL, 1, 1, 100.00), -- Session 21
('2024-12-28 14:00:00', '2024-12-28 15:00:00', NULL, 1, 1, 120.00); -- Session 22

SET @session_id1 = (SELECT session_id FROM Session WHERE start_time = '2024-12-25 10:00:00');
SET @session_id2 = (SELECT session_id FROM Session WHERE start_time = '2024-12-28 14:00:00');

INSERT INTO Educational_Session (session_id, coach_id, category_level, focus_area)
VALUES 
(@session_id1, 2, 'Intermediate', 'Endurance and Technique'), -- Session 21
(@session_id2, 2, 'Intermediate', 'Dive and Glide');          -- Session 22

-- Intermediate user with past educational session attendance
INSERT INTO User (password, first_name, surname, phone, email, date_of_birth, medical_conditions, blood_type)
VALUES ('intermediate123', 'Judith', 'Doe', '5432109876', 'judith.doe@example.com', '1993-08-15', 'None', 'AB+');
SET @new_user_id = LAST_INSERT_ID();
INSERT INTO Swimmer (user_id, role, access_level, proficiency, membership_type)
VALUES (@new_user_id, 'Casual', 'Member', 'Intermediate', 'Gold');
INSERT INTO Member (user_id, start_date, end_date, paid_private_sessions, paid_group_sessions, free_group_session_credits, eligible_discount)
VALUES (@new_user_id, '2025-01-01', '2025-12-31', 0, 0, 0, FALSE);

INSERT INTO Booked_Session (user_id, session_id)
VALUES 
(@new_user_id, 2), --  "Endurance and Technique" (inter)
(@new_user_id, 4),  --  "Dive and Glide" (inter)
(@new_user_id, @session_id1), -- Attended session on 25th Dec
(@new_user_id, @session_id2); -- Attended session on 28th Dec

-- Insert Shift Types
INSERT INTO Shift (shift_type, start_time, end_time)
VALUES ('Morning', '2025-01-01 06:00:00', '2025-01-01 14:00:00');
SET @shift_id_morning = LAST_INSERT_ID();

INSERT INTO Shift (shift_type, start_time, end_time)
VALUES ('Afternoon', '2025-01-01 14:00:00', '2025-01-01 22:00:00');
SET @shift_id_afternoon = LAST_INSERT_ID();

INSERT INTO Shift (shift_type, start_time, end_time)
VALUES ('Evening', '2025-01-01 22:00:00', '2025-01-02 06:00:00');
SET @shift_id_evening = LAST_INSERT_ID();

-- Insert users
INSERT INTO User (password, first_name, surname, phone, email, date_of_birth, medical_conditions, blood_type)
VALUES ('lifeguardPass123', 'Emily', 'Brown', '1112223333', 'emily.brown@example.com', '1995-03-15', 'None', 'O+');
SET @user_emily = LAST_INSERT_ID();

INSERT INTO User (password, first_name, surname, phone, email, date_of_birth, medical_conditions, blood_type)
VALUES ('lifeguardPass456', 'Michael', 'Johnson', '4445556666', 'michael.johnson@example.com', '1992-07-10', 'None', 'A-');
SET @user_michael = LAST_INSERT_ID();

INSERT INTO User (password, first_name, surname, phone, email, date_of_birth, medical_conditions, blood_type)
VALUES ('lifeguardPass789', 'Sophia', 'Williams', '7778889999', 'sophia.williams@example.com', '1998-11-25', 'None', 'B+');
SET @user_sophia = LAST_INSERT_ID();

INSERT INTO User (password, first_name, surname, phone, email, date_of_birth, medical_conditions, blood_type)
VALUES ('lifeguardPass101', 'Liam', 'Davis', '1234567891', 'liam.davis@example.com', '1990-12-05', 'None', 'AB-');
SET @user_liam = LAST_INSERT_ID();

INSERT INTO User (password, first_name, surname, phone, email, date_of_birth, medical_conditions, blood_type)
VALUES ('lifeguardPass102', 'Olivia', 'Miller', '9876543211', 'olivia.miller@example.com', '1997-05-20', 'None', 'O-');
SET @user_olivia = LAST_INSERT_ID();

-- Insert pool staff
INSERT INTO Pool_Staff (user_id, experience_year, address)
VALUES 
(@user_emily,   5,  '123 Elm Street'),
(@user_michael, 8,  '456 Oak Avenue'),
(@user_sophia,  3,  '789 Pine Lane'),
(@user_liam,    10, '101 Maple Road'),
(@user_olivia,  7,  '202 Cedar Drive');

-- Insert lifeguards
INSERT INTO Lifeguard (user_id, certification_level)
VALUES
(@user_emily,   'Intermediate'),
(@user_michael, 'Advanced'),
(@user_sophia,  'Beginner'),
(@user_liam,    'Expert'),
(@user_olivia,  'Intermediate');

-- Assign 
INSERT INTO Guards (pool_id, user_id, shift_id, assignment_date)
VALUES 
(1, @user_emily,   @shift_id_morning,   '2025-01-01'),
(2, @user_michael, @shift_id_afternoon, '2025-01-02'),
(3, @user_sophia,  @shift_id_evening,   '2025-01-03'),
(4, @user_liam,    @shift_id_morning,   '2025-01-04'),
(5, @user_olivia,  @shift_id_afternoon, '2025-01-05');

-- Pool is now parallel with lifeguard assignments
UPDATE Pool
SET has_lifeguard = TRUE
WHERE pool_id IN (1, 2, 3, 4, 5);
