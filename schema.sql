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

DELIMITER //

CREATE TRIGGER after_swimmer_insert
AFTER INSERT ON Swimmer
FOR EACH ROW
BEGIN
    INSERT INTO Balance (swimmer_id, current_balance)
    VALUES (NEW.user_id, 0.00);
END;
//

DELIMITER ;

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

-- Insert Users for the swimmers
INSERT INTO User (password, first_name, surname, phone, email, date_of_birth, medical_conditions, blood_type)
VALUES 
('123', 'John', 'Doe', '1234567890', 'john@example.com', '1990-01-01', NULL, 'O+'),
('456', 'Jane', 'Smith', '0987654321', 'jane@example.com', '1992-02-02', NULL, 'A-'),
('789', 'Bob', 'Johnson', '1122334455', 'bob@example.com', '1985-03-03', NULL, 'B+');

-- Retrieve user IDs for the inserted users
SELECT user_id FROM User WHERE email IN ('john@example.com', 'jane@example.com', 'bob@example.com');

-- Insert swimmers with different proficiency levels
-- Assuming the retrieved user IDs are 1, 2, and 3 for John, Jane, and Bob respectively
INSERT INTO Swimmer (user_id, role, access_level, proficiency, membership_type)
VALUES 
(1, 'Swimmer', 'Basic', 'Beginner', 'Monthly'),
(2, 'Swimmer', 'Standard', 'Intermediate', 'Yearly'),
(3, 'Swimmer', 'Premium', 'Advanced', 'Lifetime');

-- Insert the swimmers into the Member table
INSERT INTO Member (user_id, start_date, end_date, paid_private_sessions, paid_group_sessions, eligible_discount, free_group_session_credits)
VALUES
(1, CURDATE(), DATE_ADD(CURDATE(), INTERVAL 1 MONTH), 0, 0, FALSE, 0),
(2, CURDATE(), DATE_ADD(CURDATE(), INTERVAL 1 YEAR), 5, 10, TRUE, 2),
(3, CURDATE(), DATE_ADD(CURDATE(), INTERVAL 5 YEAR), 20, 50, TRUE, 10);

-- Insert Users for the coaches
INSERT INTO User (password, first_name, surname, phone, email, date_of_birth, medical_conditions, blood_type)
VALUES 
('123', 'Alice', 'Brown', '1231231234', 'alice@example.com', '1980-01-15', NULL, 'O-'),
('456', 'Tom', 'White', '4564564567', 'tom@example.com', '1985-05-20', NULL, 'A+'),
('789', 'Sarah', 'Green', '7897897890', 'sarah@example.com', '1990-10-30', NULL, 'B-');

-- Retrieve user IDs for the inserted coaches
SELECT user_id FROM User WHERE email IN ('alice@example.com', 'tom@example.com', 'sarah@example.com');

-- Insert into Pool_Staff table for each coach
-- Assuming the retrieved user IDs are 4, 5, and 6 for Alice, Tom, and Sarah respectively
INSERT INTO Pool_Staff (user_id, experience_year, address)
VALUES 
(4, 10, '123 Elm Street, Springfield'),
(5, 8, '456 Oak Avenue, Shelbyville'),
(6, 5, '789 Pine Road, Capital City');

-- Insert into Coach table with specialization details
INSERT INTO Coach (user_id, specialization)
VALUES 
(4, 'Swimming Techniques and Strokes'),
(5, 'Endurance and Speed Training'),
(6, 'Beginner Training and Motivation');


-- Insert Users for the lifeguards
INSERT INTO User (password, first_name, surname, phone, email, date_of_birth, medical_conditions, blood_type)
VALUES 
('123', 'Michael', 'Blue', '1239876543', 'michael@example.com', '1993-04-15', NULL, 'O+'),
('456', 'Emily', 'Red', '4561237890', 'emily@example.com', '1995-08-22', NULL, 'A-');

-- Retrieve user IDs for the inserted lifeguards
SELECT user_id FROM User WHERE email IN ('michael@example.com', 'emily@example.com');

-- Insert into Pool_Staff table for each lifeguard
-- Assuming the retrieved user IDs are 7 and 8 for Michael and Emily respectively
INSERT INTO Pool_Staff (user_id, experience_year, address)
VALUES 
(7, 4, '321 River Lane, Springfield'),
(8, 3, '654 Lake View Drive, Shelbyville');

-- Insert into Lifeguard table with certification levels
INSERT INTO Lifeguard (user_id, certification_level)
VALUES 
(7, 'Advanced Lifeguard Certification'),
(8, 'Intermediate Lifeguard Certification');

-- Insert a User for the admin
INSERT INTO User (password, first_name, surname, phone, email, date_of_birth, medical_conditions, blood_type)
VALUES 
('123', 'Sophia', 'Black', '9876543210', 'admin@example.com', '1987-07-10', NULL, 'AB+');

