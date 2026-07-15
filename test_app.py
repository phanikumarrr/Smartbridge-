import requests
import json
import time

BASE_URL = "http://127.0.0.1:5000"

print("--- Starting Backend API Test Suite (Friend's Variant) ---")

# Test 1: Get Country Preset List
try:
    url = f"{BASE_URL}/api/countries"
    print(f"\n[Test 1] Fetching country list from {url}...")
    res = requests.get(url, timeout=5)
    res.raise_for_status()
    countries = res.json()
    print(f"Success! Found {len(countries)} countries.")
    print(f"Sample countries: {countries[:5]}")
except Exception as e:
    print(f"FAIL [Test 1]: {e}")

# Test 2: Fetch Specific Country Preset
try:
    country = "Switzerland"
    url = f"{BASE_URL}/api/countries/{country}"
    print(f"\n[Test 2] Fetching preset data for {country} from {url}...")
    res = requests.get(url, timeout=5)
    res.raise_for_status()
    data = res.json()
    print(f"Success! Data for {country}:")
    print(json.dumps(data, indent=2))
except Exception as e:
    print(f"FAIL [Test 2]: {e}")

# Test 3: Run Scenario Predictions
scenarios = [
    {
        "name": "Scenario 1: Very High Prosperity (Developed)",
        "payload": {
            "life_expectancy": 83.5,
            "expected_schooling": 16.5,
            "mean_schooling": 13.9,
            "gni_per_capita": 85000
        }
    },
    {
        "name": "Scenario 2: Medium Prosperity (Developing)",
        "payload": {
            "life_expectancy": 70.0,
            "expected_schooling": 10.0,
            "mean_schooling": 8.0,
            "gni_per_capita": 12000
        }
    },
    {
        "name": "Scenario 3: Low Prosperity (Intervention Required)",
        "payload": {
            "life_expectancy": 55.0,
            "expected_schooling": 5.0,
            "mean_schooling": 4.0,
            "gni_per_capita": 1500
        }
    }
]

for i, sc in enumerate(scenarios, start=3):
    try:
        url = f"{BASE_URL}/api/predict"
        print(f"\n[Test {i}] Running {sc['name']} on {url}...")
        res = requests.post(url, json=sc['payload'], timeout=5)
        res.raise_for_status()
        data = res.json()
        print(f"Success! Prediction Results:")
        print(f"  Predicted Prosperity Score: {data['prosperity_score']:.3f}")
        print(f"  Classification Tier: {data['tier']}")
        print(f"  Primary Bottleneck: {data['diagnostic'][:100]}...")
        print("  Recommendations:")
        for r in data['recommendations']:
            print(f"    - {r}")
    except Exception as e:
        print(f"FAIL [Test {i}]: {e}")

# Test 6: Fetch All Data
try:
    url = f"{BASE_URL}/api/data"
    print(f"\n[Test 6] Fetching all records from {url}...")
    res = requests.get(url, timeout=5)
    res.raise_for_status()
    data = res.json()
    print(f"Success! Fetched {len(data)} global records.")
except Exception as e:
    print(f"FAIL [Test 6]: {e}")

print("\n--- Backend Test Suite Complete ---")
