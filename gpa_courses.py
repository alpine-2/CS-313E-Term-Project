import numpy as np

GRADE_POINTS = {
    "A": 4.0, "A-": 3.67, "B+": 3.33, 
    "B": 3.0, "B-": 2.67, "C+": 2.33,
    "C": 2.0, "C-": 1.67, "D+": 1.33,
    "D": 1.0, "D-": 0.67, "F": 0.0
}

STEM_DEPARTMENTS = {
    "AI", "ACF", "ARE", "ASE", "AST", "BCH", "BIO", "BME",
    "CE", "CS", "CH", "CHE", "COE", "CSE", "DSC", "EM", "ES", 
    "ECE", "EEB", "EEE", "ENM", "EVE", "EVS", "GE", "GEO", 
    "I", "INB", "INF", "ISP", "KIN", "M", "ME", "MBS", "MFG",
    "MIC", "MLS", "MNS", "MOL", "MSE", "N", "NEU", "NRP", 
    "NTR", "ORI", "PB", "PS", "PBH", "PGE", "PGS", "PHM", "PHY", 
    "RBT", "SCI", "SDS", "SSE", "STA", "STC"
}

# -------------------------
#       COURSE CLASS
# -------------------------
class Course:
    def __init__(self, name, grade):
        self.name = name.upper()

        pieces = self.name.split(" ")
        self.department = pieces[0]

        self.number = pieces[1]
        self.number = "".join(ch for ch in self.number if ch.isdigit())
        self.hours = int(self.number[0])
        self.division = int(int(self.number)%100)

        self.grade = grade.upper()

    def points(self):
        """Return the grade points for this course (credit-weighted)."""
        return self.hours * GRADE_POINTS.get(self.grade, 0.0)
    
    def is_stem(self):
        return self.department in STEM_DEPARTMENTS
    
    def is_upper_division(self):
        return self.division >= 20 and self.division < 80
    
    def to_string(self):
        return self.name


# -------------------------
#       SEMESTER CLASS
# -------------------------
class Semester:
    def __init__(self, semester_name):
        self.name = semester_name
        self.courses = []

    def add_course(self, course):
        self.courses.append(course)

    def get_courses(self):
        return self.courses

    def gpa(self):
        if not self.courses:
            return 0.0
        
        credits = np.array([c.hours for c in self.courses])
        points = np.array([c.points() for c in self.courses])

        return points.sum() / credits.sum()

# -------------------------
#         YEAR CLASS
# -------------------------
class Year:
    def __init__(self, year_name):
        self.name = year_name
        self.semesters = {}

    def add_semester(self, semester):
        self.semesters[semester.name] = semester

    def year_gpa(self):
        all_courses = []
        for sem in self.semesters.values():
            all_courses.extend(sem.courses)

        if not all_courses:
            return 0.0

        credits = np.array([c.hours for c in all_courses])
        points = np.array([c.points() for c in all_courses])

        return points.sum() / credits.sum()


# -------------------------
#     MAIN GPA SYSTEM
# -------------------------
def cumulative_gpa(years):
    all_courses = []
    for year in years.values():
        for sem in year.semesters.values():
            all_courses.extend(sem.courses)

    if not all_courses:
        return 0.0

    credits = np.array([c.hours for c in all_courses])
    points = np.array([c.points() for c in all_courses])

    return points.sum() / credits.sum()

def stem_gpa(years):
    all_stem = []

    for year in years.values():
        for sem in year.semesters.values():
            for course in sem.courses:
                if course.is_stem():
                    all_stem.append(course)

    if not all_stem:
        return 0.0

    credits = np.array([c.hours for c in all_stem])
    points  = np.array([c.points()  for c in all_stem])

    return points.sum() / credits.sum()

def upper_division_gpa(years):
    all_upper = []

    for year in years.values():
        for sem in year.semesters.values():
            for course in sem.courses:
                if course.is_upper_division():
                    all_upper.append(course)

    if not all_upper:
        return 0.0

    credits = np.array([c.hours for c in all_upper])
    points  = np.array([c.points()  for c in all_upper])

    return points.sum() / credits.sum()

def semester_hours(sem: Semester):
    return sum(c.hours for c in sem.courses)

def year_hours(year: Year):
    total = 0
    for sem in year.semesters.values():
        total += sum(c.hours for c in sem.courses)
    return total

def cumulative_hours(years):
    total = 0
    for year in years.values():
        for sem in year.semesters.values():
            total += sum(c.hours for c in sem.courses)
    return total

# -------------------------
#            MAIN
# -------------------------
def main():
    school = {}

    print("=== GPA Calculator with Classes, Years, Semesters ===")

    while True:
        year_name = input("\nEnter year (Freshman, 2024, etc.) or 'quit': ")
        if year_name.lower() == "quit":
            break

        year = Year(year_name)
        school[year_name] = year

        while True:
            sem_name = input(f"  Enter semester for {year_name} (Fall, Spring, Summer) or 'done': ")
            if sem_name.lower() == "done":
                break

            sem = Semester(sem_name)
            year.add_semester(sem)

            print(f"\n  --- Add courses for {year_name} {sem_name} ---")

            while True:
                name = input("    Course name (or 'done'): ")
                if name.lower() == "done":
                    break

                grade = input("      Letter grade: ")

                sem.add_course(Course(name, grade))

    print("\n=========== GPA RESULTS ===========\n")

    for year in school.values():
        print(f"\nYEAR: {year.name}")
        for sem in year.semesters.values():
            courses = sem.get_courses()
            for course in courses:
                print(f"  {course.to_string()}")
            print(f"  {sem.name} GPA: {sem.gpa():.4f}\n")

        print(f"  >>> Year GPA: {year.year_gpa():.4f}")

    print("\n--------------------------------------")
    print(f"CUMULATIVE GPA: {cumulative_gpa(school):.4f}")
    print(f"CUMULATIVE UPPER DIVISION GPA: {upper_division_gpa(school):.4f}")
    print(f"CUMULATIVE STEM GPA: {stem_gpa(school):.4f}")
    print("--------------------------------------")


if __name__ == "__main__":
    main()