-- Retrieve the user ID for the admin
SELECT user_id FROM User WHERE email = 'admin@example.com';

-- Insert into Admin table
-- Assuming the retrieved user ID is 9 for Sophia
INSERT INTO Admin (user_id, admin_password)
VALUES 
(9, '123');

-- Insert two pools into the Pool table
INSERT INTO Pool (pool_type, depth, length, width, capacity)
VALUES 
('Indoor', 2.50, 25.00, 10.00, 50),
('Outdoor', 3.00, 50.00, 20.00, 100);

-- Retrieve pool IDs for the inserted pools
SELECT pool_id FROM Pool WHERE pool_type IN ('Indoor', 'Outdoor');

-- Insert four lanes for each pool
-- Assuming the retrieved pool IDs are 1 for Indoor and 2 for Outdoor
INSERT INTO Lane (lane_id, pool_id)
VALUES 
(1, 1), (2, 1), (3, 1), (4, 1), -- Lanes for the Indoor pool
(1, 2), (2, 2), (3, 2), (4, 2); -- Lanes for the Outdoor pool


-- Insert 10 sessions into the Session table
INSERT INTO Session (start_time, end_time, medical_restriction, lane_id, pool_id, session_fee)
VALUES
('2025-01-02 08:00:00', '2025-01-02 09:00:00', NULL, 1, 1, 20.00),
('2024-01-05 09:30:00', '2024-01-05 10:30:00', NULL, 2, 1, 20.00),
('2025-01-03 08:00:00', '2025-01-03 09:00:00', NULL, 3, 1, 25.00),
('2025-01-06 09:30:00', '2025-01-06 10:30:00', NULL, 4, 1, 25.00),
('2025-01-07 08:00:00', '2025-01-07 09:00:00', NULL, 1, 2, 30.00),
('2025-01-07 09:30:00', '2025-01-07 10:30:00', NULL, 2, 2, 30.00),
('2025-01-08 08:00:00', '2025-01-08 09:00:00', NULL, 3, 2, 35.00),
('2025-01-08 09:30:00', '2025-01-08 10:30:00', NULL, 4, 2, 35.00),
('2025-01-09 08:00:00', '2025-01-09 09:00:00', NULL, 1, 1, 20.00),
('2025-01-09 09:30:00', '2025-01-09 10:30:00', NULL, 2, 1, 20.00);

-- Retrieve session IDs for the inserted sessions
SELECT session_id FROM Session;

-- Insert into Educational_Session using existing coaches and categories
-- Assuming coach IDs are 4, 5, and 6 for Alice, Tom, and Sarah
INSERT INTO Educational_Session (session_id, coach_id, category_level, focus_area)
VALUES
(1, 4, 'Beginner', 'Basic Strokes and Techniques'),
(2, 4, 'Intermediate', 'Improving Strokes'),
(3, 5, 'Intermediate', 'Endurance Training'),
(4, 5, 'Advanced', 'Speed Optimization'),
(5, 6, 'Beginner', 'Confidence in Water'),
(6, 6, 'Intermediate', 'Stroke Transitions'),
(7, 4, 'Advanced', 'Competitive Training'),
(8, 5, 'Beginner', 'Water Survival Skills'),
(9, 6, 'Intermediate', 'Form and Technique'),
(10, 4, 'Advanced', 'High Performance Strategies');

-- Insert into Group_Session for each educational session
INSERT INTO Group_Session (session_id, capacity, default_cost)
VALUES
(1, 10, 20.00),
(2, 15, 20.00),
(3, 12, 25.00),
(4, 10, 25.00),
(5, 20, 30.00),
(6, 18, 30.00),
(7, 15, 35.00),
(8, 12, 35.00),
(9, 10, 20.00),
(10, 15, 20.00);

-- Assign lanes to group sessions (one lane per session for simplicity)
INSERT INTO Group_Session_Lane (session_id, lane_id, pool_id)
VALUES
(1, 1, 1),
(2, 2, 1),
(3, 3, 1),
(4, 4, 1),
(5, 1, 2),
(6, 2, 2),
(7, 3, 2),
(8, 4, 2),
(9, 1, 1),
(10, 2, 1);

-- Insert private sessions into the Session table
INSERT INTO Session (start_time, end_time, medical_restriction, lane_id, pool_id, session_fee)
VALUES
('2025-01-01 08:00:00', '2025-01-01 09:00:00', NULL, 1, 1, 50.00),
('2024-01-10 09:30:00', '2024-01-10 10:30:00', NULL, 2, 1, 50.00),
('2025-01-02 08:00:00', '2025-01-02 09:00:00', NULL, 3, 1, 60.00),
('2025-01-11 09:30:00', '2025-01-11 10:30:00', NULL, 4, 1, 60.00),
('2025-01-12 08:00:00', '2025-01-12 09:00:00', NULL, 1, 2, 70.00),
('2025-01-12 09:30:00', '2025-01-12 10:30:00', NULL, 2, 2, 70.00),
('2025-01-13 08:00:00', '2025-01-13 09:00:00', NULL, 3, 2, 80.00),
('2025-01-13 09:30:00', '2025-01-13 10:30:00', NULL, 4, 2, 80.00);

