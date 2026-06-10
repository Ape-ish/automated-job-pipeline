import os
import requests
import json
from datetime import datetime

# --- USAJOBS Configuration ---
# Get your key from developer.usajobs.gov
# Credentials pulled securely from local environment variables
USAJOBS_API_KEY = os.getenv("USAJOBS_API_KEY")
YOUR_EMAIL = os.getenv("USAJOBS_EMAIL")

OLLAMA_MODEL = "llama3" 
OLLAMA_URL = "http://localhost:11434/api/generate"
MY_OUTPUT_FILE = "cyber_jobs_digest.md"
VET_OUTPUT_FILE = "veteran_cyber_jobs.md"

def evaluate_federal_job(title, duties, target_audience):
    # Base criteria for both sweeps
    prompt = f"""You are a highly selective career triage filter for a Cybersecurity Generalist / Systems Engineer.
    Analyze the following federal job title and duties.
    
    CRITICAL CRITERIA:
    1. Must be a technical cybersecurity, GRC, or IT infrastructure role.
    2. Must be mid-to-senior level.
    """
    
    # Apply clearance filter ONLY for you (Civilian)
    if target_audience == "civilian":
        prompt += """3. EXCLUDE: Any role that states the applicant "must possess" an active Top Secret, Secret, or SCI clearance at the time of application. Only accept roles that sponsor clearances (e.g., "must be able to obtain").\n"""
    else:
        prompt += """3. INCLUDE: Roles requiring active clearances (Top Secret, Secret, SCI, Polygraph) are highly encouraged for this pool, as applicants may already possess them.\n"""

    prompt += f"""
    Job Title: {title}
    Duties: {duties[:2000]}...

    Output ONLY valid JSON:
    {{
      "is_cyber_role": true/false,
      "rationale": "One brief sentence explaining why it matches or fails."
    }}
    """

    payload = {
        "model": OLLAMA_MODEL,
        "prompt": prompt,
        "stream": False,
        "format": "json"
    }

    try:
        response = requests.post(OLLAMA_URL, json=payload, timeout=30)
        response.raise_for_status()
        return json.loads(response.json().get("response", ""))
    except Exception:
        return None

def log_to_markdown(title, agency, pay_min, pay_max, link, rationale, filename, label):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    with open(filename, "a", encoding="utf-8") as f:
        f.write(f"### [{label}] {title} — {agency}\n")
        f.write(f"* **Found:** {timestamp}\n")
        f.write(f"* **Salary Range:** ${pay_min:,.2f} - ${pay_max:,.2f}\n")
        f.write(f"* **Link:** {link}\n")
        f.write(f"* **Triage Analysis:** {rationale}\n")
        f.write("\n---\n\n")

def process_hiring_path(paths, output_file, label, target_audience):
    print(f"\nFetching USAJOBS roles for: {label} (Hiring Paths: {paths})")
    url = "https://data.usajobs.gov/api/search"
    
    params = {
        "JobCategoryCode": "2210",
        "RemunerationMinimumAmount": "90000",
        "ResultsPerPage": 500,
        "HiringPath": paths
    }
    
    headers = {
        "Host": "data.usajobs.gov",
        "User-Agent": YOUR_EMAIL,
        "Authorization-Key": USAJOBS_API_KEY
    }

    try:
        response = requests.get(url, headers=headers, params=params, timeout=15)
        response.raise_for_status()
    except requests.exceptions.RequestException as e:
        print(f"  ⚠️ Failed to connect to USAJOBS API: {e}")
        return

    items = response.json().get("SearchResult", {}).get("SearchResultItems", [])
    print(f"  Found {len(items)} items to evaluate. Processing...")

    for item in items:
        descriptor = item.get("MatchedObjectDescriptor", {})
        title = descriptor.get("PositionTitle", "")
        agency = descriptor.get("DepartmentName", "")
        link = descriptor.get("PositionURI", "")
        
        duties_list = descriptor.get("UserArea", {}).get("Details", {}).get("MajorDuties", [])
        duties_text = " ".join(duties_list) if duties_list else "No duties listed."
        
        pay_ranges = descriptor.get("PositionRemuneration", [{}])
        pay_min = float(pay_ranges[0].get("MinimumRange", 0)) if pay_ranges else 0
        pay_max = float(pay_ranges[0].get("MaximumRange", 0)) if pay_ranges else 0

        print(f"    Analyzing: {title} at {agency}...")
        
        # Pass the target audience to apply the correct logic
        evaluation = evaluate_federal_job(title, duties_text, target_audience)
        
        if evaluation and evaluation.get("is_cyber_role"):
            print(f"      ✅ MATCH FOUND -> Saved to {output_file}")
            log_to_markdown(title, agency, pay_min, pay_max, link, evaluation.get("rationale", ""), output_file, label)

def main():
    # Sweep 1: Your target roles (Public + Schedule A) - Clearance restrictions applied
    process_hiring_path(["public", "disability"], MY_OUTPUT_FILE, "FEDERAL - CIVILIAN/SCHED A", "civilian")
    
    # Sweep 2: Veteran roles for your peers - Clearance restrictions bypassed
    process_hiring_path(["vet"], VET_OUTPUT_FILE, "FEDERAL - VETERAN", "veteran")

    print(f"\nRun Complete.")
    print(f"Your matches appended to: {MY_OUTPUT_FILE}")
    print(f"Veteran matches written to: {VET_OUTPUT_FILE}")

if __name__ == "__main__":
    if USAJOBS_API_KEY == "PASTE_YOUR_API_KEY_HERE":
        print("Please generate an API key at developer.usajobs.gov and paste it into the script.")
    else:
        main()