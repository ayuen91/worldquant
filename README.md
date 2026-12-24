# WorldQuant BRAIN Alpha Builder (Windows)

## What this program does
- Generates candidate Fast Expression-style ideas for Delay 0, Delay 1, or both.
- Performs basic local checks for balanced parentheses, allowed characters, and known field/operator names.
- Stores candidates in a local SQLite database.
- Lets you enter actual metrics copied from the WorldQuant BRAIN Simulator.
- Evaluates those metrics against editable preliminary thresholds.
- Exports your candidate log to CSV.

## What it does NOT do
- It is not made by or affiliated with WorldQuant.
- It does not log into BRAIN, access private datasets, run official simulations, scrape the website, or submit Alphas.
- It cannot guarantee three accepted submissions per day.
- A local expression check is not proof that BRAIN accepts the syntax or data fields.
- It never invents Sharpe, Fitness, Turnover, or other simulation results.

## Requirements
- Windows 10 or Windows 11
- Python 3.10 or newer (the program uses only Python's standard library; no pip packages required)

## Installation
1. Install Python from https://www.python.org/downloads/windows/
2. During installation, tick **Add python.exe to PATH**.
3. Extract the ZIP file to a folder such as `C:\WorldQuant\AlphaBuilder`.
4. Double-click `RUN_BRAIN_ALPHA_BUILDER.bat`.
5. If Windows asks for permission, allow the app to run. It runs locally on your computer.

## Daily workflow
1. Open WorldQuant BRAIN in your browser and sign in normally.
2. Check the current Learn materials and Data Catalog. Confirm the exact field names and operators for your chosen region, universe, instrument type and dataset.
3. In the app, open **Settings & help** and edit the field list to match the data fields available to you.
4. Choose Delay 0, Delay 1, or both, then click **Generate until target passes**.
   - "Pass" at this stage means only that the expression passed the app's basic structural checks.
   - With "Both", the target is generated separately for each delay. A target of 3 means up to 3 candidates for Delay 0 and 3 for Delay 1.
5. Open each candidate in the BRAIN Alpha editor. Set the correct region, universe, instrument type, neutralization, decay, truncation and other settings required by your research.
6. Run the official BRAIN simulation. Do not assume the app's thresholds are identical to the current official checks.
7. Copy the actual metrics from BRAIN into **Review & qualify**, including Sharpe, Fitness, Turnover, maximum absolute weight, self-correlation and sub-universe Sharpe. Click **Save metrics & evaluate**.
8. Only a row marked **PRELIMINARY PASS** passes the local thresholds you configured. It still needs to pass BRAIN's official Check/Submit process.
9. Export your daily log to CSV if needed.

## Important note about thresholds
The app starts with commonly reported reference values for Sharpe, Fitness, Turnover, maximum weight and self-correlation. WorldQuant can change criteria, and requirements may depend on settings, delay, region, universe, instrument type and current program rules. Verify every threshold against the submission checks shown in your own BRAIN account. Edit the values in Settings when necessary.

## Troubleshooting
- **Python is not recognized:** reinstall Python and tick "Add python.exe to PATH", then restart Windows.
- **A field is marked unknown:** check spelling and availability in your selected BRAIN dataset; edit the field list.
- **BRAIN rejects an expression:** treat BRAIN's error as authoritative. The local checker is deliberately basic and does not implement the complete Fast Expression parser.
- **No candidates appear:** ensure your field list includes the fields used in the generated expression templates. Restore the default list if unsure.

## Files
- `brain_alpha_builder.py` — main desktop application
- `RUN_BRAIN_ALPHA_BUILDER.bat` — Windows launcher
- `README.md` — this guide
- `brain_alpha_builder.db` — created automatically to store your candidates


## Build a standalone Windows EXE without installing Python on your PC

This project includes a GitHub Actions workflow that builds the `.exe` on a hosted Windows runner.

1. Create or sign in to a GitHub account at https://github.com/.
2. Create a new repository, e.g. `brain-alpha-builder`. You can set it to Private.
3. Upload all files and folders from this project, including the hidden `.github` folder and its workflow file.
4. Open the repository's **Actions** tab.
5. Select **Build Windows EXE** and click **Run workflow** (or push files to the `main` branch).
6. Wait for the workflow to finish successfully.
7. Open the completed workflow run. Under **Artifacts**, download `BRAIN-Alpha-Builder-Windows`.
8. Extract the artifact. It contains `BRAIN_Alpha_Builder.exe`.
9. Double-click the EXE on your Windows PC.

You do not need Python installed on your computer. GitHub builds the executable on a hosted Windows runner. GitHub may ask you to verify your account or enable Actions.

Windows SmartScreen may warn that this unsigned personal build is unrecognized. Only run a build from your own repository and source code; do not disable Windows security globally.
