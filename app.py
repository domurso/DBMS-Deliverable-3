from flask import Flask, render_template, request, redirect, url_for, flash
from db import server_con, db_con
import os
from dotenv import load_dotenv
from init_db import create_database, create_tables

load_dotenv()

# Initialize the databse
create_database()
create_tables()
# This checks if the database exists if they do it does not create new ones or overwrite data

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "")


def fetch_all(query, params=None):
    # print(f"{query.strip()}")
    # print(f"{params}")
    conn = db_con()
    try:
        with conn.cursor() as cursor:
            cursor.execute(query, params or ())
            rows = cursor.fetchall()
            # print(f"{len(rows)} row(s), nice")
            return rows
    finally:
        conn.commit()


def fetch_one(query, params=None):
    rows = fetch_all(query, params)
    return rows[0] if rows else None


def execute_query(query, params=None):
    # print(f"about to run: {query.strip()}")
    # print(f"params are: {params}")
    conn = db_con()
    try:
        with conn.cursor() as cursor:
            cursor.execute(query, params or ())
        conn.commit()
    except Exception as e:
        conn.rollback()
        print(e)
        raise e
    finally:
        conn.close()
        print("Query Executed ")


@app.route("/")
def index():
    return render_template("index.html")


# Member routes

@app.route("/members")
def members():
    search = request.args.get("search", "")
    # print(f"searching members for: '{search}'")

    if search:
        members = fetch_all("""
            select * from LabMember
            where first_name LIKE %s
               or last_name LIKE %s
               or member_type LIKE %s
            order by member_id
        """, (f"%{search}%", f"%{search}%", f"%{search}%"))
    else:
        members = fetch_all("select * from LabMember order by member_id")

    # print(f"found {len(members)} member(s))
    return render_template("members.html", members=members, search=search)


@app.route("/members/add", methods=["POST"])
def add_member():
    first_name = request.form["first_name"]
    last_name = request.form["last_name"]
    join_date = request.form["join_date"]
    member_type = request.form["member_type"]
    # print(f"adding new member {first_name} {last_name}")
    #ADDITIONAL Fields used for subtypes 
    department = (request.form.get("department") or "N/A").strip() or "N/A" #Defaults the department to N/A if no provided to avaoid issues with other subtypes
    affiliation = (request.form.get("affiliation") or "N/A").strip() or "N/A" #Collaborator info
    student_number = (request.form.get("student_number") or "").strip() #Student number required for student subtype
    academic_level = (request.form.get("academic_level") or "N/A").strip() or "N/A" #
    major = (request.form.get("major") or "Undeclared").strip() or "Undeclared"
    conn = None

    try:
        conn = db_con()
        with conn.cursor() as cursor:
            cursor.execute(
                "INSERT into LabMember (first_name, last_name, join_date, member_type) values (%s, %s, %s, %s)",
                (first_name, last_name, join_date, member_type)
            )

            member_id = cursor.lastrowid
            # print(f"sweet, new member got id {member_id}")

            if member_type == "faculty":
                cursor.execute("insert into Faculty (member_id, department) values (%s, %s)", (member_id, department))
            elif member_type == "student":
                if not student_number:
                    student_number = f"S{member_id}"

                cursor.execute("""
                    INSERT into Student
                        (member_id, student_number, academic_level, major)
                    values (%s, %s, %s, %s)
                """, (member_id, student_number, academic_level, major))
            elif member_type == "collaborator":
                cursor.execute("insert into Collaborator (member_id, affiliation) values (%s, %s)", (member_id, affiliation))

        conn.commit()
        flash(f"Member added successfully. {first_name} {last_name} ({member_type}) joined on {join_date}.")
    except Exception as e:
        try:
            conn.rollback()
        except Exception:
            pass
        flash(f"Error adding member: {e}")
    finally:
        try:
            conn.close()
        except Exception:
            pass

    return redirect(url_for("members"))


