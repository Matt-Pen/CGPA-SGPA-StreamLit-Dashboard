import math
import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt

st.set_page_config(page_title="SGPA Dashboard", layout="wide")

st.title("Trimester Performance and SGPA / CGPA Dashboard")
st.write("This dashboard shows my Trimester 1 results, what Trimester 2 still needs "
         "and how the overall CGPA is expected to look.")

GP = {"O": 4.0, "A+": 3.6, "A": 3.2, "B+": 2.8, "B": 2.4, "C": 2.0, "P": 1.6, "F": 0.0}
SHORT = {"Computer Organization & Design": "COD", "Advanced Database Technologies": "ADT",
         "Problem Solving using C": "C Prog", "Full Stack Development": "Full Stack",
         "Maths for Computer Applications": "Maths", "Holistic Education": "Holistic",
         "Industry & Scientific Communication": "ISC", "Applied Statistics": "Stats",
         "Data Structures and Algorithms": "DSA", "Operating System": "OS",
         "Python Programming": "Python", "Software Engineering": "SW Eng",
         "Research Methodology": "Research"}
GRADE_OF_CUT = {40: "P", 45: "C", 50: "B", 55: "B+", 60: "A", 70: "A+", 80: "O"}
clr = ["teal", "orange", "green", "red", "purple", "brown", "blue"]


def grade_of(p):
    # grade from total percentage
    if p >= 80: return "O"
    if p >= 70: return "A+"
    if p >= 60: return "A"
    if p >= 55: return "B+"
    if p >= 50: return "B"
    if p >= 45: return "C"
    if p >= 40: return "P"
    return "F"


def att_marks(a):
    # attendance marks from attendance percentage
    if a >= 95: return 5
    if a >= 90: return 4
    if a >= 85: return 3
    if a >= 80: return 2
    if a >= 76: return 1
    return 0


def status_of(n):
    # status word from ESE needed (% of ESE maximum)
    if n <= 85: return "On track"
    if n <= 100: return "Stretch"
    return "Out of reach"


def add_marks(df):
    # 1-credit courses are 25 + 25, so every weight is halved
    scale = df["credits"].apply(lambda c: 0.5 if c == 1 else 1)
    # CIA = cia1/20*10 + cia2/50*25 + cia3/20*10 + attendance marks
    df["CIA"] = (df["cia1_obt"] / df["cia1_max"] * 10 + df["cia2_obt"] / df["cia2_max"] * 25
                 + df["cia3_obt"] / df["cia3_max"] * 10 + df["cia4_obt"]) * scale
    df["ese_max"] = 50 * scale
    df["total_max"] = 100 * scale
    # ESE = ese_raw / ese_raw_max * ese_max
    df["ESE"] = df["ese_raw_obt"] / df["ese_raw_max"] * df["ese_max"]
    df["Total"] = df["CIA"] + df["ESE"]
    df["Percent"] = df["Total"] / df["total_max"] * 100
    df["Grade"] = df["Percent"].apply(grade_of)
    df["Point"] = df["Grade"].map(GP)
    return df


def ese_needed(df, cut):
    # ESE marks (out of the paper) for a total of cut% = max(cut% of course total - CIA, 40% of ESE weight), scaled to the paper
    need = (cut / 100 * df["total_max"] - df["CIA"]).clip(lower=0.4 * df["ese_max"])
    return need / df["ese_max"] * df["ese_raw_max"]


def sgpa_of(df):
    # SGPA = sum(grade point x credits) / graded credits (additional courses are left out)
    g = df[df["category"] != "additional"]
    return (g["Point"] * g["credits"]).sum() / g["credits"].sum()


def bar_chart(names, values, colors, title, ylabel, line=None, line_label=""):
    # simple bar chart with value labels and an optional dashed target line
    fig, ax = plt.subplots(figsize=(5, 3.5))
    bars = ax.bar(names, values, color=colors)
    ax.bar_label(bars, fmt="%.1f")
    if line is not None:
        ax.axhline(line, color="red", linestyle="--", label=line_label)
        ax.legend()
    ax.set_title(title)
    ax.set_xlabel("Course")
    ax.set_ylabel(ylabel)
    plt.xticks(rotation=45)
    fig.tight_layout()
    return fig


