<a id="readme-top"></a>

## About The Project
<div align="center">
  <a href="https://github.com/d1zzbye-mac/repo_name"></a>

<h3 align="center">ABL Lineup Analyzer</h3>
  This app allows you to get all 5-man lineups that played for your ABL teams and also will help you find the most efficient lineups sorted by plus-minus or the amount of minutes played.
</div>
<br />

<summary>Table of Contents</summary>
<ol>
  <li><a href="#prerequisites">Prerequisites</a></li>
  <li><a href="#installation">Installation</a></li>
</ol>

## Getting Started
To start, clone the project and open it with terminal
```bash
git clone https://github.com/d1zzbye-mac/LineupAnalyzerABL.git
cd LineupAnalyzerABL
```
Create `.env` file using an example
```bash
cp .env.example .env
```
Fill in the values in `.env`. You can find ABL team id using URL.
### Prerequisites

Create virtual enviroment using venv
```bash
python3 -m venv .venv
```
Activate it and install required libraries
```bash
source .venv/bin/activate
pip install -r requirements.txt
```
All done! Now you are ready to launch the application.

### Launch
To launch the application, simply go to the project root and run following commands
```
source .venv/bin/activate
python3 main.py
```
There are few flags that can help you with this application:
1. **-h** – Print help message
2. **-s**, **--seasons** – Amount of seasons used to calculate the lineups (default – 2)
3. **-p**, **--player** – Returns lineups containing player specified after this flag
4. **--sort** – Allows to sort results by plus-minus (**eff**, default) or minutes played (**min**) 
5. **--csv** – Saves the result in csv file (the amount of csv flags calls must be equal to amount of team ID's in .env)

<p align="right">(<a href="#readme-top">back to top</a>)</p>


## Usage examples
Returns lineups for the last 3 years sorted by plus-minus
```bash
python3 main.py -s 3
```

Returns lineups for the last 2 years sorted by minutes played
```bash
python3 main.py --sort min
```

Returns 2 csv-files for the last 2 years sorted by plus-minus (1 file for each team specified in `.env`)
```bash
python3 main.py --sort eff --csv team1.csv --csv team2.csv
```

<p align="right">(<a href="#readme-top">back to top</a>)</p>