@app.route("/members/update/<int:member_id>", methods=["POST"])
def update_member(member_id):
    # print(f"updating member {member_id}, let's see what changed")
    first_name = request.form["first_name"]
    last_name = request.form["last_name"]
    join_date = request.form["join_date"]
    member_type = request.form["member_type"]

    try:
        execute_query("""
            update LabMember
            set first_name=%s,
                last_name=%s,
                join_date=%s,
                member_type=%s
            where member_id=%s
        """, (first_name, last_name, join_date, member_type, member_id))

        flash("Member updated successfully.")
    except Exception as e:
        flash(f"Error updating member: {e}")

    return redirect(url_for("members"))


@app.route("/members/delete/<int:member_id>", methods=["POST"])
def delete_member(member_id):
    # print(f"deleting member {member_id}")
    try:
        execute_query("DELETE from LabMember where member_id=%s", (member_id,))

        flash("Member removed successfully.")
    except Exception as e:
        flash(f"Error deleting member: {e}")

    return redirect(url_for("members"))



#Display projects page with leader name and order by id
@app.route("/projects")
def projects():
    # print("[DEBUG] /projects route hit")

    projects = fetch_all("""
        select p.*, lm.first_name, lm.last_name
        FROM Project p
        join LabMember lm on p.leader_id = lm.member_id
        order by p.project_id
    """)

    faculty = fetch_all("select f.member_id, lm.first_name, lm.last_name from Faculty f join LabMember lm on f.member_id = lm.member_id order by lm.last_name")

    # print(f"loaded {len(projects)} project(s) and {len(faculty)} faculty members")

    return render_template("projects.html", projects=projects, faculty=faculty)

# Post request to add a project
@app.route("/projects/add", methods=["POST"])
def add_project():
    # print(f"new project coming in, form data: {dict(request.form)}")
    try:
        execute_query("""
            insert into Project (title, start_date, end_date, planned_duration, status, leader_id)
            values (%s, %s, %s, %s, %s, %s)
        """, (
            request.form["title"],
            request.form["start_date"],
            request.form["end_date"],
            request.form["planned_duration"],
            request.form["status"],
            request.form["leader_id"]
        ))



        flash("Project added successfully.")
    except Exception as e:
        flash(f"Error adding project: {e}")

    return redirect(url_for("projects"))

# Post Request to modify a project
@app.route("/projects/update/<int:project_id>", methods=["POST"])
def update_project(project_id):

    # print(f"updating project {project_id}")
    try:
        execute_query("""
            UPDATE Project set
                title=%s, start_date=%s, end_date=%s,
                planned_duration=%s, status=%s, leader_id=%s
            where project_id=%s
        """, (
            request.form["title"],
            request.form["start_date"],
            request.form["end_date"],
            request.form["planned_duration"],
            request.form["status"],
            request.form["leader_id"],
            project_id
        ))

        flash("Project updated")
    except Exception as e:
        flash(f"Error updating project: {e}")

    return redirect(url_for("projects"))


@app.route("/projects/delete/<int:project_id>", methods=["POST"])
def delete_project(project_id):
    # print(f"deleting project {project_id}")
    try:
        execute_query("delete from Project where project_id=%s", (project_id,))

        flash("Project removed")
    except Exception as e:
        flash(f"Error deleting project: {e}")

    return redirect(url_for("projects"))


@app.route("/project_status", methods=["GET", "POST"])
def project_status():


    result = None
    projects = fetch_all("SELECT project_id, title FROM Project ORDER BY title")


    if request.method == "POST":
        project_id = request.form["project_id"]
        # print(f" project {project_id}")

        result = fetch_one("""
            select p.*, lm.first_name, lm.last_name
            from Project p
            join LabMember lm on p.leader_id = lm.member_id
            where p.project_id=%s
        """, (project_id,))

    return render_template("results.html", title="Project Status", rows=[result] if result else [], projects=projects)


