# Swimming Pool Management System  
This project was done for Cs 353, database systems course as a team of five. This project focuses on managing diverse user roles, automated financial transactions, facility scheduling, and safety compliance through advanced SQL techniques.  
Multi-Role User Management: Different schemas for admins, swimmers,cCoaches and lifeguards with specific attributes such as certifications for lifeguards, specialization for coaches.  
Automated Financial System:  Dynamic balance tracking for members, automatically initializes a Balance record upon the creation of a new swimmer profile, transaction logging for balance top-ups and session payments.  
Safety & Compliance Logic: Includes a database constraint that prevents a session from being created unless a lifeguard is actively assigned to that specific pool. Automated status updates triggers that update the has_lifeguard status of a pool in real-time based on current guard assignments.  
Complex Scheduling: Manages different session types (private, group, practice) across multiple pools and lanes, accounting for shift patterns.  
Reporting & Analytics: structured tables for generating administrative reports on rush hours, top-performing instructors, and member attendance.  
