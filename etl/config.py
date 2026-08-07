"""Central config + reference tables for the ETL/ML pipeline."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEEDS = ROOT / "db" / "seeds"
DATA = ROOT / "data"
ARTIFACTS = ROOT / "ml" / "artifacts"
US_LAND = ROOT / "etl" / "us_land.geojson"   # bundled land mask (keeps points off water)

# Q3 2026 seed value; in prod pull live from FRED series DGS10.
TREASURY_10Y_CURRENT = 4.62

# S&P-style rating -> numeric (lower = stronger credit). Used as an ML feature.
RATING_NUM = {
    "AAA": 1, "AA+": 2, "AA": 3, "AA-": 4,
    "A+": 5, "A": 6, "A-": 7,
    "BBB+": 8, "BBB": 9, "BBB-": 10,
    "BB+": 11, "BB": 12, "BB-": 13,
    "B+": 14, "B": 15, "B-": 16,
    "NR": 12,  # unrated treated as ~BB midpoint proxy
}

# US locations spanning all 50 states + DC (net-lease retail is genuinely
# nationwide, incl. secondary/tertiary and small-town markets).
# (name, state, lat, lng, population_k, median_hh_income, traffic_index)
METROS = [
    # Alabama
    ("Birmingham", "AL", 33.52, -86.81, 1100, 58000, 0.93),
    ("Montgomery", "AL", 32.37, -86.30, 370, 54000, 0.86),
    ("Huntsville", "AL", 34.73, -86.59, 500, 66000, 0.90),
    # Alaska
    ("Anchorage", "AK", 61.22, -149.90, 290, 86000, 0.84),
    ("Fairbanks", "AK", 64.84, -147.72, 95, 78000, 0.78),
    # Arizona
    ("Phoenix", "AZ", 33.45, -112.07, 4900, 72000, 1.00),
    ("Tucson", "AZ", 32.22, -110.97, 1050, 58000, 0.92),
    ("Mesa", "AZ", 33.42, -111.83, 510, 70000, 0.94),
    ("Flagstaff", "AZ", 35.20, -111.65, 145, 62000, 0.82),
    # Arkansas
    ("Little Rock", "AR", 34.75, -92.29, 740, 58000, 0.88),
    ("Fayetteville", "AR", 36.06, -94.16, 560, 60000, 0.86),
    # California
    ("Los Angeles", "CA", 34.05, -118.24, 13000, 80000, 1.09),
    ("San Diego", "CA", 32.72, -117.16, 3300, 88000, 1.05),
    ("San Jose", "CA", 37.34, -121.89, 2000, 130000, 1.08),
    ("Sacramento", "CA", 38.58, -121.49, 2400, 78000, 1.00),
    ("Fresno", "CA", 36.75, -119.77, 1000, 59000, 0.92),
    ("Bakersfield", "CA", 35.37, -119.02, 900, 64000, 0.90),
    ("Redding", "CA", 40.59, -122.39, 180, 58000, 0.80),
    # Colorado
    ("Denver", "CO", 39.74, -104.99, 2960, 85000, 1.04),
    ("Colorado Springs", "CO", 38.83, -104.82, 760, 74000, 0.94),
    ("Grand Junction", "CO", 39.06, -108.55, 155, 62000, 0.82),
    # Connecticut
    ("Hartford", "CT", 41.76, -72.67, 1210, 78000, 0.96),
    ("New Haven", "CT", 41.31, -72.93, 860, 70000, 0.95),
    # Delaware
    ("Wilmington", "DE", 39.74, -75.55, 720, 72000, 0.92),
    ("Dover", "DE", 39.16, -75.52, 160, 62000, 0.84),
    # Florida
    ("Miami", "FL", 25.76, -80.19, 6200, 63000, 1.08),
    ("Orlando", "FL", 28.54, -81.38, 2700, 66000, 1.04),
    ("Tampa", "FL", 27.95, -82.46, 3200, 65000, 1.02),
    ("Jacksonville", "FL", 30.33, -81.66, 1600, 63000, 0.94),
    ("Tallahassee", "FL", 30.44, -84.28, 390, 55000, 0.86),
    ("Fort Myers", "FL", 26.64, -81.87, 790, 62000, 0.90),
    # Georgia
    ("Atlanta", "GA", 33.75, -84.39, 6100, 76000, 1.03),
    ("Savannah", "GA", 32.08, -81.09, 405, 58000, 0.88),
    ("Augusta", "GA", 33.47, -81.97, 610, 54000, 0.86),
    ("Macon", "GA", 32.84, -83.63, 235, 48000, 0.82),
    # Hawaii
    ("Honolulu", "HI", 21.31, -157.86, 1000, 92000, 0.95),
    ("Hilo", "HI", 19.71, -155.08, 200, 68000, 0.80),
    # Idaho
    ("Boise", "ID", 43.62, -116.21, 760, 70000, 0.90),
    ("Idaho Falls", "ID", 43.49, -112.03, 150, 62000, 0.80),
    # Illinois
    ("Chicago", "IL", 41.88, -87.63, 9400, 75000, 1.06),
    ("Springfield", "IL", 39.80, -89.64, 210, 60000, 0.84),
    ("Peoria", "IL", 40.69, -89.59, 400, 58000, 0.85),
    # Indiana
    ("Indianapolis", "IN", 39.77, -86.16, 2100, 62000, 0.92),
    ("Fort Wayne", "IN", 41.08, -85.14, 420, 58000, 0.86),
    ("Evansville", "IN", 37.97, -87.56, 315, 54000, 0.84),
    # Iowa
    ("Des Moines", "IA", 41.59, -93.62, 710, 72000, 0.88),
    ("Cedar Rapids", "IA", 41.98, -91.67, 270, 66000, 0.84),
    # Kansas
    ("Wichita", "KS", 37.69, -97.34, 650, 58000, 0.86),
    ("Overland Park", "KS", 38.98, -94.67, 200, 92000, 0.90),
    ("Topeka", "KS", 39.05, -95.68, 230, 57000, 0.82),
    # Kentucky
    ("Louisville", "KY", 38.25, -85.76, 1300, 60000, 0.92),
    ("Lexington", "KY", 38.04, -84.50, 520, 62000, 0.88),
    # Louisiana
    ("New Orleans", "LA", 29.95, -90.07, 1270, 52000, 0.94),
    ("Baton Rouge", "LA", 30.45, -91.19, 860, 56000, 0.88),
    ("Shreveport", "LA", 32.53, -93.75, 390, 47000, 0.82),
    # Maine
    ("Portland", "ME", 43.66, -70.26, 550, 70000, 0.86),
    ("Bangor", "ME", 44.80, -68.77, 150, 55000, 0.78),
    # Maryland
    ("Baltimore", "MD", 39.29, -76.61, 2800, 82000, 0.98),
    ("Silver Spring", "MD", 39.00, -77.03, 250, 95000, 0.94),
    # Massachusetts
    ("Boston", "MA", 42.36, -71.06, 4900, 94000, 1.06),
    ("Worcester", "MA", 42.26, -71.80, 980, 72000, 0.92),
    ("Springfield", "MA", 42.10, -72.59, 700, 58000, 0.88),
    # Michigan
    ("Detroit", "MI", 42.33, -83.05, 4300, 62000, 1.00),
    ("Grand Rapids", "MI", 42.96, -85.67, 1080, 66000, 0.90),
    ("Lansing", "MI", 42.73, -84.56, 540, 58000, 0.85),
    # Minnesota
    ("Minneapolis", "MN", 44.98, -93.27, 3700, 84000, 0.97),
    ("Duluth", "MN", 46.79, -92.10, 290, 58000, 0.80),
    ("Rochester", "MN", 44.02, -92.48, 220, 76000, 0.83),
    # Mississippi
    ("Jackson", "MS", 32.30, -90.18, 590, 46000, 0.84),
    ("Gulfport", "MS", 30.37, -89.09, 420, 50000, 0.82),
    # Missouri
    ("St. Louis", "MO", 38.63, -90.20, 2800, 66000, 0.94),
    ("Kansas City", "MO", 39.10, -94.58, 2200, 68000, 0.94),
    ("Springfield", "MO", 37.21, -93.29, 470, 52000, 0.84),
    # Montana
    ("Billings", "MT", 45.79, -108.50, 185, 62000, 0.80),
    ("Missoula", "MT", 46.87, -113.99, 120, 58000, 0.78),
    # Nebraska
    ("Omaha", "NE", 41.26, -95.93, 970, 68000, 0.88),
    ("Lincoln", "NE", 40.81, -96.68, 340, 62000, 0.84),
    # Nevada
    ("Las Vegas", "NV", 36.17, -115.14, 2300, 66000, 1.01),
    ("Reno", "NV", 39.53, -119.81, 490, 68000, 0.90),
    # New Hampshire
    ("Manchester", "NH", 42.99, -71.45, 420, 78000, 0.86),
    ("Concord", "NH", 43.21, -71.54, 90, 74000, 0.80),
    # New Jersey
    ("Newark", "NJ", 40.74, -74.17, 2500, 68000, 1.02),
    ("Trenton", "NJ", 40.22, -74.76, 370, 66000, 0.90),
    ("Atlantic City", "NJ", 39.40, -74.50, 270, 54000, 0.86),
    # New Mexico
    ("Albuquerque", "NM", 35.08, -106.65, 920, 58000, 0.90),
    ("Santa Fe", "NM", 35.69, -105.94, 170, 68000, 0.82),
    # New York
    ("New York", "NY", 40.71, -74.01, 18800, 76000, 1.10),
    ("Buffalo", "NY", 42.89, -78.88, 1130, 56000, 0.92),
    ("Rochester", "NY", 43.16, -77.61, 1070, 60000, 0.90),
    ("Albany", "NY", 42.65, -73.75, 900, 68000, 0.88),
    # North Carolina
    ("Charlotte", "NC", 35.23, -80.84, 2700, 71000, 0.99),
    ("Raleigh", "NC", 35.79, -78.64, 1490, 83000, 0.98),
    ("Greensboro", "NC", 36.07, -79.79, 770, 56000, 0.88),
    ("Asheville", "NC", 35.60, -82.55, 470, 58000, 0.84),
    # North Dakota
    ("Fargo", "ND", 46.88, -96.79, 250, 66000, 0.80),
    ("Bismarck", "ND", 46.81, -100.78, 135, 68000, 0.78),
    # Ohio
    ("Columbus", "OH", 39.96, -83.00, 2140, 66000, 0.93),
    ("Cleveland", "OH", 41.50, -81.69, 2050, 58000, 0.94),
    ("Cincinnati", "OH", 39.10, -84.51, 2260, 64000, 0.94),
    ("Toledo", "OH", 41.66, -83.56, 640, 52000, 0.85),
    # Oklahoma
    ("Oklahoma City", "OK", 35.47, -97.52, 1440, 61000, 0.86),
    ("Tulsa", "OK", 36.15, -95.99, 1020, 56000, 0.86),
    # Oregon
    ("Portland", "OR", 45.52, -122.68, 2500, 82000, 1.00),
    ("Eugene", "OR", 44.05, -123.09, 380, 58000, 0.84),
    ("Salem", "OR", 44.94, -123.04, 440, 64000, 0.85),
    # Pennsylvania
    ("Philadelphia", "PA", 39.95, -75.17, 6200, 72000, 1.04),
    ("Pittsburgh", "PA", 40.44, -79.996, 2320, 64000, 0.95),
    ("Harrisburg", "PA", 40.27, -76.88, 590, 66000, 0.86),
    ("Allentown", "PA", 40.60, -75.47, 860, 62000, 0.88),
    # Rhode Island
    ("Providence", "RI", 41.82, -71.41, 1600, 70000, 0.94),
    # South Carolina
    ("Columbia", "SC", 34.00, -81.03, 840, 56000, 0.88),
    ("Charleston", "SC", 32.78, -79.93, 810, 68000, 0.90),
    ("Greenville", "SC", 34.85, -82.39, 930, 60000, 0.88),
    # South Dakota
    ("Sioux Falls", "SD", 43.55, -96.70, 280, 66000, 0.82),
    ("Rapid City", "SD", 44.08, -103.23, 150, 62000, 0.78),
    # Tennessee
    ("Nashville", "TN", 36.16, -86.78, 2000, 68000, 1.01),
    ("Memphis", "TN", 35.15, -90.05, 1340, 52000, 0.94),
    ("Knoxville", "TN", 35.96, -83.92, 880, 58000, 0.88),
    ("Chattanooga", "TN", 35.05, -85.31, 570, 56000, 0.86),
    # Texas
    ("Dallas", "TX", 32.78, -96.80, 7600, 72000, 1.05),
    ("Houston", "TX", 29.76, -95.37, 7100, 69000, 1.02),
    ("San Antonio", "TX", 29.42, -98.49, 2600, 63000, 0.95),
    ("Austin", "TX", 30.27, -97.74, 2300, 86000, 1.10),
    ("Fort Worth", "TX", 32.75, -97.33, 2500, 70000, 0.98),
    ("El Paso", "TX", 31.76, -106.49, 870, 52000, 0.88),
    ("Lubbock", "TX", 33.58, -101.86, 320, 56000, 0.82),
    ("McAllen", "TX", 26.20, -98.23, 900, 46000, 0.86),
    # Utah
    ("Salt Lake City", "UT", 40.76, -111.89, 1260, 82000, 0.96),
    ("Provo", "UT", 40.23, -111.66, 700, 76000, 0.88),
    ("Ogden", "UT", 41.22, -111.97, 700, 72000, 0.86),
    # Vermont
    ("Burlington", "VT", 44.48, -73.21, 220, 72000, 0.82),
    # Virginia
    ("Virginia Beach", "VA", 36.85, -75.98, 1800, 76000, 0.96),
    ("Richmond", "VA", 37.54, -77.44, 1300, 72000, 0.94),
    ("Roanoke", "VA", 37.27, -79.94, 315, 58000, 0.84),
    # Washington
    ("Seattle", "WA", 47.61, -122.33, 4000, 105000, 1.06),
    ("Spokane", "WA", 47.66, -117.43, 600, 62000, 0.86),
    ("Tacoma", "WA", 47.25, -122.44, 920, 78000, 0.92),
    # West Virginia
    ("Charleston", "WV", 38.35, -81.63, 250, 52000, 0.80),
    ("Morgantown", "WV", 39.63, -79.96, 140, 56000, 0.78),
    # Wisconsin
    ("Milwaukee", "WI", 43.04, -87.91, 1570, 62000, 0.94),
    ("Madison", "WI", 43.07, -89.40, 680, 74000, 0.88),
    ("Green Bay", "WI", 44.51, -88.02, 330, 62000, 0.83),
    # Wyoming
    ("Cheyenne", "WY", 41.14, -104.82, 100, 66000, 0.78),
    ("Casper", "WY", 42.87, -106.31, 80, 68000, 0.76),
    # District of Columbia
    ("Washington", "DC", 38.90, -77.04, 6300, 101000, 1.06),
]

# Typical building footprint (sf) by sector -> drives NOI via rent psf
SECTOR_SF = {
    "qsr": (2200, 700), "coffee": (1800, 500), "convenience": (4500, 1500),
    "pharmacy": (13000, 1500), "dollar": (9500, 1200), "auto": (7000, 1500),
    "grocery": (45000, 12000), "home_improvement": (100000, 25000),
    "farm": (20000, 4000), "bank": (3500, 900), "industrial": (120000, 40000),
    "medical": (10000, 3000), "fitness": (35000, 9000),
}

# Rent per sf ($/yr) by sector (mean, sd) -> smaller pads command higher psf
SECTOR_RENT_PSF = {
    "qsr": (55, 12), "coffee": (60, 14), "convenience": (35, 8),
    "pharmacy": (28, 6), "dollar": (11, 2.5), "auto": (22, 5),
    "grocery": (14, 3), "home_improvement": (10, 2), "farm": (12, 2.5),
    "bank": (45, 10), "industrial": (8, 2), "medical": (26, 6), "fitness": (16, 4),
}
