import tkinter as tk
from tkinter import ttk, messagebox
from gpa_courses import (
    Course, Semester, Year,
    cumulative_gpa, cumulative_hours, semester_hours, stem_gpa, upper_division_gpa, year_hours
)

# ------------------------------
# DATA STRUCTURES
# ------------------------------
school = {}      # all years
current_year = None
current_sem = None
undo_stack = []     # stack of last-added courses

# ------------------------------
# CALLBACKS
# ------------------------------
def create_year():
    global current_year

    year_name = entry_year.get().strip()
    if not year_name:
        messagebox.showerror("Error", "Enter a valid year name.")
        return

    if year_name in school:
        messagebox.showerror("Error", "Year already exists.")
        return

    school[year_name] = Year(year_name)
    current_year = school[year_name]

    # refresh dropdown
    dropdown_year['values'] = list(school.keys())
    entry_year.delete(0, tk.END)



def select_year(event):
    global current_year, current_sem

    year_name = year_var.get()
    current_year = school[year_name]

    # update semester dropdown
    sem_list = list(current_year.semesters.keys())
    dropdown_sem['values'] = sem_list

    # clear course table
    current_sem = None
    clear_course_table()


def create_semester():
    global current_sem

    if current_year is None:
        messagebox.showerror("Error", "Select a year first.")
        return

    sem_name = entry_sem.get().strip()
    if not sem_name:
        messagebox.showerror("Error", "Enter a valid semester name.")
        return

    if sem_name in current_year.semesters:
        messagebox.showerror("Error", "Semester already exists in this year.")
        return

    new_sem = Semester(sem_name)
    current_year.add_semester(new_sem)

    # refresh semester dropdown
    dropdown_sem['values'] = list(current_year.semesters.keys())
    entry_sem.delete(0, tk.END)


def select_semester(event):
    global current_sem

    if current_year is None:
        return

    sem_name = sem_var.get()
    current_sem = current_year.semesters[sem_name]

    load_courses_to_table()

    # --- Calculate Semester GPA ---
    sem_gpa = current_sem.gpa()
    label_sem_gpa.config(text=f"Semester GPA: {sem_gpa:.3f}")

    # --- Calculate Year GPA ---
    yr_gpa = current_year.year_gpa()
    label_year_gpa.config(text=f"Year GPA: {yr_gpa:.3f}")

    # --- Calculate Semester Hours ---
    sh = semester_hours(current_sem)
    label_sem_hours.config(text=f"Semester Hours: {sh}")

    # --- Calculate Year Hours ---
    yh = year_hours(current_year)
    label_year_hours.config(text=f"Year Hours: {yh}")

    # --- Calculate Cumulative Hours ---
    ch = cumulative_hours(school)
    label_cum_hours.config(text=f"Cumulative Hours: {ch}")


def add_course():
    if current_sem is None:
        messagebox.showerror("Error", "Select a semester first.")
        return

    name = entry_course.get().strip()
    grade = entry_grade.get().strip().upper()

    if not name or not grade:
        messagebox.showerror("Error", "Course and grade required.")
        return

    try:
        c = Course(name, grade)
    except Exception as e:
        messagebox.showerror("Error", f"Invalid course format.\n{e}")
        return

    current_sem.add_course(c)
    undo_stack.append((current_sem, c))
    entry_course.delete(0, tk.END)
    entry_grade.delete(0, tk.END)

    load_courses_to_table()

def delete_course():
    if current_sem is None:
        messagebox.showerror("Error", "Select a semester first.")
        return

    selected = course_table.selection()
    if not selected:
        messagebox.showerror("Error", "Select a course to delete.")
        return

    # get the ID of the selected row
    row_id = selected[0]

    # get course name from the row
    values = course_table.item(row_id, "values")
    course_name = values[0]  # the first column is the full course name string

    # find the course object in the semester
    for c in current_sem.courses:
        if c.name == course_name:
            current_sem.courses.remove(c)
            break

    # remove from GUI
    course_table.delete(row_id)