# ---------- data ----------
t1 = pd.read_csv("data/t1.csv")
t2 = pd.read_csv("data/t2.csv")
t1["Short"] = t1["course_name"].map(SHORT)
t2["Short"] = t2["course_name"].map(SHORT)
t1["Color"] = clr[:len(t1)]
t2["Color"] = clr[:len(t2)]

# ---------- sidebar ----------
st.sidebar.header("Settings")
target = st.sidebar.slider("Target CGPA", 3.0, 4.0, 3.85, 0.05)
att = st.sidebar.slider("Expected attendance in T2 (%)", 60, 100, 90)
exp_ese = st.sidebar.slider("Expected ESE score (% of paper)", 40, 100, 80)
st.sidebar.write("The expected ESE score only changes the projected SGPA and CGPA. "
                 "The marks-needed table does not use it.")

# CIA 1 and CIA 2 as percentages
t2["CIA 1 %"] = t2["cia1_obt"] / t2["cia1_max"] * 100
t2["CIA 2 %"] = t2["cia2_obt"] / t2["cia2_max"] * 100

# pending T2 parts: attendance marks from the slider, ESE from the expected score (CIA 3 is assumed in the CSV)
t2["cia4_obt"] = att_marks(att)
t2["ese_raw_obt"] = exp_ese / 100 * t2["ese_raw_max"]

t1 = add_marks(t1)
t2 = add_marks(t2)

s1 = sgpa_of(t1)
s2 = sgpa_of(t2)
c1 = t1[t1["category"] != "additional"]["credits"].sum()
c2 = t2[t2["category"] != "additional"]["credits"].sum()
# required T2 SGPA = (target x (T1 credits + T2 credits) - T1 SGPA x T1 credits) / T2 credits
req = (target * (c1 + c2) - s1 * c1) / c2
# CGPA = sum(SGPA x credits) / sum(credits)
cgpa = (s1 * c1 + s2 * c2) / (c1 + c2)

# lowest grade cutoff whose grade point reaches the required SGPA
cutoff = 80
for cut, gp in [(40, 1.6), (45, 2.0), (50, 2.4), (55, 2.8), (60, 3.2), (70, 3.6)]:
    if gp >= req:
        cutoff = cut
        break

t2["Need target"] = ese_needed(t2, cutoff)
t2["Need A+"] = ese_needed(t2, 70)
# status uses ESE needed as a % of the paper
t2["ESE needed"] = t2["Need target"] / t2["ese_raw_max"] * 100
t2["Status"] = t2["ESE needed"].apply(status_of)

# grade points that can be given up: every credit moved from O to A+ costs 0.4
spare = int((4.0 - req) * c2 / 0.4 + 0.000001)

# +0.000001 so that 3.775 is shown as 3.78
show = lambda x: round(x + 0.000001, 2)

# ---------- summary ----------
st.subheader("Summary")
m1, m2, m3, m4 = st.columns(4)
m1.metric("T1 SGPA", show(s1), round(show(s1) - target, 2), help="Trimester 1 SGPA and its gap to the target.")
m2.metric("Required T2 SGPA", show(req), help="SGPA needed in Trimester 2 to reach the target CGPA.")
m3.metric("Projected T2 SGPA", show(s2), round(show(s2) - show(req), 2), help="Trimester 2 SGPA if you score the expected ESE percentage.")
m4.metric("Projected CGPA", show(cgpa), round(show(cgpa) - target, 2), help="CGPA after both trimesters.")

tab1, tab2, tab3 = st.tabs(["Trimester 1", "Trimester 2", "Overall CGPA"])

