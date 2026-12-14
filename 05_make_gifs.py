"""
Step 5: make a gif of the concentration profiles through the sample, for each
gas, over the whole simulation (irradiation, rest, TDS ramp, TDS hold).

    results/H_profiles.gif, D_profiles.gif, T_profiles.gif,
    He3_profiles.gif, He4_profiles.gif
"""

import json

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.animation import FuncAnimation, PillowWriter

import parameters as params

with open("results/irradiation_conditions.json") as f:
    irradiation = json.load(f)

irradiation_end = irradiation["irradiation_time"]
tds_start = irradiation_end + params.storage_time
hold_start = (
    tds_start
    + (params.tds_max_temperature - params.storage_temperature) / params.tds_ramp_rate
)

profiles = np.load("results/profiles.npz")

# the mobile and trapped species do not have the same points (see step 2)
x_mobile = profiles["x_mobile"] * 1e6  # microns
x_trapped = profiles["x_trapped"] * 1e6  # microns
t = profiles["time"]
T = profiles["temperature"]

# one frame every 5 timesteps
frames = range(0, len(t), 5)


final_time = t[-1]

# the four phases of the simulation: name, start (s), end (s), colour
phases = [
    ("Irradiation", 0, irradiation_end, "tab:red"),
    ("Rest", irradiation_end, tds_start, "tab:grey"),
    ("TDS ramp", tds_start, hold_start, "tab:purple"),
    ("TDS hold", hold_start, final_time, "tab:orange"),
]


def current_phase(time):
    """Returns the number, name and colour of the phase at a given time"""
    for number, (name, start, end, colour) in enumerate(phases):
        if time <= end:
            return number, name, colour


def timeline_position(time):
    """Position of a time on the timeline, where each phase has a width of 1
    whatever its duration (the irradiation is much longer than the TDS)"""
    number, name, colour = current_phase(time)
    start, end = phases[number][1], phases[number][2]
    return number + (time - start) / (end - start)


def make_gif(filename, gas_name, mobile, trapped):
    """Makes a gif with a timeline of the four phases at the top, the mobile
    concentration on the left, and the trapped concentrations on the right.

    Args:
        filename: where to save the gif
        gas_name: name of the gas, for the title
        mobile: array (time, x) of the mobile concentration
        trapped: dictionary {label: array (time, x)} of trapped concentrations
    """
    fig = plt.figure(figsize=(10, 5.5))
    grid = fig.add_gridspec(nrows=2, ncols=2, height_ratios=[1, 10])
    ax_timeline = fig.add_subplot(grid[0, :])
    ax_mobile = fig.add_subplot(grid[1, 0])
    ax_trapped = fig.add_subplot(grid[1, 1])

    # timeline: one coloured block per phase, and a marker for the current time
    for number, (name, start, end, colour) in enumerate(phases):
        duration = (end - start) / 3600
        ax_timeline.axvspan(number, number + 1, color=colour, alpha=0.3)
        ax_timeline.text(
            number + 0.5, 0.5, f"{name} ({duration:.1f} h)", ha="center", va="center"
        )
    time_marker = ax_timeline.axvline(0, color="black", linewidth=3)
    ax_timeline.set_xlim(0, len(phases))
    ax_timeline.set_ylim(0, 1)
    ax_timeline.set_xticks([])
    ax_timeline.set_yticks([])

    # mobile concentration
    (mobile_line,) = ax_mobile.plot(x_mobile, mobile[0])
    ax_mobile.set_title(f"Mobile {gas_name}")
    ax_mobile.set_ylabel("Concentration (m$^{-3}$)")
    ax_mobile.set_yscale("log")
    ax_mobile.set_ylim(mobile.max() * 1e-6, mobile.max() * 3)

    # trapped concentrations
    trapped_lines = {}
    max_trapped = 0
    for label, values in trapped.items():
        (trapped_lines[label],) = ax_trapped.plot(x_trapped, values[0], label=label)
        max_trapped = max(max_trapped, values.max())
    ax_trapped.set_title(f"Trapped {gas_name}")
    ax_trapped.set_yscale("log")
    ax_trapped.set_ylim(max_trapped * 1e-4, max_trapped * 3)
    ax_trapped.legend(loc="lower center", ncols=3)

    for ax in [ax_mobile, ax_trapped]:
        ax.set_xlabel("Depth (µm)")
        ax.set_xlim(x_mobile[0], x_mobile[-1])
        ax.spines[["top", "right"]].set_visible(False)

    # label with the current phase and temperature, in the colour of the phase
    phase_label = fig.text(0.5, 0.02, "", ha="center", fontsize=13, weight="bold")
    fig.tight_layout(rect=(0, 0.06, 1, 1))

    def update(i):
        mobile_line.set_ydata(mobile[i])
        for label, values in trapped.items():
            trapped_lines[label].set_ydata(values[i])

        position = timeline_position(t[i])
        time_marker.set_xdata([position, position])

        number, name, colour = current_phase(t[i])
        phase_label.set_text(f"{name}:  t = {t[i] / 3600:.2f} h,  T = {T[i]:.0f} K")
        phase_label.set_color(colour)

    animation = FuncAnimation(fig, update, frames=frames)
    animation.save(filename, writer=PillowWriter(fps=12))
    plt.close(fig)
    print(f"saved {filename}")


# H, D and T are trapped in the five damage-induced traps
for gas_name in ["H", "D", "T"]:
    make_gif(
        filename=f"results/{gas_name}_profiles.gif",
        gas_name=gas_name,
        mobile=profiles[gas_name],
        trapped={
            trap["name"]: profiles[f"{gas_name}_trapped_{trap['name']}"]
            for trap in params.hydrogen_traps
        },
    )

# He3 and He4 have a single trap, the vacancies
for gas_name in ["He3", "He4"]:
    make_gif(
        filename=f"results/{gas_name}_profiles.gif",
        gas_name=gas_name,
        mobile=profiles[gas_name],
        trapped={
            trap["name"]: profiles[f"{gas_name}_trapped_{trap['name']}"]
            for trap in [params.helium_trap]
        },
    )
