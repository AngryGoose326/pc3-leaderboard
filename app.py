import datetime
import os

import pandas as pd
import streamlit as st

# ── Config ──────────────────────────────────────────────────────────────────
DATA_FILE = "laptimes.csv"

# ── Helpers ─────────────────────────────────────────────────────────────────
def load_data():
    if not os.path.exists(DATA_FILE):
        return pd.DataFrame(
            columns=[
                "car",
                "class",
                "circuit",
                "lap_time",
                "lap_time_ms",
                "date_set",
                "notes",
            ]
        )

    df = pd.read_csv(DATA_FILE)
    df = df.sort_values("lap_time_ms").reset_index(drop=True)
    return df


def ms_to_laptime(ms):
    minutes = ms // 60000
    seconds = (ms % 60000) / 1000
    return f"{int(minutes)}:{seconds:06.3f}"


def laptime_to_ms(lap_time_str):
    parts = lap_time_str.strip().split(":")
    if len(parts) != 2:
        raise ValueError("Invalid lap time format")

    minutes = int(parts[0])
    seconds = float(parts[1])
    if seconds < 0 or seconds >= 60:
        raise ValueError("Invalid seconds value")

    return int(minutes * 60000 + seconds * 1000)


def ms_to_delta(ms, leader_ms):
    diff = ms - leader_ms
    if diff == 0:
        return "—"

    minutes = diff // 60000
    seconds = (diff % 60000) / 1000
    if minutes > 0:
        return f"+{int(minutes)}:{seconds:06.3f}"
    return f"+{seconds:.3f}"


def save_entry(car, car_class, circuit, lap_time, lap_time_ms, date_set, notes):
    new_row = pd.DataFrame(
        [
            {
                "car": car,
                "class": car_class,
                "circuit": circuit,
                "lap_time": lap_time,
                "lap_time_ms": lap_time_ms,
                "date_set": date_set,
                "notes": notes,
            }
        ]
    )

    df = load_data()
    df = pd.concat([df, new_row], ignore_index=True)
    df = df.sort_values("lap_time_ms").reset_index(drop=True)
    df.to_csv(DATA_FILE, index=False)


# ── App ──────────────────────────────────────────────────────────────────────
st.set_page_config(page_title="PC3 Leaderboard", layout="wide")
st.title("🏁 Project CARS 3 — Leaderboard")

df = load_data()

# ── Filters ──────────────────────────────────────────────────────────────────
col1, col2 = st.columns(2)
with col1:
    circuits = ["All"] + sorted(df["circuit"].unique().tolist())
    selected_circuit = st.selectbox("Circuit", circuits)
with col2:
    classes = ["All"] + sorted(df["class"].unique().tolist())
    selected_class = st.selectbox("Class", classes)

filtered = df.copy()
if selected_circuit != "All":
    filtered = filtered[filtered["circuit"] == selected_circuit]
if selected_class != "All":
    filtered = filtered[filtered["class"] == selected_class]

filtered = filtered.sort_values("lap_time_ms").reset_index(drop=True)

# ── Leaderboard Table ─────────────────────────────────────────────────────────
st.subheader("Leaderboard")

if filtered.empty:
    st.info("No results for the selected filters.")
else:
    leader_ms = filtered["lap_time_ms"].iloc[0]
    display = pd.DataFrame(
        {
            "Pos": range(1, len(filtered) + 1),
            "Car": filtered["car"].values,
            "Class": filtered["class"].values,
            "Circuit": filtered["circuit"].values,
            "Lap Time": filtered["lap_time"].values,
            "Delta": [ms_to_delta(ms, leader_ms) for ms in filtered["lap_time_ms"].values],
            "Date": filtered["date_set"].values,
            "Notes": filtered["notes"].fillna("").values,
        }
    )
    st.dataframe(display, use_container_width=True, hide_index=True)

# ── Add New Lap Time ─────────────────────────────────────────────────────────
with st.expander("Add New Lap Time"):
    with st.form("new_lap_time_form"):
        car = st.text_input("Car")
        car_class = st.text_input("Class")
        circuit = st.text_input("Circuit")
        lap_time = st.text_input("Lap Time (M:SS.sss)", help="Example: 1:35.789")
        date_set = st.date_input("Date Set", datetime.date.today())
        notes = st.text_area("Notes")
        submitted = st.form_submit_button("Add Lap Time")

    if submitted:
        if not car.strip() or not car_class.strip() or not circuit.strip() or not lap_time.strip():
            st.error("Please fill in Car, Class, Circuit, and Lap Time.")
        else:
            try:
                lap_time_ms = laptime_to_ms(lap_time)
                save_entry(
                    car.strip(),
                    car_class.strip(),
                    circuit.strip(),
                    lap_time.strip(),
                    lap_time_ms,
                    date_set.strftime("%Y-%m-%d"),
                    notes.strip(),
                )
                st.success("Lap time added successfully.")
                st.experimental_rerun()
            except ValueError:
                st.error("Lap time must be in M:SS.sss format, for example 1:35.789.")
