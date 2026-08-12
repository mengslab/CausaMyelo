#!/usr/bin/env python3
"""Stable UI browser validation.

Renders the actual fingerprinted stable React bundle in system Chromium with
current machine-readable API snapshots. The RC release retains the separate
networked end-to-end Design Studio proof.
"""
import runpy
runpy.run_path(__file__.replace('e2e_v110_stable.py','render_stable_screenshots.py'),run_name='__main__')