# ---------- tab 1 ----------
with tab1:
    st.subheader("Trimester 1 Results")
    best = t1.loc[t1["Percent"].idxmax()]
    low = t1.loc[t1["Percent"].idxmin()]
    st.write(f"Best course: {best['Short']} ({best['Percent']:.1f}%). "
             f"Lowest course: {low['Short']} ({low['Percent']:.1f}%). "
             f"Courses with grade O: {(t1['Grade'] == 'O').sum()} of {len(t1)}.")

    col1, col2 = st.columns(2)
    with col1:
        st.pyplot(bar_chart(t1["Short"], t1["Percent"], t1["Color"], "Total Percentage per Course",
                            "Total (%)", 80, "O grade (80%)"))
    with col2:
        tbl = t1[["Short", "credits", "Total", "total_max", "Percent", "Grade"]].round(2)
        tbl.columns = ["Course", "Credits", "Marks", "Out of", "Percent", "Grade"]
        st.table(tbl)

    st.subheader("Marks Breakdown")
    p1, p2 = st.columns(2)
    with p1:
        fig, ax = plt.subplots(figsize=(5, 3.5))
        cia_share = t1["CIA"] / t1["total_max"] * 100
        ese_share = t1["ESE"] / t1["total_max"] * 100
        ax.bar(t1["Short"], cia_share, color="skyblue", label="CIA + attendance")
        ax.bar(t1["Short"], ese_share, bottom=cia_share, color="orange", label="ESE")
        ax.set_title("CIA and ESE Share of Total")
        ax.set_xlabel("Course")
        ax.set_ylabel("Share of course total (%)")
        ax.legend()
        plt.xticks(rotation=45)
        fig.tight_layout()
        st.pyplot(fig)
    with p2:
        fig, ax = plt.subplots(figsize=(4, 3.5))
        ax.pie(t1["credits"], labels=t1["Short"], autopct="%1.1f%%", colors=t1["Color"])
        ax.set_title("Credit Share of Each Course")
        st.pyplot(fig)
    st.caption("Additional courses (ISC) are shown here but are not counted in the SGPA.")

# ---------- tab 2 ----------
with tab2:
    st.subheader("Trimester 2: Marks You Need in the End Sem")
    paper = int(t2["ese_raw_max"].iloc[0])
    n_on = (t2["Status"] == "On track").sum()
    hard = t2.loc[t2["Need target"].idxmax()]
    st.write(f"Target grade in every course: {GRADE_OF_CUT[cutoff]} (total of {cutoff}% or more). "
             f"{n_on} of {len(t2)} courses are On track. "
             f"Hardest course: {hard['Short']}, which needs {hard['Need target']:.1f} out of {paper}.")
    if req > 4:
        st.error("This target CGPA is not reachable, even with grade O in every course.")
    elif cutoff == 80:
        st.info(f"Grade O in every course gives a T2 SGPA of 4.0. You can drop to A+ in courses worth up to "
                f"{spare} credits in total and still reach the target CGPA.")

    plan = pd.DataFrame({"Course": t2["Short"], "Credits": t2["credits"],
                         "CIA marks": t2["CIA"].round(2).astype(str) + " / " + (50 * t2["total_max"] / 100).astype(str),
                         f"Exact marks needed (out of {paper})": t2["Need target"].round(2),
                         f"Aim for (out of {paper})": t2["Need target"].apply(math.ceil),
                         f"Needed for A+ (out of {paper})": t2["Need A+"].apply(math.ceil),
                         "Status": t2["Status"]})
    st.table(plan)
    st.caption(f"CIA marks include CIA 1 to CIA 3 and {att_marks(att)} attendance marks. "
               "Aim for = exact marks rounded up to a whole mark. Needed for A+ is the fallback if O slips. "
               "Status: On track = marks needed are at most 85% of the paper. "
               "Stretch = more than 85% and at most 100%. Out of reach = more than 100%.")

    col1, col2 = st.columns(2)
    with col1:
        cia_pct = t2["CIA"] / (50 * t2["total_max"] / 100) * 100
        st.pyplot(bar_chart(t2["Short"], cia_pct, "skyblue", "CIA Marks Before the End Sem",
                            "CIA marks earned (% of CIA maximum)"))
        st.caption("Includes CIA 1, CIA 2, the assumed CIA 3 and attendance marks.")
    with col2:
        scol = t2["Status"].map({"On track": "green", "Stretch": "orange", "Out of reach": "red"})
        st.pyplot(bar_chart(t2["Short"], t2["Need target"], scol, "End Sem Marks Needed per Course",
                            f"Marks needed (out of {paper})", 0.85 * paper, f"Stretch above {0.85 * paper:.1f}"))
        st.caption("Green = On track, orange = Stretch, red = Out of reach. A taller bar means a harder paper.")

    q1, q2 = st.columns(2)
    with q1:
        fig, ax = plt.subplots(figsize=(5, 3.5))
        for i in range(len(t2)):
            ax.scatter(t2["CIA 1 %"][i], t2["CIA 2 %"][i], color=t2["Color"][i], label=t2["Short"][i])
        ax.plot([60, 100], [60, 100], color="gray", linestyle="--")
        ax.set_title("CIA 1 vs CIA 2")
        ax.set_xlabel("CIA 1 (%)")
        ax.set_ylabel("CIA 2 (%)")
        ax.legend(fontsize=7)
        st.pyplot(fig)
        st.caption("Dots above the dashed line improved from CIA 1 to CIA 2.")
    with q2:
        fig, ax = plt.subplots(figsize=(4, 3.5))
        ax.pie(t2["credits"], labels=t2["Short"], autopct="%1.1f%%", colors=t2["Color"])
        ax.set_title("Credit Share of Each Course")
        st.pyplot(fig)

    with st.expander("Attendance and Pass Rules"):
        st.write(f"Expected attendance: {att}% gives {att_marks(att)} attendance marks out of 5.")
        st.write("Attendance marks: 95-100% = 5, 90-94% = 4, 85-89% = 3, 80-84% = 2, 76-79% = 1.")
        if att >= 85:
            st.success("Attendance is enough for the MSE (75% per course) and the ESE (85% overall).")
        elif att >= 75:
            st.warning("Attendance is enough for the MSE but below the 85% needed for the ESE.")
        else:
            st.error("Attendance is below 75%, so the MSE cannot be written.")
        st.write("Pass rules: ESE at least 40%, course total at least 40%, semester at least 50%.")

