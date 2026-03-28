# TripReal — Real Travel Cost Comparison

A web application that helps travelers compare real costs (flights, hotels, food, transport) across 30+ cities worldwide.

Built with Python, Flask, and SQLite.

## How to Run

### Prerequisites

- **Python 3.8+** installed ([Download Python](https://www.python.org/downloads/))

### Step-by-Step Instructions

**1. Clone the repository**

```bash
git clone https://github.com/OkuOrgil3757/tripreal.git
cd tripreal
```

**2. (Recommended) Create a virtual environment**

On Mac/Linux:
```bash
python3 -m venv venv
source venv/bin/activate
```

On Windows:
```bash
python -m venv venv
venv\Scripts\activate
```

**3. Install dependencies**

```bash
pip install -r requirements.txt
```

**4. Initialize the database**

```bash
python database.py
```

This creates `travel.db` with all the city and cost data.

**5. Run the app**

```bash
python app.py
```

**6. Open in browser**

Go to: **http://127.0.0.1:5000**

The website should now be running locally.
