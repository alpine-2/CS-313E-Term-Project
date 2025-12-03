import tkinter as tk
from tkinter import ttk, messagebox
from collections import defaultdict, deque 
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
    label_sem_gpa.config(text=f"Semester GPA: {sem_gpa:.4f}")

    # --- Calculate Year GPA ---
    yr_gpa = current_year.year_gpa()
    label_year_gpa.config(text=f"Year GPA: {yr_gpa:.4f}")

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
root.title("UT Austin GPA Calculator & Course Planner")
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

btn_open_planner = tk.Button(button_frame, text="Open Course Planner",
                             command=lambda: CoursePlannerWindow(root))
btn_open_planner.pack(side=tk.LEFT, padx=10)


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

class CoursePlannerWindow(tk.Toplevel):
    def __init__(self, master):
        super().__init__(master)
        self.title("Course Planner")
        self.geometry("800x520")

        # Planner Data
        self.courses = {}   # planned future courses: course_name -> hours
        self.prereqs = {}   # course_name -> [prereq, ...]   (AND)
        self.coreqs = {}    # course_name -> [coreq, ...]    (AND, metadata only)

        # Gather already-completed courses from GPA tracker
        self.taken = set()
        for yr in school.values():
            for sem in yr.semesters.values():
                for c in sem.courses:
                    self.taken.add(c.name.upper())

        self.build_ui()
        self.refresh_course_list()
        self.refresh_taken_box()

    # -------------------------------------------------------------------------
    # BUILD UI
    # -------------------------------------------------------------------------
    def build_ui(self):
        # LEFT: planned future courses + controls
        left = tk.Frame(self)
        left.pack(side=tk.LEFT, fill=tk.Y, padx=10, pady=10)

        tk.Label(left, text="Planned FUTURE Courses:", font=("Arial", 12, "bold")).pack()

        self.course_list = tk.Listbox(left, width=35, height=18)
        self.course_list.pack(pady=5)

        tk.Button(left, text="Add Planned Course", command=self.add_course_popup).pack(pady=3)
        tk.Button(left, text="Delete Planned Course", command=self.delete_course).pack(pady=3)
        tk.Button(left, text="Manage Prereqs/Coreqs", command=self.edit_reqs_popup).pack(pady=3)

        # RIGHT: taken courses, topo/semesters, send to main
        right = tk.Frame(self)
        right.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Top: already-taken list
        taken_frame = tk.LabelFrame(right, text="Already TAKEN (from GPA schedule)", padx=5, pady=5)
        taken_frame.pack(fill=tk.X)

        self.taken_box = tk.Text(taken_frame, height=5, width=40, wrap="word")
        self.taken_box.pack(fill=tk.X)

        # Middle: actions
        tk.Button(right, text="Topological Order (Future Only)",
                  command=self.topo_sort).pack(fill=tk.X, pady=4)

        tk.Button(right, text="Generate ≤17 Hour Semesters",
                  command=self.semester_sort).pack(fill=tk.X, pady=4)

        tk.Button(right, text="Send Selected Planned Course → Main Schedule",
                  command=self.send_to_main).pack(fill=tk.X, pady=10)

        # Bottom: output
        self.output = tk.Text(right, wrap="word")
        self.output.pack(fill=tk.BOTH, expand=True)

    # -------------------------------------------------------------------------
    # TAKEN BOX
    # -------------------------------------------------------------------------
    def refresh_taken_box(self):
        """Show all courses already taken in the main GPA schedule."""
        self.taken_box.delete("1.0", tk.END)
        if not self.taken:
            self.taken_box.insert("end", "None yet — add courses in the GPA section first.\n")
            return
        self.taken_box.insert("end", "These will automatically satisfy prereqs:\n\n")
        for name in sorted(self.taken):
            self.taken_box.insert("end", f"- {name}\n")

    # -------------------------------------------------------------------------
    # ADD PLANNED COURSE
    # -------------------------------------------------------------------------
    def add_course_popup(self):
        win = tk.Toplevel(self)
        win.title("Add Planned Course")
        win.geometry("360x130")

        tk.Label(win, text="Course Name (e.g., BIO 311C):").pack(anchor="w", padx=8, pady=(8, 2))
        entry_name = tk.Entry(win, width=40)
        entry_name.pack(padx=8)

        def save():
            name = entry_name.get().strip()
            if not name:
                messagebox.showerror("Error", "Course name required.")
                return

            # Use Course class to determine hours (same logic as GPA) :contentReference[oaicite:1]{index=1}
            try:
                temp = Course(name, "CR")   # CR so it doesn't affect GPA
                hrs = temp.hours
            except Exception:
                hrs = 3  # safe fallback

            name = name.upper()
            self.courses[name] = hrs
            self.prereqs.setdefault(name, [])
            self.coreqs.setdefault(name, [])

            win.destroy()
            self.refresh_course_list()

        tk.Button(win, text="Add", command=save).pack(pady=8)

    # -------------------------------------------------------------------------
    # DELETE PLANNED COURSE
    # -------------------------------------------------------------------------
    def delete_course(self):
        sel = self.course_list.curselection()
        if not sel:
            return
        name = self.course_list.get(sel[0])
        if name in self.courses:
            del self.courses[name]
        if name in self.prereqs:
            del self.prereqs[name]
        if name in self.coreqs:
            del self.coreqs[name]
        self.refresh_course_list()

    # -------------------------------------------------------------------------
    # REFRESH LISTBOX
    # -------------------------------------------------------------------------
    def refresh_course_list(self):
        self.course_list.delete(0, tk.END)
        for name in sorted(self.courses.keys()):
            hrs = self.courses[name]
            self.course_list.insert(tk.END, f"{name}")

    # -------------------------------------------------------------------------
    # EDIT PREREQS/COREQS
    # -------------------------------------------------------------------------
    def edit_reqs_popup(self):
        sel = self.course_list.curselection()
        if not sel:
            messagebox.showerror("Error", "Select a planned course first.")
            return

        cname = self.course_list.get(sel[0])

        win = tk.Toplevel(self)
        win.title(f"Requirements for {cname}")
        win.geometry("400x230")

        tk.Label(win, text=f"Prereqs for {cname} (comma separated):").pack(anchor="w", padx=8, pady=(8, 2))
        entry_pr = tk.Entry(win, width=45)
        entry_pr.pack(padx=8)

        tk.Label(win, text=f"Coreqs for {cname} (comma separated):").pack(anchor="w", padx=8, pady=(8, 2))
        entry_co = tk.Entry(win, width=45)
        entry_co.pack(padx=8)

        # prefill if exist
        existing_p = self.prereqs.get(cname, [])
        existing_c = self.coreqs.get(cname, [])
        entry_pr.insert(0, ", ".join(existing_p))
        entry_co.insert(0, ", ".join(existing_c))

        def save():
            pr_text = entry_pr.get().strip()
            co_text = entry_co.get().strip()

            if pr_text:
                reqs = [x.strip().upper() for x in pr_text.split(",") if x.strip()]
            else:
                reqs = []
            if co_text:
                cores = [x.strip().upper() for x in co_text.split(",") if x.strip()]
            else:
                cores = []

            self.prereqs[cname] = reqs
            self.coreqs[cname] = cores
            win.destroy()

        tk.Button(win, text="Save", command=save).pack(pady=10)

    # -------------------------------------------------------------------------
    # TOPOLOGICAL SORT (future-only, but aware of taken prereqs)
    # -------------------------------------------------------------------------
    def topo_sort(self):
        # 1. Collect taken again in case user added more courses after opening planner
        taken = set()
        for yr in school.values():
            for sem in yr.semesters.values():
                for course_obj in sem.courses:
                    taken.add(course_obj.name.upper())

        # 2. Initialize indegree ONLY for planned courses
        indegree = {c: 0 for c in self.courses}
        graph = defaultdict(list)
        missing_prereqs = set()

        # 3. Build graph respecting taken courses
        for course in self.courses:
            for pre in self.prereqs.get(course, []):
                pre = pre.upper()
                if pre in taken:
                    continue  # prereq already satisfied by taken course
                if pre in self.courses:
                    graph[pre].append(course)
                    indegree[course] += 1
                else:
                    missing_prereqs.add((course, pre))

        # 4. Topological sort
        ready = deque([c for c in self.courses if indegree[c] == 0])
        order = []

        while ready:
            c = ready.popleft()
            order.append(c)
            for nxt in graph.get(c, []):
                indegree[nxt] -= 1
                if indegree[nxt] == 0:
                    ready.append(nxt)

        # 5. Output
        self.output.delete("1.0", tk.END)

        if missing_prereqs:
            self.output.insert("end", "⚠ Missing prerequisites (not taken & not in planner):\n\n")
            for course, pre in missing_prereqs:
                self.output.insert("end", f"- {course} requires {pre}\n")
            self.output.insert("end", "\n")

        self.output.insert("end", "Topological Order (future courses only):\n\n")
        for c in order:
            hrs = self.courses.get(c, "?")
            prs = self.prereqs.get(c, [])
            self.output.insert("end", f"- {c} ({hrs} hrs), prereqs: {', '.join(prs) if prs else 'none'}\n")

    # -------------------------------------------------------------------------
    # SEMESTER GROUPING (≤17 hours), taken-aware
    # -------------------------------------------------------------------------
    def semester_sort(self):
        # 1) collect taken (completed) courses from main GPA tracker
        taken = set()
        for yr in school.values():
            for sem in yr.semesters.values():
                for course_obj in sem.courses:
                    taken.add(course_obj.name.upper())

        # 2) indegree only for planned nodes
        indegree = {c: 0 for c in self.courses}
        graph = defaultdict(list)
        missing_prereqs = set()

        # 3) build edges: only count prereqs that are planned (ignore taken)
        for course in self.courses:
            for pre in self.prereqs.get(course, []):
                pre = pre.upper()
                if pre in taken:
                    continue       # satisfied already
                if pre in self.courses:
                    graph[pre].append(course)
                    indegree[course] += 1
                else:
                    missing_prereqs.add((course, pre))

        # 4) ready queue = planned courses whose unsatisfied prereqs == 0
        ready = deque([c for c in self.courses if indegree[c] == 0])

        nodes = set(self.courses.keys())
        remaining = set(nodes)
        max_hours = 17
        semesters = []

        while remaining:
            sem_list = []
            sem_hours = 0

            # snapshot of currently ready courses
            snapshot = list(ready)
            for c in snapshot:
                hrs = self.courses.get(c, 3)
                if sem_hours + hrs <= max_hours:
                    sem_list.append(c)
                    sem_hours += hrs
                    try:
                        ready.remove(c)
                    except ValueError:
                        pass

            if not sem_list:
                # nothing fit → force one course in to avoid infinite loop
                if ready:
                    c = ready.popleft()
                    sem_list = [c]
                    sem_hours = self.courses.get(c, 3)
                else:
                    # no ready courses at all → pick some remaining node
                    c = next(iter(remaining))
                    sem_list = [c]
                    sem_hours = self.courses.get(c, 3)

            # mark completed and unlock neighbors
            for c in sem_list:
                if c in remaining:
                    remaining.remove(c)
                for nbr in graph.get(c, []):
                    indegree[nbr] -= 1
                    if indegree[nbr] == 0 and nbr in remaining:
                        ready.append(nbr)

            semesters.append((sem_list, sem_hours))

        # 5) display plan
        self.output.delete("1.0", tk.END)
        if missing_prereqs:
            self.output.insert("end", "⚠ Missing prerequisites (not in planner & not already taken):\n\n")
            for course, pre in missing_prereqs:
                self.output.insert("end", f"- {course} requires {pre}\n")
            self.output.insert("end", "\n")

        self.output.insert("end", "Semester Plan (≤17 hrs):\n\n")
        for i, (sem, hrs) in enumerate(semesters, 1):
            self.output.insert("end", f"Semester {i} — {hrs} hours\n")
            for c in sem:
                prs = self.prereqs.get(c, [])
                cos = self.coreqs.get(c, [])
                self.output.insert(
                    "end",
                    f"   - {c} ({self.courses.get(c, '?')} hrs)  "
                    f"prereqs: {', '.join(prs) if prs else 'none'}; "
                    f"coreqs: {', '.join(cos) if cos else 'none'}\n"
                )
            self.output.insert("end", "\n")

    # -------------------------------------------------------------------------
    # SEND SELECTED PLANNED COURSE TO MAIN SCHEDULE
    # -------------------------------------------------------------------------
    def send_to_main(self):
        sel = self.course_list.curselection()
        if not sel:
            messagebox.showerror("Error", "Select a planned course to send.")
            return

        if current_sem is None:
            messagebox.showerror("Error", "Select a year + semester in main window first.")
            return

        name = self.course_list.get(sel[0])  # plain course name
        hrs = self.courses.get(name, 3)

        # add to main semester using Course logic
        new_course = Course(name, "CR")  # default grade "CR"; user can edit later
        # override hours with planner's if needed
        try:
            new_course.hours = hrs
        except Exception:
            pass

        current_sem.add_course(new_course)
        load_courses_to_table()
        messagebox.showinfo("Success", f"{name} added to current semester.")


root.mainloop()
