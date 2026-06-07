import re
from typing import Dict, List

# Comprehensive exclusion layer to wipe out irrelevant resume vocabulary and noise
TECHNICAL_EXCLUSIONS = {
    # Programming Concepts, Frameworks & Libraries
    "oops", "file handling", "billing system", "query interface", "database",
    "python libraries", "c language", "structure", "location tracking", "packages",
    "logical thinking", "basics", "java", "python", "sqlite", "langchain", 
    "opencagegeocode", "cybersecurity", "ai ml", "space technology", "power bi", 
    "object-oriented programming", "google colab", "jupyternotebook", 
    "c language key concepts", "c", "sql", "html", "css", "javascript",
    
    # Structural Resume Vocabulary & Academic Headings
    "gpa", "bachelor", "computer science", "engineering", "undergraduated student",
    "work experience", "education", "project", "skills", "technologies", 
    "bachelor of computer science", "bachelor of computer science and engineering", 
    "ramco institue of technology", "ramco", "institue of technology", "psyliq", 
    "python developer", "developer", "student", "learned", "quotes", "quotes writer", 
    "story writer", "researcher", "gained experience", "real time based tasks",
    "september", "november", "august", "june", "january", "march", "april", "2023", "2024"
}

def run_ner(text: str) -> Dict[str, List[str]]:
    """
    Processes input text using SpaCy's en_core_web_sm model to extract 
    relevant Named Entities (PII) while systematically filtering out 
    common resume boilerplate, technical terms, and academic noise.
    """
    try:
        import spacy
        try:
            nlp = spacy.load("en_core_web_sm")
        except OSError:
            return {"error": ["SpaCy model missing. Run: python -m spacy download en_core_web_sm"]}

        # Restrict length to prevent high-latency memory blocks on huge log dumps
        doc = nlp(text[:100000])
        
        entities: Dict[str, List[str]] = {
            "PERSON": [],
            "ORG": [],
            "GPE": [],
            "LOC": [],
            "FAC": [],
        }
        
        label_map = {
            "PERSON": "Person Names",
            "ORG": "Organizations",
            "GPE": "Locations / Cities",
            "LOC": "Locations",
            "FAC": "Facilities / Addresses",
        }

        for ent in doc.ents:
            if ent.label_ in entities:
                val = ent.text.strip()
                
                # Strip leading resume bullets, dots, hyphens, and whitespace blocks
                val_clean = re.sub(r'^[\u2022\u00b7\u25cf\s\-]+', '', val).strip()
                val_lower = val_clean.lower()
                
                # 1. Drop matches that are empty or belong to our comprehensive exclusion matrix
                if not val_lower or val_lower in TECHNICAL_EXCLUSIONS:
                    continue
                    
                # 2. Drop fragments that match academic phrases partially or fully
                if any(phrase in val_lower for phrase in ["bachelor", "computer science", "engineering", "institue"]):
                    continue
                    
                # 3. Suppress code fragments, syntax noise, short snippets or punctuation errors
                if len(val_clean) < 2 or any(char in val_clean for char in ['(', ')', '{', '}', '[', ']', '=', ':', '<', '>']):
                    continue
                    
                # 4. Clean up trailing artifacts left by raw file converters
                if val_clean.endswith(" -") or val_clean.endswith(":"):
                    val_clean = val_clean.rstrip(" -:").strip()

                # Deduplicate and append cleanly parsed entity nodes
                if val_clean and val_clean not in entities[ent.label_]:
                    entities[ent.label_].append(val_clean)

        # Re-map labels to match web dashboard templates while filtering out empty sets
        return {
            label_map.get(k, k): v
            for k, v in entities.items()
            if v
        }
        
    except ImportError:
        return {"error": ["SpaCy is not installed."]}
    except Exception as e:
        return {"error": [str(e)]}