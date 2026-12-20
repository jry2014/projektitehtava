import folium
import numpy as np
import pandas as pd
import streamlit as st
from streamlit_folium import st_folium


st.set_page_config(page_title="Liikuntadatan analyysi", page_icon="🚶", layout="wide")

LOW_CUTOFF_HZ, HIGH_CUTOFF_HZ = 0.5, 3.5
MIN_PEAK_DISTANCE_SECONDS = 0.3
DATA_URL = "https://raw.githubusercontent.com/jry2014/projektitehtava/main/"
acceleration = pd.read_csv(DATA_URL + "Linear%20Acceleration.csv")
location = pd.read_csv(DATA_URL + "Location.csv")


def prepare_acceleration(frame, component, trim_start, trim_end):
    data = frame[["Time (s)", component]].dropna().sort_values("Time (s)")
    data = data.drop_duplicates("Time (s)")
    data = data[
        (data["Time (s)"] >= data["Time (s)"].iloc[0] + trim_start)
        & (data["Time (s)"] <= data["Time (s)"].iloc[-1] - trim_end)
    ]
    source_time = data["Time (s)"].to_numpy()
    rate = 1 / np.median(np.diff(source_time))
    time = np.arange(source_time[0], source_time[-1], 1 / rate)
    signal = np.interp(time, source_time, data[component].to_numpy())
    signal -= signal.mean()
    frequency = np.fft.rfftfreq(len(signal), 1 / rate)
    band = (frequency >= LOW_CUTOFF_HZ) & (frequency <= HIGH_CUTOFF_HZ)
    filtered = np.fft.irfft(np.fft.rfft(signal) * band, n=len(signal))
    return time, signal, filtered, rate


def detect_steps(signal, rate):
    threshold = np.median(signal) + 0.25 * np.std(signal)
    candidates = np.flatnonzero(
        (signal[1:-1] > signal[:-2])
        & (signal[1:-1] >= signal[2:])
        & (signal[1:-1] > threshold)
    ) + 1
    distance = int(MIN_PEAK_DISTANCE_SECONDS * rate)
    selected = []
    for index in candidates[np.argsort(signal[candidates])[::-1]]:
        if all(abs(index - chosen) >= distance for chosen in selected):
            selected.append(int(index))
    return sorted(selected)


def power_spectrum(signal, rate):
    count = len(signal)
    frequency = np.fft.rfftfreq(count, 1 / rate)
    power = np.abs(np.fft.rfft(signal)) ** 2 / (rate * count)
    power[1:-1 if count % 2 == 0 else None] *= 2
    return frequency, power


def haversine(lat1, lon1, lat2, lon2):
    radius = 6_371_000
    lat1, lon1, lat2, lon2 = np.radians([lat1, lon1, lat2, lon2])
    dlat, dlon = lat2 - lat1, lon2 - lon1
    value = np.sin(dlat / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin(dlon / 2) ** 2
    return 2 * radius * np.arcsin(np.sqrt(value))


def prepare_location(frame, trim_start, trim_end):
    data = frame[["Time (s)", "Latitude (°)", "Longitude (°)"]].dropna()
    data = data.sort_values("Time (s)").drop_duplicates("Time (s)")
    data = data[
        (data["Time (s)"] >= data["Time (s)"].iloc[0] + trim_start)
        & (data["Time (s)"] <= data["Time (s)"].iloc[-1] - trim_end)
    ].reset_index(drop=True)
    lat, lon = data["Latitude (°)"].to_numpy(), data["Longitude (°)"].to_numpy()
    duration = np.diff(data["Time (s)"].to_numpy())
    distance = haversine(lat[:-1], lon[:-1], lat[1:], lon[1:])
    speed = distance / duration
    total_distance = float(np.sum(distance[(duration > 0) & (speed <= 12)]))
    elapsed = float(data["Time (s)"].iloc[-1] - data["Time (s)"].iloc[0])
    return data, total_distance, elapsed

with st.sidebar:
    st.header("Mittausdata")
    acceleration_start = st.number_input("Ohita kiihtyvyyden alusta (s)", min_value=0.0)
    acceleration_end = st.number_input("Ohita kiihtyvyyden lopusta (s)", min_value=0.0)
    location_start = st.number_input("Ohita GPS:n alusta (s)", min_value=0.0)
    location_end = st.number_input("Ohita GPS:n lopusta (s)", min_value=0.0)
    components = acceleration.columns[1:4].tolist()
    component = st.selectbox("Kiihtyvyyskomponentti", ["Automaattinen", *components])

if component == "Automaattinen":
    component = max(
        components,
        key=lambda column: np.var(
            prepare_acceleration(
                acceleration, column, acceleration_start, acceleration_end
            )[2]
        ),
    )

time, signal, filtered, sample_rate = prepare_acceleration(
    acceleration, component, acceleration_start, acceleration_end
)
steps = detect_steps(filtered, sample_rate)
frequencies, power = power_spectrum(signal, sample_rate)
walking = (frequencies >= LOW_CUTOFF_HZ) & (frequencies <= HIGH_CUTOFF_HZ)
dominant = frequencies[walking][np.argmax(power[walking])]
fourier_steps = round(dominant * (time[-1] - time[0]))

route, distance, duration = prepare_location(
    location, location_start, location_end
)
speed = distance / duration * 3.6
step_length = distance / len(steps)

st.title("Harjoituksen yhteenveto")
st.write("GPS-reitti ja kiihtyvyysdata samassa näkymässä.")
st.subheader("Harjoituksen tunnusluvut")
for column, label, value in zip(
    st.columns(5),
    (
        "Suodatetut askeleet",
        "Fourier-askelmäärä",
        "Keskinopeus",
        "Kuljettu matka",
        "Askelpituus",
    ),
    (
        f"{len(steps)}",
        f"{fourier_steps}",
        f"{speed:.2f} km/h",
        f"{distance / 1000:.2f} km",
        f"{step_length:.2f} m",
    ),
):
    column.metric(label, value)
st.caption(f"Komponentti: {component} · näytteenottotaajuus {sample_rate:.1f} Hz")
st.caption(
    f"GPS-kesto {int(duration) // 60} min {int(duration) % 60} s · "
    "yli 12 m/s pistevälit jätetään matkalaskusta pois"
)

left, right = st.columns(2)
with left:
    st.subheader("Suodatettu kiihtyvyys")
    chart = pd.DataFrame({"Kiihtyvyys (m/s²)": filtered}, index=time)
    chart.index.name = "Aika (s)"
    st.line_chart(chart, height=380)
with right:
    st.subheader("Tehospektritiheys")
    visible = frequencies <= min(8, sample_rate / 2)
    chart = pd.DataFrame({"Teho": power[visible]}, index=frequencies[visible])
    chart.index.name = "Taajuus (Hz)"
    st.line_chart(chart, height=380)
    st.caption(f"Kävelytaajuusalue {LOW_CUTOFF_HZ}–{HIGH_CUTOFF_HZ} Hz")

st.subheader("GPS-reitti")
points = route[["Latitude (°)", "Longitude (°)"]].to_numpy()
map_view = folium.Map(location=points.mean(axis=0).tolist(), zoom_start=14)
folium.PolyLine(points.tolist(), color="green").add_to(map_view)
for point, color, label in zip((points[0], points[-1]), ("green", "red"), ("Lähtö", "Maali")):
    folium.CircleMarker(
        point.tolist(), radius=6, color=color, fill=True, tooltip=label
    ).add_to(map_view)
st_folium(map_view, width=900, height=440)
st.caption(f"{len(route)} GPS-pistettä · {distance:.0f} m")