@app.route("/grant_members", methods=["GET", "POST"])
def grant_members():

    rows = []
    grants = fetch_all("select grant_id, funding_agency, budget from GrantTable order by grant_id")


    if request.method == "POST":
        grant_id = request.form["grant_id"]
        # print(f"{grant_id}")

        rows = fetch_all("""
            select distinct
                lm.member_id, lm.first_name, lm.last_name,
                lm.member_type, p.title as project_title, wo.role
            from GrantTable gt
            join Project p on gt.project_id = p.project_id
            join Works_On wo on p.project_id = wo.project_id
            join LabMember lm on wo.member_id = lm.member_id
            where gt.grant_id = %s
            order by lm.last_name
        """, (grant_id,))

    return render_template("results.html", title="Members on Projects with Grants", rows=rows, grants=grants)

# Mentor Mentee that work on the same project 
@app.route("/mentorship_same_project")
def mentorship_same_project():
    rows = fetch_all("""
        SELECT distinct
            p.title as project_title,
            mentor.first_name as mentor_first_name,
            mentor.last_name as mentor_last_name,
            mentee.first_name as mentee_first_name,
            mentee.last_name as mentee_last_name,
            m.start_date, m.end_date
        from Mentorship m
        JOIN LabMember mentor on m.mentor_id = mentor.member_id
        JOIN LabMember mentee on m.mentee_id = mentee.member_id
        JOIN Works_On mentor_work on mentor_work.member_id = mentor.member_id
        JOIN Works_On mentee_work on mentee_work.member_id = mentee.member_id
            and mentor_work.project_id = mentee_work.project_id
        JOIN Project p on p.project_id = mentor_work.project_id
        order by p.title, mentor.last_name, mentee.last_name
    """)

    return render_template("results.html", title="Mentorship relations that are on the same project", rows=rows)


# Equipment routes

@app.route("/equipment")
def equipment():
    equipment = fetch_all("select * from Equipment order by equipment_id")

    return render_template("equipment.html", equipment=equipment)


@app.route("/equipment/add", methods=["POST"])
def add_equipment():
    # print(f"{dict(request.form)}")
    try:
        execute_query("insert into Equipment (name, type, manual_text) values (%s, %s, %s)", (
            request.form["name"],
            request.form["type"],
            request.form["manual_text"]
        ))

        flash(f"Equipment {request.form['name']} added to DB.")
    except Exception as e:
        print(e)
        flash(f"Error adding equipment: {e}")

    return redirect(url_for("equipment"))


@app.route("/equipment/update/<int:equipment_id>", methods=["POST"])
def update_equipment(equipment_id):

    # print(f"updating equipment {equipment_id}")
    try:
    
        execute_query("""
            update Equipment
            set name=%s, type=%s, manual_text=%s
            where equipment_id=%s
        """, (
            request.form["name"],
            request.form["type"],
            request.form["manual_text"],
            equipment_id
        ))

        flash(f"Equipment {request.form['name']} updated")
    except Exception as e:
        print(e)
        flash(f"Error updating equipment: {e}")

    return redirect(url_for("equipment"))


@app.route("/equipment/delete/<int:equipment_id>", methods=["POST"])
def delete_equipment(equipment_id):
    # print(f"removing equipment {equipment_id}, out it goes")
    try:
    
        execute_query("delete from Equipment where equipment_id=%s", (equipment_id,))

        flash("Equipment removed from DB.")
    except Exception as e:
        flash(f"Error deleting equipment: {e}")

    return redirect(url_for("equipment"))


@app.route("/equipment_status", methods=["GET", "POST"])
def equipment_status():
    rows = []
    equipment_list = fetch_all("select equipment_id, name from Equipment order by name")

    if request.method == "POST":
        equipment_id = request.form["equipment_id"]
        rows = fetch_all("""
            SELECT e.name, e.type,
                d.device_number, d.purchase_date, d.status
            from Equipment e
            join Device d on e.equipment_id = d.equipment_id
            where e.equipment_id = %s
        """, (equipment_id,))

    return render_template("results.html", title="Equipment Status", rows=rows, equipment_list=equipment_list)