-- Retrieve session IDs for the inserted sessions
SELECT session_id FROM Session;

-- Insert into Educational_Session using existing coaches and categories
-- Assuming coach IDs are 4, 5, and 6 for Alice, Tom, and Sarah
INSERT INTO Educational_Session (session_id, coach_id, category_level, focus_area)
VALUES
(11, 4, 'Beginner', 'Personalized Basic Strokes'),
(12, 4, 'Intermediate', 'Tailored Stroke Improvement'),
(13, 5, 'Intermediate', 'Custom Endurance Training'),
(14, 5, 'Advanced', 'Individual Speed Optimization'),
(15, 6, 'Beginner', 'Confidence Building'),
(16, 6, 'Intermediate', 'Private Stroke Refinement'),
(17, 4, 'Advanced', 'High Performance One-on-One'),
(18, 5, 'Beginner', 'Individual Survival Skills');

-- Insert into Private_Session, assigning lanes and pools
INSERT INTO Private_Session (session_id, lane_id, pool_id)
VALUES
(11, 1, 1),
(12, 2, 1),
(13, 3, 1),
(14, 4, 1),
(15, 1, 2),
(16, 2, 2),
(17, 3, 2),
(18, 4, 2);

-- Insert two past group educational sessions into Booking_Member
-- Assuming session IDs 1 and 2 correspond to past group educational sessions
INSERT INTO Booking_Member (session_id, member_id, booking_date)
VALUES
(1, 1, '2025-01-01'), -- Past group session 1
(2, 1, '2025-01-02'); -- Past group session 2

-- Insert one future private educational session into Booking_Member
-- Assuming session ID 11 corresponds to a future private educational session
INSERT INTO Booking_Member (session_id, member_id, booking_date)
VALUES
(11, 1, '2025-01-09'); -- Future private session


-- Insert one past group educational session into Booking_Member
-- Assuming session ID 3 corresponds to a past group educational session
INSERT INTO Booking_Member (session_id, member_id, booking_date)
VALUES
(3, 2, '2025-01-03'); -- Past group session

-- Insert two past private educational sessions into Booking_Member
-- Assuming session IDs 12 and 13 correspond to past private educational sessions
INSERT INTO Booking_Member (session_id, member_id, booking_date)
VALUES
(12, 2, '2025-01-04'), -- Past private session 1
(13, 2, '2025-01-05'); -- Past private session 2

-- Insert one future group educational session into Booking_Member
-- Assuming session ID 4 corresponds to a future group educational session
INSERT INTO Booking_Member (session_id, member_id, booking_date)
VALUES
(4, 2, '2025-01-10'); 

INSERT INTO Comment (rating_id, user_id, session_id, rating, comment, rating_date)
VALUES
(1, 1, 1, 5, 'Excellent session, very informative and enjoyable!', '2025-01-02'),
(2, 1, 2, 4, 'Good session, but the pace was a bit fast.', '2025-01-02'),
(3, 2, 3, 3, 'Average session, could be more interactive.', '2025-01-02'),
(5, 2, 13, 1, 'Poor experience, needs a lot of improvement.', '2025-01-02');

INSERT INTO Shift (shift_type, start_time, end_time)
VALUES
('Morning Shift', '09:00:00', '14:00:00'),
('Afternoon Shift', '14:00:00', '19:00:00'),
('Evening Shift', '19:00:00', '00:00:00'),
('Night Shift', '00:00:00', '06:00:00'),
('Early Morning Shift', '06:00:00', '09:00:00');


INSERT INTO Balance (swimmer_id, current_balance)
SELECT user_id, 0.00
FROM Swimmer
WHERE user_id NOT IN (SELECT swimmer_id FROM Balance);

INSERT INTO Balance (swimmer_id, current_balance)
VALUES 
(1, 500.00),  -- John Doe's initial balance
(2, 800.00),  -- Jane Doe's initial balance
(3, 0.00)     -- New member Judith Doe
ON DUPLICATE KEY UPDATE current_balance = VALUES(current_balance);

INSERT INTO Transaction (swimmer_id, amount, transaction_type, transaction_date, notes)
VALUES 
(1, 500.00, 'Add Balance', '2025-01-01 08:00:00', ''),  -- John Doe adds balance
(2, 100.00, 'Add Balance', '2025-01-02 10:00:00', '');  -- Jane Doe adds balance