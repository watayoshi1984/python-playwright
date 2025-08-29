# python-playwright

This repository contains scripts for web scraping using Playwright with Python.

## Files

- `scraping.py`: Main scraping script designed to run on Google Colab.
- `local-scraping.py`: Local version of the scraping script for environments other than Google Colab.

## Requirements

- Python 3.x
- Playwright for Python

## Installation

1. Clone this repository.
2. Install the required packages:
   ```bash
   pip install -r requirements.txt
   ```
3. Install Playwright browsers:
   ```bash
   playwright install
   ```

## Usage

To run the scraping script locally:
```bash
python local-scraping.py
```

For Google Colab, use `scraping.py`.