def edit_course():
    if current_sem is None:
        messagebox.showerror("Error", "Select a semester first.")
        return

    selected = course_table.selection()
    if not selected:
        messagebox.showerror("Error", "Select a course to edit.")
        return

    row_id = selected[0]
    values = course_table.item(row_id, "values")
    course_name = values[0]
    old_grade = values[2]

    # Popup window
    edit_win = tk.Toplevel(root)
    edit_win.title("Edit Course Grade")
    edit_win.geometry("300x150")

    tk.Label(edit_win, text=f"Editing: {course_name}", font=("Arial", 10)).pack(pady=5)

    tk.Label(edit_win, text="New Grade:").pack()
    entry_new_grade = tk.Entry(edit_win)
    entry_new_grade.insert(0, old_grade)
    entry_new_grade.pack(pady=5)

    def apply_edit():
        new_grade = entry_new_grade.get().upper().strip()
        if not new_grade:
            messagebox.showerror("Error", "Grade cannot be empty.")
            return

        # Update the Course object backend
        for c in current_sem.courses:
            if c.name == course_name and c.grade == old_grade:
                c.grade = new_grade
                break

        # Update the table visually
        course_table.item(row_id, values=(course_name, values[1], new_grade))

        edit_win.destroy()

        # Optionally recalc GPA automatically:
        calculate_gpas()
        # And update semester/year metrics if semester selected:
        if current_sem is not None:
            sem_gpa = current_sem.gpa()
            label_sem_gpa.config(text=f"Semester GPA: {sem_gpa:.4f}")

            yr_gpa = current_year.year_gpa()
            label_year_gpa.config(text=f"Year GPA: {yr_gpa:.4f}")

    tk.Button(edit_win, text="Save", command=apply_edit).pack(pady=10)

def undo_last():
    if not undo_stack:
        messagebox.showinfo("Undo", "Nothing to undo.")
        return

    sem, course = undo_stack.pop()
    if course in sem.courses:
        sem.courses.remove(course)

    # Update the table if this is the current semester
    if sem is current_sem:
        load_courses_to_table()


def clear_course_table():
    for row in course_table.get_children():
        course_table.delete(row)


def load_courses_to_table():
    clear_course_table()

    if current_sem is None:
        return

    for c in current_sem.get_courses():
        course_table.insert("", tk.END,
                            values=(c.name, c.hours, c.grade))


def calculate_gpas():
    if not school:
        return

    cum = cumulative_gpa(school)
    stem = stem_gpa(school)
    upper = upper_division_gpa(school)
    ch = cumulative_hours(school)

    label_cum.config(text=f"Cumulative GPA: {cum:.4f}")
    label_stem.config(text=f"STEM GPA: {stem:.4f}")
    label_upper.config(text=f"Upper Division GPA: {upper:.4f}")
    label_cum_hours.config(text=f"Cumulative Hours: {ch}")



# ------------------------------
# GUI SETUP
# ------------------------------

root = tk.Tk()
root.title("UT Austin GPA Calculator")
root.geometry("900x600")

# ---------------- YEAR FRAME ----------------
frame_year = tk.LabelFrame(root, text="Years", padx=10, pady=10)
frame_year.pack(side=tk.LEFT, fill=tk.Y)

tk.Label(frame_year, text="Add Year:").pack()
entry_year = tk.Entry(frame_year)
entry_year.pack(pady=3)

tk.Button(frame_year, text="Add Year", command=create_year).pack(pady=5)

tk.Label(frame_year, text="Select Year:").pack(pady=5)
year_var = tk.StringVar()
dropdown_year = ttk.Combobox(frame_year, textvariable=year_var, state="readonly")
dropdown_year.pack(pady=3)

dropdown_year.bind("<<ComboboxSelected>>", select_year)

# ---------------- SEMESTER FRAME ----------------
frame_sem = tk.LabelFrame(root, text="Semesters", padx=10, pady=10)
frame_sem.pack(side=tk.LEFT, fill=tk.Y)

