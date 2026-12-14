"""
Step 5: make a gif of the concentration profiles through the sample, for each
gas, over the whole simulation (irradiation, rest, TDS ramp, TDS hold).

The gifs are made for one of the two scenarios of parameters.py:

    python 05_make_gifs.py helium_stabilises     (default)
    python 05_make_gifs.py no_stabilisation

    results/<gas>_<scenario>.gif
"""

import json
import sys

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.animation import FuncAnimation, PillowWriter

import parameters as params

plt.style.use("lmnt.mplstyle")

if len(sys.argv) > 1:
    scenario = sys.argv[1]
else:
    scenario = "helium_stabilises"

with open("results/irradiation_conditions.json") as f:
    irradiation = json.load(f)

profiles = np.load(f"results/profiles_{scenario}.npz")

# the mobile and trapped species do not have the same points (see step 2)
x_mobile = profiles["x_mobile"] * 1e6  # microns
x_trapped = profiles["x_trapped"] * 1e6  # microns
t = profiles["time"]
T = profiles["temperature"]

# ----------------------------------------------------------------------------
# The four phases of the simulation
# ----------------------------------------------------------------------------

irradiation_end = irradiation["irradiation_time"]
tds_start = irradiation_end + params.storage_time
hold_start = (
    tds_start
    + (params.tds_max_temperature - params.storage_temperature) / params.tds_ramp_rate
)
final_time = t[-1]

# name, start (s), end (s)
phases = [
    ("Irradiation", 0, irradiation_end),
    ("Rest", irradiation_end, tds_start),
    ("TDS ramp", tds_start, hold_start),
    ("TDS hold", hold_start, final_time),
]


def current_phase(time):
    """Returns the number of the phase at a given time"""
    for number, (name, start, end) in enumerate(phases):
        if time <= end:
            return number


def timeline_position(time):
    """Position of a time on the timeline, where each phase has a width of 1
    whatever its duration (the irradiation is much longer than the TDS)"""
    number = current_phase(time)
    name, start, end = phases[number]
    return number + (time - start) / (end - start)


# ----------------------------------------------------------------------------
# Frames: the timesteps are short in the TDS ramp and long in the other
# phases, so the same number of frames is taken in each phase
# ----------------------------------------------------------------------------

frames_per_phase = 50

frames = []
for name, start, end in phases:
    frame_times = np.linspace(start, end, num=frames_per_phase, endpoint=False)
    for frame_time in frame_times:
        frames.append(np.argmin(np.abs(t - frame_time)))
frames.append(len(t) - 1)


def make_gif(filename, gas_name, mobile, trapped):
    """Makes a gif with a timeline of the four phases at the top, the mobile
    concentration on the left, and the trapped concentrations on the right.

    Args:
        filename: where to save the gif
        gas_name: name of the gas, for the titles
        mobile: array (time, x) of the mobile concentration
        trapped: dictionary {label: array (time, x)} of trapped concentrations
    """
    fig = plt.figure(figsize=(10, 5.8), dpi=110)
    grid = fig.add_gridspec(nrows=2, ncols=2, height_ratios=[1, 9])
    ax_timeline = fig.add_subplot(grid[0, :])
    ax_mobile = fig.add_subplot(grid[1, 0])
    ax_trapped = fig.add_subplot(grid[1, 1])

    # timeline: one block per phase, filled as the time goes by
    for number, (name, start, end) in enumerate(phases):
        duration = (end - start) / 3600
        ax_timeline.barh(0, width=0.98, left=number + 0.01, color="#f0f0f4")
        ax_timeline.text(
            number + 0.5,
            0,
            f"{name} ({duration:.1f} h)",
            ha="center",
            va="center",
            zorder=3,
        )
    (progress,) = ax_timeline.barh(0, width=0, left=0, color="#f7b000", alpha=0.6)
    ax_timeline.set_xlim(0, len(phases))
    ax_timeline.axis("off")

    # current time and temperature
    clock = ax_timeline.set_title("", loc="right", fontweight="bold")
    ax_timeline.set_title(params.scenarios[scenario]["label"], loc="left")

    # mobile concentration
    (mobile_line,) = ax_mobile.plot(
        x_mobile, mobile[0], color=params.gas_colours[gas_name]
    )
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
    # legend under the plots, so that it never covers a profile
    fig.legend(loc="outside lower right", ncols=5)

    for ax in [ax_mobile, ax_trapped]:
        ax.set_xlabel("Depth (µm)")
        ax.set_xlim(x_mobile[0], x_mobile[-1])

    def update(i):
        mobile_line.set_ydata(mobile[i])
        for label, values in trapped.items():
            trapped_lines[label].set_ydata(values[i])

        progress.set_width(timeline_position(t[i]))
        clock.set_text(f"t = {t[i] / 3600:.2f} h     T = {T[i]:.0f} K")

    # the layout is computed once, then frozen: much faster to render
    fig.canvas.draw()
    fig.set_layout_engine("none")

    animation = FuncAnimation(fig, update, frames=frames)
    animation.save(filename, writer=PillowWriter(fps=15), dpi=110)
    plt.close(fig)
    print(f"saved {filename}")


# H, D and T are trapped in the five damage-induced traps
for gas_name in ["H", "D", "T"]:
    make_gif(
        filename=f"results/{gas_name}_{scenario}.gif",
        gas_name=gas_name,
        mobile=profiles[gas_name],
        trapped={
            f"{trap['name']} ({trap['E_p']} eV)": profiles[
                f"{gas_name}_trapped_{trap['name']}"
            ]
            for trap in params.hydrogen_traps
        },
    )

# He3 and He4 have a single trap, the vacancies
for gas_name in ["He3", "He4"]:
    make_gif(
        filename=f"results/{gas_name}_{scenario}.gif",
        gas_name=gas_name,
        mobile=profiles[gas_name],
        trapped={
            f"vacancy ({params.helium_trap['E_p']} eV)": profiles[
                f"{gas_name}_trapped_vacancy"
            ]
        },
    )