# ---------- tab 3 ----------
with tab3:
    st.subheader("Overall CGPA")
    st.write(f"Required T2 SGPA for a CGPA of {target:.2f} is {show(req):.2f}. "
             f"With the expected ESE score the projected CGPA is {show(cgpa):.2f}.")

    col1, col2 = st.columns(2)
    with col1:
        fig, ax = plt.subplots(figsize=(5, 3.5))
        xs = ["Trimester 1", "Trimester 2 (projected)"]
        ax.plot(xs, [s1, s2], marker="o", color="green", label="SGPA")
        ax.plot(xs, [s1, cgpa], marker="o", color="teal", label="CGPA")
        ax.axhline(target, color="red", linestyle="--", label="Target")
        ax.set_ylim(2, 4)
        ax.set_title("SGPA and CGPA Trend")
        ax.set_xlabel("Trimester")
        ax.set_ylabel("Grade points (out of 4)")
        ax.legend()
        st.pyplot(fig)
    with col2:
        fig, ax = plt.subplots(figsize=(5, 3.5))
        names = ["T1 SGPA", "Required T2", "Projected T2", "Projected CGPA"]
        vals = [s1, req, s2, cgpa]
        bars = ax.bar(names, vals, color=["teal", "orange", "green", "purple"])
        ax.bar_label(bars, fmt="%.2f")
        ax.axhline(target, color="red", linestyle="--", label="Target")
        ax.set_title("Results against the Target")
        ax.set_xlabel("Measure")
        ax.set_ylabel("Grade points (out of 4)")
        ax.legend()
        plt.xticks(rotation=20)
        st.pyplot(fig)

    summ = pd.DataFrame({"Trimester": ["Trimester 1", "Trimester 2 (projected)"], "Credits": [c1, c2],
                         "SGPA": [show(s1), show(s2)], "CGPA after": [show(s1), show(cgpa)]})
    st.table(summ)
    st.caption("CGPA = sum(SGPA x credits) / sum(credits), using only core and value added credits.")

    with st.expander("View Course Data"):
        st.write("Trimester 1")
        st.dataframe(t1.drop(columns=["Color"]))
        st.write("Trimester 2 (CIA 3 assumed, ESE at the expected score)")
        st.dataframe(t2.drop(columns=["Color"]))