tk.Label(frame_sem, text="Add Semester:").pack()
entry_sem = tk.Entry(frame_sem)
entry_sem.pack(pady=3)

tk.Button(frame_sem, text="Add Semester", command=create_semester).pack(pady=5)

tk.Label(frame_sem, text="Select Semester:").pack(pady=5)
sem_var = tk.StringVar()
dropdown_sem = ttk.Combobox(frame_sem, textvariable=sem_var, state="readonly")
dropdown_sem.pack(pady=3)

dropdown_sem.bind("<<ComboboxSelected>>", select_semester)

# ---------------- COURSE FRAME ----------------
frame_course = tk.LabelFrame(root, text="Add Course", padx=10, pady=10)
frame_course.pack(side=tk.TOP, fill=tk.X, padx=10)

tk.Label(frame_course, text="Course (e.g., BIO 311C)").grid(row=0, column=0)
entry_course = tk.Entry(frame_course, width=30)
entry_course.grid(row=0, column=1)

tk.Label(frame_course, text="Grade").grid(row=0, column=2)
entry_grade = tk.Entry(frame_course, width=10)
entry_grade.grid(row=0, column=3)

tk.Button(frame_course, text="Add Course", command=add_course).grid(row=0, column=4, padx=5)
root.bind('<Return>', lambda event: add_course())

# ---------------- COURSE TABLE ----------------
columns = ("Name", "Credit Hours", "Grade")
course_table = ttk.Treeview(root, columns=columns, show="headings", height=12)

course_table.heading("Name", text="Course")
course_table.heading("Credit Hours", text="Credit Hours")
course_table.heading("Grade", text="Grade")

course_table.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

button_frame = tk.Frame(root)
button_frame.pack(pady=5)

btn_edit = tk.Button(button_frame, text="Edit Course Grade", command=edit_course)
btn_edit.pack(side=tk.LEFT, padx=10)

btn_delete = tk.Button(button_frame, text="Delete Selected Course", command=delete_course)
btn_delete.pack(side=tk.LEFT, padx=10)

btn_undo = tk.Button(button_frame, text="Undo Last Course", command=undo_last)
btn_undo.pack(side=tk.LEFT, padx=10)

btn_calc = tk.Button(button_frame, text="Calculate GPAs", command=calculate_gpas)
btn_calc.pack(side=tk.LEFT, padx=10)

# ---------------- GPA OUTPUT ----------------
gpa_frame = tk.Frame(root)
gpa_frame.pack(fill=tk.X, pady=10)

# LEFT COLUMN
gpa_left = tk.Frame(gpa_frame)
gpa_left.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=20)

label_sem_hours = tk.Label(gpa_left, text="Semester Hours: ---", font=("Arial", 12))
label_sem_hours.pack(anchor="w")

label_year_hours = tk.Label(gpa_left, text="Year Hours: ---", font=("Arial", 12))
label_year_hours.pack(anchor="w")

label_cum_hours = tk.Label(gpa_left, text="Cumulative Hours: ---", font=("Arial", 12))
label_cum_hours.pack(anchor="w")

label_sem_gpa = tk.Label(gpa_left, text="Semester GPA: ---", font=("Arial", 12))
label_sem_gpa.pack(anchor="w")

# RIGHT COLUMN
gpa_right = tk.Frame(gpa_frame)
gpa_right.pack(side=tk.RIGHT, expand=True, fill=tk.X, padx=20)

label_year_gpa = tk.Label(gpa_right, text="Year GPA: ---", font=("Arial", 12))
label_year_gpa.pack(anchor="e")

label_cum = tk.Label(gpa_right, text="Cumulative GPA: ---", font=("Arial", 12))
label_cum.pack(anchor="e")

label_stem = tk.Label(gpa_right, text="STEM GPA: ---", font=("Arial", 12))
label_stem.pack(anchor="e")

label_upper = tk.Label(gpa_right, text="Upper Division GPA: ---", font=("Arial", 12))
label_upper.pack(anchor="e")

root.mainloop()
