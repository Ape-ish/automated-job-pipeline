import requests
import json
import re
import os
from datetime import datetime

# Expanded ATS Configuration
GREENHOUSE_BOARDS = [
    "expel", "tenableinc", "sentinelone", "kaseya", "knowbe4", 
    "cloudflare", "datadog", "gitlab", "zscaler", "paloaltonetworks", 
    "netskope", "cyberark", "sailpoint", "hashicorp", "snowflake", 
    "asana", "box", "smartsheet", "twilio", "stripe", "plaid", 
    "squarespace", "mongodb", "confluent", "elastic", "splunk", 
    "dynatrace", "newrelic", "omadahealth", "cloverhealth", "tempus"
]

LEVER_BOARDS = [
    "sophos"
]

OLLAMA_MODEL = "llama3" 
OLLAMA_URL = "http://localhost:11434/api/generate"
OUTPUT_FILE = "cyber_jobs_digest.md"
SEEN_FILE = "seen_jobs.txt"

def strip_html(text):
    if not text:
        return ""
    clean = re.compile('<.*?>')
    return re.sub(clean, '', text)

def load_seen_jobs():
    if os.path.exists(SEEN_FILE):
        with open(SEEN_FILE, "r") as f:
            return set(f.read().splitlines())
    return set()

def mark_as_seen(job_id):
    with open(SEEN_FILE, "a") as f:
        f.write(f"{job_id}\n")

def evaluate_job_with_ollama(title, description):
    prompt = f"""You are a brutal, highly selective career triage filter for a Cybersecurity / Infrastructure professional.
    Analyze the following job title and description extract.
    
    CRITICAL CRITERIA FOR SELECTION:
    1. Must be a cybersecurity, GRC, or IT infrastructure role (e.g., Security Engineer, Risk Analyst, Compliance Specialist, IT Systems Admin, SOC Tier 2/3). Allow adjacent roles if they require strong foundational IT or network security knowledge.
    2. Must be a mid-to-senior technical tier capable of commanding a market rate or baseline of $90,000+ annually.
    3. EXCLUDE: Product Management (PM), Project Management, Sales Engineering, entry-level help desk, or pure finance/marketing.
    4. LOCATION EXCLUSION: The role MUST be open to US-based or US-Remote applicants. If a role is open globally or across multiple regions (e.g., "APAC, EMEA, or US"), ACCEPT it. ONLY exclude roles that are strictly restricted to countries outside the US (e.g., roles that are ONLY for the Philippines, India, UK, etc.).

    Job Title: {title}
    Description Extract: {description[:2000]}...

    Output ONLY valid JSON in this exact format. Do not include introductory/concluding text or markdown codeblocks:
    {{
      "is_cyber_role": true/false,
      "rationale": "One brief sentence explaining how it hits the parameters, or exactly why it was rejected."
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
        result_text = response.json().get("response", "")
        return json.loads(result_text)
    except Exception:
        return None

def log_to_markdown(title, company, link, rationale):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    with open(OUTPUT_FILE, "a", encoding="utf-8") as f:
        f.write(f"### {title} — {company.upper()}\n")
        f.write(f"* **Found:** {timestamp}\n")
        f.write(f"* **Link:** {link}\n")
        f.write(f"* **Triage Analysis:** {rationale}\n")
        f.write("\n---\n\n")

def main():
    seen_jobs = load_seen_jobs()
    
    with open(OUTPUT_FILE, "a", encoding="utf-8") as f:
        f.write(f"\n# Job Search Digest Run: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n\n")

    # --- GREENHOUSE PROCESSING ---
    for company in GREENHOUSE_BOARDS:
        print(f"\nFetching GREENHOUSE roles from {company.upper()}...")
        try:
            response = requests.get(f"https://boards-api.greenhouse.io/v1/boards/{company}/jobs", timeout=15)
        except requests.exceptions.RequestException:
            print(f"  Warning: Skipping {company}: Network timeout or connection error.")
            continue

        if response.status_code != 200:
            print(f"  Warning: Skipping {company}: Board not found.")
            continue

        jobs = response.json().get("jobs", [])
        
        for job in jobs:
            job_id = str(job.get('id'))
            if job_id in seen_jobs:
                continue

            title = job.get('title')
            link = job.get('absolute_url')
            print(f"  Analyzing: {title}...")
            
            try:
                detail_url = f"https://boards-api.greenhouse.io/v1/boards/{company}/jobs/{job_id}"
                detail_response = requests.get(detail_url, timeout=15)
                
                if detail_response.status_code == 200:
                    clean_text = strip_html(detail_response.json().get('content', ''))
                    evaluation = evaluate_job_with_ollama(title, clean_text)
                    
                    if evaluation and evaluation.get("is_cyber_role"):
                         print(f"    Match Found")
                         log_to_markdown(title, company, link, evaluation.get("rationale", ""))
                    
                    mark_as_seen(job_id)
                    seen_jobs.add(job_id)
            except requests.exceptions.RequestException:
                print(f"    Warning: Failed to fetch details: Connection timed out.")
                continue

    # --- LEVER PROCESSING ---
    for company in LEVER_BOARDS:
        print(f"\nFetching LEVER roles from {company.upper()}...")
        try:
            response = requests.get(f"https://api.lever.co/v0/postings/{company}?mode=json", timeout=15)
        except requests.exceptions.RequestException:
            print(f"  Warning: Skipping {company}: Network timeout or connection error.")
            continue

        if response.status_code != 200:
            print(f"  Warning: Skipping {company}: Board not found.")
            continue

        jobs = response.json()
        
        for job in jobs:
            job_id = str(job.get('id'))
            if job_id in seen_jobs:
                continue

            title = job.get('text', '')
            link = job.get('hostedUrl', '')
            description = job.get('descriptionPlain', '') 
            
            print(f"  Analyzing: {title}...")
            
            evaluation = evaluate_job_with_ollama(title, description)
            
            if evaluation and evaluation.get("is_cyber_role"):
                 print(f"    Match Found")
                 log_to_markdown(title, company, link, evaluation.get("rationale", ""))
            
            mark_as_seen(job_id)
            seen_jobs.add(job_id)

    print(f"\nRun Complete. Matches are in: '{OUTPUT_FILE}'")

if __name__ == "__main__":
    main()