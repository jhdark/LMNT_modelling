"""
Step 0: download the TENDL-2025 evaluated nuclear data files (ENDF-6 format)
for protons on the natural isotopes of tungsten.

One file per isotope is saved in data/tendl/ (about 3.5 MB each). They
contain the production cross sections of the light particles (p, d, t, He-3,
alpha) and the energy spectra they are emitted with.
"""

import os
import urllib.request

import parameters as params

# TENDL-2025, proton sub-library (mirror of https://tendl.web.psi.ch)
tendl_url = "https://tendl.imperial.ac.uk/tendl_2025/proton_files/W"

os.makedirs("data/tendl", exist_ok=True)

for isotope in params.w_abundances:
    url = f"{tendl_url}/{isotope}/lib/endf/p-{isotope}.tendl"
    filename = f"data/tendl/p-{isotope}.tendl"

    urllib.request.urlretrieve(url, filename)
    print(f"downloaded {filename}")
