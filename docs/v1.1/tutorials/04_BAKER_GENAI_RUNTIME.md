# Tutorial 4 — Baker GenAI runtime

1. Open **Baker GenAI Studio**.
2. Discover source archives or register reviewed source paths.
3. Inspect source/checkpoint/environment readiness independently.
4. Choose Local/Conda/Apptainer/Docker/Slurm execution.
5. Preview the exact upstream command before launch.
6. Launch only when the environment gate is ready.
7. Completed outputs are converted into the stable candidate/evidence schema.

`ENTRYPOINT_SMOKE_PASS` is not equivalent to full neural inference. PLACER can correctly report an environment block if OpenBabel/DGL/e3nn or related dependencies are absent.
