import os
import datetime
from google import genai

# --- Configuration ---
gemini_api_key = os.getenv("GEMINI_API_KEY")
RESUME_FILE = "master_resume.md"
OUTPUT_DIR = "Targeted_Applications"

# Initialize the modernized Gemini Client
client = genai.Client(api_key=API_KEY)

def read_master_resume():
    if not os.path.exists(RESUME_FILE):
        print(f"❌ Error: Could not find '{RESUME_FILE}' in this directory.")
        return None
    with open(RESUME_FILE, "r", encoding="utf-8") as f:
        return f.read()

def generate_materials(master_resume, job_description):
    print("\n🧠 Analyzing target requirements against the Mayo golden standard profile...")
    
    prompt = f"""
    You are an unyielding, elite technical resume writer specializing in high-velocity ATS optimization for top-tier healthcare and corporate infrastructures.
    Your mission is to output a FULL, complete Chronological Resume and a highly tailored 4-paragraph Cover Letter matching the exact baseline style of the provided Golden Standard examples.

    === CRITICAL REFERENCE PROFILE (THE GOLDEN STANDARD) ===
    When generating documents, you must strictly replicate the stylistic, structural, and semantic parameters shown here:
    
    1. COVER LETTER GOLDEN PATTERN:
       - Paragraph 1: Direct target position identification, immediate framing as an internal professional, clear statement of intent to transition advanced credentials.
       - Paragraph 2: High-signal technical status updates (e.g., current advanced academic tracks, elite certifications like CASP+) and explicit alignment to incident containment/analysis.
       - Paragraph 3: Direct application of technical tools (e.g., Wireshark, Nessus, Proxmox lab environments) broken out by explicit sub-headers, alongside logistical alignment (stamina for 4x10 shifts).
       - Paragraph 4: Tying current operations knowledge directly to clinical workflows/data integrity standards, closing with an invitation to analyze technical portfolios.
       
    2. RESUME GOLDEN PATTERN:
       - Summary: Frame the identity as a Cybersecurity Professional and Systems Optimizer expert in "Technical Translation"—bridging the gap between network infrastructure and enterprise integrity.
       - Headings: Use these exact headings in order: Summary, Core Technical Competencies, Professional Experience, Education & Elite Certifications.
       - Constraints: Absolutely zero first-person pronouns (I, me, my). Every bullet under Professional Experience must start with a definitive, high-signal engineering action verb (e.g., Navigate, Interpret, Deliver, Achieve, Design, Conduct, Supervise, Optimize).
       - Context-Grounding: Do not hallucinate or invent new roles, tool experiences, or certifications. Map the existing master resume parameters directly into the keywords required by the target job description.

    TONE DIRECTIVE:
    Highly professional, mechanistic, direct, and matter-of-fact. Zero fluff, zero generic productivity buzzwords, and absolutely NO pre-emptive apologies or self-deprecation. State the capability and stop.

    === OUTPUT SEPARATION ===
    You must split the final output using exactly this string on its own line:
    ===FILE_SPLIT===
    Output the Cover Letter first, then the split string, then the full Resume.

    TARGET JOB DESCRIPTION:
    {job_description}

    APPLICANT MASTER RESUME DATA:
    {master_resume}
    """
    
    try:
        response = client.models.generate_content(
            model='gemini-3.1-flash-lite',
            contents=prompt
        )
        return response.text
    except Exception as e:
        print(f"❌ API Error: {e}")
        return None

def main():
    master_resume_data = read_master_resume()
    if not master_resume_data:
        return

    print("--- Gemini Application Materials Generator ---")
    print("Paste the target Job Description below. When finished, press Enter, then Ctrl+Z, then Enter to submit:")
    
    lines = []
    while True:
        try:
            line = input()
            lines.append(line)
        except EOFError:
            break
            
    job_description = "\n".join(lines).strip()
    
    if not job_description:
        print("❌ Error: Job description cannot be empty.")
        return

    result = generate_materials(master_resume_data, job_description)
    
    if result:
        if not os.path.exists(OUTPUT_DIR):
            os.makedirs(OUTPUT_DIR)
            
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        cover_letter_path = os.path.join(OUTPUT_DIR, f"Cover_Letter_{timestamp}.md")
        resume_path = os.path.join(OUTPUT_DIR, f"Resume_{timestamp}.md")
        
        if "===FILE_SPLIT===" in result:
            parts = result.split("===FILE_SPLIT===")
            cover_letter = parts[0].strip()
            resume = parts[1].strip()
            
            with open(cover_letter_path, "w", encoding="utf-8") as f:
                f.write(cover_letter)
            with open(resume_path, "w", encoding="utf-8") as f:
                f.write(resume)
                
            print(f"\n✅ Success! Targeted documents isolated inside the subfolder:")
            print(f"  📄 {cover_letter_path}")
            print(f"  📄 {resume_path}")
        else:
            print("\n⚠️ Warning: Standard splitting delimiter omitted by engine. Archiving raw text:")
            raw_path = os.path.join(OUTPUT_DIR, f"Raw_Output_{timestamp}.md")
            with open(raw_path, "w", encoding="utf-8") as f:
                f.write(result)
            print(f"  📄 {raw_path}")

if __name__ == "__main__":
    main()