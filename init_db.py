import os
import pymysql
from dotenv import load_dotenv
from db import db_con,server_con,DB_HOST,DB_USER,DB_PASSWORD,DB_NAME

load_dotenv()



def create_database():
    conn = server_con()

    try:
        with conn.cursor() as cursor:
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS {DB_NAME}")
            print(f"Database checked/created: {DB_NAME}")

        conn.commit()
    finally:
        conn.commit()
    

### Table creation with the change to add auto incrementing IDS so they do not repeat
def create_tables():
    conn = db_con()

    table_statements = [

        """
        CREATE TABLE IF NOT EXISTS LabMember (
            member_id INT PRIMARY KEY AUTO_INCREMENT,
            first_name VARCHAR(50) NOT NULL,
            last_name VARCHAR(50) NOT NULL,
            join_date DATE NOT NULL,
            member_type VARCHAR(20) NOT NULL,
            CHECK (member_type IN ('faculty','student','collaborator'))
        )
        """,

        """
        CREATE TABLE IF NOT EXISTS Faculty (
            member_id INT PRIMARY KEY,
            department VARCHAR(100) NOT NULL,
            FOREIGN KEY (member_id)
                REFERENCES LabMember(member_id)
                ON DELETE CASCADE
        )
        """,

        """
        CREATE TABLE IF NOT EXISTS Student (
            member_id INT PRIMARY KEY,
            student_number VARCHAR(20) NOT NULL UNIQUE,
            academic_level VARCHAR(50) NOT NULL,
            major VARCHAR(100) NOT NULL,
            FOREIGN KEY (member_id)
                REFERENCES LabMember(member_id)
                ON DELETE CASCADE
        )
        """,

        """
        CREATE TABLE IF NOT EXISTS Collaborator (
            member_id INT PRIMARY KEY,
            affiliation VARCHAR(150) NOT NULL,
            short_cv TEXT,
            FOREIGN KEY (member_id)
                REFERENCES LabMember(member_id)
                ON DELETE CASCADE
        )
        """,

        """
        CREATE TABLE IF NOT EXISTS Project (
            project_id INT PRIMARY KEY AUTO_INCREMENT,
            title VARCHAR(150) NOT NULL,
            start_date DATE NOT NULL,
            end_date DATE NOT NULL,
            planned_duration INT,
            status VARCHAR(20) NOT NULL,
            leader_id INT NOT NULL,
            CHECK (status IN ('active','completed','paused')),
            CHECK (end_date > start_date),
            FOREIGN KEY (leader_id)
                REFERENCES Faculty(member_id)
        )
        """,

        """
        CREATE TABLE IF NOT EXISTS GrantTable (
            grant_id INT PRIMARY KEY AUTO_INCREMENT,
            funding_agency VARCHAR(150) NOT NULL,
            budget DECIMAL(12,2) NOT NULL,
            start_date DATE NOT NULL,
            expected_duration INT NOT NULL,
            project_id INT NOT NULL UNIQUE,
            CHECK (budget > 0),
            FOREIGN KEY (project_id)
                REFERENCES Project(project_id)
        )
        """,

        """
        CREATE TABLE IF NOT EXISTS Equipment (
            equipment_id INT PRIMARY KEY AUTO_INCREMENT,
            name VARCHAR(150) NOT NULL,
            type VARCHAR(100) NOT NULL,
            manual_text TEXT
        )
        """,

        """
        CREATE TABLE IF NOT EXISTS Device (
            equipment_id INT NOT NULL,
            device_number INT NOT NULL,
            purchase_date DATE NOT NULL,
            status VARCHAR(20) NOT NULL,
            PRIMARY KEY (equipment_id, device_number),
            CHECK (status IN ('available','in_use','retired')),
            FOREIGN KEY (equipment_id)
                REFERENCES Equipment(equipment_id)
                ON DELETE CASCADE
        )
        """,

        """
        CREATE TABLE IF NOT EXISTS Publication (
            publication_id INT PRIMARY KEY AUTO_INCREMENT,
            title VARCHAR(200) NOT NULL,
            publication_month INT NOT NULL,
            publication_year INT NOT NULL,
            venue VARCHAR(200) NOT NULL,
            doi VARCHAR(150) UNIQUE,
            CHECK (publication_month BETWEEN 1 AND 12)
        )
        """,

        """
        CREATE TABLE IF NOT EXISTS Works_On (
            member_id INT NOT NULL,
            project_id INT NOT NULL,
            role VARCHAR(100) NOT NULL,
            weekly_hours INT NOT NULL,
            PRIMARY KEY (member_id, project_id),
            CHECK (weekly_hours > 0),
            FOREIGN KEY (member_id)
                REFERENCES LabMember(member_id)
                ON DELETE CASCADE,
            FOREIGN KEY (project_id)
                REFERENCES Project(project_id)
                ON DELETE CASCADE
        )
        """,

        """
        CREATE TABLE IF NOT EXISTS Authorship (
            publication_id INT NOT NULL,
            member_id INT NOT NULL,
            PRIMARY KEY (publication_id, member_id),
            FOREIGN KEY (publication_id)
                REFERENCES Publication(publication_id)
                ON DELETE CASCADE,
            FOREIGN KEY (member_id)
                REFERENCES LabMember(member_id)
                ON DELETE CASCADE
        )
        """,

        """
        CREATE TABLE IF NOT EXISTS DeviceUsage (
            equipment_id INT NOT NULL,
            device_number INT NOT NULL,
            member_id INT NOT NULL,
            start_date DATE NOT NULL,
            end_date DATE NULL,
            purpose VARCHAR(200) NOT NULL,
            PRIMARY KEY (equipment_id, device_number, member_id, start_date),
            CHECK (end_date IS NULL OR end_date > start_date),
            FOREIGN KEY (equipment_id, device_number)
                REFERENCES Device(equipment_id, device_number)
                ON DELETE CASCADE,
            FOREIGN KEY (member_id)
                REFERENCES LabMember(member_id)
                ON DELETE CASCADE
        )
        """,

        """
        CREATE TABLE IF NOT EXISTS Mentorship (
            mentee_id INT PRIMARY KEY,
            mentor_id INT NOT NULL,
            start_date DATE NOT NULL,
            end_date DATE NOT NULL,
            CHECK (end_date > start_date),
            FOREIGN KEY (mentee_id)
                REFERENCES LabMember(member_id)
                ON DELETE CASCADE,
            FOREIGN KEY (mentor_id)
                REFERENCES LabMember(member_id)
        )
        """
    ]

    try:
        with conn.cursor() as cursor:
            for statement in table_statements:
                cursor.execute(statement)

        conn.commit()
        print("Tables checked/created successfully.")

    finally:
        conn.commit()


if __name__ == "__main__":
    create_database()
    create_tables()
    print("Database initialization complete.")