@app.route("/current_equipment_users", methods=["GET", "POST"])
def current_equipment_users():
    rows = []
    equipment_list = fetch_all("select equipment_id, name from Equipment order by name")

    if request.method == "POST":
        equipment_id = request.form["equipment_id"]
        rows = fetch_all("""
            select
                e.name as equipment_name,
                du.device_number, lm.first_name, lm.last_name,
                du.start_date, du.purpose,
                p.title as project_title, wo.role
            from DeviceUsage du
            join Equipment e on du.equipment_id = e.equipment_id
            join LabMember lm on du.member_id = lm.member_id
            left join Works_On wo on lm.member_id = wo.member_id
            left join Project p on wo.project_id = p.project_id
            where du.equipment_id = %s
              and du.end_date IS NULL
            order by lm.last_name, p.title
        """, (equipment_id,))

    return render_template("results.html", title="Current Equipment Users", rows=rows, equipment_list=equipment_list)


# Reporting Routes

@app.route("/reports")
def reports():
    return render_template("reports.html")


@app.route("/reports/top_projects")
def top_projects():
    rows = fetch_all("""
        select p.project_id, p.title, SUM(gt.budget) as total_funding
        from Project p
        join GrantTable gt on p.project_id = gt.project_id
        group by p.project_id, p.title
        order by total_funding desc
        limit 5
    """)

    return render_template("results.html", title="Top 5 Projects by Grant Funding", rows=rows)


@app.route("/reports/top_mentors")
def top_mentors():
    rows = fetch_all("""
        SELECT m.mentor_id, mentor.first_name, mentor.last_name,
            COUNT(distinct a.publication_id) as total_mentee_publications
        from Mentorship m
        join LabMember mentor on m.mentor_id = mentor.member_id
        join Authorship a on m.mentee_id = a.member_id
        group by m.mentor_id, mentor.first_name, mentor.last_name
        having total_mentee_publications = (
            select MAX(pub_count) from (
                select COUNT(distinct a2.publication_id) as pub_count
                from Mentorship m2
                join Authorship a2 on m2.mentee_id = a2.member_id
                group by m2.mentor_id
            ) as mentor_counts
        )
    """)

    return render_template("results.html", title="Mentors Whos Mentees have most publications", rows=rows)


@app.route("/reports/student_publications")
def student_publications():
    rows = fetch_all("""
        select s.major, p.publication_year,
            COUNT(distinct p.publication_id) as total_publications
        from Student s
        join Authorship a on s.member_id = a.member_id
        join Publication p on a.publication_id = p.publication_id
        group by s.major, p.publication_year
        order by p.publication_year, s.major
    """)

    return render_template("results.html", title="Student Publications Aggregated by Major and Year", rows=rows)


@app.route("/reports/projects_before_date", methods=["GET", "POST"])
def projects_before_date():
    rows = []

    if request.method == "POST":
        date_x = request.form["date_x"]
        # print(f"{date_x}")

        rows = fetch_all("""
            select p.project_id, p.title, p.end_date, COUNT(gt.grant_id) as number_of_grants
            from Project p
            left join GrantTable gt on p.project_id = gt.project_id
            where p.end_date < %s
            group by p.project_id, p.title, p.end_date
            order by p.end_date
        """, (date_x,))

    return render_template("results.html", title="Projects Ended Before Date X", rows=rows)


@app.route("/reports/productive_years")
def productive_years():
    
    rows = fetch_all("""
        select p.publication_year, COUNT(distinct p.publication_id) as student_publications
        from Publication p
        join Authorship a on p.publication_id = a.publication_id
        join Student s on a.member_id = s.member_id
        group by p.publication_year order by student_publications desc limit 3
    """)

    return render_template("results.html", title="Three Most Productive Student Publication Years", rows=rows)


if __name__ == "__main__":
    app.run(port=8000, debug=True)